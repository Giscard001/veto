/**
 * Client HTTP unique de l'application.
 *
 * Un seul mot de passe protège tout le site : il n'y a ni comptes ni rôles.
 * Le mot de passe est échangé une fois contre un jeton signé, conservé ici et
 * envoyé en en-tête sur chaque appel.
 *
 * Le jeton voyage en en-tête et non en cookie : le frontend et l'API sont sur
 * deux domaines distincts en production, et un cookie inter-domaines demande
 * une configuration fragile que rien ne justifie ici.
 */

import axios from 'axios'

/**
 * En développement, l'adresse reste relative : le proxy Vite relaie vers Django
 * sur la même origine. En production le frontend et l'API sont sur deux
 * domaines distincts (Vercel et Render), et `VITE_API_URL` doit porter
 * l'adresse complète du backend — sans quoi l'application interrogerait Vercel.
 */
const BASE = import.meta.env.VITE_API_URL
  ? `${String(import.meta.env.VITE_API_URL).replace(/\/+$/, '')}/api/v1`
  : '/api/v1'

export const api = axios.create({
  baseURL: BASE,
  headers: { 'Content-Type': 'application/json' },
  // Une requête sans délai maximal peut rester suspendue indéfiniment quand le
  // serveur s'arrête en gardant la connexion ouverte : l'écran reste alors sur
  // son état de chargement, sans jamais dire que ça a échoué. Observé serveur
  // éteint. 15 s laisse une marge confortable — un appel normal tourne autour
  // de 400 ms, et la génération d'un reçu autour de 2,5 s.
  timeout: 15_000,
})

const CLE_JETON = 'veto.acces'

export const acces = {
  jeton: () => localStorage.getItem(CLE_JETON),
  enregistrer: (jeton: string) => localStorage.setItem(CLE_JETON, jeton),
  effacer: () => localStorage.removeItem(CLE_JETON),
}

api.interceptors.request.use((config) => {
  const jeton = acces.jeton()
  if (jeton) config.headers.Authorization = `Bearer ${jeton}`
  return config
})

/** Appelé quand le jeton n'est plus accepté : l'app doit redemander le mot de passe. */
let surAccesPerdu: () => void = () => {}
export function definirSurAccesPerdu(rappel: () => void) {
  surAccesPerdu = rappel
}

api.interceptors.response.use(
  (reponse) => reponse,
  (erreur) => {
    // 401 sur autre chose que la demande d'accès : le jeton a expiré ou n'est
    // plus valide. On l'oublie et on redemande le mot de passe, plutôt que de
    // laisser l'écran échouer silencieusement.
    if (
      erreur.response?.status === 401 &&
      !String(erreur.config?.url ?? '').includes('/acces/')
    ) {
      acces.effacer()
      surAccesPerdu()
    }
    return Promise.reject(erreur)
  },
)

/** Échange le mot de passe contre un jeton de session. */
export async function ouvrirAcces(motDePasse: string) {
  const { data } = await api.post<{ jeton: string }>('/acces/', {
    mot_de_passe: motDePasse,
  })
  acces.enregistrer(data.jeton)
  return data.jeton
}

/** Extrait un message lisible d'une erreur DRF, quel que soit son format. */
export function messageErreur(
  erreur: unknown,
  defaut = 'Une erreur est survenue.',
): string {
  if (!axios.isAxiosError(erreur)) return defaut
  const donnees = erreur.response?.data as Record<string, unknown> | undefined
  if (!donnees) return erreur.message || defaut

  if (typeof donnees.detail === 'string') return donnees.detail

  // Erreurs de validation : { champ: ["message", ...] }
  const premiere = Object.values(donnees).find(
    (v) => Array.isArray(v) && typeof v[0] === 'string',
  ) as string[] | undefined
  return premiere?.[0] ?? defaut
}

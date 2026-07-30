/**
 * Client HTTP unique de l'application.
 *
 * Le jeton d'accès est court (60 min) et le rafraîchissement est transparent :
 * sur un 401, on renouvelle une seule fois et on rejoue les requêtes mises en
 * attente, pour qu'un caissier ne soit jamais déconnecté en pleine vente.
 *
 * Les jetons sont conservés dans `localStorage`. C'est le compromis habituel
 * pour une SPA sans backend de session : simple, mais lisible par un script
 * injecté. Si le contexte l'exige plus tard, la parade est de passer le
 * rafraîchissement en cookie httpOnly côté Django.
 */

import axios, {
  AxiosError,
  type AxiosRequestConfig,
  type InternalAxiosRequestConfig,
} from 'axios'

const CLE_ACCES = 'veto.jeton_acces'
const CLE_REFRESH = 'veto.jeton_refresh'

export const jetons = {
  acces: () => localStorage.getItem(CLE_ACCES),
  refresh: () => localStorage.getItem(CLE_REFRESH),
  enregistrer(acces: string, refresh?: string) {
    localStorage.setItem(CLE_ACCES, acces)
    if (refresh) localStorage.setItem(CLE_REFRESH, refresh)
  },
  effacer() {
    localStorage.removeItem(CLE_ACCES)
    localStorage.removeItem(CLE_REFRESH)
  },
}

export const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const jeton = jetons.acces()
  if (jeton) config.headers.Authorization = `Bearer ${jeton}`
  return config
})

/** Appelé quand le rafraîchissement échoue : l'app doit renvoyer vers /connexion. */
let surDeconnexion: () => void = () => {}
export function definirSurDeconnexion(rappel: () => void) {
  surDeconnexion = rappel
}

let rafraichissementEnCours: Promise<string> | null = null

async function rafraichirJeton(): Promise<string> {
  const refresh = jetons.refresh()
  if (!refresh) throw new Error('Aucun jeton de rafraîchissement.')

  // Instance nue : passer par `api` relancerait l'intercepteur en boucle.
  const { data } = await axios.post<{ access: string; refresh?: string }>(
    '/api/v1/auth/rafraichir/',
    { refresh },
  )
  jetons.enregistrer(data.access, data.refresh)
  return data.access
}

api.interceptors.response.use(
  (reponse) => reponse,
  async (erreur: AxiosError) => {
    const requete = erreur.config as AxiosRequestConfig & { _rejouee?: boolean }

    const estExpiration =
      erreur.response?.status === 401 &&
      requete &&
      !requete._rejouee &&
      !requete.url?.includes('/auth/')

    if (!estExpiration) return Promise.reject(erreur)

    requete._rejouee = true
    try {
      // Un seul rafraîchissement pour toutes les requêtes qui échouent
      // simultanément — sinon la rotation des jetons en invalide certaines.
      rafraichissementEnCours ??= rafraichirJeton().finally(() => {
        rafraichissementEnCours = null
      })
      const nouveauJeton = await rafraichissementEnCours
      requete.headers = { ...requete.headers, Authorization: `Bearer ${nouveauJeton}` }
      return api(requete)
    } catch (echec) {
      jetons.effacer()
      surDeconnexion()
      return Promise.reject(echec)
    }
  },
)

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

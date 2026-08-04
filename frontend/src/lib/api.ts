/**
 * Client HTTP unique de l'application.
 *
 * Il n'y a plus d'authentification : l'application est utilisée par une seule
 * personne, sur le poste du commerce. Aucun jeton n'est donc envoyé ni stocké.
 *
 * Conséquence à garder en tête au déploiement : l'API est ouverte à qui atteint
 * son adresse. L'accès réseau doit être restreint à la machine ou au réseau
 * local du commerce.
 */

import axios from 'axios'

export const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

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

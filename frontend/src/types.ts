/** Types partagés, alignés sur les serializers de l'API. */

export type Role = 'ADMIN' | 'VENDEUR'

export interface Utilisateur {
  id: number
  nom: string
  email: string
  role: Role
  role_libelle: string
  is_active: boolean
  date_creation: string
}

export interface ReponseConnexion {
  access: string
  refresh: string
  utilisateur: Utilisateur
}

/** Enveloppe de pagination de DRF (PageNumberPagination). */
export interface Page<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

import { createContext, use } from 'react'

import type { Utilisateur } from '@/types'

export interface ValeurAuth {
  utilisateur: Utilisateur | null
  /** `true` tant qu'on n'a pas déterminé si une session existe déjà. */
  chargement: boolean
  connecter: (email: string, motDePasse: string) => Promise<void>
  deconnecter: () => void
  estAdmin: boolean
}

export const ContexteAuth = createContext<ValeurAuth | null>(null)

export function useAuth(): ValeurAuth {
  const valeur = use(ContexteAuth)
  if (!valeur) {
    throw new Error('useAuth doit être utilisé dans un <FournisseurAuth>.')
  }
  return valeur
}

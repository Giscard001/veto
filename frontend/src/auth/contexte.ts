import { createContext, use } from 'react'

import type { Utilisateur } from '@/types'

/**
 * Identité de l'opérateur.
 *
 * Ce n'est pas de l'authentification : personne ne se connecte. L'application
 * lit simplement le nom rattaché aux écritures, pour l'afficher sur le tableau
 * de bord et le reporter sur les reçus.
 */
export interface ValeurOperateur {
  operateur: Utilisateur | null
  chargement: boolean
}

export const ContexteOperateur = createContext<ValeurOperateur | null>(null)

export function useOperateur(): ValeurOperateur {
  const valeur = use(ContexteOperateur)
  if (!valeur) {
    throw new Error('useOperateur doit être utilisé dans un <FournisseurOperateur>.')
  }
  return valeur
}

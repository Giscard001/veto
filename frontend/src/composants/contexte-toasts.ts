import { createContext, use } from 'react'

export type TonToast = 'succes' | 'erreur'

export interface Toast {
  id: number
  ton: TonToast
  message: string
}

export interface ValeurToasts {
  succes: (message: string) => void
  erreur: (message: string) => void
}

export const ContexteToasts = createContext<ValeurToasts | null>(null)

export function useToasts(): ValeurToasts {
  const valeur = use(ContexteToasts)
  if (!valeur) {
    throw new Error('useToasts doit être utilisé dans un <FournisseurToasts>.')
  }
  return valeur
}

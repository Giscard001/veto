import { useEffect, useMemo, useState, type ReactNode } from 'react'

import { api } from '@/lib/api'
import type { Utilisateur } from '@/types'

import { ContexteOperateur, type ValeurOperateur } from './contexte'

export function FournisseurOperateur({ children }: { children: ReactNode }) {
  const [operateur, setOperateur] = useState<Utilisateur | null>(null)
  const [chargement, setChargement] = useState(true)

  useEffect(() => {
    let annule = false
    api
      .get<Utilisateur>('/operateur/')
      .then(({ data }) => {
        if (!annule) setOperateur(data)
      })
      // L'identité n'est qu'un libellé : si l'appel échoue, l'application doit
      // rester utilisable. Le tableau de bord affichera simplement un nom vide.
      .catch(() => undefined)
      .finally(() => {
        if (!annule) setChargement(false)
      })

    return () => {
      annule = true
    }
  }, [])

  const valeur = useMemo<ValeurOperateur>(
    () => ({ operateur, chargement }),
    [operateur, chargement],
  )

  return <ContexteOperateur value={valeur}>{children}</ContexteOperateur>
}

import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { api, definirSurDeconnexion, jetons } from '@/lib/api'
import type { ReponseConnexion, Utilisateur } from '@/types'

import { ContexteAuth, type ValeurAuth } from './contexte'

export function FournisseurAuth({ children }: { children: ReactNode }) {
  const [utilisateur, setUtilisateur] = useState<Utilisateur | null>(null)
  const [chargement, setChargement] = useState(true)

  const deconnecter = useCallback(() => {
    jetons.effacer()
    setUtilisateur(null)
  }, [])

  // Au démarrage : si un jeton traîne, on demande à l'API qui il désigne.
  // C'est le serveur qui tranche — un jeton présent ne prouve pas une session
  // valide (expiré, compte désactivé entre-temps...).
  useEffect(() => {
    if (!jetons.acces()) {
      setChargement(false)
      return
    }

    let annule = false
    api
      .get<Utilisateur>('/auth/moi/')
      .then(({ data }) => {
        if (!annule) setUtilisateur(data)
      })
      .catch(() => {
        if (!annule) deconnecter()
      })
      .finally(() => {
        if (!annule) setChargement(false)
      })

    return () => {
      annule = true
    }
  }, [deconnecter])

  // Permet à l'intercepteur axios de vider l'état React quand le
  // rafraîchissement du jeton échoue définitivement.
  useEffect(() => {
    definirSurDeconnexion(() => setUtilisateur(null))
  }, [])

  const connecter = useCallback(async (email: string, motDePasse: string) => {
    const { data } = await api.post<ReponseConnexion>('/auth/connexion/', {
      email,
      password: motDePasse,
    })
    jetons.enregistrer(data.access, data.refresh)
    setUtilisateur(data.utilisateur)
  }, [])

  const valeur = useMemo<ValeurAuth>(
    () => ({
      utilisateur,
      chargement,
      connecter,
      deconnecter,
      estAdmin: utilisateur?.role === 'ADMIN',
    }),
    [utilisateur, chargement, connecter, deconnecter],
  )

  return <ContexteAuth value={valeur}>{children}</ContexteAuth>
}

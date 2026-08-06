import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MotionConfig } from 'motion/react'
import { useCallback, useEffect, useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { FournisseurOperateur } from '@/auth/FournisseurOperateur'
import { MiseEnPage } from '@/composants/MiseEnPage'
import { FournisseurToasts } from '@/composants/Toast'
import { acces, definirSurAccesPerdu } from '@/lib/api'
import Acces from '@/pages/Acces'
import Clients from '@/pages/Clients'
import Fournisseurs from '@/pages/Fournisseurs'
import HistoriqueVentes from '@/pages/HistoriqueVentes'
import Journal from '@/pages/Journal'
import Rapports from '@/pages/Rapports'
import Stock from '@/pages/Stock'
import TableauDeBord from '@/pages/TableauDeBord'
import Vente from '@/pages/Vente'

const clientRequetes = new QueryClient({
  defaultOptions: {
    queries: {
      // Connexion instable : on retente, mais sans acharnement sur une
      // ressource réellement absente ou interdite.
      retry: (tentatives, erreur) => {
        const statut = (erreur as { response?: { status?: number } }).response?.status
        if (statut && statut >= 400 && statut < 500) return false
        return tentatives < 2
      },
      staleTime: 30_000,
      refetchOnWindowFocus: false,
    },
  },
})

export default function App() {
  const [ouvert, setOuvert] = useState(() => Boolean(acces.jeton()))

  // Quand le serveur refuse le jeton — expiré, ou mot de passe changé — on
  // revient à l'écran de saisie plutôt que de laisser les écrans échouer.
  const fermer = useCallback(() => setOuvert(false), [])
  useEffect(() => {
    definirSurAccesPerdu(fermer)
  }, [fermer])

  if (!ouvert) {
    return (
      <MotionConfig reducedMotion="user">
        <Acces onOuvert={() => setOuvert(true)} />
      </MotionConfig>
    )
  }

  return (
    <QueryClientProvider client={clientRequetes}>
      {/* La règle CSS `prefers-reduced-motion` ne touche pas les animations
          pilotées en JavaScript. `reducedMotion="user"` fait que Motion suit
          lui aussi la préférence système : sans elle, la moitié du mouvement
          resterait active pour les personnes qui l'ont désactivé. */}
      <MotionConfig reducedMotion="user">
        <BrowserRouter>
          <FournisseurOperateur>
            <FournisseurToasts>
              {/* Plus de route protégée : l'application n'authentifie personne
                  et toutes les sections sont accessibles directement. */}
              <Routes>
                <Route element={<MiseEnPage />}>
                  <Route index element={<TableauDeBord />} />
                  <Route path="vente" element={<Vente />} />
                  <Route path="ventes" element={<HistoriqueVentes />} />
                  <Route path="stock" element={<Stock />} />
                  <Route path="clients" element={<Clients />} />
                  <Route path="fournisseurs" element={<Fournisseurs />} />
                  <Route path="rapports" element={<Rapports />} />
                  <Route path="journal" element={<Journal />} />
                </Route>

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </FournisseurToasts>
          </FournisseurOperateur>
        </BrowserRouter>
      </MotionConfig>
    </QueryClientProvider>
  )
}

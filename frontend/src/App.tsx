import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { MotionConfig } from 'motion/react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { FournisseurAuth } from '@/auth/FournisseurAuth'
import { RouteProtegee } from '@/auth/RouteProtegee'
import { MiseEnPage } from '@/composants/MiseEnPage'
import { FournisseurToasts } from '@/composants/Toast'
import Clients from '@/pages/Clients'
import Connexion from '@/pages/Connexion'
import Fournisseurs from '@/pages/Fournisseurs'
import HistoriqueVentes from '@/pages/HistoriqueVentes'
import Journal from '@/pages/Journal'
import Rapports from '@/pages/Rapports'
import Stock from '@/pages/Stock'
import TableauDeBord from '@/pages/TableauDeBord'
import Utilisateurs from '@/pages/Utilisateurs'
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
  return (
    <QueryClientProvider client={clientRequetes}>
      {/* La règle CSS `prefers-reduced-motion` ne touche pas les animations
          pilotées en JavaScript. `reducedMotion="user"` fait que Motion suit
          lui aussi la préférence système : sans elle, la moitié du mouvement
          resterait active pour les personnes qui l'ont désactivé. */}
      <MotionConfig reducedMotion="user">
        <BrowserRouter>
          <FournisseurAuth>
            <FournisseurToasts>
              <Routes>
                <Route path="/connexion" element={<Connexion />} />

                <Route element={<RouteProtegee />}>
                  <Route element={<MiseEnPage />}>
                    <Route index element={<TableauDeBord />} />
                    <Route path="stock" element={<Stock />} />
                    <Route path="fournisseurs" element={<Fournisseurs />} />
                    <Route path="vente" element={<Vente />} />
                    <Route path="ventes" element={<HistoriqueVentes />} />
                    <Route path="clients" element={<Clients />} />
                  </Route>
                </Route>

                <Route element={<RouteProtegee adminSeulement />}>
                  <Route element={<MiseEnPage />}>
                    <Route path="rapports" element={<Rapports />} />
                    <Route path="journal" element={<Journal />} />
                    <Route path="utilisateurs" element={<Utilisateurs />} />
                  </Route>
                </Route>

                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </FournisseurToasts>
          </FournisseurAuth>
        </BrowserRouter>
      </MotionConfig>
    </QueryClientProvider>
  )
}

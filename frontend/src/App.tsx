import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'

import { FournisseurAuth } from '@/auth/FournisseurAuth'
import { RouteProtegee } from '@/auth/RouteProtegee'
import { MiseEnPage } from '@/composants/MiseEnPage'
import { FournisseurToasts } from '@/composants/Toast'
import Connexion from '@/pages/Connexion'
import Fournisseurs from '@/pages/Fournisseurs'
import HistoriqueVentes from '@/pages/HistoriqueVentes'
import { SectionAVenir } from '@/pages/SectionAVenir'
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
  return (
    <QueryClientProvider client={clientRequetes}>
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
                  <Route
                    path="clients"
                    element={
                      <SectionAVenir
                        titre="Clients"
                        sousTitre="Particuliers et professionnels."
                        phase="Phase 3 — Clients"
                        contenu="Fiches clients et historique d'achats. La vente reste possible sans client identifié."
                      />
                    }
                  />
                </Route>
              </Route>

              <Route element={<RouteProtegee adminSeulement />}>
                <Route element={<MiseEnPage />}>
                  <Route
                    path="rapports"
                    element={
                      <SectionAVenir
                        titre="Rapports"
                        sousTitre="Analyse de l'activité."
                        phase="Phase 4 — Tableau de bord & rapports"
                        contenu="Top produits, valeur du stock, produits périmés, ventes par période, exports CSV et PDF."
                      />
                    }
                  />
                </Route>
              </Route>

              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </FournisseurToasts>
        </FournisseurAuth>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

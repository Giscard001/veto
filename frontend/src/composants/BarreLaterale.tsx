import {
  BarChart3,
  Boxes,
  LayoutDashboard,
  ReceiptText,
  ScrollText,
  ShoppingCart,
  Truck,
  Users,
} from 'lucide-react'
import { motion } from 'motion/react'
import { NavLink } from 'react-router'

import { useOperateur } from '@/auth/contexte'
import { cn } from '@/lib/utils'

interface Entree {
  vers: string
  libelle: string
  Icone: typeof LayoutDashboard
}

const ENTREES: Entree[] = [
  { vers: '/', libelle: 'Tableau de bord', Icone: LayoutDashboard },
  { vers: '/vente', libelle: 'Vente', Icone: ShoppingCart },
  { vers: '/ventes', libelle: 'Historique', Icone: ReceiptText },
  { vers: '/stock', libelle: 'Stock', Icone: Boxes },
  { vers: '/clients', libelle: 'Clients', Icone: Users },
  { vers: '/fournisseurs', libelle: 'Fournisseurs', Icone: Truck },
  { vers: '/rapports', libelle: 'Rapports', Icone: BarChart3 },
  { vers: '/journal', libelle: 'Journal', Icone: ScrollText },
]

export function BarreLaterale({ onNaviguer }: { onNaviguer?: () => void }) {
  const { operateur } = useOperateur()

  return (
    <aside className="border-bordure bg-surface-elevee flex h-full w-64 shrink-0 flex-col border-r">
      <div className="px-6 py-6">
        <p className="font-display text-vert-profond text-2xl leading-none font-semibold">
          Veto
        </p>
        <p className="text-texte-doux mt-1 text-xs">Gestion vétérinaire</p>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3">
        {ENTREES.map(({ vers, libelle, Icone }) => (
          <NavLink
            key={vers}
            to={vers}
            end={vers === '/'}
            onClick={onNaviguer}
            className={({ isActive }) =>
              cn(
                'relative flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                isActive
                  ? 'text-vert-profond'
                  : 'text-texte-doux hover:bg-surface-sourde hover:text-texte',
              )
            }
          >
            {({ isActive }) => (
              <>
                {isActive && (
                  // `layoutId` fait glisser le fond d'un onglet à l'autre
                  // plutôt que de le faire clignoter.
                  <motion.span
                    layoutId="onglet-actif"
                    className="bg-vert-profond/10 absolute inset-0 rounded-lg"
                    transition={{ duration: 0.22, ease: [0.32, 0.72, 0, 1] }}
                  />
                )}
                <Icone className="relative size-4.5" aria-hidden />
                <span className="relative">{libelle}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Plus de déconnexion : il n'y a pas de session à quitter. Le nom reste
          affiché parce qu'il figure sur les reçus. */}
      <div className="border-bordure border-t px-6 py-4">
        <p className="truncate text-sm font-medium">{operateur?.nom}</p>
        <p className="text-texte-doux text-xs">Opérateur</p>
      </div>
    </aside>
  )
}

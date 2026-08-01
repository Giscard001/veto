import {
  BarChart3,
  Boxes,
  LayoutDashboard,
  LogOut,
  ReceiptText,
  ScrollText,
  ShoppingCart,
  Truck,
  UserCog,
  Users,
} from 'lucide-react'
import { motion } from 'motion/react'
import { NavLink } from 'react-router'

import { useAuth } from '@/auth/contexte'
import { cn } from '@/lib/utils'

interface Entree {
  vers: string
  libelle: string
  Icone: typeof LayoutDashboard
  adminSeulement?: boolean
}

const ENTREES: Entree[] = [
  { vers: '/', libelle: 'Tableau de bord', Icone: LayoutDashboard },
  { vers: '/vente', libelle: 'Vente', Icone: ShoppingCart },
  { vers: '/ventes', libelle: 'Historique', Icone: ReceiptText },
  { vers: '/stock', libelle: 'Stock', Icone: Boxes },
  { vers: '/clients', libelle: 'Clients', Icone: Users },
  { vers: '/fournisseurs', libelle: 'Fournisseurs', Icone: Truck },
  { vers: '/rapports', libelle: 'Rapports', Icone: BarChart3, adminSeulement: true },
  { vers: '/journal', libelle: 'Journal', Icone: ScrollText, adminSeulement: true },
  {
    vers: '/utilisateurs',
    libelle: 'Utilisateurs',
    Icone: UserCog,
    adminSeulement: true,
  },
]

export function BarreLaterale({ onNaviguer }: { onNaviguer?: () => void }) {
  const { utilisateur, estAdmin, deconnecter } = useAuth()
  const entrees = ENTREES.filter((e) => !e.adminSeulement || estAdmin)

  return (
    <aside className="border-bordure bg-surface-elevee flex h-full w-64 shrink-0 flex-col border-r">
      <div className="px-6 py-6">
        <p className="font-display text-vert-profond text-2xl leading-none font-semibold">
          Veto
        </p>
        <p className="text-texte-doux mt-1 text-xs">Gestion vétérinaire</p>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3">
        {entrees.map(({ vers, libelle, Icone }) => (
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

      <div className="border-bordure border-t p-3">
        <div className="px-3 py-2">
          <p className="truncate text-sm font-medium">{utilisateur?.nom}</p>
          <p className="text-texte-doux text-xs">{utilisateur?.role_libelle}</p>
        </div>
        <button
          type="button"
          onClick={deconnecter}
          className="text-texte-doux hover:bg-surface-sourde hover:text-alerte-rouge flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors"
        >
          <LogOut className="size-4.5" aria-hidden />
          Se déconnecter
        </button>
      </div>
    </aside>
  )
}

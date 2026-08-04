import { Menu, X } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router'

import { TRANSITION_RAPIDE, variantesPage } from '@/lib/motion'

import { BanniereServeur } from './BanniereServeur'
import { BarreLaterale } from './BarreLaterale'

/** Coquille de l'application : navigation fixe, contenu animé. */
export function MiseEnPage() {
  const emplacement = useLocation()
  const [menuOuvert, setMenuOuvert] = useState(false)

  // Échap ferme le menu, et le fond ne défile pas derrière lui.
  useEffect(() => {
    if (!menuOuvert) return
    const surTouche = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMenuOuvert(false)
    }
    document.addEventListener('keydown', surTouche)
    const debordement = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.removeEventListener('keydown', surTouche)
      document.body.style.overflow = debordement
    }
  }, [menuOuvert])

  return (
    <div className="flex min-h-dvh">
      {/* Un lien d'évitement en tête de page : au clavier, on ne devrait pas
          traverser toute la navigation pour atteindre le contenu. */}
      <a
        href="#contenu"
        className="bg-vert-profond text-texte-inverse sr-only rounded-lg px-4 py-2 text-sm font-medium focus:not-sr-only focus:absolute focus:top-3 focus:left-3 focus:z-[70]"
      >
        Aller au contenu
      </a>

      {/* Desktop : la navigation est toujours là. */}
      <div className="hidden lg:block">
        <BarreLaterale />
      </div>

      {/* Mobile : elle se replie derrière un bouton, sinon elle mangerait la
          moitié d'un écran de téléphone. */}
      <AnimatePresence>
        {menuOuvert && (
          <div className="fixed inset-0 z-50 lg:hidden">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={TRANSITION_RAPIDE}
              onClick={() => setMenuOuvert(false)}
              className="bg-encre/25 absolute inset-0"
              aria-hidden
            />
            <motion.div
              initial={{ x: '-100%' }}
              animate={{ x: 0 }}
              exit={{ x: '-100%' }}
              transition={TRANSITION_RAPIDE}
              className="absolute inset-y-0 left-0"
            >
              <BarreLaterale onNaviguer={() => setMenuOuvert(false)} />
            </motion.div>
          </div>
        )}
      </AnimatePresence>

      <main id="contenu" className="min-w-0 flex-1 overflow-x-hidden">
        <BanniereServeur />

        <div className="border-bordure bg-surface-elevee sticky top-0 z-30 flex items-center gap-3 border-b px-4 py-3 lg:hidden">
          <button
            type="button"
            onClick={() => setMenuOuvert((ouvert) => !ouvert)}
            aria-label={menuOuvert ? 'Fermer le menu' : 'Ouvrir le menu'}
            aria-expanded={menuOuvert}
            className="hover:bg-surface-sourde rounded-lg p-2 transition-colors"
          >
            {menuOuvert ? (
              <X className="size-5" aria-hidden />
            ) : (
              <Menu className="size-5" aria-hidden />
            )}
          </button>
          <span className="font-display text-vert-profond text-lg font-semibold">
            Veto
          </span>
        </div>

        {/* `mode="wait"` : la page sortante finit avant l'entrante, sinon les
            deux se superposent et le contenu saute. */}
        <AnimatePresence mode="wait">
          <motion.div
            key={emplacement.pathname}
            variants={variantesPage}
            initial="initial"
            animate="animate"
            exit="exit"
            className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8 lg:py-8"
          >
            <Outlet />
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  )
}

import { AnimatePresence, motion } from 'motion/react'
import { Outlet, useLocation } from 'react-router'

import { variantesPage } from '@/lib/motion'

import { BarreLaterale } from './BarreLaterale'

/** Coquille de l'application : navigation fixe, contenu animé. */
export function MiseEnPage() {
  const emplacement = useLocation()

  return (
    <div className="flex min-h-dvh">
      <BarreLaterale />
      <main className="min-w-0 flex-1 overflow-x-hidden">
        {/* `mode="wait"` : la page sortante finit avant l'entrante, sinon les
            deux se superposent et le contenu saute. */}
        <AnimatePresence mode="wait">
          <motion.div
            key={emplacement.pathname}
            variants={variantesPage}
            initial="initial"
            animate="animate"
            exit="exit"
            className="mx-auto max-w-7xl px-8 py-8"
          >
            <Outlet />
          </motion.div>
        </AnimatePresence>
      </main>
    </div>
  )
}

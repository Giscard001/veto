import { X } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useEffect, type ReactNode } from 'react'
import { createPortal } from 'react-dom'

import { TRANSITION_DOUCE, TRANSITION_RAPIDE } from '@/lib/motion'

export function Modale({
  ouverte,
  onFermer,
  titre,
  description,
  children,
}: {
  ouverte: boolean
  onFermer: () => void
  titre: string
  description?: string
  children: ReactNode
}) {
  // Échap ferme, et le fond de page ne défile pas derrière la modale.
  useEffect(() => {
    if (!ouverte) return

    const surTouche = (evenement: KeyboardEvent) => {
      if (evenement.key === 'Escape') onFermer()
    }
    document.addEventListener('keydown', surTouche)
    const debordementInitial = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      document.removeEventListener('keydown', surTouche)
      document.body.style.overflow = debordementInitial
    }
  }, [ouverte, onFermer])

  // Rendue dans <body> plutôt que dans l'arbre courant : sinon la modale vit
  // à l'intérieur du conteneur animé des routes et de son `overflow-hidden`,
  // qui la ferait bouger avec la page et pourrait la rogner.
  return createPortal(
    <AnimatePresence>
      {ouverte && (
        // `key` obligatoire : AnimatePresence identifie ses enfants par leur
        // clé pour savoir lequel entre et lequel sort.
        <motion.div
          key="modale"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={TRANSITION_RAPIDE}
          className="fixed inset-0 z-50 grid place-items-center overflow-y-auto p-4"
        >
          <div onClick={onFermer} className="bg-encre/25 fixed inset-0" aria-hidden />
          <motion.div
            role="dialog"
            aria-modal="true"
            aria-label={titre}
            initial={{ opacity: 0, y: 12, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 8, scale: 0.99 }}
            transition={TRANSITION_DOUCE}
            className="rounded-carte border-bordure bg-surface-elevee relative w-full max-w-lg border p-6 shadow-lg"
          >
            <div className="mb-5 flex items-start justify-between gap-4">
              <div>
                <h2 className="font-display text-encre text-xl font-semibold">{titre}</h2>
                {description && (
                  <p className="text-texte-doux mt-1 text-sm">{description}</p>
                )}
              </div>
              <button
                type="button"
                onClick={onFermer}
                aria-label="Fermer"
                className="text-texte-doux hover:bg-surface-sourde hover:text-texte -mt-1 -mr-1 rounded-lg p-1.5 transition-colors"
              >
                <X className="size-4.5" aria-hidden />
              </button>
            </div>
            {children}
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>,
    document.body,
  )
}

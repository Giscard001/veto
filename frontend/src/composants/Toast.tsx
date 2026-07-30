/**
 * Toasts de confirmation et d'erreur.
 *
 * Un toast de succès s'efface seul : il confirme un geste déjà réussi. Un toast
 * d'erreur reste jusqu'à lecture — le caissier doit savoir que son opération
 * n'a pas eu lieu, même s'il regardait ailleurs à ce moment.
 */

import { AlertCircle, CheckCircle2, X } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useCallback, useMemo, useState, type ReactNode } from 'react'

import { TRANSITION_DOUCE } from '@/lib/motion'

import {
  ContexteToasts,
  type Toast,
  type TonToast,
  type ValeurToasts,
} from '@/composants/contexte-toasts'

const DUREE_SUCCES = 3500

export function FournisseurToasts({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([])

  const retirer = useCallback((id: number) => {
    setToasts((actuels) => actuels.filter((toast) => toast.id !== id))
  }, [])

  const ajouter = useCallback(
    (ton: TonToast, message: string) => {
      const id = Date.now() + Math.random()
      setToasts((actuels) => [...actuels, { id, ton, message }])
      if (ton === 'succes') {
        setTimeout(() => retirer(id), DUREE_SUCCES)
      }
    },
    [retirer],
  )

  const valeur = useMemo<ValeurToasts>(
    () => ({
      succes: (message) => ajouter('succes', message),
      erreur: (message) => ajouter('erreur', message),
    }),
    [ajouter],
  )

  return (
    <ContexteToasts value={valeur}>
      {children}
      <div
        className="pointer-events-none fixed bottom-6 left-1/2 z-[60] flex w-full max-w-md -translate-x-1/2 flex-col gap-2 px-4"
        role="status"
        aria-live="polite"
      >
        <AnimatePresence initial={false}>
          {toasts.map((toast) => (
            <motion.div
              key={toast.id}
              layout
              initial={{ opacity: 0, y: 16, scale: 0.97 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: 8, scale: 0.98 }}
              transition={TRANSITION_DOUCE}
              className={
                'pointer-events-auto flex items-start gap-3 rounded-lg border px-4 py-3 text-sm shadow-md ' +
                (toast.ton === 'succes'
                  ? 'border-succes/20 bg-succes-fond text-succes'
                  : 'border-alerte-rouge/20 bg-alerte-rouge-fond text-alerte-rouge')
              }
            >
              {toast.ton === 'succes' ? (
                <CheckCircle2 className="mt-0.5 size-4.5 shrink-0" aria-hidden />
              ) : (
                <AlertCircle className="mt-0.5 size-4.5 shrink-0" aria-hidden />
              )}
              <p className="flex-1">{toast.message}</p>
              <button
                type="button"
                onClick={() => retirer(toast.id)}
                aria-label="Fermer la notification"
                className="-mt-0.5 -mr-1 rounded p-1 opacity-60 transition-opacity hover:opacity-100"
              >
                <X className="size-3.5" aria-hidden />
              </button>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </ContexteToasts>
  )
}

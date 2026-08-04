import { useQuery } from '@tanstack/react-query'
import { WifiOff } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'

import { api } from '@/lib/api'
import { TRANSITION_RAPIDE } from '@/lib/motion'

/**
 * Signale que le serveur ne répond plus.
 *
 * Le shell de l'application est mis en cache par le service worker : elle
 * s'ouvre et se navigue normalement même quand l'API est arrêtée. Sans ce
 * bandeau, rien ne distingue « le commerce n'a rien vendu » de « le serveur est
 * éteint », et on peut saisir une vente entière avant de découvrir qu'elle
 * n'est pas enregistrable.
 */
export function BanniereServeur() {
  const { isError } = useQuery({
    queryKey: ['serveur-joignable'],
    // `/operateur/` est la route la moins coûteuse : une seule ligne lue.
    queryFn: async () => {
      await api.get('/operateur/')
      return true
    },
    refetchInterval: 20_000,
    refetchIntervalInBackground: false,
    retry: false,
    // Sans cela, l'état resterait en succès pendant tout le `staleTime` et le
    // bandeau mettrait une minute à apparaître.
    staleTime: 0,
  })

  return (
    <AnimatePresence>
      {isError && (
        <motion.div
          initial={{ opacity: 0, y: -8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={TRANSITION_RAPIDE}
          role="alert"
          className="bg-alerte-rouge sticky top-0 z-40 flex items-center justify-center gap-2 px-4 py-2 text-center text-sm font-medium text-white"
        >
          <WifiOff className="size-4 shrink-0" aria-hidden />
          <span>
            Serveur injoignable. Les chiffres affichés peuvent être périmés et aucune
            vente ne peut être enregistrée.
          </span>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

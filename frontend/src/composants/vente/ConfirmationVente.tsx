import { Check, FileText, Printer } from 'lucide-react'
import { motion } from 'motion/react'

import { ouvrirRecu } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Modale } from '@/composants/Modale'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { montant } from '@/lib/format'
import type { Vente } from '@/types'

/**
 * Le « moment signature » du plan (section 6).
 *
 * C'est le seul endroit où l'on se permet une animation marquée : la validation
 * d'une vente est l'acte que le caissier répète des dizaines de fois par jour,
 * et il doit voir sans ambiguïté qu'elle est passée. Tout le reste de
 * l'interface reste sobre.
 */
export function ConfirmationVente({
  vente,
  onFermer,
}: {
  vente: Vente
  onFermer: () => void
}) {
  const toasts = useToasts()

  async function imprimer(gabarit: 'TICKET' | 'A5') {
    try {
      await ouvrirRecu(vente.id, gabarit)
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "Le reçu n'a pas pu être ouvert."))
    }
  }

  return (
    <Modale ouverte onFermer={onFermer} titre="Vente enregistrée">
      <div className="flex flex-col items-center py-2 text-center">
        <motion.span
          initial={{ scale: 0.4, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ type: 'spring', stiffness: 380, damping: 22 }}
          className="bg-succes-fond text-succes grid size-16 place-items-center rounded-full"
        >
          <motion.span
            initial={{ pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{ delay: 0.12, duration: 0.3 }}
          >
            <Check className="size-8" strokeWidth={2.5} aria-hidden />
          </motion.span>
        </motion.span>

        <motion.p
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="chiffres text-encre mt-5 text-3xl font-semibold"
        >
          {montant(vente.total)}
        </motion.p>
        <motion.p
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.16 }}
          className="text-texte-doux code mt-1 text-sm"
        >
          {vente.numero}
        </motion.p>
        {vente.client_nom && (
          <motion.p
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ delay: 0.18 }}
            className="text-texte-doux mt-1 text-sm"
          >
            {vente.client_nom}
          </motion.p>
        )}

        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.22 }}
          className="mt-7 flex w-full gap-2"
        >
          <Bouton
            variante="secondaire"
            className="flex-1"
            onClick={() => imprimer('TICKET')}
          >
            <Printer className="size-4" aria-hidden />
            Ticket
          </Bouton>
          <Bouton variante="secondaire" className="flex-1" onClick={() => imprimer('A5')}>
            <FileText className="size-4" aria-hidden />
            A5
          </Bouton>
          <Bouton className="flex-1" onClick={onFermer} autoFocus>
            Vente suivante
          </Bouton>
        </motion.div>
      </div>
    </Modale>
  )
}

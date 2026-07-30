import { Construction } from 'lucide-react'

import { Carte } from '@/composants/Carte'
import { EnTetePage } from '@/composants/EnTetePage'

/**
 * Emplacement d'une section pas encore développée.
 *
 * La navigation complète existe dès la Phase 0 pour valider la structure avec
 * le client ; chaque écran indique franchement la phase qui l'apportera.
 */
export function SectionAVenir({
  titre,
  sousTitre,
  phase,
  contenu,
}: {
  titre: string
  sousTitre: string
  phase: string
  contenu: string
}) {
  return (
    <>
      <EnTetePage titre={titre} sousTitre={sousTitre} />
      <Carte className="flex items-start gap-4">
        <span className="bg-surface-sourde text-texte-doux grid size-10 shrink-0 place-items-center rounded-lg">
          <Construction className="size-5" aria-hidden />
        </span>
        <div>
          <p className="font-medium">{phase}</p>
          <p className="text-texte-doux mt-1 text-sm">{contenu}</p>
        </div>
      </Carte>
    </>
  )
}

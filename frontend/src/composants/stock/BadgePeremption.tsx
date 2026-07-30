import { Badge } from '@/composants/Badge'
import { date as formaterDate } from '@/lib/format'
import type { Lot } from '@/types'

/** Seuil d'alerte ambre côté interface, aligné sur le défaut du serveur. */
const SEUIL_PROCHE_JOURS = 60

/**
 * Traduit une date de péremption en signal visuel.
 *
 * Trois états seulement : périmé (rouge, bloquant), bientôt périmé (ambre, à
 * écouler), valide (neutre). Multiplier les paliers rendrait la lecture en
 * caisse plus lente, pas plus précise.
 */
export function BadgePeremption({ lot }: { lot: Lot }) {
  if (lot.est_perime) {
    return <Badge ton="danger">Périmé le {formaterDate(lot.date_peremption)}</Badge>
  }

  if (lot.jours_avant_peremption <= SEUIL_PROCHE_JOURS) {
    return (
      <Badge ton="attention">
        {lot.jours_avant_peremption === 0
          ? "Périme aujourd'hui"
          : `Périme dans ${lot.jours_avant_peremption} j`}
      </Badge>
    )
  }

  return <span className="text-texte-doux">{formaterDate(lot.date_peremption)}</span>
}

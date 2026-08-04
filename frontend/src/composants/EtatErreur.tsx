import { AlertCircle, RefreshCw } from 'lucide-react'

import { Bouton } from './Bouton'
import { Carte } from './Carte'

/**
 * Affiché à la place des chiffres quand leur chargement a échoué.
 *
 * Sans lui, une requête en erreur laisse les composants retomber sur leurs
 * valeurs par défaut et afficher « 0 FCFA » — ce qui se lit comme une journée
 * sans vente. Dans un commerce, croire n'avoir rien vendu à cause d'un serveur
 * arrêté est une erreur coûteuse : mieux vaut ne rien afficher et le dire.
 */
export function EtatErreur({
  titre = 'Chiffres indisponibles',
  message = "Le serveur n'a pas répondu. Les montants affichés seraient faux, ils ne sont donc pas affichés.",
  onReessayer,
}: {
  titre?: string
  message?: string
  onReessayer?: () => void
}) {
  return (
    <Carte className="border-alerte-ambre/40">
      <div className="flex items-start gap-3">
        <AlertCircle className="text-alerte-ambre mt-0.5 size-5 shrink-0" aria-hidden />
        <div className="flex-1">
          <p className="font-medium">{titre}</p>
          <p className="text-texte-doux mt-1 text-sm">{message}</p>
          {onReessayer && (
            <Bouton
              variante="secondaire"
              taille="sm"
              onClick={onReessayer}
              className="mt-3"
            >
              <RefreshCw className="size-4" aria-hidden />
              Réessayer
            </Bouton>
          )}
        </div>
      </div>
    </Carte>
  )
}

import { useState } from 'react'

import { useJournal } from '@/api/requetes'
import { Badge } from '@/composants/Badge'
import { EnTetePage } from '@/composants/EnTetePage'
import { Selection } from '@/composants/Champ'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { dateHeure } from '@/lib/format'
import type { ActionJournal, EntreeJournal } from '@/types'

const ACTIONS: { valeur: string; libelle: string }[] = [
  { valeur: '', libelle: 'Toutes les actions' },
  { valeur: 'RECEPTION_STOCK', libelle: 'Réception de stock' },
  { valeur: 'SORTIE_STOCK', libelle: 'Sortie de stock' },
  { valeur: 'ANNULATION_VENTE', libelle: 'Annulation de vente' },
  { valeur: 'CREATION', libelle: 'Création' },
  { valeur: 'MODIFICATION', libelle: 'Modification' },
  { valeur: 'DESACTIVATION', libelle: 'Désactivation' },
  { valeur: 'REACTIVATION', libelle: 'Réactivation' },
]

/** Les actions qui retirent ou annulent quelque chose méritent d'être repérables. */
const TONS: Partial<Record<ActionJournal, 'danger' | 'attention' | 'succes'>> = {
  ANNULATION_VENTE: 'danger',
  DESACTIVATION: 'danger',
  SORTIE_STOCK: 'attention',
  RECEPTION_STOCK: 'succes',
}

export default function Journal() {
  const [action, setAction] = useState('')
  const { data, isPending } = useJournal({
    action: action || undefined,
    page_size: 100,
  })

  const colonnes: Colonne<EntreeJournal>[] = [
    {
      cle: 'date',
      entete: 'Date',
      rendu: (e) => <span className="chiffres">{dateHeure(e.date)}</span>,
    },
    { cle: 'utilisateur', entete: 'Utilisateur', rendu: (e) => e.utilisateur_nom },
    {
      cle: 'action',
      entete: 'Action',
      rendu: (e) => <Badge ton={TONS[e.action]}>{e.action_libelle}</Badge>,
    },
    {
      cle: 'description',
      entete: 'Détail',
      rendu: (e) => (
        <div>
          <p>{e.description}</p>
          {/* Le détail d'un changement de prix est la seule information que la
              modification a détruite : elle mérite d'être visible sans clic. */}
          {typeof e.details?.prix_vente === 'object' && e.details.prix_vente && (
            <p className="chiffres text-texte-doux text-xs">
              {String((e.details.prix_vente as Record<string, string>).avant)} →{' '}
              {String((e.details.prix_vente as Record<string, string>).apres)} FCFA
            </p>
          )}
        </div>
      ),
    },
  ]

  return (
    <>
      <EnTetePage
        titre="Journal d'activité"
        sousTitre="Qui a fait quoi, et quand. Les entrées ne peuvent être ni modifiées ni supprimées."
      />

      <div className="mb-4 max-w-xs">
        <Selection
          label="Filtrer"
          value={action}
          onChange={(e) => setAction(e.target.value)}
          options={ACTIONS}
        />
      </div>

      <Tableau
        colonnes={colonnes}
        lignes={data?.results ?? []}
        cleDeLigne={(e) => e.id}
        chargement={isPending}
        messageVide="Aucune activité enregistrée."
      />
    </>
  )
}

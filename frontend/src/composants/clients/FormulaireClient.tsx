import { useState, type FormEvent } from 'react'

import { useEnregistrerClient } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Champ, Selection, ZoneTexte } from '@/composants/Champ'
import { Modale } from '@/composants/Modale'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import type { Client, TypeClient } from '@/types'

const TYPES: { valeur: TypeClient; libelle: string }[] = [
  { valeur: 'PARTICULIER', libelle: 'Particulier' },
  { valeur: 'PROFESSIONNEL', libelle: 'Professionnel' },
]

export function FormulaireClient({
  ouvert,
  onFermer,
  client,
  onEnregistre,
}: {
  ouvert: boolean
  onFermer: () => void
  client?: Client | null
  /** Permet à la caisse de sélectionner aussitôt la fiche qu'elle vient de créer. */
  onEnregistre?: (client: Client) => void
}) {
  const enregistrer = useEnregistrerClient()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = new FormData(evenement.currentTarget)
    try {
      const enregistre = await enregistrer.mutateAsync({
        id: client?.id,
        nom: String(formulaire.get('nom')),
        type: String(formulaire.get('type')) as TypeClient,
        telephone: String(formulaire.get('telephone') ?? ''),
        remarques: String(formulaire.get('remarques') ?? ''),
      })
      toasts.succes(client ? 'Fiche modifiée.' : 'Client ajouté.')
      onEnregistre?.(enregistre)
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "La fiche n'a pas pu être enregistrée."))
    }
  }

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre={client ? 'Modifier la fiche' : 'Nouveau client'}
      description={
        client ? undefined : 'Le type est informatif : le prix est le même pour tous.'
      }
    >
      <form onSubmit={soumettre} className="space-y-4">
        <Champ label="Nom" name="nom" required autoFocus defaultValue={client?.nom} />

        <div className="grid grid-cols-2 gap-4">
          <Selection
            label="Type"
            name="type"
            required
            defaultValue={client?.type ?? 'PARTICULIER'}
            options={TYPES}
          />
          <Champ
            label="Téléphone"
            name="telephone"
            type="tel"
            defaultValue={client?.telephone}
          />
        </div>

        <ZoneTexte label="Remarques" name="remarques" defaultValue={client?.remarques} />

        {erreur && (
          <p
            role="alert"
            className="bg-alerte-rouge-fond text-alerte-rouge rounded-lg px-3 py-2 text-sm"
          >
            {erreur}
          </p>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Bouton type="button" variante="secondaire" onClick={onFermer}>
            Annuler
          </Bouton>
          <Bouton type="submit" disabled={enregistrer.isPending}>
            {enregistrer.isPending ? 'Enregistrement…' : 'Enregistrer'}
          </Bouton>
        </div>
      </form>
    </Modale>
  )
}

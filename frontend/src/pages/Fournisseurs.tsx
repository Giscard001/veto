import { Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import { useEnregistrerFournisseur, useFournisseurs, useLots } from '@/api/requetes'
import { useAuth } from '@/auth/contexte'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { Champ, ZoneTexte } from '@/composants/Champ'
import { EnTetePage } from '@/composants/EnTetePage'
import { Modale } from '@/composants/Modale'
import { BadgePeremption } from '@/composants/stock/BadgePeremption'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { date as formaterDate, montant, nombre } from '@/lib/format'
import type { Fournisseur, Lot } from '@/types'

export default function Fournisseurs() {
  const { estAdmin } = useAuth()
  const { data, isPending } = useFournisseurs()
  const [formulaire, setFormulaire] = useState<{
    ouvert: boolean
    fournisseur?: Fournisseur
  }>({ ouvert: false })
  const [historique, setHistorique] = useState<Fournisseur | null>(null)

  const colonnes: Colonne<Fournisseur>[] = [
    {
      cle: 'nom',
      entete: 'Fournisseur',
      rendu: (f) => <span className="font-medium">{f.nom}</span>,
    },
    {
      cle: 'contact',
      entete: 'Contact',
      rendu: (f) => f.contact || <span className="text-texte-doux">—</span>,
    },
    {
      cle: 'lots',
      entete: 'Lots reçus',
      numerique: true,
      rendu: (f) => nombre(f.nombre_lots),
    },
    {
      cle: 'etat',
      entete: 'État',
      rendu: (f) => (f.actif ? null : <Badge>Désactivé</Badge>),
    },
    ...(estAdmin
      ? [
          {
            cle: 'actions',
            entete: '',
            rendu: (f: Fournisseur) => (
              <Bouton
                variante="discret"
                taille="sm"
                onClick={(evenement) => {
                  evenement.stopPropagation()
                  setFormulaire({ ouvert: true, fournisseur: f })
                }}
              >
                Modifier
              </Bouton>
            ),
          },
        ]
      : []),
  ]

  return (
    <>
      <EnTetePage
        titre="Fournisseurs"
        sousTitre="Provenance des lots reçus, utile en cas de rappel produit."
        actions={
          estAdmin && (
            <Bouton onClick={() => setFormulaire({ ouvert: true })}>
              <Plus className="size-4" aria-hidden />
              Fournisseur
            </Bouton>
          )
        }
      />

      <Tableau
        colonnes={colonnes}
        lignes={data?.results ?? []}
        cleDeLigne={(f) => f.id}
        chargement={isPending}
        onLigneCliquee={setHistorique}
        messageVide="Aucun fournisseur enregistré."
      />

      <FormulaireFournisseur
        ouvert={formulaire.ouvert}
        fournisseur={formulaire.fournisseur}
        onFermer={() => setFormulaire({ ouvert: false })}
      />

      {historique && (
        <HistoriqueFournisseur
          fournisseur={historique}
          onFermer={() => setHistorique(null)}
        />
      )}
    </>
  )
}

function FormulaireFournisseur({
  ouvert,
  onFermer,
  fournisseur,
}: {
  ouvert: boolean
  onFermer: () => void
  fournisseur?: Fournisseur
}) {
  const enregistrer = useEnregistrerFournisseur()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = new FormData(evenement.currentTarget)
    try {
      await enregistrer.mutateAsync({
        id: fournisseur?.id,
        nom: String(formulaire.get('nom')),
        contact: String(formulaire.get('contact') ?? ''),
        remarques: String(formulaire.get('remarques') ?? ''),
      })
      toasts.succes(fournisseur ? 'Fournisseur modifié.' : 'Fournisseur ajouté.')
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "Le fournisseur n'a pas pu être enregistré."))
    }
  }

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre={fournisseur ? 'Modifier le fournisseur' : 'Nouveau fournisseur'}
    >
      <form onSubmit={soumettre} className="space-y-4">
        <Champ label="Nom" name="nom" required defaultValue={fournisseur?.nom} />
        <Champ
          label="Contact"
          name="contact"
          defaultValue={fournisseur?.contact}
          aide="Téléphone, e-mail ou adresse"
        />
        <ZoneTexte
          label="Remarques"
          name="remarques"
          defaultValue={fournisseur?.remarques}
        />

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

function HistoriqueFournisseur({
  fournisseur,
  onFermer,
}: {
  fournisseur: Fournisseur
  onFermer: () => void
}) {
  const { data, isPending } = useLots({
    fournisseur: fournisseur.id,
    ordering: '-date_reception',
    page_size: 100,
  })

  const colonnes: Colonne<Lot>[] = [
    {
      cle: 'produit',
      entete: 'Produit',
      rendu: (lot) => (
        <div>
          <p className="font-medium">{lot.produit_nom}</p>
          <p className="code text-texte-doux text-xs">{lot.numero_lot}</p>
        </div>
      ),
    },
    {
      cle: 'reception',
      entete: 'Reçu le',
      rendu: (lot) => formaterDate(lot.date_reception),
    },
    {
      cle: 'peremption',
      entete: 'Péremption',
      rendu: (lot) => <BadgePeremption lot={lot} />,
    },
    {
      cle: 'quantite',
      entete: 'Reçu / restant',
      numerique: true,
      rendu: (lot) =>
        `${nombre(lot.quantite_initiale)} / ${nombre(lot.quantite_restante)}`,
    },
    {
      cle: 'achat',
      entete: "Prix d'achat",
      numerique: true,
      rendu: (lot) => montant(lot.prix_achat),
    },
  ]

  return (
    <Modale
      ouverte
      onFermer={onFermer}
      titre={fournisseur.nom}
      description={fournisseur.contact || 'Historique des approvisionnements'}
    >
      {fournisseur.remarques && (
        <p className="bg-surface text-texte-doux mb-4 rounded-lg px-3 py-2 text-sm">
          {fournisseur.remarques}
        </p>
      )}
      <div className="-mx-2">
        <Tableau
          colonnes={colonnes}
          lignes={data?.results ?? []}
          cleDeLigne={(lot) => lot.id}
          chargement={isPending}
          messageVide="Aucun lot reçu de ce fournisseur."
        />
      </div>
    </Modale>
  )
}

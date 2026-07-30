import { useState, type FormEvent } from 'react'

import { useLots, useSortirDuLot } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Champ, Selection, ZoneTexte } from '@/composants/Champ'
import { Modale } from '@/composants/Modale'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { date as formaterDate, montant, nombre } from '@/lib/format'
import type { Lot, MotifSortieManuelle, Produit } from '@/types'

import { BadgePeremption } from './BadgePeremption'

// VENTE et RECEPTION sont volontairement absents : l'API les refuse ici. Une
// sortie de vente doit venir de la caisse pour que le FEFO s'applique, et une
// réception est une entrée.
const MOTIFS: { valeur: MotifSortieManuelle; libelle: string }[] = [
  { valeur: 'CASSE', libelle: 'Casse' },
  { valeur: 'PEREMPTION', libelle: 'Péremption' },
  { valeur: 'INVENTAIRE', libelle: "Ajustement d'inventaire" },
  { valeur: 'RETOUR', libelle: 'Retour client' },
  { valeur: 'AUTRE', libelle: 'Autre' },
]

export function DetailProduit({
  produit,
  onFermer,
  peutModifier,
}: {
  produit: Produit
  onFermer: () => void
  peutModifier: boolean
}) {
  const { data: lots, isPending } = useLots({
    produit: produit.id,
    ordering: 'date_peremption',
    page_size: 100,
  })
  const [lotEnSortie, setLotEnSortie] = useState<Lot | null>(null)

  const colonnes: Colonne<Lot>[] = [
    {
      cle: 'numero',
      entete: 'Lot',
      rendu: (lot) => <span className="code">{lot.numero_lot}</span>,
    },
    {
      cle: 'fournisseur',
      entete: 'Fournisseur',
      rendu: (lot) => lot.fournisseur_nom,
    },
    {
      cle: 'peremption',
      entete: 'Péremption',
      rendu: (lot) => <BadgePeremption lot={lot} />,
    },
    {
      cle: 'restante',
      entete: 'Restant',
      numerique: true,
      rendu: (lot) => (
        <span className={lot.quantite_restante === '0.000' ? 'text-texte-doux' : ''}>
          {nombre(lot.quantite_restante)} / {nombre(lot.quantite_initiale)}
        </span>
      ),
    },
    {
      cle: 'achat',
      entete: "Prix d'achat",
      numerique: true,
      rendu: (lot) => montant(lot.prix_achat),
    },
    {
      cle: 'reception',
      entete: 'Reçu le',
      rendu: (lot) => (
        <span className="text-texte-doux">{formaterDate(lot.date_reception)}</span>
      ),
    },
    ...(peutModifier
      ? [
          {
            cle: 'actions',
            entete: '',
            rendu: (lot: Lot) =>
              Number(lot.quantite_restante) > 0 ? (
                <Bouton
                  variante="discret"
                  taille="sm"
                  onClick={() => setLotEnSortie(lot)}
                >
                  Sortie
                </Bouton>
              ) : null,
          },
        ]
      : []),
  ]

  return (
    <>
      <Modale
        ouverte
        onFermer={onFermer}
        titre={produit.nom}
        description={`${produit.categorie_nom} · ${produit.espece_cible_libelle} · vendu au ${produit.unite_libelle.toLowerCase()}`}
      >
        <div className="mb-5 grid grid-cols-3 gap-3">
          <ResumeChiffre libelle="Prix de vente" valeur={montant(produit.prix_vente)} />
          <ResumeChiffre
            libelle="Stock vendable"
            valeur={nombre(produit.stock)}
            alerte={produit.stock_bas}
          />
          <ResumeChiffre
            libelle="Seuil d'alerte"
            valeur={nombre(produit.seuil_stock_bas)}
          />
        </div>

        <h3 className="mb-2 text-sm font-medium">Lots</h3>
        <p className="text-texte-doux mb-3 text-xs">
          Triés par péremption : c'est l'ordre dans lequel la caisse les consommera.
        </p>

        <div className="-mx-2">
          <Tableau
            colonnes={colonnes}
            lignes={lots?.results ?? []}
            cleDeLigne={(lot) => lot.id}
            chargement={isPending}
            messageVide="Aucun lot reçu pour ce produit."
          />
        </div>
      </Modale>

      {lotEnSortie && (
        <FormulaireSortie lot={lotEnSortie} onFermer={() => setLotEnSortie(null)} />
      )}
    </>
  )
}

function ResumeChiffre({
  libelle,
  valeur,
  alerte,
}: {
  libelle: string
  valeur: string
  alerte?: boolean
}) {
  return (
    <div className="bg-surface rounded-lg px-3 py-2.5">
      <p className="text-texte-doux text-xs">{libelle}</p>
      <p
        className={
          'chiffres mt-0.5 text-lg font-semibold ' +
          (alerte ? 'text-alerte-rouge' : 'text-encre')
        }
      >
        {valeur}
      </p>
    </div>
  )
}

function FormulaireSortie({ lot, onFermer }: { lot: Lot; onFermer: () => void }) {
  const sortir = useSortirDuLot()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = new FormData(evenement.currentTarget)
    try {
      await sortir.mutateAsync({
        lot: lot.id,
        quantite: String(formulaire.get('quantite')),
        motif: String(formulaire.get('motif')) as MotifSortieManuelle,
        commentaire: String(formulaire.get('commentaire') ?? ''),
      })
      toasts.succes('Sortie enregistrée.')
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "La sortie n'a pas pu être enregistrée."))
    }
  }

  return (
    <Modale
      ouverte
      onFermer={onFermer}
      titre="Sortie de stock"
      description={`Lot ${lot.numero_lot} — ${nombre(lot.quantite_restante)} restant(s)`}
    >
      <form onSubmit={soumettre} className="space-y-4">
        {lot.est_perime && (
          <p className="bg-alerte-rouge-fond text-alerte-rouge rounded-lg px-3 py-2 text-sm">
            Ce lot est périmé. Seule une sortie de motif « Péremption » est acceptée.
          </p>
        )}

        <div className="grid grid-cols-2 gap-4">
          <Champ
            label="Quantité"
            name="quantite"
            type="number"
            min="0.001"
            max={lot.quantite_restante}
            step="any"
            required
            numerique
            autoFocus
          />
          <Selection
            label="Motif"
            name="motif"
            required
            defaultValue={lot.est_perime ? 'PEREMPTION' : undefined}
            options={MOTIFS}
          />
        </div>

        <ZoneTexte
          label="Commentaire"
          name="commentaire"
          aide="Ce texte reste dans le journal des mouvements."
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
          <Bouton type="submit" variante="danger" disabled={sortir.isPending}>
            {sortir.isPending ? 'Enregistrement…' : 'Enregistrer la sortie'}
          </Bouton>
        </div>
      </form>
    </Modale>
  )
}

import { useState, type FormEvent } from 'react'

import { useFournisseurs, useProduits, useReceptionnerLot } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Champ, Selection, ZoneTexte } from '@/composants/Champ'
import { Modale } from '@/composants/Modale'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'

/**
 * Réception d'un approvisionnement.
 *
 * C'est la seule façon de faire entrer du stock. Le formulaire ne calcule rien :
 * il envoie la saisie à l'API, qui crée le lot et son mouvement d'entrée dans
 * la même transaction.
 */
export function FormulaireReception({
  ouvert,
  onFermer,
  produitPreselectionne,
}: {
  ouvert: boolean
  onFermer: () => void
  produitPreselectionne?: number
}) {
  const { data: produits } = useProduits({ actif: true, page_size: 500 })
  const { data: fournisseurs } = useFournisseurs()
  const receptionner = useReceptionnerLot()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = new FormData(evenement.currentTarget)
    try {
      await receptionner.mutateAsync({
        produit: Number(formulaire.get('produit')),
        fournisseur: Number(formulaire.get('fournisseur')),
        numero_lot: String(formulaire.get('numero_lot')),
        date_peremption: String(formulaire.get('date_peremption')),
        prix_achat: String(formulaire.get('prix_achat')),
        quantite: String(formulaire.get('quantite')),
        commentaire: String(formulaire.get('commentaire') ?? ''),
      })
      toasts.succes('Stock réceptionné.')
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "La réception n'a pas pu être enregistrée."))
    }
  }

  const optionsProduits =
    produits?.results.map((p) => ({
      valeur: p.id,
      libelle: `${p.nom} — ${p.reference}`,
    })) ?? []

  const optionsFournisseurs =
    fournisseurs?.results
      .filter((f) => f.actif)
      .map((f) => ({ valeur: f.id, libelle: f.nom })) ?? []

  const manque =
    optionsProduits.length === 0
      ? 'Créez d’abord un produit.'
      : optionsFournisseurs.length === 0
        ? 'Créez d’abord un fournisseur : chaque lot doit être rattaché à sa provenance.'
        : null

  // Demain : une réception concerne toujours un lot non périmé, l'API refuse
  // une date passée.
  const demain = new Date()
  demain.setDate(demain.getDate() + 1)

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre="Réception de stock"
      description="Chaque approvisionnement crée un lot tracé, avec sa date de péremption."
    >
      {manque ? (
        <p className="bg-alerte-ambre-fond text-alerte-ambre rounded-lg px-3 py-2 text-sm">
          {manque}
        </p>
      ) : (
        <form onSubmit={soumettre} className="space-y-4">
          <Selection
            label="Produit"
            name="produit"
            required
            defaultValue={produitPreselectionne}
            options={optionsProduits}
          />
          <Selection
            label="Fournisseur"
            name="fournisseur"
            required
            options={optionsFournisseurs}
          />

          <div className="grid grid-cols-2 gap-4">
            <Champ
              label="Numéro de lot"
              name="numero_lot"
              required
              aide="Tel qu'imprimé sur le conditionnement"
            />
            <Champ
              label="Date de péremption"
              name="date_peremption"
              type="date"
              required
              min={demain.toISOString().slice(0, 10)}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Champ
              label="Quantité reçue"
              name="quantite"
              type="number"
              min="0.001"
              step="any"
              required
              numerique
            />
            <Champ
              label="Prix d'achat unitaire"
              name="prix_achat"
              type="number"
              min="0"
              step="1"
              required
              numerique
              aide="En FCFA"
            />
          </div>

          <ZoneTexte label="Commentaire" name="commentaire" />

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
            <Bouton type="submit" disabled={receptionner.isPending}>
              {receptionner.isPending ? 'Enregistrement…' : 'Réceptionner'}
            </Bouton>
          </div>
        </form>
      )}
    </Modale>
  )
}

import { useState, type FormEvent } from 'react'

import { useCategories, useEnregistrerProduit } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Champ, Selection, ZoneTexte } from '@/composants/Champ'
import { Modale } from '@/composants/Modale'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import type { EspeceCible, Produit, UniteVente } from '@/types'

const ESPECES: { valeur: EspeceCible; libelle: string }[] = [
  { valeur: 'BOVINS', libelle: 'Bovins' },
  { valeur: 'VOLAILLES', libelle: 'Volailles' },
  { valeur: 'OVINS_CAPRINS', libelle: 'Ovins / caprins' },
  { valeur: 'COMPAGNIE', libelle: 'Animaux de compagnie' },
  { valeur: 'AUTRE', libelle: 'Autre' },
]

const UNITES: { valeur: UniteVente; libelle: string }[] = [
  { valeur: 'UNITE', libelle: 'Unité' },
  { valeur: 'FLACON', libelle: 'Flacon' },
  { valeur: 'BOITE', libelle: 'Boîte' },
  { valeur: 'SACHET', libelle: 'Sachet' },
  { valeur: 'DOSE', libelle: 'Dose' },
  { valeur: 'KG', libelle: 'Kilogramme' },
  { valeur: 'LITRE', libelle: 'Litre' },
  { valeur: 'SAC', libelle: 'Sac' },
]

export function FormulaireProduit({
  ouvert,
  onFermer,
  produit,
}: {
  ouvert: boolean
  onFermer: () => void
  produit?: Produit | null
}) {
  const { data: categories } = useCategories()
  const enregistrer = useEnregistrerProduit()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  const modification = Boolean(produit)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = new FormData(evenement.currentTarget)
    const donnees = {
      reference: String(formulaire.get('reference')),
      nom: String(formulaire.get('nom')),
      description: String(formulaire.get('description') ?? ''),
      categorie: Number(formulaire.get('categorie')),
      espece_cible: String(formulaire.get('espece_cible')) as EspeceCible,
      unite: String(formulaire.get('unite')) as UniteVente,
      prix_vente: String(formulaire.get('prix_vente')),
      seuil_stock_bas: String(formulaire.get('seuil_stock_bas') || '0'),
    }

    try {
      await enregistrer.mutateAsync(produit ? { id: produit.id, ...donnees } : donnees)
      toasts.succes(modification ? 'Produit modifié.' : 'Produit ajouté au catalogue.')
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "Le produit n'a pas pu être enregistré."))
    }
  }

  const optionsCategories =
    categories?.results.map((c) => ({ valeur: c.id, libelle: c.nom })) ?? []

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre={modification ? 'Modifier le produit' : 'Nouveau produit'}
      description={
        modification
          ? undefined
          : 'Le stock ne se saisit pas ici : il viendra des lots réceptionnés.'
      }
    >
      {optionsCategories.length === 0 ? (
        <p className="bg-alerte-ambre-fond text-alerte-ambre rounded-lg px-3 py-2 text-sm">
          Créez d'abord une catégorie : un produit doit être classé.
        </p>
      ) : (
        <form onSubmit={soumettre} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <Champ
              label="Référence"
              name="reference"
              required
              defaultValue={produit?.reference}
              aide="Code interne ou code-barres"
            />
            <Selection
              label="Catégorie"
              name="categorie"
              required
              defaultValue={produit?.categorie}
              options={optionsCategories}
            />
          </div>

          <Champ label="Nom" name="nom" required defaultValue={produit?.nom} />

          <div className="grid grid-cols-2 gap-4">
            <Selection
              label="Espèce cible"
              name="espece_cible"
              required
              defaultValue={produit?.espece_cible}
              options={ESPECES}
            />
            <Selection
              label="Unité de vente"
              name="unite"
              required
              defaultValue={produit?.unite}
              options={UNITES}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <Champ
              label="Prix de vente"
              name="prix_vente"
              type="number"
              min="0"
              step="1"
              required
              numerique
              defaultValue={produit?.prix_vente}
              aide="En FCFA, identique pour tous les clients"
            />
            <Champ
              label="Seuil de stock bas"
              name="seuil_stock_bas"
              type="number"
              min="0"
              step="1"
              numerique
              defaultValue={produit?.seuil_stock_bas ?? '0'}
              aide="Déclenche une alerte sous ce niveau"
            />
          </div>

          <ZoneTexte
            label="Description"
            name="description"
            defaultValue={produit?.description}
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
      )}
    </Modale>
  )
}

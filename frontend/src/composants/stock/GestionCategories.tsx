import { useState, type FormEvent } from 'react'

import { useCategories, useCreerCategorie } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Champ } from '@/composants/Champ'
import { Modale } from '@/composants/Modale'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { nombre } from '@/lib/format'
import type { Categorie } from '@/types'

export function GestionCategories({
  ouvert,
  onFermer,
}: {
  ouvert: boolean
  onFermer: () => void
}) {
  const { data, isPending } = useCategories()
  const creer = useCreerCategorie()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const formulaire = evenement.currentTarget
    const donnees = new FormData(formulaire)
    try {
      await creer.mutateAsync({
        nom: String(donnees.get('nom')),
        description: String(donnees.get('description') ?? ''),
      })
      toasts.succes('Catégorie créée.')
      formulaire.reset()
    } catch (echec) {
      setErreur(messageErreur(echec, "La catégorie n'a pas pu être créée."))
    }
  }

  const colonnes: Colonne<Categorie>[] = [
    {
      cle: 'nom',
      entete: 'Catégorie',
      rendu: (c) => <span className="font-medium">{c.nom}</span>,
    },
    {
      cle: 'description',
      entete: 'Description',
      rendu: (c) => c.description || <span className="text-texte-doux">—</span>,
    },
    {
      cle: 'produits',
      entete: 'Produits',
      numerique: true,
      rendu: (c) => nombre(c.nombre_produits),
    },
  ]

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre="Catégories"
      description="Un produit appartient toujours à une catégorie."
    >
      <form onSubmit={soumettre} className="mb-6 flex items-end gap-3">
        <Champ
          label="Nouvelle catégorie"
          name="nom"
          required
          conteneurClassName="flex-1"
        />
        <Bouton type="submit" disabled={creer.isPending}>
          {creer.isPending ? 'Création…' : 'Ajouter'}
        </Bouton>
      </form>

      {erreur && (
        <p
          role="alert"
          className="bg-alerte-rouge-fond text-alerte-rouge mb-4 rounded-lg px-3 py-2 text-sm"
        >
          {erreur}
        </p>
      )}

      <div className="-mx-2">
        <Tableau
          colonnes={colonnes}
          lignes={data?.results ?? []}
          cleDeLigne={(c) => c.id}
          chargement={isPending}
          messageVide="Aucune catégorie. Créez-en une pour pouvoir ajouter des produits."
        />
      </div>
    </Modale>
  )
}

import { Plus, ShieldCheck, UserRound } from 'lucide-react'
import { useState, type FormEvent } from 'react'

import {
  useCreerUtilisateur,
  useDesactiverUtilisateur,
  useReactiverUtilisateur,
  useUtilisateurs,
} from '@/api/requetes'
import { useAuth } from '@/auth/contexte'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { Champ, Selection } from '@/composants/Champ'
import { EnTetePage } from '@/composants/EnTetePage'
import { Modale } from '@/composants/Modale'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { date as formaterDate } from '@/lib/format'
import type { Role, Utilisateur } from '@/types'

const ROLES: { valeur: Role; libelle: string }[] = [
  { valeur: 'VENDEUR', libelle: 'Vendeur' },
  { valeur: 'ADMIN', libelle: 'Administrateur' },
]

export default function Utilisateurs() {
  const { utilisateur: moi } = useAuth()
  const { data, isPending } = useUtilisateurs()
  const desactiver = useDesactiverUtilisateur()
  const reactiver = useReactiverUtilisateur()
  const toasts = useToasts()
  const [formulaireOuvert, setFormulaireOuvert] = useState(false)

  async function basculerActivation(compte: Utilisateur) {
    try {
      if (compte.is_active) {
        await desactiver.mutateAsync(compte.id)
        toasts.succes(`${compte.nom} ne peut plus se connecter.`)
      } else {
        await reactiver.mutateAsync(compte.id)
        toasts.succes(`${compte.nom} peut à nouveau se connecter.`)
      }
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "Le compte n'a pas pu être modifié."))
    }
  }

  const colonnes: Colonne<Utilisateur>[] = [
    {
      cle: 'nom',
      entete: 'Nom',
      rendu: (u) => (
        <div>
          <p className="font-medium">
            {u.nom}
            {u.id === moi?.id && (
              <span className="text-texte-doux font-normal"> — vous</span>
            )}
          </p>
          <p className="text-texte-doux text-xs">{u.email}</p>
        </div>
      ),
    },
    {
      cle: 'role',
      entete: 'Rôle',
      rendu: (u) => (
        <span className="inline-flex items-center gap-1.5">
          {u.role === 'ADMIN' ? (
            <ShieldCheck className="text-vert-profond size-4" aria-hidden />
          ) : (
            <UserRound className="text-texte-doux size-4" aria-hidden />
          )}
          {u.role_libelle}
        </span>
      ),
    },
    {
      cle: 'creation',
      entete: 'Créé le',
      rendu: (u) => (
        <span className="text-texte-doux">{formaterDate(u.date_creation)}</span>
      ),
    },
    {
      cle: 'etat',
      entete: 'État',
      rendu: (u) => (u.is_active ? null : <Badge ton="danger">Désactivé</Badge>),
    },
    {
      cle: 'actions',
      entete: '',
      rendu: (u) =>
        // On ne se désactive pas soi-même : l'administrateur se retrouverait
        // enfermé dehors, sans personne pour le réactiver.
        u.id === moi?.id ? null : (
          <Bouton
            variante={u.is_active ? 'discret' : 'secondaire'}
            taille="sm"
            onClick={() => basculerActivation(u)}
          >
            {u.is_active ? 'Désactiver' : 'Réactiver'}
          </Bouton>
        ),
    },
  ]

  return (
    <>
      <EnTetePage
        titre="Utilisateurs"
        sousTitre="Les comptes sont créés ici. Personne ne peut s'inscrire seul : l'application donne accès aux prix d'achat et aux ventes."
        actions={
          <Bouton onClick={() => setFormulaireOuvert(true)}>
            <Plus className="size-4" aria-hidden />
            Compte
          </Bouton>
        }
      />

      <Tableau
        colonnes={colonnes}
        lignes={data?.results ?? []}
        cleDeLigne={(u) => u.id}
        chargement={isPending}
        messageVide="Aucun compte."
      />

      <FormulaireUtilisateur
        ouvert={formulaireOuvert}
        onFermer={() => setFormulaireOuvert(false)}
      />
    </>
  )
}

function FormulaireUtilisateur({
  ouvert,
  onFermer,
}: {
  ouvert: boolean
  onFermer: () => void
}) {
  const creer = useCreerUtilisateur()
  const toasts = useToasts()
  const [erreur, setErreur] = useState<string | null>(null)

  async function soumettre(evenement: FormEvent<HTMLFormElement>) {
    evenement.preventDefault()
    setErreur(null)

    const donnees = new FormData(evenement.currentTarget)
    try {
      await creer.mutateAsync({
        nom: String(donnees.get('nom')),
        email: String(donnees.get('email')),
        role: String(donnees.get('role')) as Role,
        mot_de_passe: String(donnees.get('mot_de_passe')),
      })
      toasts.succes('Compte créé.')
      onFermer()
    } catch (echec) {
      setErreur(messageErreur(echec, "Le compte n'a pas pu être créé."))
    }
  }

  return (
    <Modale
      ouverte={ouvert}
      onFermer={onFermer}
      titre="Nouveau compte"
      description="Communiquez le mot de passe initial à la personne, qui pourra le changer depuis son profil."
    >
      <form onSubmit={soumettre} className="space-y-4">
        <Champ label="Nom complet" name="nom" required autoFocus />
        <Champ
          label="Adresse e-mail"
          name="email"
          type="email"
          required
          autoComplete="off"
          aide="Sert d'identifiant de connexion."
        />
        <Selection
          label="Rôle"
          name="role"
          required
          options={ROLES}
          aide="Un vendeur ne voit ni les rapports financiers ni la gestion des comptes."
        />
        <Champ
          label="Mot de passe initial"
          name="mot_de_passe"
          type="password"
          required
          autoComplete="new-password"
          aide="10 caractères minimum, pas uniquement des chiffres."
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
          <Bouton type="submit" disabled={creer.isPending}>
            {creer.isPending ? 'Création…' : 'Créer le compte'}
          </Bouton>
        </div>
      </form>
    </Modale>
  )
}

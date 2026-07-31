import { Plus, Search } from 'lucide-react'
import { useState } from 'react'

import { useAchatsClient, useClients } from '@/api/requetes'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { EnTetePage } from '@/composants/EnTetePage'
import { Modale } from '@/composants/Modale'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { FormulaireClient } from '@/composants/clients/FormulaireClient'
import { date as formaterDate, dateHeure, montant, nombre } from '@/lib/format'
import type { Client, VenteResume } from '@/types'

export default function Clients() {
  const [recherche, setRecherche] = useState('')
  const [formulaire, setFormulaire] = useState<{ ouvert: boolean; client?: Client }>({
    ouvert: false,
  })
  const [ficheOuverte, setFicheOuverte] = useState<Client | null>(null)

  const { data, isPending } = useClients({ search: recherche || undefined })

  const colonnes: Colonne<Client>[] = [
    {
      cle: 'nom',
      entete: 'Client',
      rendu: (c) => (
        <div>
          <p className="font-medium">{c.nom}</p>
          <p className="text-texte-doux text-xs">{c.type_libelle}</p>
        </div>
      ),
    },
    {
      cle: 'telephone',
      entete: 'Téléphone',
      rendu: (c) =>
        c.telephone ? (
          <span className="chiffres">{c.telephone}</span>
        ) : (
          <span className="text-texte-doux">—</span>
        ),
    },
    {
      cle: 'achats',
      entete: 'Achats',
      numerique: true,
      rendu: (c) => nombre(c.nombre_achats),
    },
    {
      cle: 'total',
      entete: 'Total',
      numerique: true,
      // `total_achats` est nul tant que le client n'a rien acheté : afficher
      // « 0 FCFA » laisserait croire à un achat à montant nul.
      rendu: (c) =>
        c.total_achats ? (
          montant(c.total_achats)
        ) : (
          <span className="text-texte-doux">—</span>
        ),
    },
    {
      cle: 'dernier',
      entete: 'Dernier achat',
      rendu: (c) =>
        c.dernier_achat ? (
          formaterDate(c.dernier_achat)
        ) : (
          <span className="text-texte-doux">—</span>
        ),
    },
    {
      cle: 'etat',
      entete: '',
      rendu: (c) => (c.actif ? null : <Badge>Désactivé</Badge>),
    },
  ]

  return (
    <>
      <EnTetePage
        titre="Clients"
        sousTitre="Le type de client est informatif : le prix est unique pour tous."
        actions={
          <Bouton onClick={() => setFormulaire({ ouvert: true })}>
            <Plus className="size-4" aria-hidden />
            Client
          </Bouton>
        }
      />

      <div className="relative mb-4 max-w-sm">
        <Search
          className="text-texte-doux absolute top-1/2 left-3 size-4 -translate-y-1/2"
          aria-hidden
        />
        <input
          type="search"
          value={recherche}
          onChange={(e) => setRecherche(e.target.value)}
          placeholder="Rechercher par nom ou téléphone…"
          aria-label="Rechercher un client"
          className="border-bordure bg-surface-elevee focus:border-vert-profond h-11 w-full rounded-lg border pr-3 pl-9 text-sm outline-none"
        />
      </div>

      <Tableau
        colonnes={colonnes}
        lignes={data?.results ?? []}
        cleDeLigne={(c) => c.id}
        chargement={isPending}
        onLigneCliquee={setFicheOuverte}
        messageVide={
          recherche
            ? 'Aucun client ne correspond à cette recherche.'
            : 'Aucun client enregistré. Les ventes de passage restent possibles sans fiche.'
        }
      />

      <FormulaireClient
        ouvert={formulaire.ouvert}
        client={formulaire.client}
        onFermer={() => setFormulaire({ ouvert: false })}
      />

      {ficheOuverte && (
        <FicheClient
          client={ficheOuverte}
          onFermer={() => setFicheOuverte(null)}
          onModifier={() => {
            setFormulaire({ ouvert: true, client: ficheOuverte })
            setFicheOuverte(null)
          }}
        />
      )}
    </>
  )
}

function FicheClient({
  client,
  onFermer,
  onModifier,
}: {
  client: Client
  onFermer: () => void
  onModifier: () => void
}) {
  const { data, isPending } = useAchatsClient(client.id)

  const colonnes: Colonne<VenteResume>[] = [
    {
      cle: 'numero',
      entete: 'Vente',
      rendu: (v) => <span className="code">{v.numero}</span>,
    },
    { cle: 'date', entete: 'Date', rendu: (v) => dateHeure(v.date) },
    {
      cle: 'total',
      entete: 'Total',
      numerique: true,
      rendu: (v) => (
        <span className={v.statut === 'ANNULEE' ? 'text-texte-doux line-through' : ''}>
          {montant(v.total)}
        </span>
      ),
    },
    {
      cle: 'statut',
      entete: '',
      rendu: (v) => (v.statut === 'ANNULEE' ? <Badge ton="danger">Annulée</Badge> : null),
    },
  ]

  return (
    <Modale
      ouverte
      onFermer={onFermer}
      titre={client.nom}
      description={`${client.type_libelle}${client.telephone ? ` · ${client.telephone}` : ''}`}
    >
      {client.remarques && (
        <p className="bg-surface text-texte-doux mb-4 rounded-lg px-3 py-2 text-sm">
          {client.remarques}
        </p>
      )}

      <div className="mb-5 grid grid-cols-3 gap-3">
        <Resume libelle="Achats" valeur={nombre(client.nombre_achats)} />
        <Resume
          libelle="Total dépensé"
          valeur={client.total_achats ? montant(client.total_achats) : '—'}
        />
        <Resume
          libelle="Dernier achat"
          valeur={client.dernier_achat ? formaterDate(client.dernier_achat) : '—'}
        />
      </div>

      <h3 className="mb-1 text-sm font-medium">Historique d'achats</h3>
      <p className="text-texte-doux mb-3 text-xs">
        Les ventes annulées restent listées, pour expliquer un achat introuvable.
      </p>

      <div className="-mx-2">
        <Tableau
          colonnes={colonnes}
          lignes={data?.results ?? []}
          cleDeLigne={(v) => v.id}
          chargement={isPending}
          messageVide="Aucun achat enregistré pour ce client."
        />
      </div>

      <div className="mt-5 flex justify-end">
        <Bouton variante="secondaire" onClick={onModifier}>
          Modifier la fiche
        </Bouton>
      </div>
    </Modale>
  )
}

function Resume({ libelle, valeur }: { libelle: string; valeur: string }) {
  return (
    <div className="bg-surface rounded-lg px-3 py-2.5">
      <p className="text-texte-doux text-xs">{libelle}</p>
      <p className="chiffres text-encre mt-0.5 text-base font-semibold">{valeur}</p>
    </div>
  )
}

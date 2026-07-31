import { Plus, UserPlus, X } from 'lucide-react'
import { useState } from 'react'

import { useClients } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { Modale } from '@/composants/Modale'
import { FormulaireClient } from '@/composants/clients/FormulaireClient'
import { cn } from '@/lib/utils'
import type { Client } from '@/types'

/**
 * Rattachement facultatif d'un client à la vente en cours.
 *
 * Rien n'oblige à en choisir un : la vente de passage est le cas courant, et
 * imposer une fiche ralentirait la caisse sans rien apporter. Le type de
 * client n'a aucun effet sur le total.
 */
export function SelecteurClient({
  client,
  onChanger,
}: {
  client: Client | null
  onChanger: (client: Client | null) => void
}) {
  const [ouvert, setOuvert] = useState(false)

  return (
    <>
      <div className="border-bordure flex items-center gap-2 border-b px-4 py-2.5">
        {client ? (
          <>
            <div className="min-w-0 flex-1">
              <p className="truncate text-sm font-medium">{client.nom}</p>
              <p className="text-texte-doux text-xs">{client.type_libelle}</p>
            </div>
            <button
              type="button"
              onClick={() => onChanger(null)}
              aria-label="Retirer le client"
              className="text-texte-doux hover:text-alerte-rouge transition-colors"
            >
              <X className="size-4" aria-hidden />
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={() => setOuvert(true)}
            className="text-texte-doux hover:text-vert-profond flex items-center gap-2 text-sm transition-colors"
          >
            <UserPlus className="size-4" aria-hidden />
            Client de passage — rattacher une fiche
          </button>
        )}
      </div>

      {ouvert && (
        <ChoixClient
          onFermer={() => setOuvert(false)}
          onChoisir={(choisi) => {
            onChanger(choisi)
            setOuvert(false)
          }}
        />
      )}
    </>
  )
}

function ChoixClient({
  onFermer,
  onChoisir,
}: {
  onFermer: () => void
  onChoisir: (client: Client) => void
}) {
  const [recherche, setRecherche] = useState('')
  const [creation, setCreation] = useState(false)
  const { data, isPending } = useClients({
    search: recherche || undefined,
    actif: true,
  })

  const clients = data?.results ?? []

  return (
    <>
      <Modale ouverte onFermer={onFermer} titre="Rattacher un client">
        <input
          type="search"
          value={recherche}
          onChange={(e) => setRecherche(e.target.value)}
          placeholder="Nom ou téléphone…"
          aria-label="Rechercher un client"
          autoFocus
          className="border-bordure bg-surface focus:border-vert-profond h-11 w-full rounded-lg border px-3 text-sm outline-none"
        />

        <div className="mt-3 max-h-72 overflow-y-auto">
          {isPending ? (
            <p className="text-texte-doux py-6 text-center text-sm">Chargement…</p>
          ) : clients.length === 0 ? (
            <p className="text-texte-doux py-6 text-center text-sm">
              Aucune fiche ne correspond.
            </p>
          ) : (
            clients.map((client) => (
              <button
                key={client.id}
                type="button"
                onClick={() => onChoisir(client)}
                className={cn(
                  'border-bordure hover:bg-surface w-full border-b px-3 py-2.5 text-left transition-colors last:border-0',
                )}
              >
                <p className="text-sm font-medium">{client.nom}</p>
                <p className="text-texte-doux text-xs">
                  {client.type_libelle}
                  {client.telephone ? ` · ${client.telephone}` : ''}
                </p>
              </button>
            ))
          )}
        </div>

        <div className="mt-4 flex justify-between">
          {/* Créer sans quitter la caisse : un client qui attend au comptoir ne
              doit pas obliger à changer d'écran. */}
          <Bouton variante="secondaire" onClick={() => setCreation(true)}>
            <Plus className="size-4" aria-hidden />
            Nouvelle fiche
          </Bouton>
          <Bouton variante="discret" onClick={onFermer}>
            Continuer sans client
          </Bouton>
        </div>
      </Modale>

      <FormulaireClient
        ouvert={creation}
        onFermer={() => setCreation(false)}
        onEnregistre={onChoisir}
      />
    </>
  )
}

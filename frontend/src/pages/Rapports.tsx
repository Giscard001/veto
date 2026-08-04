import { Download } from 'lucide-react'
import { motion } from 'motion/react'
import { useState } from 'react'

import {
  telechargerCsv,
  usePeremptions,
  useRapportVentes,
  useTopProduits,
  useValeurStock,
} from '@/api/requetes'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { Carte } from '@/composants/Carte'
import { EnTetePage } from '@/composants/EnTetePage'
import { EtatErreur } from '@/composants/EtatErreur'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { date as formaterDate, montant, nombre } from '@/lib/format'
import { TRANSITION_DOUCE } from '@/lib/motion'
import { cn } from '@/lib/utils'
import type { LotSurveille, TopProduit } from '@/types'

type Onglet = 'ventes' | 'produits' | 'stock' | 'peremptions'

function ilYA(jours: number) {
  const d = new Date()
  d.setDate(d.getDate() - jours)
  return d.toISOString().slice(0, 10)
}

const AUJOURDHUI = () => new Date().toISOString().slice(0, 10)

export default function Rapports() {
  const [onglet, setOnglet] = useState<Onglet>('ventes')
  const [periode, setPeriode] = useState({ debut: ilYA(29), fin: AUJOURDHUI() })
  const toasts = useToasts()

  async function exporter(chemin: string, params: Record<string, string> = {}) {
    try {
      await telechargerCsv(chemin, params)
      toasts.succes('Export téléchargé.')
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "L'export n'a pas pu être généré."))
    }
  }

  return (
    <>
      <EnTetePage
        titre="Rapports"
        sousTitre="Les ventes annulées sont exclues de tous les totaux."
      />

      <div className="border-bordure mb-6 flex items-center gap-1 border-b">
        {(
          [
            ['ventes', 'Ventes'],
            ['produits', 'Top produits'],
            ['stock', 'Valeur du stock'],
            ['peremptions', 'Péremptions'],
          ] as const
        ).map(([cle, libelle]) => (
          <BoutonOnglet key={cle} actif={onglet === cle} onClick={() => setOnglet(cle)}>
            {libelle}
          </BoutonOnglet>
        ))}
      </div>

      {(onglet === 'ventes' || onglet === 'produits') && (
        <div className="mb-5 flex flex-wrap items-end gap-3">
          <label className="text-sm">
            <span className="mb-1.5 block font-medium">Du</span>
            <input
              type="date"
              value={periode.debut}
              max={periode.fin}
              onChange={(e) => setPeriode((p) => ({ ...p, debut: e.target.value }))}
              className="border-bordure bg-surface-elevee focus:border-vert-profond chiffres h-11 rounded-lg border px-3 text-sm outline-none"
            />
          </label>
          <label className="text-sm">
            <span className="mb-1.5 block font-medium">Au</span>
            <input
              type="date"
              value={periode.fin}
              min={periode.debut}
              max={AUJOURDHUI()}
              onChange={(e) => setPeriode((p) => ({ ...p, fin: e.target.value }))}
              className="border-bordure bg-surface-elevee focus:border-vert-profond chiffres h-11 rounded-lg border px-3 text-sm outline-none"
            />
          </label>
          <div className="flex gap-2">
            {[
              ['7 jours', 6],
              ['30 jours', 29],
              ['90 jours', 89],
            ].map(([libelle, jours]) => (
              <Bouton
                key={libelle as string}
                variante="secondaire"
                taille="sm"
                onClick={() =>
                  setPeriode({ debut: ilYA(jours as number), fin: AUJOURDHUI() })
                }
              >
                {libelle}
              </Bouton>
            ))}
          </div>
        </div>
      )}

      {onglet === 'ventes' && <OngletVentes periode={periode} onExporter={exporter} />}
      {onglet === 'produits' && (
        <OngletTopProduits periode={periode} onExporter={exporter} />
      )}
      {onglet === 'stock' && <OngletValeurStock onExporter={exporter} />}
      {onglet === 'peremptions' && <OngletPeremptions onExporter={exporter} />}
    </>
  )
}

function BoutonOnglet({
  actif,
  onClick,
  children,
}: {
  actif: boolean
  onClick: () => void
  children: React.ReactNode
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-current={actif ? 'page' : undefined}
      className={cn(
        'relative px-4 py-2.5 text-sm font-medium transition-colors',
        actif ? 'text-vert-profond' : 'text-texte-doux hover:text-texte',
      )}
    >
      {children}
      {actif && (
        <motion.span
          layoutId="onglet-rapports"
          transition={TRANSITION_DOUCE}
          className="bg-vert-profond absolute inset-x-0 -bottom-px h-0.5"
        />
      )}
    </button>
  )
}

function BoutonExport({ onClick }: { onClick: () => void }) {
  return (
    <Bouton variante="secondaire" taille="sm" onClick={onClick}>
      <Download className="size-4" aria-hidden />
      Export CSV
    </Bouton>
  )
}

function OngletVentes({
  periode,
  onExporter,
}: {
  periode: { debut: string; fin: string }
  onExporter: (chemin: string, params?: Record<string, string>) => void
}) {
  const { data, isPending, isError, refetch } = useRapportVentes(periode)
  const maximum = Math.max(1, ...(data?.par_jour ?? []).map((j) => Number(j.total)))

  // Un échec de chargement ne doit pas se lire comme une période sans vente.
  if (isError) return <EtatErreur onReessayer={() => refetch()} />

  return (
    <>
      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <Carte>
          <p className="text-texte-doux text-sm">Chiffre d'affaires</p>
          <p className="chiffres text-encre mt-2 text-3xl font-semibold">
            {isPending ? '—' : montant(data?.total ?? 0)}
          </p>
        </Carte>
        <Carte>
          <p className="text-texte-doux text-sm">Ventes</p>
          <p className="chiffres text-encre mt-2 text-3xl font-semibold">
            {isPending ? '—' : nombre(data?.nombre ?? 0)}
          </p>
        </Carte>
        <Carte>
          <p className="text-texte-doux text-sm">Panier moyen</p>
          <p className="chiffres text-encre mt-2 text-3xl font-semibold">
            {isPending || !data?.nombre ? '—' : montant(Number(data.total) / data.nombre)}
          </p>
        </Carte>
      </div>

      {data && data.par_jour.length > 0 && (
        <Carte className="mb-5">
          <div className="mb-3 flex items-center justify-between">
            <p className="text-sm font-medium">Chiffre d'affaires par jour</p>
            <BoutonExport onClick={() => onExporter('/rapports/ventes/', periode)} />
          </div>
          {/* Histogramme simple : pas de librairie de graphiques pour trois
              barres, et l'échelle reste lisible sans axe. */}
          <div
            className="flex h-32 items-end gap-px"
            role="img"
            aria-label="Ventes par jour"
          >
            {data.par_jour.map((jour) => (
              <div
                key={jour.jour}
                title={`${formaterDate(jour.jour)} — ${montant(jour.total)}`}
                className="bg-vert-profond/15 hover:bg-vert-profond/30 flex-1 rounded-t transition-colors"
                style={{
                  height: `${Math.max(2, (Number(jour.total) / maximum) * 100)}%`,
                }}
              />
            ))}
          </div>
          <div className="text-texte-doux chiffres mt-2 flex justify-between text-xs">
            <span>{formaterDate(data.debut)}</span>
            <span>{formaterDate(data.fin)}</span>
          </div>
        </Carte>
      )}

      <Tableau
        colonnes={[
          {
            cle: 'numero',
            entete: 'Numéro',
            rendu: (v: RapportLigne) => <span className="code">{v.numero}</span>,
          },
          {
            cle: 'date',
            entete: 'Date',
            rendu: (v: RapportLigne) => formaterDate(v.date),
          },
          {
            cle: 'vendeur',
            entete: 'Vendeur',
            rendu: (v: RapportLigne) => v.vendeur_nom,
          },
          {
            cle: 'client',
            entete: 'Client',
            rendu: (v: RapportLigne) =>
              v.client_nom ?? <span className="text-texte-doux">Passage</span>,
          },
          {
            cle: 'total',
            entete: 'Total',
            numerique: true,
            rendu: (v: RapportLigne) => montant(v.total),
          },
        ]}
        lignes={data?.ventes ?? []}
        cleDeLigne={(v) => v.id}
        chargement={isPending}
        messageVide="Aucune vente sur cette période."
      />
    </>
  )
}

type RapportLigne = NonNullable<
  ReturnType<typeof useRapportVentes>['data']
>['ventes'][number]

function OngletTopProduits({
  periode,
  onExporter,
}: {
  periode: { debut: string; fin: string }
  onExporter: (chemin: string, params?: Record<string, string>) => void
}) {
  const { data, isPending, isError, refetch } = useTopProduits(periode)

  // Un echec de chargement ne doit pas se lire comme une absence de donnees.
  if (isError) return <EtatErreur onReessayer={() => refetch()} />

  const colonnes: Colonne<TopProduit>[] = [
    {
      cle: 'rang',
      entete: '#',
      rendu: (p) => (
        <span className="chiffres text-texte-doux">{(data?.indexOf(p) ?? 0) + 1}</span>
      ),
    },
    {
      cle: 'produit',
      entete: 'Produit',
      rendu: (p) => (
        <div>
          <p className="font-medium">{p.nom}</p>
          <p className="code text-texte-doux text-xs">{p.reference}</p>
        </div>
      ),
    },
    {
      cle: 'quantite',
      entete: 'Quantité vendue',
      numerique: true,
      rendu: (p) => nombre(p.quantite_vendue),
    },
    {
      cle: 'ventes',
      entete: 'Ventes',
      numerique: true,
      rendu: (p) => nombre(p.nombre_ventes),
    },
    {
      cle: 'montant',
      entete: 'Montant',
      numerique: true,
      rendu: (p) => <span className="font-medium">{montant(p.montant_vendu)}</span>,
    },
  ]

  return (
    <>
      <div className="mb-3 flex justify-end">
        <BoutonExport onClick={() => onExporter('/rapports/top-produits/', periode)} />
      </div>
      <Tableau
        colonnes={colonnes}
        lignes={data ?? []}
        cleDeLigne={(p) => p.produit}
        chargement={isPending}
        messageVide="Aucune vente sur cette période."
      />
    </>
  )
}

function OngletValeurStock({
  onExporter,
}: {
  onExporter: (chemin: string, params?: Record<string, string>) => void
}) {
  const { data, isPending, isError, refetch } = useValeurStock()

  // Un echec de chargement ne doit pas se lire comme une absence de donnees.
  if (isError) return <EtatErreur onReessayer={() => refetch()} />

  return (
    <>
      <div className="mb-3 flex justify-end">
        <BoutonExport onClick={() => onExporter('/rapports/valeur-stock/')} />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <Carte>
          <p className="font-medium">Stock vendable</p>
          <p className="text-texte-doux mt-0.5 text-sm">
            {isPending ? '—' : `${nombre(data?.vendable.nombre_lots ?? 0)} lot(s)`}
          </p>
          <dl className="mt-4 space-y-2 text-sm">
            <Ligne
              libelle="Valeur d'achat"
              valeur={isPending ? '—' : montant(data?.vendable.valeur_achat ?? 0)}
            />
            <Ligne
              libelle="Valeur de vente"
              valeur={isPending ? '—' : montant(data?.vendable.valeur_vente ?? 0)}
            />
            <Ligne
              libelle="Marge potentielle"
              valeur={isPending ? '—' : montant(data?.marge_potentielle ?? 0)}
              accent
            />
          </dl>
        </Carte>

        <Carte
          className={cn((data?.perime.nombre_lots ?? 0) > 0 && 'border-alerte-rouge/30')}
        >
          <div className="flex items-start justify-between">
            <div>
              <p className="font-medium">Stock périmé</p>
              <p className="text-texte-doux mt-0.5 text-sm">
                {isPending ? '—' : `${nombre(data?.perime.nombre_lots ?? 0)} lot(s)`}
              </p>
            </div>
            {(data?.perime.nombre_lots ?? 0) > 0 && <Badge ton="danger">Perte</Badge>}
          </div>
          <dl className="mt-4 space-y-2 text-sm">
            <Ligne
              libelle="Valeur d'achat"
              valeur={isPending ? '—' : montant(data?.perime.valeur_achat ?? 0)}
            />
          </dl>
          <p className="text-texte-doux mt-4 text-xs">
            Ces quantités occupent la réserve mais ne peuvent plus être vendues. Le
            montant est la perte déjà subie, au prix payé au fournisseur.
          </p>
        </Carte>
      </div>
    </>
  )
}

function Ligne({
  libelle,
  valeur,
  accent,
}: {
  libelle: string
  valeur: string
  accent?: boolean
}) {
  return (
    <div className="flex items-baseline justify-between">
      <dt className="text-texte-doux">{libelle}</dt>
      <dd
        className={cn(
          'chiffres font-medium',
          accent && 'text-vert-profond text-base font-semibold',
        )}
      >
        {valeur}
      </dd>
    </div>
  )
}

function OngletPeremptions({
  onExporter,
}: {
  onExporter: (chemin: string, params?: Record<string, string>) => void
}) {
  const { data, isPending, isError, refetch } = usePeremptions()

  // Un echec de chargement ne doit pas se lire comme une absence de donnees.
  if (isError) return <EtatErreur onReessayer={() => refetch()} />

  const colonnes: Colonne<LotSurveille>[] = [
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
    { cle: 'fournisseur', entete: 'Fournisseur', rendu: (lot) => lot.fournisseur_nom },
    {
      cle: 'peremption',
      entete: 'Péremption',
      rendu: (lot) => formaterDate(lot.date_peremption),
    },
    {
      cle: 'restant',
      entete: 'Restant',
      numerique: true,
      rendu: (lot) => nombre(lot.quantite_restante),
    },
    {
      cle: 'valeur',
      entete: "Valeur d'achat",
      numerique: true,
      rendu: (lot) => <span className="font-medium">{montant(lot.valeur_achat)}</span>,
    },
  ]

  return (
    <>
      <div className="mb-3 flex justify-end">
        <BoutonExport onClick={() => onExporter('/rapports/peremptions/')} />
      </div>

      <section className="mb-8">
        <h2 className="font-display text-encre mb-1 text-lg font-semibold">
          Lots périmés
        </h2>
        <p className="text-texte-doux mb-3 text-sm">
          Perte déjà subie. À sortir du stock avec le motif « Péremption ».
        </p>
        <Tableau
          colonnes={colonnes}
          lignes={data?.perimes ?? []}
          cleDeLigne={(lot) => lot.id}
          chargement={isPending}
          messageVide="Aucun lot périmé."
        />
      </section>

      <section>
        <h2 className="font-display text-encre mb-1 text-lg font-semibold">
          À écouler en priorité
        </h2>
        <p className="text-texte-doux mb-3 text-sm">
          Perte encore évitable. La caisse sert déjà ces lots en premier.
        </p>
        <Tableau
          colonnes={colonnes}
          lignes={data?.proches ?? []}
          cleDeLigne={(lot) => lot.id}
          chargement={isPending}
          messageVide="Aucun lot proche de la péremption."
        />
      </section>
    </>
  )
}

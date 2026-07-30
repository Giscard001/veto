import { AlertTriangle, FolderTree, PackagePlus, Plus, Search } from 'lucide-react'
import { motion } from 'motion/react'
import { useState } from 'react'

import {
  useLotsPerimes,
  useLotsProchesPeremption,
  useProduits,
  useProduitsStockBas,
} from '@/api/requetes'
import { useAuth } from '@/auth/contexte'
import { Badge } from '@/composants/Badge'
import { Bouton } from '@/composants/Bouton'
import { Carte } from '@/composants/Carte'
import { EnTetePage } from '@/composants/EnTetePage'
import { BadgePeremption } from '@/composants/stock/BadgePeremption'
import { DetailProduit } from '@/composants/stock/DetailProduit'
import { FormulaireProduit } from '@/composants/stock/FormulaireProduit'
import { FormulaireReception } from '@/composants/stock/FormulaireReception'
import { GestionCategories } from '@/composants/stock/GestionCategories'
import { Tableau, type Colonne } from '@/composants/Tableau'
import { montant, nombre } from '@/lib/format'
import { TRANSITION_DOUCE } from '@/lib/motion'
import { cn } from '@/lib/utils'
import type { Lot, Produit } from '@/types'

type Onglet = 'catalogue' | 'alertes'

export default function Stock() {
  const { estAdmin } = useAuth()
  const [onglet, setOnglet] = useState<Onglet>('catalogue')
  const [recherche, setRecherche] = useState('')
  const [produitOuvert, setProduitOuvert] = useState<Produit | null>(null)
  const [formulaireProduit, setFormulaireProduit] = useState(false)
  const [formulaireReception, setFormulaireReception] = useState(false)
  const [gestionCategories, setGestionCategories] = useState(false)

  const { data: produits, isPending } = useProduits({
    search: recherche || undefined,
    page_size: 100,
  })
  const { data: stockBas } = useProduitsStockBas()
  const { data: prochesPeremption } = useLotsProchesPeremption()
  const { data: perimes } = useLotsPerimes()

  const nombreAlertes =
    (stockBas?.count ?? 0) + (prochesPeremption?.count ?? 0) + (perimes?.count ?? 0)

  const colonnesProduits: Colonne<Produit>[] = [
    {
      cle: 'reference',
      entete: 'Réf.',
      rendu: (p) => <span className="code text-texte-doux">{p.reference}</span>,
    },
    {
      cle: 'nom',
      entete: 'Produit',
      rendu: (p) => (
        <div>
          <p className="font-medium">{p.nom}</p>
          <p className="text-texte-doux text-xs">
            {p.categorie_nom} · {p.espece_cible_libelle}
          </p>
        </div>
      ),
    },
    {
      cle: 'prix',
      entete: 'Prix',
      numerique: true,
      rendu: (p) => montant(p.prix_vente),
    },
    {
      cle: 'stock',
      entete: 'Stock',
      numerique: true,
      rendu: (p) => (
        <span className={cn('font-medium', p.stock_bas && 'text-alerte-rouge')}>
          {nombre(p.stock)}
        </span>
      ),
    },
    {
      cle: 'unite',
      entete: 'Unité',
      rendu: (p) => <span className="text-texte-doux">{p.unite_libelle}</span>,
    },
    {
      cle: 'etat',
      entete: 'État',
      rendu: (p) =>
        !p.actif ? (
          <Badge>Désactivé</Badge>
        ) : p.stock_bas ? (
          <Badge ton="danger">Stock bas</Badge>
        ) : null,
    },
  ]

  return (
    <>
      <EnTetePage
        titre="Stock"
        sousTitre="Le stock affiché est calculé à partir des lots en réserve."
        actions={
          estAdmin && (
            <>
              <Bouton variante="discret" onClick={() => setGestionCategories(true)}>
                <FolderTree className="size-4" aria-hidden />
                Catégories
              </Bouton>
              <Bouton variante="secondaire" onClick={() => setFormulaireProduit(true)}>
                <Plus className="size-4" aria-hidden />
                Produit
              </Bouton>
              <Bouton onClick={() => setFormulaireReception(true)}>
                <PackagePlus className="size-4" aria-hidden />
                Réceptionner
              </Bouton>
            </>
          )
        }
      />

      <div className="border-bordure mb-6 flex items-center gap-1 border-b">
        <BoutonOnglet
          actif={onglet === 'catalogue'}
          onClick={() => setOnglet('catalogue')}
        >
          Catalogue
        </BoutonOnglet>
        <BoutonOnglet actif={onglet === 'alertes'} onClick={() => setOnglet('alertes')}>
          Alertes
          {nombreAlertes > 0 && (
            <span className="chiffres bg-alerte-rouge ml-2 rounded-full px-1.5 py-0.5 text-[11px] font-semibold text-white">
              {nombreAlertes}
            </span>
          )}
        </BoutonOnglet>
      </div>

      {onglet === 'catalogue' ? (
        <>
          <div className="relative mb-4 max-w-sm">
            <Search
              className="text-texte-doux absolute top-1/2 left-3 size-4 -translate-y-1/2"
              aria-hidden
            />
            <input
              type="search"
              value={recherche}
              onChange={(e) => setRecherche(e.target.value)}
              placeholder="Rechercher un produit ou une référence…"
              aria-label="Rechercher un produit"
              className="border-bordure bg-surface-elevee focus:border-vert-profond h-11 w-full rounded-lg border pr-3 pl-9 text-sm outline-none"
            />
          </div>

          <Tableau
            colonnes={colonnesProduits}
            lignes={produits?.results ?? []}
            cleDeLigne={(p) => p.id}
            chargement={isPending}
            onLigneCliquee={setProduitOuvert}
            messageVide={
              recherche
                ? 'Aucun produit ne correspond à cette recherche.'
                : 'Le catalogue est vide. Commencez par créer un produit.'
            }
          />
        </>
      ) : (
        <SectionAlertes
          stockBas={stockBas?.results ?? []}
          perimes={perimes?.results ?? []}
          prochesPeremption={prochesPeremption?.results ?? []}
          onProduitOuvert={setProduitOuvert}
        />
      )}

      {produitOuvert && (
        <DetailProduit
          produit={produitOuvert}
          peutModifier={estAdmin}
          onFermer={() => setProduitOuvert(null)}
        />
      )}
      <FormulaireProduit
        ouvert={formulaireProduit}
        onFermer={() => setFormulaireProduit(false)}
      />
      <FormulaireReception
        ouvert={formulaireReception}
        onFermer={() => setFormulaireReception(false)}
      />
      <GestionCategories
        ouvert={gestionCategories}
        onFermer={() => setGestionCategories(false)}
      />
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
          layoutId="onglet-stock"
          transition={TRANSITION_DOUCE}
          className="bg-vert-profond absolute inset-x-0 -bottom-px h-0.5"
        />
      )}
    </button>
  )
}

function SectionAlertes({
  stockBas,
  perimes,
  prochesPeremption,
  onProduitOuvert,
}: {
  stockBas: Produit[]
  perimes: Lot[]
  prochesPeremption: Lot[]
  onProduitOuvert: (produit: Produit) => void
}) {
  if (stockBas.length === 0 && perimes.length === 0 && prochesPeremption.length === 0) {
    return (
      <Carte className="text-center">
        <p className="font-medium">Aucune alerte.</p>
        <p className="text-texte-doux mt-1 text-sm">
          Aucun produit sous son seuil, aucun lot périmé ni proche de la péremption.
        </p>
      </Carte>
    )
  }

  const colonnesLots: Colonne<Lot>[] = [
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
      rendu: (lot) => <BadgePeremption lot={lot} />,
    },
    {
      cle: 'restant',
      entete: 'Restant',
      numerique: true,
      rendu: (lot) => nombre(lot.quantite_restante),
    },
  ]

  return (
    <div className="space-y-8">
      {perimes.length > 0 && (
        <BlocAlerte
          titre="Lots périmés"
          ton="danger"
          explication="Ces quantités sont encore en réserve mais ne peuvent plus être vendues. Sortez-les avec le motif « Péremption »."
        >
          <Tableau
            colonnes={colonnesLots}
            lignes={perimes}
            cleDeLigne={(lot) => lot.id}
          />
        </BlocAlerte>
      )}

      {prochesPeremption.length > 0 && (
        <BlocAlerte
          titre="Lots proches de la péremption"
          ton="attention"
          explication="À écouler en priorité. La caisse les servira d'abord, conformément au déstockage FEFO."
        >
          <Tableau
            colonnes={colonnesLots}
            lignes={prochesPeremption}
            cleDeLigne={(lot) => lot.id}
          />
        </BlocAlerte>
      )}

      {stockBas.length > 0 && (
        <BlocAlerte
          titre="Produits en stock bas"
          ton="danger"
          explication="Le stock vendable est passé sous le seuil défini pour ces produits."
        >
          <Tableau
            colonnes={[
              {
                cle: 'nom',
                entete: 'Produit',
                rendu: (p: Produit) => (
                  <div>
                    <p className="font-medium">{p.nom}</p>
                    <p className="code text-texte-doux text-xs">{p.reference}</p>
                  </div>
                ),
              },
              {
                cle: 'stock',
                entete: 'Stock',
                numerique: true,
                rendu: (p: Produit) => (
                  <span className="text-alerte-rouge font-medium">{nombre(p.stock)}</span>
                ),
              },
              {
                cle: 'seuil',
                entete: 'Seuil',
                numerique: true,
                rendu: (p: Produit) => (
                  <span className="text-texte-doux">{nombre(p.seuil_stock_bas)}</span>
                ),
              },
            ]}
            lignes={stockBas}
            cleDeLigne={(p) => p.id}
            onLigneCliquee={onProduitOuvert}
          />
        </BlocAlerte>
      )}
    </div>
  )
}

function BlocAlerte({
  titre,
  ton,
  explication,
  children,
}: {
  titre: string
  ton: 'danger' | 'attention'
  explication: string
  children: React.ReactNode
}) {
  return (
    <section>
      <div className="mb-3 flex items-start gap-3">
        <AlertTriangle
          className={cn(
            'mt-0.5 size-5 shrink-0',
            ton === 'danger' ? 'text-alerte-rouge' : 'text-alerte-ambre',
          )}
          aria-hidden
        />
        <div>
          <h2 className="font-display text-encre text-lg font-semibold">{titre}</h2>
          <p className="text-texte-doux mt-0.5 text-sm">{explication}</p>
        </div>
      </div>
      {children}
    </section>
  )
}

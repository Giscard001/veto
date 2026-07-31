import { Minus, Plus, Search, ShoppingCart, Trash2 } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { useMemo, useRef, useState, type KeyboardEvent } from 'react'

import { useEncaisser, useProduits } from '@/api/requetes'
import { Bouton } from '@/composants/Bouton'
import { ConfirmationVente } from '@/composants/vente/ConfirmationVente'
import { SelecteurClient } from '@/composants/vente/SelecteurClient'
import { useToasts } from '@/composants/contexte-toasts'
import { messageErreur } from '@/lib/api'
import { montant, nombre } from '@/lib/format'
import { TRANSITION_RAPIDE } from '@/lib/motion'
import { cn } from '@/lib/utils'
import type { Client, Produit, Vente as TypeVente } from '@/types'

interface LignePanier {
  produit: Produit
  quantite: number
}

export default function Vente() {
  const [recherche, setRecherche] = useState('')
  const [panier, setPanier] = useState<LignePanier[]>([])
  const [client, setClient] = useState<Client | null>(null)
  const [venteConfirmee, setVenteConfirmee] = useState<TypeVente | null>(null)
  const champRecherche = useRef<HTMLInputElement>(null)

  const encaisser = useEncaisser()
  const toasts = useToasts()

  const { data: produits } = useProduits({
    search: recherche || undefined,
    actif: true,
    page_size: 20,
  })

  const resultats = produits?.results ?? []
  const total = useMemo(
    () =>
      panier.reduce(
        (somme, ligne) => somme + Number(ligne.produit.prix_vente) * ligne.quantite,
        0,
      ),
    [panier],
  )

  /**
   * Le stock affiché est un garde-fou immédiat, pas une autorité : c'est le
   * serveur qui tranche au moment de valider. Entre l'affichage et la
   * validation, une autre caisse a pu vendre le même produit — d'où le 409
   * que l'API sait renvoyer.
   */
  function stockRestant(produit: Produit) {
    const auPanier = panier.find((l) => l.produit.id === produit.id)?.quantite ?? 0
    return Number(produit.stock) - auPanier
  }

  function ajouter(produit: Produit) {
    if (stockRestant(produit) <= 0) {
      toasts.erreur(`Stock épuisé pour « ${produit.nom} ».`)
      return
    }
    setPanier((actuel) => {
      const existante = actuel.find((l) => l.produit.id === produit.id)
      if (existante) {
        return actuel.map((l) =>
          l.produit.id === produit.id ? { ...l, quantite: l.quantite + 1 } : l,
        )
      }
      return [...actuel, { produit, quantite: 1 }]
    })
    setRecherche('')
    champRecherche.current?.focus()
  }

  function ajusterQuantite(produitId: number, delta: number) {
    setPanier((actuel) =>
      actuel.flatMap((ligne) => {
        if (ligne.produit.id !== produitId) return [ligne]
        const nouvelle = ligne.quantite + delta
        if (nouvelle <= 0) return []
        if (nouvelle > Number(ligne.produit.stock)) {
          toasts.erreur(
            `Seulement ${nombre(ligne.produit.stock)} en stock pour « ${ligne.produit.nom} ».`,
          )
          return [ligne]
        }
        return [{ ...ligne, quantite: nouvelle }]
      }),
    )
  }

  function retirer(produitId: number) {
    setPanier((actuel) => actuel.filter((l) => l.produit.id !== produitId))
  }

  /** Entrée ajoute le premier résultat : la caisse se pilote au clavier. */
  function surToucheRecherche(evenement: KeyboardEvent<HTMLInputElement>) {
    if (evenement.key === 'Enter' && resultats.length > 0) {
      evenement.preventDefault()
      ajouter(resultats[0])
    }
    if (evenement.key === 'Escape') setRecherche('')
  }

  async function valider() {
    if (panier.length === 0) return
    try {
      const vente = await encaisser.mutateAsync({
        articles: panier.map((ligne) => ({
          produit: ligne.produit.id,
          quantite: String(ligne.quantite),
        })),
        client: client?.id ?? null,
      })
      setPanier([])
      // Le client n'est pas conservé d'une vente à l'autre : l'oublier ferait
      // rattacher l'achat du client suivant à la mauvaise fiche.
      setClient(null)
      setVenteConfirmee(vente)
    } catch (echec) {
      toasts.erreur(messageErreur(echec, "La vente n'a pas pu être enregistrée."))
    }
  }

  return (
    <>
      {/* Deux colonnes : recherche à gauche, panier à droite, total toujours
          dans le champ de vision. */}
      <div className="grid gap-6 lg:grid-cols-[1fr_22rem]">
        <section>
          <div className="relative mb-4">
            <Search
              className="text-texte-doux absolute top-1/2 left-3 size-4 -translate-y-1/2"
              aria-hidden
            />
            <input
              ref={champRecherche}
              type="search"
              value={recherche}
              onChange={(e) => setRecherche(e.target.value)}
              onKeyDown={surToucheRecherche}
              placeholder="Rechercher un produit, puis Entrée pour l'ajouter…"
              aria-label="Rechercher un produit"
              autoFocus
              className="border-bordure bg-surface-elevee focus:border-vert-profond h-12 w-full rounded-lg border pr-3 pl-9 text-sm outline-none"
            />
          </div>

          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">
            {resultats.map((produit) => {
              const restant = stockRestant(produit)
              const epuise = restant <= 0
              return (
                <button
                  key={produit.id}
                  type="button"
                  onClick={() => ajouter(produit)}
                  disabled={epuise}
                  className={cn(
                    'rounded-carte border-bordure bg-surface-elevee border p-3 text-left transition-colors',
                    epuise
                      ? 'cursor-not-allowed opacity-50'
                      : 'hover:border-vert-profond active:scale-[0.99]',
                  )}
                >
                  <p className="line-clamp-2 text-sm font-medium">{produit.nom}</p>
                  <p className="code text-texte-doux mt-0.5 text-xs">
                    {produit.reference}
                  </p>
                  <div className="mt-2 flex items-baseline justify-between">
                    <span className="chiffres text-vert-profond text-sm font-semibold">
                      {montant(produit.prix_vente)}
                    </span>
                    <span
                      className={cn(
                        'chiffres text-xs',
                        epuise ? 'text-alerte-rouge' : 'text-texte-doux',
                      )}
                    >
                      {epuise ? 'épuisé' : `${nombre(restant)} dispo.`}
                    </span>
                  </div>
                </button>
              )
            })}
          </div>

          {resultats.length === 0 && (
            <p className="text-texte-doux rounded-carte border-bordure border border-dashed px-6 py-12 text-center text-sm">
              {recherche
                ? 'Aucun produit ne correspond.'
                : 'Recherchez un produit pour commencer la vente.'}
            </p>
          )}
        </section>

        <aside className="rounded-carte border-bordure bg-surface-elevee flex h-fit flex-col border lg:sticky lg:top-8">
          <header className="border-bordure flex items-center gap-2 border-b px-4 py-3">
            <ShoppingCart className="size-4" aria-hidden />
            <h2 className="font-display text-base font-semibold">Panier</h2>
            {panier.length > 0 && (
              <span className="chiffres text-texte-doux ml-auto text-xs">
                {panier.length} ligne{panier.length > 1 ? 's' : ''}
              </span>
            )}
          </header>

          <SelecteurClient client={client} onChanger={setClient} />

          <div className="max-h-[50vh] overflow-y-auto">
            <AnimatePresence initial={false}>
              {panier.map((ligne) => (
                <motion.div
                  key={ligne.produit.id}
                  layout
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={TRANSITION_RAPIDE}
                  className="border-bordure border-b px-4 py-3 last:border-0"
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium">{ligne.produit.nom}</p>
                    <button
                      type="button"
                      onClick={() => retirer(ligne.produit.id)}
                      aria-label={`Retirer ${ligne.produit.nom}`}
                      className="text-texte-doux hover:text-alerte-rouge shrink-0 transition-colors"
                    >
                      <Trash2 className="size-4" aria-hidden />
                    </button>
                  </div>
                  <div className="mt-2 flex items-center justify-between">
                    <div className="flex items-center gap-1">
                      <BoutonQuantite
                        onClick={() => ajusterQuantite(ligne.produit.id, -1)}
                        aria-label="Diminuer"
                      >
                        <Minus className="size-3.5" aria-hidden />
                      </BoutonQuantite>
                      <span className="chiffres w-8 text-center text-sm font-medium">
                        {ligne.quantite}
                      </span>
                      <BoutonQuantite
                        onClick={() => ajusterQuantite(ligne.produit.id, 1)}
                        aria-label="Augmenter"
                      >
                        <Plus className="size-3.5" aria-hidden />
                      </BoutonQuantite>
                    </div>
                    <span className="chiffres text-sm font-medium">
                      {montant(Number(ligne.produit.prix_vente) * ligne.quantite)}
                    </span>
                  </div>
                </motion.div>
              ))}
            </AnimatePresence>

            {panier.length === 0 && (
              <p className="text-texte-doux px-4 py-10 text-center text-sm">
                Panier vide.
              </p>
            )}
          </div>

          <footer className="border-bordure border-t p-4">
            <div className="mb-3 flex items-baseline justify-between">
              <span className="text-sm font-medium">Total</span>
              {/* Le total change de valeur, pas de place : `layout` sur le
                  conteneur ferait sautiller la colonne à chaque ajout. */}
              <motion.span
                key={total}
                initial={{ opacity: 0.5 }}
                animate={{ opacity: 1 }}
                transition={TRANSITION_RAPIDE}
                className="chiffres text-encre text-2xl font-semibold"
              >
                {montant(total)}
              </motion.span>
            </div>
            <Bouton
              taille="lg"
              className="w-full"
              disabled={panier.length === 0 || encaisser.isPending}
              onClick={valider}
            >
              {encaisser.isPending ? 'Enregistrement…' : 'Valider la vente'}
            </Bouton>
            <p className="text-texte-doux mt-2 text-center text-xs">
              Règlement en espèces
            </p>
          </footer>
        </aside>
      </div>

      <AnimatePresence>
        {venteConfirmee && (
          <ConfirmationVente
            vente={venteConfirmee}
            onFermer={() => {
              setVenteConfirmee(null)
              champRecherche.current?.focus()
            }}
          />
        )}
      </AnimatePresence>
    </>
  )
}

function BoutonQuantite({
  children,
  ...reste
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className="border-bordure hover:bg-surface-sourde grid size-7 place-items-center rounded border transition-colors"
      {...reste}
    >
      {children}
    </button>
  )
}

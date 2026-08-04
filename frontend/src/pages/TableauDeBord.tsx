import { AlertTriangle, CalendarDays, Clock, PackageX, TrendingDown } from 'lucide-react'
import { motion } from 'motion/react'
import { Link } from 'react-router'

import { useTableauDeBord } from '@/api/requetes'
import { useOperateur } from '@/auth/contexte'
import { Carte } from '@/composants/Carte'
import { EnTetePage } from '@/composants/EnTetePage'
import { EtatErreur } from '@/composants/EtatErreur'
import { montant, nombre } from '@/lib/format'
import { variantesElement, variantesListe } from '@/lib/motion'
import { cn } from '@/lib/utils'

export default function TableauDeBord() {
  const { operateur } = useOperateur()
  const { data, isPending, isError, refetch } = useTableauDeBord()

  const tuiles = [
    {
      libelle: "Chiffre d'affaires du jour",
      valeur: data ? montant(data.jour.total) : null,
      detail: data ? `${nombre(data.jour.nombre)} vente(s)` : null,
      Icone: Clock,
    },
    {
      libelle: 'Cette semaine',
      valeur: data ? montant(data.semaine.total) : null,
      detail: data ? `${nombre(data.semaine.nombre)} vente(s)` : null,
      Icone: CalendarDays,
    },
    {
      libelle: 'Ce mois',
      valeur: data ? montant(data.mois.total) : null,
      detail: data ? `${nombre(data.mois.nombre)} vente(s)` : null,
      Icone: CalendarDays,
    },
  ]

  const alertes = data?.alertes

  return (
    <>
      <EnTetePage
        titre={`Bonjour ${operateur?.nom?.split(' ')[0] ?? ''}`}
        sousTitre="Activité du commerce en un coup d'œil."
      />

      {/* Une requête en erreur ne doit pas retomber sur « 0 FCFA » : le
          commerçant lirait une journée sans vente là où le serveur n'a
          simplement pas répondu. */}
      {isError && (
        <EtatErreur
          message="Le serveur n'a pas répondu. Les montants seraient faux, ils ne sont donc pas affichés. Vérifiez que le serveur du commerce est démarré."
          onReessayer={() => refetch()}
        />
      )}

      {!isError && (
        <motion.div
          variants={variantesListe}
          initial="initial"
          animate="animate"
          className="grid gap-4 sm:grid-cols-3"
        >
          {tuiles.map((tuile) => (
            <motion.div key={tuile.libelle} variants={variantesElement}>
              <Carte>
                <div className="flex items-start justify-between">
                  <p className="text-texte-doux text-sm">{tuile.libelle}</p>
                  <tuile.Icone className="text-texte-doux size-4" aria-hidden />
                </div>
                {/* Tant que la valeur n'est pas connue, on affiche un tiret plutôt
                  qu'un zéro : « 0 FCFA » se lirait comme une journée sans vente. */}
                <p className="chiffres text-encre mt-2 text-3xl font-semibold">
                  {isPending ? '—' : tuile.valeur}
                </p>
                <p className="text-texte-doux mt-1 text-xs">
                  {isPending ? ' ' : tuile.detail}
                </p>
              </Carte>
            </motion.div>
          ))}
        </motion.div>
      )}

      {!isError && (
        <section className="mt-8">
          <h2 className="font-display text-encre mb-3 text-lg font-semibold">Alertes</h2>

          {alertes &&
          alertes.stock_bas + alertes.lots_perimes + alertes.lots_proches_peremption ===
            0 ? (
            <Carte>
              <p className="text-sm font-medium">Rien à signaler.</p>
              <p className="text-texte-doux mt-1 text-sm">
                Aucun produit sous son seuil, aucun lot périmé ni proche de la péremption.
              </p>
            </Carte>
          ) : (
            <motion.div
              variants={variantesListe}
              initial="initial"
              animate="animate"
              className="grid gap-4 sm:grid-cols-3"
            >
              <TuileAlerte
                vers="/stock"
                libelle="Produits en stock bas"
                valeur={alertes?.stock_bas}
                Icone={TrendingDown}
                ton="danger"
                chargement={isPending}
              />
              <TuileAlerte
                vers="/stock"
                libelle="Lots périmés"
                valeur={alertes?.lots_perimes}
                Icone={PackageX}
                ton="danger"
                chargement={isPending}
              />
              <TuileAlerte
                vers="/stock"
                libelle={`À écouler sous ${alertes?.seuil_peremption_jours ?? 60} jours`}
                valeur={alertes?.lots_proches_peremption}
                Icone={AlertTriangle}
                ton="attention"
                chargement={isPending}
              />
            </motion.div>
          )}
        </section>
      )}
    </>
  )
}

function TuileAlerte({
  vers,
  libelle,
  valeur,
  Icone,
  ton,
  chargement,
}: {
  vers: string
  libelle: string
  valeur: number | undefined
  Icone: typeof AlertTriangle
  ton: 'danger' | 'attention'
  chargement: boolean
}) {
  const actif = (valeur ?? 0) > 0
  return (
    <motion.div variants={variantesElement}>
      <Link to={vers} className="block">
        <Carte
          className={cn(
            'transition-colors',
            actif && ton === 'danger' && 'border-alerte-rouge/30',
            actif && ton === 'attention' && 'border-alerte-ambre/30',
          )}
        >
          <div className="flex items-start justify-between">
            <p className="text-texte-doux text-sm">{libelle}</p>
            <Icone
              className={cn(
                'size-4',
                !actif
                  ? 'text-texte-doux'
                  : ton === 'danger'
                    ? 'text-alerte-rouge'
                    : 'text-alerte-ambre',
              )}
              aria-hidden
            />
          </div>
          <p
            className={cn(
              'chiffres mt-2 text-3xl font-semibold',
              !actif
                ? 'text-texte-doux'
                : ton === 'danger'
                  ? 'text-alerte-rouge'
                  : 'text-alerte-ambre',
            )}
          >
            {chargement ? '—' : nombre(valeur ?? 0)}
          </p>
        </Carte>
      </Link>
    </motion.div>
  )
}

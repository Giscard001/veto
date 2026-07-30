import { motion } from 'motion/react'

import { useAuth } from '@/auth/contexte'
import { Carte } from '@/composants/Carte'
import { EnTetePage } from '@/composants/EnTetePage'
import { montant } from '@/lib/format'
import { variantesElement, variantesListe } from '@/lib/motion'

/**
 * Tableau de bord — squelette de la Phase 0.
 *
 * Les tuiles sont en place avec leur mise en forme définitive ; elles seront
 * alimentées par l'API des rapports en Phase 4. Les valeurs affichées ici sont
 * neutres (—), jamais des chiffres inventés : un tableau de bord qui ment est
 * pire qu'un tableau de bord vide.
 */
export default function TableauDeBord() {
  const { utilisateur } = useAuth()

  const tuiles = [
    { libelle: "Chiffre d'affaires du jour", valeur: montant(0), indisponible: true },
    { libelle: 'Ventes du jour', valeur: '—', indisponible: true },
    { libelle: 'Alertes de stock bas', valeur: '—', indisponible: true },
    { libelle: 'Lots proches de péremption', valeur: '—', indisponible: true },
  ]

  return (
    <>
      <EnTetePage
        titre={`Bonjour ${utilisateur?.nom.split(' ')[0] ?? ''}`}
        sousTitre="Activité du commerce en un coup d'œil."
      />

      <motion.div
        variants={variantesListe}
        initial="initial"
        animate="animate"
        className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"
      >
        {tuiles.map((tuile) => (
          <motion.div key={tuile.libelle} variants={variantesElement}>
            <Carte>
              <p className="text-texte-doux text-sm">{tuile.libelle}</p>
              <p className="chiffres text-encre mt-2 text-3xl font-semibold">
                {tuile.indisponible ? '—' : tuile.valeur}
              </p>
            </Carte>
          </motion.div>
        ))}
      </motion.div>

      <p className="text-texte-doux mt-6 text-sm">
        Les indicateurs seront alimentés en Phase 4, une fois les ventes et le stock en
        place.
      </p>
    </>
  )
}

import { motion } from 'motion/react'
import type { ReactNode } from 'react'

import { variantesElement, variantesListe } from '@/lib/motion'
import { cn } from '@/lib/utils'

export interface Colonne<T> {
  cle: string
  entete: string
  /** Aligne à droite et applique les chiffres tabulaires : prix, quantités. */
  numerique?: boolean
  rendu: (ligne: T) => ReactNode
  className?: string
}

export function Tableau<T>({
  colonnes,
  lignes,
  cleDeLigne,
  onLigneCliquee,
  chargement,
  messageVide = 'Aucun élément à afficher.',
}: {
  colonnes: Colonne<T>[]
  lignes: T[]
  cleDeLigne: (ligne: T) => string | number
  onLigneCliquee?: (ligne: T) => void
  chargement?: boolean
  messageVide?: string
}) {
  if (chargement) return <SqueletteTableau colonnes={colonnes.length} />

  if (lignes.length === 0) {
    return (
      <div className="rounded-carte border-bordure text-texte-doux border border-dashed px-6 py-12 text-center text-sm">
        {messageVide}
      </div>
    )
  }

  return (
    // Le tableau défile dans son propre conteneur : la page ne doit jamais
    // déborder horizontalement.
    <div className="rounded-carte border-bordure bg-surface-elevee overflow-x-auto border">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr className="border-bordure border-b">
            {colonnes.map((colonne) => (
              <th
                key={colonne.cle}
                scope="col"
                className={cn(
                  'text-texte-doux px-4 py-3 text-left text-xs font-medium tracking-wide uppercase',
                  colonne.numerique && 'text-right',
                  colonne.className,
                )}
              >
                {colonne.entete}
              </th>
            ))}
          </tr>
        </thead>
        <motion.tbody variants={variantesListe} initial="initial" animate="animate">
          {lignes.map((ligne) => (
            <motion.tr
              key={cleDeLigne(ligne)}
              variants={variantesElement}
              onClick={onLigneCliquee ? () => onLigneCliquee(ligne) : undefined}
              tabIndex={onLigneCliquee ? 0 : undefined}
              onKeyDown={
                onLigneCliquee
                  ? (evenement) => {
                      if (evenement.key === 'Enter') onLigneCliquee(ligne)
                    }
                  : undefined
              }
              className={cn(
                'border-bordure border-b last:border-0',
                onLigneCliquee && 'hover:bg-surface cursor-pointer transition-colors',
              )}
            >
              {colonnes.map((colonne) => (
                <td
                  key={colonne.cle}
                  className={cn(
                    'px-4 py-3',
                    colonne.numerique && 'chiffres text-right',
                    colonne.className,
                  )}
                >
                  {colonne.rendu(ligne)}
                </td>
              ))}
            </motion.tr>
          ))}
        </motion.tbody>
      </table>
    </div>
  )
}

/** Squelette de chargement : préserve la hauteur, évite le saut de mise en page. */
export function SqueletteTableau({ colonnes = 4 }: { colonnes?: number }) {
  return (
    <div className="rounded-carte border-bordure bg-surface-elevee overflow-hidden border">
      {Array.from({ length: 5 }).map((_, ligne) => (
        <div
          key={ligne}
          className="border-bordure flex gap-4 border-b px-4 py-3.5 last:border-0"
        >
          {Array.from({ length: colonnes }).map((__, colonne) => (
            <div
              key={colonne}
              className="bg-surface-sourde h-4 flex-1 animate-pulse rounded"
              style={{ animationDelay: `${(ligne * colonnes + colonne) * 40}ms` }}
            />
          ))}
        </div>
      ))}
    </div>
  )
}

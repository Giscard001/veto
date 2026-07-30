import {
  useId,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
} from 'react'

import { cn } from '@/lib/utils'

const STYLE_CONTROLE =
  'h-11 w-full rounded-lg border border-bordure bg-surface px-3 text-sm outline-none transition-colors focus:border-vert-profond disabled:opacity-50'

function Enveloppe({
  label,
  htmlFor,
  erreur,
  aide,
  children,
  className,
}: {
  label: string
  htmlFor: string
  erreur?: string
  aide?: string
  children: ReactNode
  className?: string
}) {
  return (
    <div className={className}>
      <label htmlFor={htmlFor} className="block text-sm font-medium">
        {label}
      </label>
      {children}
      {/* L'aide disparaît quand une erreur s'affiche : deux messages sous un
          même champ se contredisent plus qu'ils n'aident. */}
      {erreur ? (
        <p className="text-alerte-rouge mt-1 text-xs">{erreur}</p>
      ) : (
        aide && <p className="text-texte-doux mt-1 text-xs">{aide}</p>
      )}
    </div>
  )
}

interface ProprietesChamp extends InputHTMLAttributes<HTMLInputElement> {
  label: string
  erreur?: string
  aide?: string
  /** Aligne les chiffres : à utiliser pour prix, quantités et seuils. */
  numerique?: boolean
  conteneurClassName?: string
}

export function Champ({
  label,
  erreur,
  aide,
  numerique,
  className,
  conteneurClassName,
  id,
  ...reste
}: ProprietesChamp) {
  const idGenere = useId()
  const idChamp = id ?? idGenere

  return (
    <Enveloppe
      label={label}
      htmlFor={idChamp}
      erreur={erreur}
      aide={aide}
      className={conteneurClassName}
    >
      <input
        id={idChamp}
        aria-invalid={erreur ? true : undefined}
        className={cn(
          STYLE_CONTROLE,
          'mt-1.5',
          numerique && 'chiffres',
          erreur && 'border-alerte-rouge',
          className,
        )}
        {...reste}
      />
    </Enveloppe>
  )
}

interface ProprietesSelection extends SelectHTMLAttributes<HTMLSelectElement> {
  label: string
  erreur?: string
  aide?: string
  options: { valeur: string | number; libelle: string }[]
  conteneurClassName?: string
}

export function Selection({
  label,
  erreur,
  aide,
  options,
  className,
  conteneurClassName,
  id,
  ...reste
}: ProprietesSelection) {
  const idGenere = useId()
  const idChamp = id ?? idGenere

  return (
    <Enveloppe
      label={label}
      htmlFor={idChamp}
      erreur={erreur}
      aide={aide}
      className={conteneurClassName}
    >
      <select
        id={idChamp}
        aria-invalid={erreur ? true : undefined}
        className={cn(
          STYLE_CONTROLE,
          'mt-1.5',
          erreur && 'border-alerte-rouge',
          className,
        )}
        {...reste}
      >
        {options.map((option) => (
          <option key={option.valeur} value={option.valeur}>
            {option.libelle}
          </option>
        ))}
      </select>
    </Enveloppe>
  )
}

export function ZoneTexte({
  label,
  erreur,
  aide,
  className,
  conteneurClassName,
  id,
  ...reste
}: {
  label: string
  erreur?: string
  aide?: string
  conteneurClassName?: string
} & InputHTMLAttributes<HTMLTextAreaElement>) {
  const idGenere = useId()
  const idChamp = id ?? idGenere

  return (
    <Enveloppe
      label={label}
      htmlFor={idChamp}
      erreur={erreur}
      aide={aide}
      className={conteneurClassName}
    >
      <textarea
        id={idChamp}
        rows={3}
        className={cn(
          STYLE_CONTROLE,
          'mt-1.5 h-auto py-2',
          erreur && 'border-alerte-rouge',
          className,
        )}
        {...reste}
      />
    </Enveloppe>
  )
}

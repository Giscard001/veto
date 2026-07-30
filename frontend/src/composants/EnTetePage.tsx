import type { ReactNode } from 'react'

/** En-tête de section : titre, sous-titre, actions alignées à droite. */
export function EnTetePage({
  titre,
  sousTitre,
  actions,
}: {
  titre: string
  sousTitre?: string
  actions?: ReactNode
}) {
  return (
    <header className="mb-8 flex items-start justify-between gap-6">
      <div>
        <h1 className="font-display text-encre text-3xl font-semibold">{titre}</h1>
        {sousTitre && <p className="text-texte-doux mt-1.5 text-sm">{sousTitre}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  )
}

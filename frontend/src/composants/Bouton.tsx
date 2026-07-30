import { cva, type VariantProps } from 'class-variance-authority'
import type { ButtonHTMLAttributes } from 'react'

import { cn } from '@/lib/utils'

const bouton = cva(
  'inline-flex items-center justify-center gap-2 rounded-lg font-medium transition-[background-color,color,transform] duration-150 active:scale-[0.98] disabled:pointer-events-none disabled:opacity-50',
  {
    variants: {
      variante: {
        principal: 'bg-vert-profond text-texte-inverse hover:bg-vert-profond-sombre',
        secondaire:
          'border border-bordure bg-surface-elevee text-texte hover:bg-surface-sourde',
        discret: 'text-texte-doux hover:bg-surface-sourde hover:text-texte',
        danger: 'bg-alerte-rouge text-white hover:brightness-95',
      },
      taille: {
        sm: 'h-9 px-3 text-sm',
        md: 'h-11 px-4 text-sm',
        lg: 'h-12 px-6 text-base',
      },
    },
    defaultVariants: { variante: 'principal', taille: 'md' },
  },
)

type ProprietesBouton = ButtonHTMLAttributes<HTMLButtonElement> &
  VariantProps<typeof bouton>

export function Bouton({ className, variante, taille, ...reste }: ProprietesBouton) {
  return <button className={cn(bouton({ variante, taille }), className)} {...reste} />
}

import { cva, type VariantProps } from 'class-variance-authority'
import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

const badge = cva(
  'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium whitespace-nowrap',
  {
    variants: {
      ton: {
        neutre: 'bg-surface-sourde text-texte-doux',
        succes: 'bg-succes-fond text-succes',
        // Les deux tons d'alerte du plan : ambre = à surveiller, rouge = bloquant.
        attention: 'bg-alerte-ambre-fond text-alerte-ambre',
        danger: 'bg-alerte-rouge-fond text-alerte-rouge',
      },
    },
    defaultVariants: { ton: 'neutre' },
  },
)

export function Badge({
  children,
  ton,
  className,
}: { children: ReactNode; className?: string } & VariantProps<typeof badge>) {
  return <span className={cn(badge({ ton }), className)}>{children}</span>
}

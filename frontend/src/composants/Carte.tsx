import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

/** Surface de base : coins arrondis, ombre discrète (section 6 du plan). */
export function Carte({
  children,
  className,
}: {
  children: ReactNode
  className?: string
}) {
  return (
    <div
      className={cn(
        'rounded-carte border-bordure bg-surface-elevee border p-6 shadow-[0_1px_2px_rgba(26,36,32,0.04)]',
        className,
      )}
    >
      {children}
    </div>
  )
}

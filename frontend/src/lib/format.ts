/**
 * Formatage localisé — français, franc CFA.
 *
 * Le FCFA n'a pas de sous-unité : on n'affiche jamais de décimales sur un
 * montant. Les instances `Intl` sont créées une seule fois (leur construction
 * est coûteuse et l'écran de vente reformate des montants en continu).
 */

const LOCALE = 'fr-FR'

const formateurMontant = new Intl.NumberFormat(LOCALE, {
  maximumFractionDigits: 0,
})

const formateurNombre = new Intl.NumberFormat(LOCALE, {
  maximumFractionDigits: 2,
})

const formateurDate = new Intl.DateTimeFormat(LOCALE, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
})

const formateurDateHeure = new Intl.DateTimeFormat(LOCALE, {
  day: '2-digit',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})

/** 12500 → « 12 500 FCFA » */
export function montant(valeur: number | string): string {
  const nombre = typeof valeur === 'string' ? Number(valeur) : valeur
  if (!Number.isFinite(nombre)) return '—'
  return `${formateurMontant.format(nombre)} FCFA`
}

/** 12500 → « 12 500 » (sans devise, pour les colonnes de tableau) */
export function nombre(valeur: number | string): string {
  const n = typeof valeur === 'string' ? Number(valeur) : valeur
  if (!Number.isFinite(n)) return '—'
  return formateurNombre.format(n)
}

export function date(valeur: string | Date | null | undefined): string {
  if (!valeur) return '—'
  const d = valeur instanceof Date ? valeur : new Date(valeur)
  return Number.isNaN(d.getTime()) ? '—' : formateurDate.format(d)
}

export function dateHeure(valeur: string | Date | null | undefined): string {
  if (!valeur) return '—'
  const d = valeur instanceof Date ? valeur : new Date(valeur)
  return Number.isNaN(d.getTime()) ? '—' : formateurDateHeure.format(d)
}

/**
 * Nombre de jours entiers d'ici à une date de péremption.
 * Négatif si le lot est déjà périmé.
 */
export function joursAvant(dateCible: string | Date): number {
  const cible = dateCible instanceof Date ? dateCible : new Date(dateCible)
  const aujourdhui = new Date()
  aujourdhui.setHours(0, 0, 0, 0)
  cible.setHours(0, 0, 0, 0)
  return Math.round((cible.getTime() - aujourdhui.getTime()) / 86_400_000)
}

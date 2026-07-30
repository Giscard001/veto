/**
 * Variantes de motion partagées.
 *
 * Règle du plan (section 6) : le mouvement donne du feedback et guide, il ne
 * décore pas. Durées 150–250 ms, un seul moment marqué (validation de vente).
 */

import type { Transition, Variants } from 'motion/react'

export const TRANSITION_DOUCE: Transition = {
  duration: 0.22,
  ease: [0.32, 0.72, 0, 1],
}

export const TRANSITION_RAPIDE: Transition = {
  duration: 0.15,
  ease: [0.32, 0.72, 0, 1],
}

/** Entrée de page : fondu + léger glissement vers le haut. */
export const variantesPage: Variants = {
  initial: { opacity: 0, y: 8 },
  animate: { opacity: 1, y: 0, transition: TRANSITION_DOUCE },
  exit: { opacity: 0, y: -6, transition: TRANSITION_RAPIDE },
}

/** Conteneur de liste : déclenche l'apparition en cascade de ses enfants. */
export const variantesListe: Variants = {
  initial: {},
  animate: { transition: { staggerChildren: 0.035, delayChildren: 0.04 } },
}

/** Élément de liste ou carte, à utiliser dans un `variantesListe`. */
export const variantesElement: Variants = {
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0, transition: TRANSITION_DOUCE },
}

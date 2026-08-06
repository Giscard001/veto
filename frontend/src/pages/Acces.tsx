import { motion } from 'motion/react'
import { useState, type FormEvent } from 'react'

import { Bouton } from '@/composants/Bouton'
import { messageErreur, ouvrirAcces } from '@/lib/api'
import { TRANSITION_DOUCE } from '@/lib/motion'

/**
 * Porte d'entrée de l'application : un seul mot de passe, pas de compte.
 *
 * Il n'y a rien à « s'inscrire » ici — l'outil sert au commerce, pas à ses
 * clients. Le mot de passe est celui configuré sur le serveur.
 */
export default function Acces({ onOuvert }: { onOuvert: () => void }) {
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [envoi, setEnvoi] = useState(false)

  async function soumettre(evenement: FormEvent) {
    evenement.preventDefault()
    setErreur(null)
    setEnvoi(true)
    try {
      await ouvrirAcces(motDePasse)
      onOuvert()
    } catch (echec) {
      setErreur(messageErreur(echec, 'Mot de passe incorrect.'))
      setMotDePasse('')
    } finally {
      setEnvoi(false)
    }
  }

  return (
    <div className="bg-surface grid min-h-dvh place-items-center px-6">
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={TRANSITION_DOUCE}
        className="w-full max-w-sm"
      >
        <div className="mb-8 text-center">
          <h1 className="font-display text-vert-profond text-4xl font-semibold">Veto</h1>
          <p className="text-texte-doux mt-2 text-sm">
            Gestion de vente de produits vétérinaires
          </p>
        </div>

        <form
          onSubmit={soumettre}
          className="rounded-carte border-bordure bg-surface-elevee border p-6 shadow-[0_1px_2px_rgba(26,36,32,0.04)]"
        >
          <label className="block text-sm font-medium" htmlFor="mot-de-passe">
            Mot de passe d'accès
          </label>
          <input
            id="mot-de-passe"
            type="password"
            autoComplete="current-password"
            required
            autoFocus
            value={motDePasse}
            onChange={(e) => setMotDePasse(e.target.value)}
            className="border-bordure bg-surface focus:border-vert-profond mt-1.5 h-11 w-full rounded-lg border px-3 text-sm outline-none"
          />

          {erreur && (
            <p
              role="alert"
              className="bg-alerte-rouge-fond text-alerte-rouge mt-4 rounded-lg px-3 py-2 text-sm"
            >
              {erreur}
            </p>
          )}

          <Bouton type="submit" taille="lg" disabled={envoi} className="mt-6 w-full">
            {envoi ? 'Vérification…' : 'Entrer'}
          </Bouton>
        </form>

        <p className="text-texte-doux mt-6 text-center text-sm">
          Un seul mot de passe protège l'application. Il n'y a pas de compte à créer.
        </p>
      </motion.div>
    </div>
  )
}

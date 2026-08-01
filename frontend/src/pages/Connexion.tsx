import { motion } from 'motion/react'
import { useState, type FormEvent } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router'

import { useAuth } from '@/auth/contexte'
import { Bouton } from '@/composants/Bouton'
import { messageErreur } from '@/lib/api'
import { TRANSITION_DOUCE } from '@/lib/motion'

export default function Connexion() {
  const { utilisateur, chargement, connecter } = useAuth()
  const naviguer = useNavigate()
  const emplacement = useLocation()

  const [email, setEmail] = useState('')
  const [motDePasse, setMotDePasse] = useState('')
  const [erreur, setErreur] = useState<string | null>(null)
  const [envoi, setEnvoi] = useState(false)

  if (!chargement && utilisateur) {
    const destination = (emplacement.state as { de?: string } | null)?.de ?? '/'
    return <Navigate to={destination} replace />
  }

  async function soumettre(evenement: FormEvent) {
    evenement.preventDefault()
    setErreur(null)
    setEnvoi(true)
    try {
      await connecter(email, motDePasse)
      naviguer((emplacement.state as { de?: string } | null)?.de ?? '/', {
        replace: true,
      })
    } catch (echec) {
      setErreur(messageErreur(echec, 'E-mail ou mot de passe incorrect.'))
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
          <label className="block text-sm font-medium" htmlFor="email">
            Adresse e-mail
          </label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="border-bordure bg-surface focus:border-vert-profond mt-1.5 h-11 w-full rounded-lg border px-3 text-sm outline-none"
          />

          <label className="mt-4 block text-sm font-medium" htmlFor="mot-de-passe">
            Mot de passe
          </label>
          <input
            id="mot-de-passe"
            type="password"
            autoComplete="current-password"
            required
            value={motDePasse}
            onChange={(e) => setMotDePasse(e.target.value)}
            className="border-bordure bg-surface focus:border-vert-profond mt-1.5 h-11 w-full rounded-lg border px-3 text-sm outline-none"
          />

          {erreur && (
            <motion.p
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              role="alert"
              className="bg-alerte-rouge-fond text-alerte-rouge mt-4 rounded-lg px-3 py-2 text-sm"
            >
              {erreur}
            </motion.p>
          )}

          <Bouton type="submit" taille="lg" disabled={envoi} className="mt-6 w-full">
            {envoi ? 'Connexion…' : 'Se connecter'}
          </Bouton>
        </form>

        {/* Sans cette phrase, quelqu'un qui n'arrive pas à se connecter cherche
            un bouton « s'inscrire » qui n'existera jamais : l'application donne
            accès aux prix d'achat et aux ventes, les comptes sont donc créés par
            le responsable. Autant le dire plutôt que de laisser une impasse. */}
        <p className="text-texte-doux mt-6 text-center text-sm">
          Pas de compte ? Les accès sont créés par le responsable du commerce.
          Rapprochez-vous de lui.
        </p>
      </motion.div>
    </div>
  )
}

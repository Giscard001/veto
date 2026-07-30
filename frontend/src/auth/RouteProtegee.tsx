import { Navigate, Outlet, useLocation } from 'react-router'

import { useAuth } from './contexte'

/** Barrière de navigation. La vraie autorisation reste côté API. */
export function RouteProtegee({ adminSeulement = false }: { adminSeulement?: boolean }) {
  const { utilisateur, chargement, estAdmin } = useAuth()
  const emplacement = useLocation()

  if (chargement) {
    return (
      <div className="text-texte-doux grid min-h-dvh place-items-center">Chargement…</div>
    )
  }

  if (!utilisateur) {
    return <Navigate to="/connexion" state={{ de: emplacement.pathname }} replace />
  }

  if (adminSeulement && !estAdmin) {
    return <Navigate to="/" replace />
  }

  return <Outlet />
}

"""Permissions par rôle.

Le plan (section 8) exige qu'un vendeur ne voie ni les rapports financiers
globaux ni la gestion des utilisateurs. Ces classes sont le seul endroit où
cette frontière est décidée — les vues s'y réfèrent, elles ne la réimplémentent
jamais.
"""

from rest_framework.permissions import SAFE_METHODS, BasePermission

from .models import Role


class EstAdministrateur(BasePermission):
    """Réservé au propriétaire / administrateur."""

    message = "Cette action est réservée aux administrateurs."

    def has_permission(self, request, view):
        utilisateur = request.user
        return bool(
            utilisateur
            and utilisateur.is_authenticated
            and utilisateur.role == Role.ADMIN
        )


class EstAdministrateurOuLectureSeule(BasePermission):
    """Lecture ouverte à tout utilisateur connecté, écriture réservée à l'admin.

    C'est le régime du catalogue et des fournisseurs : un vendeur doit pouvoir
    consulter les produits et le stock pour vendre, sans pouvoir les modifier.
    """

    message = "Seul un administrateur peut modifier cette ressource."

    def has_permission(self, request, view):
        utilisateur = request.user
        if not (utilisateur and utilisateur.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return utilisateur.role == Role.ADMIN

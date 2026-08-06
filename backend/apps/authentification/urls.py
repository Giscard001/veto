"""Routes du module utilisateurs.

Il ne reste que le journal d'activité : l'application n'ayant plus
d'authentification, les endpoints de connexion, de rafraîchissement de jeton et
de gestion des comptes n'ont plus d'objet.
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AccesView, JournalActiviteViewSet, OperateurView

routeur = DefaultRouter()
routeur.register("journal", JournalActiviteViewSet, basename="journal")

urlpatterns = [
    path("acces/", AccesView.as_view(), name="acces"),
    path("operateur/", OperateurView.as_view(), name="operateur"),
    path("", include(routeur.urls)),
]

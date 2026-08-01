from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from .views import (
    ChangementMotDePasseView,
    ConnexionView,
    JournalActiviteViewSet,
    MoiView,
    UtilisateurViewSet,
)

routeur = DefaultRouter()
routeur.register("utilisateurs", UtilisateurViewSet, basename="utilisateur")
routeur.register("journal", JournalActiviteViewSet, basename="journal")

urlpatterns = [
    path("auth/connexion/", ConnexionView.as_view(), name="connexion"),
    path("auth/rafraichir/", TokenRefreshView.as_view(), name="rafraichir-jeton"),
    path("auth/verifier/", TokenVerifyView.as_view(), name="verifier-jeton"),
    path("auth/moi/", MoiView.as_view(), name="moi"),
    path(
        "auth/mot-de-passe/",
        ChangementMotDePasseView.as_view(),
        name="changer-mot-de-passe",
    ),
    path("", include(routeur.urls)),
]

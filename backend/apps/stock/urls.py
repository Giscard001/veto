from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import FournisseurViewSet, LotViewSet, MouvementStockViewSet

routeur = DefaultRouter()
routeur.register("fournisseurs", FournisseurViewSet, basename="fournisseur")
routeur.register("lots", LotViewSet, basename="lot")
routeur.register("mouvements", MouvementStockViewSet, basename="mouvement")

urlpatterns = [path("", include(routeur.urls))]

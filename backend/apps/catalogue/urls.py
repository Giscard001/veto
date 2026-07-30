from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import CategorieViewSet, ProduitViewSet

routeur = DefaultRouter()
routeur.register("categories", CategorieViewSet, basename="categorie")
routeur.register("produits", ProduitViewSet, basename="produit")

urlpatterns = [path("", include(routeur.urls))]

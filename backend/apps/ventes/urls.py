from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import VenteViewSet

routeur = DefaultRouter()
routeur.register("ventes", VenteViewSet, basename="vente")

urlpatterns = [path("", include(routeur.urls))]

from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import ClientViewSet

routeur = DefaultRouter()
routeur.register("clients", ClientViewSet, basename="client")

urlpatterns = [path("", include(routeur.urls))]

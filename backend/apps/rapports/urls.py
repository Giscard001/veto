from django.urls import path

from . import views

urlpatterns = [
    path("rapports/tableau-de-bord/", views.tableau_de_bord, name="tableau-de-bord"),
    path("rapports/top-produits/", views.top_produits, name="top-produits"),
    path("rapports/valeur-stock/", views.valeur_stock, name="valeur-stock"),
    path("rapports/peremptions/", views.lots_a_surveiller, name="peremptions"),
    path("rapports/ventes/", views.ventes_periode, name="ventes-periode"),
]

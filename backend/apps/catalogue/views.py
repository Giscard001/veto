from django.db.models import Count, F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.authentification.permissions import EstAdministrateurOuLectureSeule

from .models import Categorie, Produit
from .serializers import CategorieSerializer, ProduitSerializer


class CategorieViewSet(viewsets.ModelViewSet):
    """Catégories de produits. Lecture pour tous, écriture réservée à l'admin."""

    serializer_class = CategorieSerializer
    permission_classes = [EstAdministrateurOuLectureSeule]
    search_fields = ["nom"]
    ordering_fields = ["nom"]

    def get_queryset(self):
        return Categorie.objects.annotate(nombre_produits=Count("produits"))


class ProduitViewSet(viewsets.ModelViewSet):
    """Catalogue produits.

    Le champ `stock` renvoyé est calculé à partir des lots à chaque requête. Il
    n'est jamais stocké, donc jamais désynchronisé.
    """

    serializer_class = ProduitSerializer
    permission_classes = [EstAdministrateurOuLectureSeule]
    filterset_fields = ["categorie", "espece_cible", "actif"]
    search_fields = ["nom", "reference", "description"]
    ordering_fields = ["nom", "prix_vente", "stock"]

    def get_queryset(self):
        # L'ordre est explicite : l'agrégat de `avec_stock()` fait perdre à Django
        # la certitude que le tri du Meta s'applique, et une pagination sur un
        # queryset non ordonné peut répéter ou omettre des lignes entre deux pages.
        return Produit.objects.select_related("categorie").avec_stock().order_by("nom")

    def perform_destroy(self, instance):
        # Un produit vendu doit rester lisible dans l'historique : on le retire
        # du catalogue en le désactivant, jamais en le supprimant.
        instance.actif = False
        instance.save(update_fields=["actif"])

    @action(detail=False, methods=["get"], url_path="stock-bas")
    def stock_bas(self, request):
        """Produits actifs dont le stock est passé sous leur seuil d'alerte."""
        produits = (
            self.get_queryset()
            .actifs()
            .filter(stock__lt=F("seuil_stock_bas"))
            .order_by("stock")
        )
        page = self.paginate_queryset(produits)
        serializer = self.get_serializer(page or produits, many=True)
        return (
            self.get_paginated_response(serializer.data)
            if page is not None
            else Response(serializer.data)
        )

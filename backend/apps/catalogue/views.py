from django.db.models import Count, F
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.authentification.journal import ActionJournal, journaliser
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

    def perform_create(self, serializer):
        produit = serializer.save()
        journaliser(
            utilisateur=self.request.user,
            action=ActionJournal.CREATION,
            entite="Produit",
            entite_id=produit.pk,
            description=f"Création du produit {produit.nom} ({produit.reference})",
            details={"prix_vente": str(produit.prix_vente)},
        )

    def perform_update(self, serializer):
        # L'ancien prix est capturé avant l'écriture : c'est la seule
        # information que la mise à jour détruit et qu'un contrôle a posteriori
        # réclamera.
        ancien_prix = serializer.instance.prix_vente
        produit = serializer.save()

        details = {}
        if produit.prix_vente != ancien_prix:
            details["prix_vente"] = {
                "avant": str(ancien_prix),
                "apres": str(produit.prix_vente),
            }
        journaliser(
            utilisateur=self.request.user,
            action=ActionJournal.MODIFICATION,
            entite="Produit",
            entite_id=produit.pk,
            description=f"Modification du produit {produit.nom} ({produit.reference})",
            details=details,
        )

    def perform_destroy(self, instance):
        # Un produit vendu doit rester lisible dans l'historique : on le retire
        # du catalogue en le désactivant, jamais en le supprimant.
        instance.actif = False
        instance.save(update_fields=["actif"])
        journaliser(
            utilisateur=self.request.user,
            action=ActionJournal.DESACTIVATION,
            entite="Produit",
            entite_id=instance.pk,
            description=f"Retrait du catalogue : {instance.nom} ({instance.reference})",
        )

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

from django.db.models import Count, Max, Q, Sum
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.ventes.models import StatutVente, Vente
from apps.ventes.serializers import VenteResumeSerializer

from .models import Client
from .serializers import ClientSerializer


class ClientViewSet(viewsets.ModelViewSet):
    """Fiches clients.

    L'écriture est ouverte à tout utilisateur connecté, contrairement au
    catalogue : un vendeur doit pouvoir créer une fiche en pleine vente sans
    aller chercher l'administrateur. Une fiche client ne porte aucune donnée
    tarifaire, le risque est donc sans commune mesure.
    """

    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ["type", "actif"]
    search_fields = ["nom", "telephone"]
    ordering_fields = ["nom", "date_creation"]

    def get_queryset(self):
        ventes_validees = Q(ventes__statut=StatutVente.VALIDEE)
        return Client.objects.annotate(
            nombre_achats=Count("ventes", filter=ventes_validees),
            total_achats=Sum("ventes__total", filter=ventes_validees),
            dernier_achat=Max("ventes__date", filter=ventes_validees),
        ).order_by("nom")

    def perform_destroy(self, instance):
        # Ses ventes passées restent rattachées : on désactive, on ne supprime pas.
        instance.actif = False
        instance.save(update_fields=["actif"])

    @action(detail=True, methods=["get"])
    def achats(self, request, pk=None):
        """Historique d'achats du client, ventes annulées comprises.

        Les annulations restent visibles : masquer une vente annulée
        empêcherait de comprendre pourquoi un client dit avoir acheté un
        produit qui n'apparaît nulle part.
        """
        ventes = (
            Vente.objects.filter(client=self.get_object())
            .select_related("utilisateur")
            .annotate(nombre_lignes=Count("lignes"))
            .order_by("-date", "-id")
        )
        page = self.paginate_queryset(ventes)
        serializer = VenteResumeSerializer(
            page if page is not None else ventes, many=True
        )
        return (
            self.get_paginated_response(serializer.data)
            if page is not None
            else Response(serializer.data)
        )

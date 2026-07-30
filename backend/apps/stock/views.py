from django.conf import settings
from django.db.models import Count
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.authentification.permissions import (
    EstAdministrateur,
    EstAdministrateurOuLectureSeule,
)

from . import services
from .models import Fournisseur, Lot, MouvementStock
from .serializers import (
    FournisseurSerializer,
    LotSerializer,
    MouvementStockSerializer,
    ReceptionLotSerializer,
    SortieStockSerializer,
)


class FournisseurViewSet(viewsets.ModelViewSet):
    serializer_class = FournisseurSerializer
    permission_classes = [EstAdministrateurOuLectureSeule]
    filterset_fields = ["actif"]
    search_fields = ["nom", "contact"]
    ordering_fields = ["nom"]

    def get_queryset(self):
        return Fournisseur.objects.annotate(nombre_lots=Count("lots"))

    def perform_destroy(self, instance):
        # Les lots reçus gardent leur fournisseur : on désactive, on ne supprime pas.
        instance.actif = False
        instance.save(update_fields=["actif"])

    @action(detail=True, methods=["get"])
    def lots(self, request, pk=None):
        """Historique des approvisionnements reçus de ce fournisseur."""
        lots = (
            Lot.objects.filter(fournisseur=self.get_object())
            .select_related("produit", "fournisseur")
            .order_by("-date_reception")
        )
        page = self.paginate_queryset(lots)
        serializer = LotSerializer(page if page is not None else lots, many=True)
        return (
            self.get_paginated_response(serializer.data)
            if page is not None
            else Response(serializer.data)
        )


class LotViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Lots en stock.

    Volontairement sans `create`, `update` ni `destroy` : un lot naît d'une
    réception et ne varie que par des mouvements. Toutes les écritures passent
    par les actions ci-dessous, qui délèguent à `services`.
    """

    serializer_class = LotSerializer
    permission_classes = [EstAdministrateurOuLectureSeule]
    filterset_fields = ["produit", "fournisseur"]
    search_fields = ["numero_lot", "produit__nom", "produit__reference"]
    ordering_fields = ["date_peremption", "date_reception", "quantite_restante"]

    def get_queryset(self):
        return Lot.objects.select_related("produit", "fournisseur")

    @action(
        detail=False,
        methods=["post"],
        url_path="reception",
        permission_classes=[EstAdministrateur],
    )
    def reception(self, request):
        """Enregistre un approvisionnement et crée le mouvement d'entrée."""
        serializer = ReceptionLotSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        lot = services.receptionner_lot(
            utilisateur=request.user, **serializer.validated_data
        )
        return Response(LotSerializer(lot).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[EstAdministrateur])
    def sortie(self, request, pk=None):
        """Sortie manuelle justifiée depuis ce lot."""
        serializer = SortieStockSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        lot = self.get_object()

        try:
            mouvement = services.sortir_du_lot(
                lot=lot,
                utilisateur=request.user,
                # Une sortie pour péremption est le seul cas où toucher un lot
                # périmé est légitime.
                autoriser_perime=serializer.validated_data["motif"] == "PEREMPTION",
                **serializer.validated_data,
            )
        except (services.StockInsuffisant, services.LotPerime) as echec:
            raise ValidationError({"detail": str(echec)}) from echec

        return Response(
            MouvementStockSerializer(mouvement).data, status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=["get"])
    def perimes(self, request):
        return self._lister(self.get_queryset().perimes().non_epuises())

    @action(detail=False, methods=["get"], url_path="proches-peremption")
    def proches_peremption(self, request):
        """Lots à écouler en priorité, selon le seuil configuré."""
        jours = request.query_params.get("jours")
        try:
            jours = int(jours) if jours else settings.SEUIL_ALERTE_PEREMPTION_JOURS
        except ValueError as echec:
            raise ValidationError(
                {"jours": "Doit être un nombre de jours entier."}
            ) from echec

        return self._lister(
            self.get_queryset().proches_peremption(jours=jours).non_epuises()
        )

    def _lister(self, queryset):
        page = self.paginate_queryset(queryset)
        serializer = self.get_serializer(
            page if page is not None else queryset, many=True
        )
        return (
            self.get_paginated_response(serializer.data)
            if page is not None
            else Response(serializer.data)
        )


class MouvementStockViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Journal des mouvements : lecture seule, par construction.

    Un mouvement est une trace historique. Le modifier ou le supprimer
    reviendrait à réécrire l'histoire du stock ; une correction s'enregistre
    comme un nouveau mouvement.
    """

    serializer_class = MouvementStockSerializer
    permission_classes = [EstAdministrateurOuLectureSeule]
    filterset_fields = ["lot", "type", "motif", "utilisateur"]
    search_fields = ["lot__numero_lot", "lot__produit__nom", "commentaire"]
    ordering_fields = ["date", "quantite"]

    def get_queryset(self):
        return MouvementStock.objects.select_related(
            "lot", "lot__produit", "utilisateur"
        )

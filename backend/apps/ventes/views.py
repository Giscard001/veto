from django.db.models import Count
from django.http import FileResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentification.models import Role
from apps.authentification.permissions import EstAdministrateur
from apps.stock.services import StockInsuffisant

from . import recus as service_recus
from . import services
from .models import FormatRecu, Vente
from .serializers import (
    AnnulationVenteSerializer,
    CreationVenteSerializer,
    FormatRecuSerializer,
    VenteResumeSerializer,
    VenteSerializer,
)


class VenteViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Ventes.

    Ni `update` ni `destroy` : une vente validée est un document comptable.
    Corriger une erreur passe par l'annulation, qui laisse une trace.
    """

    permission_classes = [IsAuthenticated]
    filterset_fields = ["statut", "utilisateur", "methode_paiement"]
    search_fields = ["numero"]
    ordering_fields = ["date", "total", "numero"]

    def get_queryset(self):
        queryset = Vente.objects.select_related("utilisateur", "annulee_par", "client")

        # Le plan (section 8) réserve la vue d'ensemble à l'administrateur ;
        # un vendeur ne consulte que ses propres ventes.
        if self.request.user.role != Role.ADMIN:
            queryset = queryset.filter(utilisateur=self.request.user)

        if self.action == "retrieve":
            return queryset.prefetch_related("lignes__lot", "lignes__produit")
        # Tri explicite : l'agrégat fait perdre à Django la certitude que
        # l'ordre du Meta s'applique, et paginer un queryset non ordonné peut
        # répéter ou omettre des lignes d'une page à l'autre.
        return queryset.annotate(nombre_lignes=Count("lignes")).order_by("-date", "-id")

    def get_serializer_class(self):
        return VenteSerializer if self.action == "retrieve" else VenteResumeSerializer

    def create(self, request):
        """POST /api/v1/ventes/ — encaisse une vente."""
        serializer = CreationVenteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            vente = services.creer_vente(
                articles=serializer.validated_data["articles"],
                utilisateur=request.user,
                methode_paiement=serializer.validated_data["methode_paiement"],
                client=serializer.validated_data.get("client"),
            )
        except StockInsuffisant as echec:
            # 409 plutôt que 400 : la requête est bien formée, c'est l'état du
            # stock qui a changé sous les pieds du caissier.
            return Response(
                {
                    "detail": str(echec),
                    "produit": echec.produit.pk,
                    "disponible": str(echec.disponible),
                },
                status=status.HTTP_409_CONFLICT,
            )
        except (services.VenteVide, services.ProduitIndisponible, ValueError) as echec:
            raise ValidationError({"detail": str(echec)}) from echec

        return Response(VenteSerializer(vente).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], permission_classes=[EstAdministrateur])
    def annuler(self, request, pk=None):
        """Annule la vente et réintègre le stock dans ses lots d'origine."""
        serializer = AnnulationVenteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            vente = services.annuler_vente(
                vente=self.get_object(),
                utilisateur=request.user,
                motif=serializer.validated_data["motif"],
            )
        except services.VenteDejaAnnulee as echec:
            raise ValidationError({"detail": str(echec)}) from echec

        return Response(VenteSerializer(vente).data)

    @action(detail=True, methods=["get"])
    def recu(self, request, pk=None):
        """Renvoie le PDF du reçu, en le générant à la première demande."""
        parametres = FormatRecuSerializer(data=request.query_params)
        parametres.is_valid(raise_exception=True)
        format_recu = parametres.validated_data["gabarit"]

        vente = self.get_object()
        recu = service_recus.generer_recu(vente, format_recu)

        return FileResponse(
            recu.fichier.open("rb"),
            content_type="application/pdf",
            filename=f"{vente.numero}-{FormatRecu(format_recu).label}.pdf",
        )

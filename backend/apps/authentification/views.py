from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .journal import ActionJournal, journaliser
from .models import JournalActivite, Utilisateur
from .permissions import EstAdministrateur
from .serializers import (
    ChangementMotDePasseSerializer,
    ConnexionSerializer,
    CreationUtilisateurSerializer,
    JournalActiviteSerializer,
    UtilisateurSerializer,
)


class ConnexionView(TokenObtainPairView):
    """POST /api/v1/auth/connexion/ — e-mail + mot de passe → jetons JWT."""

    serializer_class = ConnexionSerializer


class MoiView(APIView):
    """GET /api/v1/auth/moi/ — profil de l'utilisateur connecté."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UtilisateurSerializer(request.user).data)


class ChangementMotDePasseView(APIView):
    """POST /api/v1/auth/mot-de-passe/ — changement de son propre mot de passe."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangementMotDePasseSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Mot de passe modifié."}, status=status.HTTP_200_OK)


class JournalActiviteViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Journal d'activité — lecture seule, administrateurs uniquement.

    Ni création, ni modification, ni suppression : les entrées ne naissent que
    des actions elles-mêmes, et une piste d'audit modifiable ne vaut rien.
    """

    serializer_class = JournalActiviteSerializer
    permission_classes = [EstAdministrateur]
    filterset_fields = ["action", "entite", "utilisateur"]
    search_fields = ["description", "entite"]
    ordering_fields = ["date"]

    def get_queryset(self):
        return JournalActivite.objects.select_related("utilisateur").order_by(
            "-date", "-id"
        )


class UtilisateurViewSet(viewsets.ModelViewSet):
    """Gestion des comptes — administrateurs uniquement."""

    queryset = Utilisateur.objects.all()
    permission_classes = [EstAdministrateur]
    filterset_fields = ["role", "is_active"]
    search_fields = ["nom", "email"]
    ordering_fields = ["nom", "date_creation"]

    def get_serializer_class(self):
        if self.action == "create":
            return CreationUtilisateurSerializer
        return UtilisateurSerializer

    def perform_create(self, serializer):
        compte = serializer.save()
        journaliser(
            utilisateur=self.request.user,
            action=ActionJournal.CREATION,
            entite="Utilisateur",
            entite_id=compte.pk,
            description=f"Création du compte {compte.email} ({compte.get_role_display()})",
            details={"role": compte.role},
        )

    def perform_destroy(self, instance):
        # On ne supprime jamais un utilisateur : ses ventes doivent rester
        # attribuables. La suppression est donc une désactivation.
        instance.is_active = False
        instance.save(update_fields=["is_active"])
        journaliser(
            utilisateur=self.request.user,
            action=ActionJournal.DESACTIVATION,
            entite="Utilisateur",
            entite_id=instance.pk,
            description=f"Désactivation du compte {instance.email}",
        )

    @action(detail=True, methods=["post"], url_path="reactiver")
    def reactiver(self, request, pk=None):
        utilisateur = self.get_object()
        utilisateur.is_active = True
        utilisateur.save(update_fields=["is_active"])
        journaliser(
            utilisateur=request.user,
            action=ActionJournal.REACTIVATION,
            entite="Utilisateur",
            entite_id=utilisateur.pk,
            description=f"Réactivation du compte {utilisateur.email}",
        )
        return Response(UtilisateurSerializer(utilisateur).data)

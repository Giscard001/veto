from rest_framework import mixins, status, viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .acces import MotDePasseNonConfigure, creer_jeton, verifier_mot_de_passe
from .models import JournalActivite
from .serializers import JournalActiviteSerializer, UtilisateurSerializer


class AccesView(APIView):
    """POST /api/v1/acces/ — échange le mot de passe contre un jeton de session.

    Seule route ouverte : c'est par elle qu'on obtient le droit d'appeler les
    autres.
    """

    authentication_classes = ()
    permission_classes = [AllowAny]

    def post(self, request):
        try:
            correct = verifier_mot_de_passe(request.data.get("mot_de_passe", ""))
        except MotDePasseNonConfigure as echec:
            # 503 et non 401 : ce n'est pas la personne qui se trompe, c'est le
            # serveur qui est mal configuré.
            return Response(
                {"detail": str(echec)}, status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        if not correct:
            # Message volontairement avare : distinguer les cas aiderait qui
            # essaie de deviner.
            return Response(
                {"detail": "Mot de passe incorrect."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        return Response({"jeton": creer_jeton()})


class OperateurView(APIView):
    """GET /api/v1/operateur/ — identité rattachée aux écritures.

    L'application n'authentifie plus personne. Cet endpoint sert uniquement à
    l'interface, qui affiche le nom sur le tableau de bord et le reporte sur les
    reçus. Ce n'est pas un contrôle d'accès.
    """

    def get(self, request):
        return Response(UtilisateurSerializer(request.user).data)


class JournalActiviteViewSet(
    mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet
):
    """Journal d'activité — lecture seule.

    Ni création, ni modification, ni suppression : les entrées ne naissent que
    des actions elles-mêmes, et une piste d'audit modifiable ne vaut rien.
    """

    serializer_class = JournalActiviteSerializer
    filterset_fields = ["action", "entite", "utilisateur"]
    search_fields = ["description", "entite"]
    ordering_fields = ["date"]

    def get_queryset(self):
        return JournalActivite.objects.select_related("utilisateur").order_by(
            "-date", "-id"
        )

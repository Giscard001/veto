from rest_framework import mixins, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import JournalActivite
from .serializers import JournalActiviteSerializer, UtilisateurSerializer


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

from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    type_libelle = serializers.CharField(source="get_type_display", read_only=True)

    # Agrégats annotés par la vue. Le total cumulé ne compte que les ventes
    # validées : additionner une vente annulée gonflerait l'historique d'un
    # achat qui n'a pas eu lieu.
    nombre_achats = serializers.IntegerField(read_only=True)
    total_achats = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    dernier_achat = serializers.DateTimeField(read_only=True)

    class Meta:
        model = Client
        fields = [
            "id",
            "nom",
            "type",
            "type_libelle",
            "telephone",
            "remarques",
            "actif",
            "date_creation",
            "nombre_achats",
            "total_achats",
            "dernier_achat",
        ]
        read_only_fields = ["id", "date_creation"]
        # DRF déduit déjà un contrôle d'unicité de la contrainte du modèle ;
        # on ne le réécrit pas, on remplace seulement son message par une
        # phrase compréhensible en caisse.
        validators = [
            UniqueTogetherValidator(
                queryset=Client.objects.all(),
                fields=["nom", "telephone"],
                message="Une fiche existe déjà avec ce nom et ce numéro.",
            )
        ]

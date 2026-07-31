from rest_framework import serializers

from apps.clients.models import Client

from .models import FormatRecu, LigneVente, MethodePaiement, Vente


class LigneVenteSerializer(serializers.ModelSerializer):
    numero_lot = serializers.CharField(source="lot.numero_lot", read_only=True)
    date_peremption = serializers.DateField(
        source="lot.date_peremption", read_only=True
    )

    class Meta:
        model = LigneVente
        fields = [
            "id",
            "produit",
            "designation",
            "lot",
            "numero_lot",
            "date_peremption",
            "quantite",
            "prix_unitaire",
            "sous_total",
        ]
        read_only_fields = fields


class VenteSerializer(serializers.ModelSerializer):
    lignes = LigneVenteSerializer(many=True, read_only=True)
    vendeur_nom = serializers.CharField(source="utilisateur.nom", read_only=True)
    client_nom = serializers.CharField(source="client.nom", read_only=True)
    annulee_par_nom = serializers.CharField(source="annulee_par.nom", read_only=True)
    statut_libelle = serializers.CharField(source="get_statut_display", read_only=True)
    methode_paiement_libelle = serializers.CharField(
        source="get_methode_paiement_display", read_only=True
    )

    class Meta:
        model = Vente
        fields = [
            "id",
            "numero",
            "date",
            "utilisateur",
            "vendeur_nom",
            "client",
            "client_nom",
            "total",
            "methode_paiement",
            "methode_paiement_libelle",
            "statut",
            "statut_libelle",
            "date_annulation",
            "annulee_par",
            "annulee_par_nom",
            "motif_annulation",
            "lignes",
        ]
        read_only_fields = fields


class VenteResumeSerializer(serializers.ModelSerializer):
    """Version allégée pour l'historique : les lignes coûtent cher à charger."""

    vendeur_nom = serializers.CharField(source="utilisateur.nom", read_only=True)
    client_nom = serializers.CharField(source="client.nom", read_only=True)
    statut_libelle = serializers.CharField(source="get_statut_display", read_only=True)
    nombre_lignes = serializers.IntegerField(read_only=True)

    class Meta:
        model = Vente
        fields = [
            "id",
            "numero",
            "date",
            "vendeur_nom",
            "client",
            "client_nom",
            "total",
            "methode_paiement",
            "statut",
            "statut_libelle",
            "nombre_lignes",
        ]
        read_only_fields = fields


class ArticleSerializer(serializers.Serializer):
    produit = serializers.IntegerField()
    quantite = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=0)

    def validate_quantite(self, valeur):
        if valeur <= 0:
            raise serializers.ValidationError(
                "La quantité doit être strictement positive."
            )
        return valeur


class CreationVenteSerializer(serializers.Serializer):
    """Ce que la caisse envoie : des produits et des quantités.

    Ni prix ni total : le serveur les établit depuis le catalogue. Un montant
    reçu du client ne serait qu'une suggestion à ignorer.
    """

    articles = ArticleSerializer(many=True, allow_empty=False)
    methode_paiement = serializers.ChoiceField(
        choices=MethodePaiement.choices, default=MethodePaiement.ESPECES
    )
    # Facultatif : une vente sans client est une vente de passage. Seules les
    # fiches actives sont proposées, mais les ventes déjà rattachées à une fiche
    # désactivée gardent leur lien.
    client = serializers.PrimaryKeyRelatedField(
        queryset=Client.objects.filter(actif=True),
        required=False,
        allow_null=True,
        default=None,
    )


class AnnulationVenteSerializer(serializers.Serializer):
    motif = serializers.CharField(allow_blank=True, required=False, default="")


class FormatRecuSerializer(serializers.Serializer):
    # Le paramètre s'appelle `gabarit` et non `format` : DRF réserve `format`
    # à la négociation de contenu, et une valeur inconnue y produit un 404.
    gabarit = serializers.ChoiceField(
        choices=FormatRecu.choices, default=FormatRecu.TICKET
    )

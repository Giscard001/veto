from django.utils import timezone
from rest_framework import serializers

from apps.catalogue.models import Produit

from .models import Fournisseur, Lot, MotifMouvement, MouvementStock


class FournisseurSerializer(serializers.ModelSerializer):
    nombre_lots = serializers.IntegerField(read_only=True)

    class Meta:
        model = Fournisseur
        fields = ["id", "nom", "contact", "remarques", "actif", "nombre_lots"]


class LotSerializer(serializers.ModelSerializer):
    """Lecture d'un lot. Les quantités ne sont jamais modifiables ici.

    Faire varier `quantite_restante` par un PATCH court-circuiterait les
    `MouvementStock` et rendrait l'historique faux. Les seules voies d'écriture
    sont la réception, la sortie et la réintégration, toutes exposées par des
    actions dédiées.
    """

    produit_nom = serializers.CharField(source="produit.nom", read_only=True)
    produit_reference = serializers.CharField(
        source="produit.reference", read_only=True
    )
    fournisseur_nom = serializers.CharField(source="fournisseur.nom", read_only=True)
    est_perime = serializers.BooleanField(read_only=True)
    jours_avant_peremption = serializers.IntegerField(read_only=True)

    class Meta:
        model = Lot
        fields = [
            "id",
            "produit",
            "produit_nom",
            "produit_reference",
            "fournisseur",
            "fournisseur_nom",
            "numero_lot",
            "date_peremption",
            "prix_achat",
            "quantite_initiale",
            "quantite_restante",
            "date_reception",
            "est_perime",
            "jours_avant_peremption",
        ]
        read_only_fields = fields


class ReceptionLotSerializer(serializers.Serializer):
    """Entrée de stock : valide la saisie, la création revient au service."""

    # Seuls un produit et un fournisseur actifs peuvent recevoir du stock :
    # approvisionner une fiche désactivée serait toujours une erreur de saisie.
    produit = serializers.PrimaryKeyRelatedField(queryset=Produit.objects.actifs())
    fournisseur = serializers.PrimaryKeyRelatedField(
        queryset=Fournisseur.objects.filter(actif=True)
    )
    numero_lot = serializers.CharField(max_length=100)
    date_peremption = serializers.DateField()
    prix_achat = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    quantite = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=0)
    date_reception = serializers.DateField(required=False)
    commentaire = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_quantite(self, valeur):
        if valeur <= 0:
            raise serializers.ValidationError(
                "La quantité reçue doit être strictement positive."
            )
        return valeur

    def validate(self, donnees):
        if donnees["date_peremption"] <= timezone.localdate():
            raise serializers.ValidationError(
                {
                    "date_peremption": "Un lot déjà périmé ne peut pas être réceptionné "
                    "en stock vendable."
                }
            )
        return donnees


class SortieStockSerializer(serializers.Serializer):
    """Sortie manuelle justifiée : casse, péremption, ajustement d'inventaire."""

    quantite = serializers.DecimalField(max_digits=12, decimal_places=3, min_value=0)
    motif = serializers.ChoiceField(choices=MotifMouvement.choices)
    commentaire = serializers.CharField(required=False, allow_blank=True, default="")

    def validate_motif(self, valeur):
        if valeur == MotifMouvement.VENTE:
            raise serializers.ValidationError(
                "Une sortie pour vente ne se saisit pas à la main : elle est créée "
                "par l'écran de vente, qui applique le déstockage FEFO."
            )
        if valeur == MotifMouvement.RECEPTION:
            raise serializers.ValidationError(
                "« Réception » qualifie une entrée de stock, pas une sortie."
            )
        return valeur


class MouvementStockSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source="lot.produit.nom", read_only=True)
    numero_lot = serializers.CharField(source="lot.numero_lot", read_only=True)
    type_libelle = serializers.CharField(source="get_type_display", read_only=True)
    motif_libelle = serializers.CharField(source="get_motif_display", read_only=True)
    utilisateur_nom = serializers.CharField(source="utilisateur.nom", read_only=True)

    class Meta:
        model = MouvementStock
        fields = [
            "id",
            "lot",
            "numero_lot",
            "produit_nom",
            "type",
            "type_libelle",
            "quantite",
            "motif",
            "motif_libelle",
            "commentaire",
            "utilisateur",
            "utilisateur_nom",
            "date",
        ]
        read_only_fields = fields

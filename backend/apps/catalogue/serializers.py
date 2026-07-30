from rest_framework import serializers

from .models import Categorie, Produit


class CategorieSerializer(serializers.ModelSerializer):
    nombre_produits = serializers.IntegerField(read_only=True)

    class Meta:
        model = Categorie
        fields = ["id", "nom", "description", "nombre_produits"]


class ProduitSerializer(serializers.ModelSerializer):
    categorie_nom = serializers.CharField(source="categorie.nom", read_only=True)
    espece_cible_libelle = serializers.CharField(
        source="get_espece_cible_display", read_only=True
    )
    unite_libelle = serializers.CharField(source="get_unite_display", read_only=True)

    # Annoté par `ProduitQuerySet.avec_stock()`. Le stock n'est jamais un champ
    # du modèle : l'exposer en lecture seule empêche toute tentative de l'écrire
    # via l'API, ce qui contournerait les mouvements de stock.
    stock = serializers.DecimalField(max_digits=12, decimal_places=3, read_only=True)
    stock_bas = serializers.SerializerMethodField()

    class Meta:
        model = Produit
        fields = [
            "id",
            "reference",
            "nom",
            "description",
            "categorie",
            "categorie_nom",
            "espece_cible",
            "espece_cible_libelle",
            "unite",
            "unite_libelle",
            "prix_vente",
            "seuil_stock_bas",
            "actif",
            "stock",
            "stock_bas",
        ]

    def get_stock_bas(self, produit) -> bool:
        stock = getattr(produit, "stock", None)
        if stock is None:
            return False
        return stock < produit.seuil_stock_bas

from rest_framework import serializers


class PeriodeSerializer(serializers.Serializer):
    debut = serializers.DateField(required=False)
    fin = serializers.DateField(required=False)


class AgregatSerializer(serializers.Serializer):
    total = serializers.DecimalField(max_digits=16, decimal_places=2)
    nombre = serializers.IntegerField()


class AlertesSerializer(serializers.Serializer):
    stock_bas = serializers.IntegerField()
    lots_perimes = serializers.IntegerField()
    lots_proches_peremption = serializers.IntegerField()
    seuil_peremption_jours = serializers.IntegerField()


class TableauDeBordSerializer(serializers.Serializer):
    date = serializers.DateField()
    # Indique si les montants couvrent tout le commerce ou les seules ventes de
    # l'utilisateur : sans cela, un vendeur lirait ses chiffres comme étant
    # ceux du commerce.
    portee = serializers.CharField()
    jour = AgregatSerializer()
    semaine = AgregatSerializer()
    mois = AgregatSerializer()
    alertes = AlertesSerializer()


class TopProduitSerializer(serializers.Serializer):
    produit = serializers.IntegerField()
    nom = serializers.CharField(source="produit__nom")
    reference = serializers.CharField(source="produit__reference")
    unite = serializers.CharField(source="produit__unite")
    quantite_vendue = serializers.DecimalField(max_digits=14, decimal_places=3)
    montant_vendu = serializers.DecimalField(max_digits=16, decimal_places=2)
    nombre_ventes = serializers.IntegerField()


class ValeurCategorieSerializer(serializers.Serializer):
    valeur_achat = serializers.DecimalField(max_digits=16, decimal_places=2)
    valeur_vente = serializers.DecimalField(max_digits=16, decimal_places=2)
    nombre_lots = serializers.IntegerField()


class ValeurStockSerializer(serializers.Serializer):
    vendable = ValeurCategorieSerializer()
    perime = ValeurCategorieSerializer()
    marge_potentielle = serializers.DecimalField(max_digits=16, decimal_places=2)


class LotSurveilleSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    numero_lot = serializers.CharField()
    produit_nom = serializers.CharField(source="produit.nom")
    produit_reference = serializers.CharField(source="produit.reference")
    fournisseur_nom = serializers.CharField(source="fournisseur.nom")
    date_peremption = serializers.DateField()
    jours_avant_peremption = serializers.IntegerField()
    quantite_restante = serializers.DecimalField(max_digits=12, decimal_places=3)
    valeur_achat = serializers.DecimalField(max_digits=16, decimal_places=2)


class VentePeriodeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    numero = serializers.CharField()
    date = serializers.DateTimeField()
    vendeur_nom = serializers.CharField(source="utilisateur.nom")
    client_nom = serializers.CharField(source="client.nom", default=None)
    nombre_lignes = serializers.IntegerField()
    total = serializers.DecimalField(max_digits=14, decimal_places=2)

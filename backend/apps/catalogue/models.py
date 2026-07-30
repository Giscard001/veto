"""Catalogue : ce que le commerce vend.

Ce module ne connaît pas le stock. Un produit décrit un article et son prix ;
la quantité disponible est la somme des lots qui le référencent, calculée dans
`apps.stock`. Cette séparation est ce qui garantit qu'il n'existe jamais de
compteur de stock à resynchroniser.
"""

from django.core.validators import MinValueValidator
from django.db import models


class EspeceCible(models.TextChoices):
    BOVINS = "BOVINS", "Bovins"
    VOLAILLES = "VOLAILLES", "Volailles"
    OVINS_CAPRINS = "OVINS_CAPRINS", "Ovins / caprins"
    COMPAGNIE = "COMPAGNIE", "Animaux de compagnie"
    AUTRE = "AUTRE", "Autre"


class UniteVente(models.TextChoices):
    UNITE = "UNITE", "Unité"
    FLACON = "FLACON", "Flacon"
    BOITE = "BOITE", "Boîte"
    SACHET = "SACHET", "Sachet"
    DOSE = "DOSE", "Dose"
    KILOGRAMME = "KG", "Kilogramme"
    LITRE = "LITRE", "Litre"
    SAC = "SAC", "Sac"


class Categorie(models.Model):
    nom = models.CharField("nom", max_length=100, unique=True)
    description = models.TextField("description", blank=True)

    class Meta:
        verbose_name = "catégorie"
        verbose_name_plural = "catégories"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class ProduitQuerySet(models.QuerySet):
    def actifs(self):
        return self.filter(actif=True)

    def avec_stock(self):
        """Annote chaque produit de son stock réel, dérivé de ses lots.

        Un produit sans lot doit ressortir à 0, pas à NULL : sans le `default`,
        les comparaisons de seuil l'excluraient silencieusement des alertes,
        alors que c'est précisément un produit en rupture.
        """
        return self.annotate(
            stock=models.Sum(
                "lots__quantite_restante",
                default=models.Value(0, output_field=models.DecimalField()),
            )
        )


class Produit(models.Model):
    reference = models.CharField(
        "référence",
        max_length=50,
        unique=True,
        help_text="Code interne ou code-barres, utilisé pour la recherche en caisse.",
    )
    nom = models.CharField("nom", max_length=200)
    description = models.TextField("description", blank=True)
    categorie = models.ForeignKey(
        Categorie,
        verbose_name="catégorie",
        on_delete=models.PROTECT,
        related_name="produits",
    )
    espece_cible = models.CharField(
        "espèce cible", max_length=15, choices=EspeceCible.choices
    )
    unite = models.CharField(
        "unité de vente", max_length=10, choices=UniteVente.choices
    )
    prix_vente = models.DecimalField(
        "prix de vente",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="En FCFA. Prix unique, identique pour tous les clients.",
    )
    seuil_stock_bas = models.DecimalField(
        "seuil de stock bas",
        max_digits=12,
        decimal_places=3,
        default=0,
        validators=[MinValueValidator(0)],
        help_text="Une alerte est levée quand le stock total passe sous ce seuil.",
    )

    # Un produit n'est jamais supprimé : ses lots et ses lignes de vente doivent
    # rester lisibles. Le retirer du catalogue, c'est le désactiver.
    actif = models.BooleanField("actif", default=True)

    objects = ProduitQuerySet.as_manager()

    class Meta:
        verbose_name = "produit"
        verbose_name_plural = "produits"
        ordering = ["nom"]
        indexes = [
            models.Index(fields=["nom"]),
            models.Index(fields=["actif", "nom"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(prix_vente__gte=0),
                name="produit_prix_vente_positif",
            ),
            models.CheckConstraint(
                condition=models.Q(seuil_stock_bas__gte=0),
                name="produit_seuil_positif",
            ),
        ]

    def __str__(self):
        return f"{self.nom} ({self.reference})"

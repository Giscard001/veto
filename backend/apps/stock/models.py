"""Stock : les lots physiquement détenus et tout ce qui les fait varier.

Deux invariants gouvernent ce module, et rien ne doit les contourner :

1. Le stock d'un produit est `SUM(lots.quantite_restante)`. Il n'existe aucun
   compteur global à maintenir en parallèle.
2. Toute variation de `quantite_restante` s'accompagne d'un `MouvementStock`.
   C'est ce qui rend l'historique auditable et permet de retrouver l'origine
   d'un écart d'inventaire.

Les contraintes CHECK ci-dessous placent le premier invariant au niveau de la
base : même un script mal écrit ou une écriture directe ne peuvent pas rendre
un lot négatif.
"""

from datetime import timedelta

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Fournisseur(models.Model):
    nom = models.CharField("nom", max_length=200, unique=True)
    contact = models.CharField(
        "contact", max_length=200, blank=True, help_text="Téléphone, e-mail ou adresse."
    )
    remarques = models.TextField("remarques", blank=True)
    actif = models.BooleanField("actif", default=True)

    class Meta:
        verbose_name = "fournisseur"
        verbose_name_plural = "fournisseurs"
        ordering = ["nom"]

    def __str__(self):
        return self.nom


class LotQuerySet(models.QuerySet):
    def non_epuises(self):
        return self.filter(quantite_restante__gt=0)

    def perimes(self):
        return self.filter(date_peremption__lt=timezone.localdate())

    def proches_peremption(self, jours=None):
        """Lots non périmés dont la péremption tombe dans les `jours` à venir."""
        if jours is None:
            jours = settings.SEUIL_ALERTE_PEREMPTION_JOURS
        aujourdhui = timezone.localdate()
        return self.filter(
            date_peremption__gte=aujourdhui,
            date_peremption__lte=aujourdhui + timedelta(days=jours),
        )

    def vendables(self):
        """Lots réellement mobilisables en caisse : il en reste, et ils sont valides.

        Un lot périmé garde sa quantité — elle existe physiquement en rayon —
        mais ne doit jamais alimenter une vente. Il sort du stock par un
        mouvement de motif PEREMPTION.
        """
        return self.non_epuises().filter(date_peremption__gte=timezone.localdate())

    def fefo(self):
        """Lots vendables dans l'ordre de sortie : péremption la plus proche d'abord.

        `First Expired, First Out` — règle métier centrale du plan : c'est ce
        qui minimise les pertes. L'ordre est déjà celui du `Meta.ordering`,
        répété ici pour que l'intention soit explicite là où on l'utilise.
        """
        return self.vendables().order_by("date_peremption", "id")


class Lot(models.Model):
    """Un approvisionnement identifiable, avec sa date de péremption propre.

    C'est l'unité de traçabilité : en cas de rappel produit, c'est le lot qu'on
    remonte, pas le produit.
    """

    produit = models.ForeignKey(
        "catalogue.Produit",
        verbose_name="produit",
        on_delete=models.PROTECT,
        related_name="lots",
    )
    fournisseur = models.ForeignKey(
        Fournisseur,
        verbose_name="fournisseur",
        on_delete=models.PROTECT,
        related_name="lots",
    )
    numero_lot = models.CharField(
        "numéro de lot",
        max_length=100,
        help_text="Numéro imprimé par le fabricant sur le conditionnement.",
    )
    date_peremption = models.DateField("date de péremption")
    prix_achat = models.DecimalField(
        "prix d'achat unitaire",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="En FCFA, pour une unité de vente du produit.",
    )
    quantite_initiale = models.DecimalField(
        "quantité reçue",
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(0)],
    )
    quantite_restante = models.DecimalField(
        "quantité restante",
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(0)],
    )
    date_reception = models.DateField("date de réception", default=timezone.localdate)

    objects = LotQuerySet.as_manager()

    class Meta:
        verbose_name = "lot"
        verbose_name_plural = "lots"
        # Ordre FEFO par défaut : le lot qui périme le plus tôt sort le premier.
        # `id` départage deux lots de même date pour rendre l'ordre déterministe.
        ordering = ["date_peremption", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["produit", "fournisseur", "numero_lot"],
                name="lot_unique_par_produit_fournisseur",
            ),
            models.CheckConstraint(
                condition=models.Q(quantite_restante__gte=0),
                name="lot_quantite_restante_positive",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    quantite_restante__lte=models.F("quantite_initiale")
                ),
                name="lot_restante_inferieure_a_initiale",
            ),
            models.CheckConstraint(
                condition=models.Q(quantite_initiale__gt=0),
                name="lot_quantite_initiale_strictement_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["produit", "date_peremption"]),
            models.Index(fields=["date_peremption"]),
        ]

    def __str__(self):
        return f"{self.produit.nom} — lot {self.numero_lot}"

    @property
    def est_perime(self):
        return self.date_peremption < timezone.localdate()

    @property
    def jours_avant_peremption(self):
        return (self.date_peremption - timezone.localdate()).days

    @property
    def quantite_vendue(self):
        return self.quantite_initiale - self.quantite_restante


class TypeMouvement(models.TextChoices):
    ENTREE = "ENTREE", "Entrée"
    SORTIE = "SORTIE", "Sortie"
    AJUSTEMENT = "AJUSTEMENT", "Ajustement"


class MotifMouvement(models.TextChoices):
    """Pourquoi le stock a bougé — dans un sens comme dans l'autre.

    Le motif est la première colonne lue quand on cherche à comprendre un écart
    d'inventaire : il doit toujours dire quelque chose. `RECEPTION` existe pour
    qu'une entrée de stock ne soit jamais classée « Autre ».
    """

    RECEPTION = "RECEPTION", "Réception"
    VENTE = "VENTE", "Vente"
    CASSE = "CASSE", "Casse"
    PEREMPTION = "PEREMPTION", "Péremption"
    INVENTAIRE = "INVENTAIRE", "Ajustement d'inventaire"
    RETOUR = "RETOUR", "Retour client"
    AUTRE = "AUTRE", "Autre"


class MouvementStock(models.Model):
    """Trace immuable d'une variation de stock.

    Un mouvement n'est jamais modifié ni supprimé après coup : corriger une
    erreur, c'est enregistrer un mouvement inverse. C'est ce qui permet de
    reconstituer l'état du stock à n'importe quelle date.
    """

    lot = models.ForeignKey(
        Lot, verbose_name="lot", on_delete=models.PROTECT, related_name="mouvements"
    )
    type = models.CharField("type", max_length=12, choices=TypeMouvement.choices)
    # Toujours positive : c'est `type` qui porte le sens. Signer la quantité en
    # plus du type ouvrirait la porte aux doubles négations.
    quantite = models.DecimalField(
        "quantité",
        max_digits=12,
        decimal_places=3,
        validators=[MinValueValidator(0)],
    )
    motif = models.CharField(
        "motif",
        max_length=12,
        choices=MotifMouvement.choices,
        default=MotifMouvement.AUTRE,
    )
    commentaire = models.TextField("commentaire", blank=True)
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="utilisateur",
        on_delete=models.PROTECT,
        related_name="mouvements_stock",
    )
    date = models.DateTimeField("date", default=timezone.now)

    # Relie un mouvement à la vente qui l'a provoqué. Nul pour une réception ou
    # une sortie manuelle. `PROTECT` interdirait de supprimer une vente ayant
    # bougé du stock ; de toute façon une vente ne se supprime pas, elle
    # s'annule.
    vente = models.ForeignKey(
        "ventes.Vente",
        verbose_name="vente",
        on_delete=models.PROTECT,
        related_name="mouvements",
        null=True,
        blank=True,
    )

    class Meta:
        verbose_name = "mouvement de stock"
        verbose_name_plural = "mouvements de stock"
        ordering = ["-date", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="mouvement_quantite_strictement_positive",
            ),
        ]
        indexes = [
            models.Index(fields=["-date"]),
            models.Index(fields=["lot", "-date"]),
        ]

    def __str__(self):
        return f"{self.get_type_display()} {self.quantite} — {self.lot}"

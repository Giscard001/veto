"""Ventes et reçus.

Une vente est un document comptable : une fois validée, ni son total ni ses
lignes ne changent. Se tromper se corrige en annulant la vente — ce qui
réintègre le stock dans les lots exacts d'où il venait — puis en en saisissant
une nouvelle. C'est ce qui permet de retrouver, des mois plus tard, ce qui a
réellement été vendu et à quel prix.
"""

from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class MethodePaiement(models.TextChoices):
    """Modélisée comme une valeur dès le départ.

    Le commerce n'encaisse qu'en espèces aujourd'hui, mais la section 8 du plan
    demande de pouvoir brancher le mobile money sans refonte : il suffira
    d'ajouter une entrée ici et la logique d'encaissement correspondante.
    """

    ESPECES = "ESPECES", "Espèces"


class StatutVente(models.TextChoices):
    VALIDEE = "VALIDEE", "Validée"
    ANNULEE = "ANNULEE", "Annulée"


class CompteurVente(models.Model):
    """Dernier numéro attribué pour une année.

    Une simple requête `MAX(numero) + 1` laisserait deux caisses simultanées
    lire la même valeur et produire deux ventes de même numéro. Ici la ligne de
    l'année est verrouillée le temps d'incrémenter, ce qui sérialise
    l'attribution.
    """

    annee = models.PositiveIntegerField("année", primary_key=True)
    dernier_numero = models.PositiveIntegerField("dernier numéro", default=0)

    class Meta:
        verbose_name = "compteur de ventes"
        verbose_name_plural = "compteurs de ventes"

    def __str__(self):
        return f"{self.annee} — {self.dernier_numero} vente(s)"


class VenteQuerySet(models.QuerySet):
    def validees(self):
        return self.filter(statut=StatutVente.VALIDEE)

    def du_jour(self, jour=None):
        return self.filter(date__date=jour or timezone.localdate())


class Vente(models.Model):
    numero = models.CharField("numéro", max_length=20, unique=True, editable=False)
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="vendeur",
        on_delete=models.PROTECT,
        related_name="ventes",
    )
    date = models.DateTimeField("date", default=timezone.now)

    # Recalculé par le serveur à partir des lignes : le client n'est jamais
    # source de vérité pour un montant.
    total = models.DecimalField(
        "total",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    methode_paiement = models.CharField(
        "méthode de paiement",
        max_length=20,
        choices=MethodePaiement.choices,
        default=MethodePaiement.ESPECES,
    )
    statut = models.CharField(
        "statut",
        max_length=10,
        choices=StatutVente.choices,
        default=StatutVente.VALIDEE,
    )

    # Renseignés à l'annulation, jamais effacés : une vente annulée reste
    # visible dans l'historique avec la trace de qui l'a annulée et pourquoi.
    date_annulation = models.DateTimeField("date d'annulation", null=True, blank=True)
    annulee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        verbose_name="annulée par",
        on_delete=models.PROTECT,
        related_name="ventes_annulees",
        null=True,
        blank=True,
    )
    motif_annulation = models.TextField("motif d'annulation", blank=True)

    # Nul pour un client de passage, qui reste le cas courant. `PROTECT` parce
    # qu'une fiche client ne se supprime pas quand elle porte des ventes — elle
    # se désactive.
    client = models.ForeignKey(
        "clients.Client",
        verbose_name="client",
        on_delete=models.PROTECT,
        related_name="ventes",
        null=True,
        blank=True,
    )

    objects = VenteQuerySet.as_manager()

    class Meta:
        verbose_name = "vente"
        verbose_name_plural = "ventes"
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["-date"]),
            models.Index(fields=["statut", "-date"]),
            models.Index(fields=["utilisateur", "-date"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total__gte=0), name="vente_total_positif"
            ),
        ]

    def __str__(self):
        return f"{self.numero} — {self.total} FCFA"

    @property
    def est_annulee(self):
        return self.statut == StatutVente.ANNULEE

    @property
    def nombre_articles(self):
        return sum((ligne.quantite for ligne in self.lignes.all()), Decimal("0"))


class LigneVente(models.Model):
    """Une ligne par lot ponctionné, pas une par produit.

    Vendre 10 flacons pris sur deux lots différents produit deux lignes. C'est
    ce qui rend la traçabilité utilisable : en cas de rappel d'un lot, on
    retrouve exactement les ventes concernées.
    """

    vente = models.ForeignKey(
        Vente, verbose_name="vente", on_delete=models.CASCADE, related_name="lignes"
    )
    produit = models.ForeignKey(
        "catalogue.Produit",
        verbose_name="produit",
        on_delete=models.PROTECT,
        related_name="lignes_vente",
    )
    lot = models.ForeignKey(
        "stock.Lot",
        verbose_name="lot",
        on_delete=models.PROTECT,
        related_name="lignes_vente",
    )

    # Le nom et le prix sont figés au moment de la vente : renommer un produit
    # ou changer son tarif ne doit pas réécrire les reçus déjà remis.
    designation = models.CharField("désignation", max_length=200)
    quantite = models.DecimalField(
        "quantité", max_digits=12, decimal_places=3, validators=[MinValueValidator(0)]
    )
    prix_unitaire = models.DecimalField(
        "prix unitaire",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    sous_total = models.DecimalField(
        "sous-total",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        verbose_name = "ligne de vente"
        verbose_name_plural = "lignes de vente"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantite__gt=0),
                name="ligne_quantite_strictement_positive",
            ),
        ]

    def __str__(self):
        return f"{self.designation} × {self.quantite}"


class FormatRecu(models.TextChoices):
    TICKET = "TICKET", "Ticket 80 mm"
    A5 = "A5", "A5"


class Recu(models.Model):
    """Reçu généré pour une vente.

    Le fichier est conservé plutôt que régénéré à la demande : un reçu remis au
    client doit rester identique, même si le gabarit ou les informations du
    commerce changent ensuite.
    """

    vente = models.ForeignKey(
        Vente, verbose_name="vente", on_delete=models.CASCADE, related_name="recus"
    )
    format = models.CharField(
        "format", max_length=10, choices=FormatRecu.choices, default=FormatRecu.TICKET
    )
    fichier = models.FileField("fichier", upload_to="recus/%Y/%m/")
    date_generation = models.DateTimeField("date de génération", default=timezone.now)

    class Meta:
        verbose_name = "reçu"
        verbose_name_plural = "reçus"
        ordering = ["-date_generation"]
        constraints = [
            models.UniqueConstraint(
                fields=["vente", "format"], name="recu_unique_par_vente_et_format"
            ),
        ]

    def __str__(self):
        return f"Reçu {self.vente.numero} ({self.get_format_display()})"

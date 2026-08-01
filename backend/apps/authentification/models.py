"""Utilisateurs de l'application.

L'identifiant de connexion est l'adresse e-mail : le commerce n'a pas de
convention de noms d'utilisateur, et l'e-mail est déjà unique par personne.
"""

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone


class Role(models.TextChoices):
    ADMIN = "ADMIN", "Administrateur"
    VENDEUR = "VENDEUR", "Vendeur"


class GestionnaireUtilisateur(BaseUserManager):
    """Création d'utilisateurs — l'e-mail remplace le `username` de Django."""

    use_in_migrations = True

    def _creer(self, email, mot_de_passe, **champs):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        email = self.normalize_email(email)
        utilisateur = self.model(email=email, **champs)
        utilisateur.set_password(mot_de_passe)
        utilisateur.save(using=self._db)
        return utilisateur

    def create_user(self, email, password=None, **champs):
        champs.setdefault("role", Role.VENDEUR)
        champs.setdefault("is_staff", False)
        champs.setdefault("is_superuser", False)
        return self._creer(email, password, **champs)

    def create_superuser(self, email, password=None, **champs):
        champs.setdefault("role", Role.ADMIN)
        champs.setdefault("is_staff", True)
        champs.setdefault("is_superuser", True)

        if champs.get("is_staff") is not True:
            raise ValueError("Un superutilisateur doit avoir is_staff=True.")
        if champs.get("is_superuser") is not True:
            raise ValueError("Un superutilisateur doit avoir is_superuser=True.")

        return self._creer(email, password, **champs)


class Utilisateur(AbstractBaseUser, PermissionsMixin):
    nom = models.CharField("nom complet", max_length=150)
    email = models.EmailField("adresse e-mail", unique=True)
    role = models.CharField(
        "rôle", max_length=10, choices=Role.choices, default=Role.VENDEUR
    )

    # `actif` du plan : un compte désactivé ne peut plus se connecter, mais ses
    # ventes passées lui restent rattachées (on ne supprime jamais un vendeur).
    is_active = models.BooleanField("actif", default=True)
    is_staff = models.BooleanField("accès à l'admin Django", default=False)
    date_creation = models.DateTimeField("date de création", default=timezone.now)

    objects = GestionnaireUtilisateur()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nom"]

    class Meta:
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
        ordering = ["nom"]

    def __str__(self):
        return f"{self.nom} ({self.get_role_display()})"

    @property
    def est_admin(self):
        return self.role == Role.ADMIN

    @property
    def est_vendeur(self):
        return self.role == Role.VENDEUR


class ActionJournal(models.TextChoices):
    CREATION = "CREATION", "Création"
    MODIFICATION = "MODIFICATION", "Modification"
    DESACTIVATION = "DESACTIVATION", "Désactivation"
    REACTIVATION = "REACTIVATION", "Réactivation"
    RECEPTION_STOCK = "RECEPTION_STOCK", "Réception de stock"
    SORTIE_STOCK = "SORTIE_STOCK", "Sortie de stock"
    ANNULATION_VENTE = "ANNULATION_VENTE", "Annulation de vente"
    CONNEXION = "CONNEXION", "Connexion"


class JournalActivite(models.Model):
    """Trace horodatée des actions sensibles (module 6 du plan).

    Le journal répond à une question précise : « qui a fait ça, et quand ? ».
    Il ne remplace pas les `MouvementStock`, qui disent ce qu'est devenu le
    stock ; il dit qui en a décidé.

    Une entrée n'est jamais modifiée ni supprimée. Un journal qu'on peut
    retoucher ne prouve rien, c'est pourquoi l'API et l'admin le servent en
    lecture seule.
    """

    utilisateur = models.ForeignKey(
        "authentification.Utilisateur",
        verbose_name="utilisateur",
        on_delete=models.PROTECT,
        related_name="activites",
    )
    action = models.CharField("action", max_length=20, choices=ActionJournal.choices)

    # L'entité est stockée sous forme de texte plutôt qu'en clé étrangère : une
    # entrée doit rester lisible même si l'objet visé disparaît, et le journal
    # ne doit jamais empêcher une suppression.
    entite = models.CharField("entité", max_length=50)
    entite_id = models.CharField("identifiant", max_length=50, blank=True)
    description = models.CharField(
        "description",
        max_length=300,
        help_text="Phrase lisible telle qu'elle sera affichée dans le journal.",
    )
    details = models.JSONField("détails", default=dict, blank=True)
    date = models.DateTimeField("date", default=timezone.now, db_index=True)

    class Meta:
        verbose_name = "activité"
        verbose_name_plural = "journal d'activité"
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["-date"]),
            models.Index(fields=["utilisateur", "-date"]),
            models.Index(fields=["entite", "entite_id"]),
        ]

    def __str__(self):
        return f"{self.date:%d/%m/%Y %H:%M} — {self.description}"

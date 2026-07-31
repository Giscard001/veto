"""Clients du commerce.

Deux points de cadrage du plan, qui expliquent ce que ce module ne contient
pas :

- le prix est unique pour tous. Le type de client est une information de
  contact, pas un tarif ; rien ici ne doit jamais entrer dans un calcul de
  montant ;
- il n'y a pas de vente à crédit. On ne suit donc aucun solde, aucune dette,
  aucun encours.

Une vente peut n'avoir aucun client : c'est le cas du client de passage, qui
reste le cas courant en officine.
"""

from django.db import models


class TypeClient(models.TextChoices):
    PARTICULIER = "PARTICULIER", "Particulier"
    PROFESSIONNEL = "PROFESSIONNEL", "Professionnel"


class Client(models.Model):
    nom = models.CharField("nom", max_length=200)
    type = models.CharField(
        "type",
        max_length=15,
        choices=TypeClient.choices,
        default=TypeClient.PARTICULIER,
        help_text="Information de contact uniquement : sans effet sur les prix.",
    )
    telephone = models.CharField("téléphone", max_length=30, blank=True)
    remarques = models.TextField("remarques", blank=True)

    # Un client n'est jamais supprimé : ses ventes passées doivent rester
    # lisibles et rattachées. Le retirer de la liste, c'est le désactiver.
    actif = models.BooleanField("actif", default=True)
    date_creation = models.DateTimeField("date de création", auto_now_add=True)

    class Meta:
        verbose_name = "client"
        verbose_name_plural = "clients"
        ordering = ["nom"]
        indexes = [
            models.Index(fields=["nom"]),
            models.Index(fields=["telephone"]),
        ]
        constraints = [
            # Deux fiches au même nom ET même téléphone sont un doublon de
            # saisie. Le nom seul ne suffit pas : deux éleveurs peuvent
            # s'appeler pareil.
            models.UniqueConstraint(
                fields=["nom", "telephone"],
                name="client_unique_par_nom_et_telephone",
            ),
        ]

    def __str__(self):
        return self.nom

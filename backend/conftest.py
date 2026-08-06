"""Fixtures partagées par les tests.

L'application n'a plus d'authentification : un seul opérateur, attaché à chaque
requête par le middleware. Les fixtures `api`, `api_admin` et `api_vendeur`
restent distinctes par commodité de lecture des tests, mais désignent le même
client sans jeton — le serveur ne distingue plus les appelants.
"""

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.authentification.models import Role, Utilisateur
from apps.catalogue.models import Categorie, EspeceCible, Produit, UniteVente
from apps.stock.models import Fournisseur, Lot


@pytest.fixture
def operateur(db):
    """Le compte auquel toutes les écritures sont rattachées."""
    from apps.authentification.operateur import obtenir_operateur

    return obtenir_operateur()


# Les tests écrits avant le retrait de l'authentification parlent d'« admin » et
# de « vendeur ». Les deux désignent désormais le même opérateur.
@pytest.fixture
def admin(operateur):
    return operateur


@pytest.fixture
def vendeur(operateur):
    return operateur


MOT_DE_PASSE_TEST = "mot-de-passe-de-test"


@pytest.fixture
def acces_configure(settings):
    """Mot de passe d'accès connu, pour les clients authentifiés des tests."""
    settings.ACCES_MOT_DE_PASSE = MOT_DE_PASSE_TEST
    return MOT_DE_PASSE_TEST


@pytest.fixture
def api(db):
    """Client sans jeton : tout doit lui être refusé."""
    return APIClient()


def _client_authentifie():
    from apps.authentification.acces import creer_jeton

    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {creer_jeton()}")
    return client


@pytest.fixture
def api_admin(db, operateur, acces_configure):
    return _client_authentifie()


@pytest.fixture
def api_vendeur(db, operateur, acces_configure):
    return _client_authentifie()


@pytest.fixture
def categorie(db):
    return Categorie.objects.create(nom="Vermifuges")


@pytest.fixture
def fournisseur(db):
    return Fournisseur.objects.create(nom="Sahel Véto Distribution")


@pytest.fixture
def produit(db, categorie):
    return Produit.objects.create(
        reference="VER-001",
        nom="Vermifuge bovins 500 ml",
        categorie=categorie,
        espece_cible=EspeceCible.BOVINS,
        unite=UniteVente.FLACON,
        prix_vente=3500,
        seuil_stock_bas=5,
    )


@pytest.fixture
def creer_lot(db, produit, fournisseur):
    """Fabrique de lots : `creer_lot(quantite=10, jours_avant_peremption=30)`."""

    compteur = {"n": 0}

    def _creer(
        quantite=10, jours_avant_peremption=90, produit_cible=None, prix_achat=2000
    ):
        compteur["n"] += 1
        return Lot.objects.create(
            produit=produit_cible or produit,
            fournisseur=fournisseur,
            numero_lot=f"LOT-{compteur['n']:03d}",
            date_peremption=timezone.localdate()
            + timedelta(days=jours_avant_peremption),
            prix_achat=prix_achat,
            quantite_initiale=quantite,
            quantite_restante=quantite,
        )

    return _creer


@pytest.fixture
def second_utilisateur(db):
    """Second compte, pour les tests qui vérifient un rattachement distinct."""
    return Utilisateur.objects.create_user(
        email="autre@veto.test",
        password="MotDePasseSolide1",
        nom="Autre",
        role=Role.VENDEUR,
    )

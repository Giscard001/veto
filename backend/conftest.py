"""Fixtures partagées par les tests."""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authentification.models import Role, Utilisateur
from apps.catalogue.models import Categorie, EspeceCible, Produit, UniteVente
from apps.stock.models import Fournisseur, Lot


@pytest.fixture
def admin(db):
    return Utilisateur.objects.create_user(
        email="admin@veto.test",
        password="MotDePasseSolide1",
        nom="Admin",
        role=Role.ADMIN,
    )


@pytest.fixture
def vendeur(db):
    return Utilisateur.objects.create_user(
        email="vendeur@veto.test",
        password="MotDePasseSolide1",
        nom="Vendeur",
        role=Role.VENDEUR,
    )


@pytest.fixture
def api():
    """Client HTTP non authentifié."""
    from rest_framework.test import APIClient

    return APIClient()


@pytest.fixture
def api_admin(admin):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user=admin)
    return client


@pytest.fixture
def api_vendeur(vendeur):
    from rest_framework.test import APIClient

    client = APIClient()
    client.force_authenticate(user=vendeur)
    return client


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

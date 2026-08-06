"""Tests du mot de passe d'accès.

Ce qui doit tenir : sans jeton valide on n'atteint rien, un mauvais mot de passe
ne donne rien, et un déploiement sans mot de passe ne doit pas silencieusement
ouvrir l'application.
"""

import pytest
from django.core import signing
from rest_framework.test import APIClient

from apps.authentification import acces

pytestmark = pytest.mark.django_db

ACCES = "/api/v1/acces/"
PRODUITS = "/api/v1/produits/"
VENTES = "/api/v1/ventes/"
MOT_DE_PASSE = "mot-de-passe-de-test"


@pytest.fixture
def mot_de_passe(settings):
    settings.ACCES_MOT_DE_PASSE = MOT_DE_PASSE
    return MOT_DE_PASSE


@pytest.fixture
def client_nu():
    return APIClient()


@pytest.fixture
def client_authentifie(client_nu, mot_de_passe):
    jeton = client_nu.post(ACCES, {"mot_de_passe": mot_de_passe}, format="json").data[
        "jeton"
    ]
    client_nu.credentials(HTTP_AUTHORIZATION=f"Bearer {jeton}")
    return client_nu


# ---------------------------------------------------------------------------
# Obtention du jeton
# ---------------------------------------------------------------------------


def test_bon_mot_de_passe_donne_un_jeton(client_nu, mot_de_passe):
    reponse = client_nu.post(ACCES, {"mot_de_passe": mot_de_passe}, format="json")

    assert reponse.status_code == 200
    assert acces.jeton_valide(reponse.data["jeton"])


def test_mauvais_mot_de_passe_refuse(client_nu, mot_de_passe):
    reponse = client_nu.post(ACCES, {"mot_de_passe": "autre-chose"}, format="json")

    assert reponse.status_code == 401
    assert "jeton" not in reponse.data


def test_mot_de_passe_vide_refuse(client_nu, mot_de_passe):
    assert client_nu.post(ACCES, {"mot_de_passe": ""}, format="json").status_code == 401


def test_serveur_sans_mot_de_passe_refuse_de_delivrer(client_nu, settings):
    """Une installation mal configurée ne doit pas se comporter comme ouverte."""
    settings.ACCES_MOT_DE_PASSE = ""

    reponse = client_nu.post(ACCES, {"mot_de_passe": "peu importe"}, format="json")

    assert reponse.status_code == 503


# ---------------------------------------------------------------------------
# Le jeton protège bien toute l'application
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url", [PRODUITS, VENTES, "/api/v1/journal/", "/api/v1/clients/"]
)
def test_sans_jeton_tout_est_ferme(client_nu, url):
    assert client_nu.get(url).status_code == 401


def test_jeton_invalide_refuse(client_nu):
    client_nu.credentials(HTTP_AUTHORIZATION="Bearer nimporte.quoi")

    assert client_nu.get(PRODUITS).status_code == 401


def test_jeton_expire_refuse(client_nu, settings, mot_de_passe):
    settings.ACCES_DUREE_SESSION_SECONDES = -1
    jeton = acces.creer_jeton()
    client_nu.credentials(HTTP_AUTHORIZATION=f"Bearer {jeton}")

    assert client_nu.get(PRODUITS).status_code == 401


def test_jeton_signe_avec_un_autre_sel_refuse(client_nu, mot_de_passe):
    """Un jeton fabriqué ailleurs dans l'application ne doit pas ouvrir l'API."""
    contrefacon = signing.dumps({"acces": True}, salt="autre.sel")
    client_nu.credentials(HTTP_AUTHORIZATION=f"Bearer {contrefacon}")

    assert client_nu.get(PRODUITS).status_code == 401


def test_avec_jeton_valide_l_application_repond(client_authentifie, produit):
    reponse = client_authentifie.get(PRODUITS)

    assert reponse.status_code == 200
    assert reponse.data["count"] == 1


def test_les_ecritures_restent_rattachees_a_l_operateur(
    client_authentifie, produit, creer_lot, operateur
):
    creer_lot(quantite=10)

    reponse = client_authentifie.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )

    assert reponse.status_code == 201
    assert reponse.data["utilisateur"] == operateur.pk

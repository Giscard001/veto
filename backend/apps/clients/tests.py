"""Tests des clients et de leur rattachement aux ventes.

Deux règles de cadrage sont figées ici, parce qu'elles sont faciles à casser
par inadvertance plus tard : le type de client n'a aucun effet sur le prix, et
une vente reste possible sans client identifié.
"""

from decimal import Decimal

import pytest

from apps.clients.models import Client, TypeClient
from apps.ventes import services
from apps.ventes.models import Vente

pytestmark = pytest.mark.django_db

CLIENTS = "/api/v1/clients/"
VENTES = "/api/v1/ventes/"


@pytest.fixture
def client_particulier(db):
    return Client.objects.create(
        nom="Ouédraogo Salif", type=TypeClient.PARTICULIER, telephone="70112233"
    )


@pytest.fixture
def client_professionnel(db):
    return Client.objects.create(
        nom="Clinique vétérinaire du Nord",
        type=TypeClient.PROFESSIONNEL,
        telephone="25334455",
    )


# ---------------------------------------------------------------------------
# Le type de client est informatif
# ---------------------------------------------------------------------------


def test_le_type_de_client_ne_change_pas_le_prix(
    produit, creer_lot, vendeur, client_particulier, client_professionnel
):
    """Prix unique pour tous : c'est une décision de cadrage du plan."""
    creer_lot(quantite=20)

    vente_particulier = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    vente_pro = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}],
        utilisateur=vendeur,
        client=client_professionnel,
    )
    vente_passage = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    assert vente_particulier.total == vente_pro.total == vente_passage.total
    assert vente_particulier.total == Decimal("7000.00")


# ---------------------------------------------------------------------------
# Vente sans client
# ---------------------------------------------------------------------------


def test_vente_sans_client_est_valide(api_vendeur, produit, creer_lot):
    creer_lot(quantite=10)

    reponse = api_vendeur.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )

    assert reponse.status_code == 201
    assert reponse.data["client"] is None
    assert Vente.objects.get().client is None


def test_vente_avec_client_le_rattache(
    api_vendeur, produit, creer_lot, client_particulier
):
    creer_lot(quantite=10)

    reponse = api_vendeur.post(
        VENTES,
        {
            "articles": [{"produit": produit.pk, "quantite": "1"}],
            "client": client_particulier.pk,
        },
        format="json",
    )

    assert reponse.status_code == 201
    assert reponse.data["client"] == client_particulier.pk
    assert reponse.data["client_nom"] == "Ouédraogo Salif"


def test_client_desactive_ne_peut_pas_etre_rattache(
    api_vendeur, produit, creer_lot, client_particulier
):
    creer_lot(quantite=10)
    client_particulier.actif = False
    client_particulier.save(update_fields=["actif"])

    reponse = api_vendeur.post(
        VENTES,
        {
            "articles": [{"produit": produit.pk, "quantite": "1"}],
            "client": client_particulier.pk,
        },
        format="json",
    )

    assert reponse.status_code == 400


# ---------------------------------------------------------------------------
# Fiches clients
# ---------------------------------------------------------------------------


def test_vendeur_peut_creer_une_fiche(api_vendeur):
    """Un vendeur doit pouvoir créer une fiche en pleine vente."""
    reponse = api_vendeur.post(
        CLIENTS,
        {"nom": "Compaoré Awa", "type": "PARTICULIER", "telephone": "76998877"},
        format="json",
    )

    assert reponse.status_code == 201
    assert Client.objects.filter(nom="Compaoré Awa").exists()


def test_doublon_nom_et_telephone_refuse(api_vendeur, client_particulier):
    reponse = api_vendeur.post(
        CLIENTS,
        {"nom": client_particulier.nom, "telephone": client_particulier.telephone},
        format="json",
    )

    assert reponse.status_code == 400
    # Le contrôle porte sur le couple, donc l'erreur n'est rattachée à aucun
    # champ isolé : c'est `non_field_errors` que l'interface doit afficher.
    assert "existe déjà" in str(reponse.data["non_field_errors"][0])


def test_meme_nom_avec_telephone_different_accepte(api_vendeur, client_particulier):
    """Deux éleveurs peuvent porter le même nom : seul le couple est unique."""
    reponse = api_vendeur.post(
        CLIENTS,
        {"nom": client_particulier.nom, "telephone": "70445566"},
        format="json",
    )

    assert reponse.status_code == 201


def test_suppression_desactive_sans_detruire(api_vendeur, client_particulier):
    reponse = api_vendeur.delete(f"{CLIENTS}{client_particulier.pk}/")

    assert reponse.status_code == 204
    client_particulier.refresh_from_db()
    assert client_particulier.actif is False


def test_fiche_client_reste_supprimable_meme_avec_des_ventes(
    api_vendeur, produit, creer_lot, vendeur, client_particulier
):
    """La désactivation ne doit pas buter sur la protection de clé étrangère."""
    creer_lot(quantite=10)
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        client=client_particulier,
    )

    reponse = api_vendeur.delete(f"{CLIENTS}{client_particulier.pk}/")

    assert reponse.status_code == 204
    assert Vente.objects.get().client == client_particulier


# ---------------------------------------------------------------------------
# Historique d'achats
# ---------------------------------------------------------------------------


def test_agregats_ne_comptent_que_les_ventes_validees(
    api_vendeur, produit, creer_lot, vendeur, admin, client_particulier
):
    creer_lot(quantite=20)
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    annulee = services.creer_vente(
        articles=[{"produit": produit, "quantite": 3}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    services.annuler_vente(vente=annulee, utilisateur=admin)

    reponse = api_vendeur.get(f"{CLIENTS}{client_particulier.pk}/")

    assert reponse.data["nombre_achats"] == 1
    assert Decimal(reponse.data["total_achats"]) == Decimal("7000.00")


def test_historique_liste_aussi_les_ventes_annulees(
    api_vendeur, produit, creer_lot, vendeur, admin, client_particulier
):
    """Masquer une annulation empêcherait d'expliquer un achat introuvable."""
    creer_lot(quantite=20)
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    annulee = services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    services.annuler_vente(vente=annulee, utilisateur=admin)

    reponse = api_vendeur.get(f"{CLIENTS}{client_particulier.pk}/achats/")

    assert reponse.status_code == 200
    assert reponse.data["count"] == 2
    assert {v["statut"] for v in reponse.data["results"]} == {"VALIDEE", "ANNULEE"}


def test_client_sans_achat_a_des_agregats_a_zero(api_vendeur, client_particulier):
    reponse = api_vendeur.get(f"{CLIENTS}{client_particulier.pk}/")

    assert reponse.data["nombre_achats"] == 0
    assert reponse.data["total_achats"] is None


def test_historique_ne_melange_pas_les_clients(
    api_vendeur, produit, creer_lot, vendeur, client_particulier, client_professionnel
):
    creer_lot(quantite=20)
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        client=client_particulier,
    )
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        client=client_professionnel,
    )
    services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
    )

    reponse = api_vendeur.get(f"{CLIENTS}{client_particulier.pk}/achats/")

    assert reponse.data["count"] == 1


def test_recherche_par_telephone(api_vendeur, client_particulier):
    reponse = api_vendeur.get(CLIENTS, {"search": "70112233"})

    assert reponse.data["count"] == 1
    assert reponse.data["results"][0]["nom"] == "Ouédraogo Salif"

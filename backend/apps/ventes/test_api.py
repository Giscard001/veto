"""Tests de l'API de vente et de la génération des reçus."""

from decimal import Decimal

import pytest

from apps.ventes.models import Recu, StatutVente, Vente

pytestmark = pytest.mark.django_db

VENTES = "/api/v1/ventes/"


# ---------------------------------------------------------------------------
# Encaissement
# ---------------------------------------------------------------------------


def test_vendeur_peut_encaisser(api_vendeur, produit, creer_lot, vendeur):
    creer_lot(quantite=10)

    reponse = api_vendeur.post(
        VENTES,
        {"articles": [{"produit": produit.pk, "quantite": "3"}]},
        format="json",
    )

    assert reponse.status_code == 201
    assert Decimal(reponse.data["total"]) == Decimal("10500.00")
    assert reponse.data["numero"].startswith("V")
    assert Vente.objects.get().utilisateur == vendeur


def test_total_envoye_par_le_client_est_ignore(api_vendeur, produit, creer_lot):
    creer_lot(quantite=10)

    reponse = api_vendeur.post(
        VENTES,
        {
            "articles": [{"produit": produit.pk, "quantite": "2"}],
            "total": "1",
            "prix_unitaire": "1",
        },
        format="json",
    )

    assert reponse.status_code == 201
    assert Decimal(reponse.data["total"]) == Decimal("7000.00")


def test_stock_insuffisant_renvoie_409_et_le_disponible(
    api_vendeur, produit, creer_lot
):
    creer_lot(quantite=2)

    reponse = api_vendeur.post(
        VENTES,
        {"articles": [{"produit": produit.pk, "quantite": "5"}]},
        format="json",
    )

    assert reponse.status_code == 409
    assert reponse.data["disponible"] == "2.000"
    assert Vente.objects.count() == 0


def test_vente_sans_article_refusee(api_vendeur):
    reponse = api_vendeur.post(VENTES, {"articles": []}, format="json")

    assert reponse.status_code == 400


def test_encaissement_refuse_sans_authentification(api, produit):
    reponse = api.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )

    assert reponse.status_code == 401


# ---------------------------------------------------------------------------
# Historique et cloisonnement par rôle
# ---------------------------------------------------------------------------


def test_vendeur_ne_voit_que_ses_propres_ventes(
    api_vendeur, api_admin, produit, creer_lot
):
    creer_lot(quantite=20)
    api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )
    api_vendeur.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "2"}]}, format="json"
    )

    vu_par_vendeur = api_vendeur.get(VENTES)
    vu_par_admin = api_admin.get(VENTES)

    assert vu_par_vendeur.data["count"] == 1
    assert vu_par_admin.data["count"] == 2


def test_vente_non_modifiable(api_admin, produit, creer_lot):
    creer_lot(quantite=10)
    creation = api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )
    identifiant = creation.data["id"]

    assert api_admin.patch(f"{VENTES}{identifiant}/", {"total": "1"}).status_code == 405
    assert api_admin.delete(f"{VENTES}{identifiant}/").status_code == 405


# ---------------------------------------------------------------------------
# Annulation
# ---------------------------------------------------------------------------


def test_admin_peut_annuler_et_le_stock_revient(api_admin, produit, creer_lot):
    lot = creer_lot(quantite=10)
    creation = api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "4"}]}, format="json"
    )

    reponse = api_admin.post(
        f"{VENTES}{creation.data['id']}/annuler/",
        {"motif": "Erreur de caisse"},
        format="json",
    )

    assert reponse.status_code == 200
    assert reponse.data["statut"] == StatutVente.ANNULEE
    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("10")


def test_vendeur_ne_peut_pas_annuler(api_vendeur, api_admin, produit, creer_lot):
    creer_lot(quantite=10)
    creation = api_vendeur.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )

    reponse = api_vendeur.post(f"{VENTES}{creation.data['id']}/annuler/", {})

    assert reponse.status_code == 403
    assert Vente.objects.get().statut == StatutVente.VALIDEE


def test_double_annulation_refusee_par_l_api(api_admin, produit, creer_lot):
    creer_lot(quantite=10)
    creation = api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )
    api_admin.post(f"{VENTES}{creation.data['id']}/annuler/", {})

    reponse = api_admin.post(f"{VENTES}{creation.data['id']}/annuler/", {})

    assert reponse.status_code == 400


# ---------------------------------------------------------------------------
# Reçus
# ---------------------------------------------------------------------------


def test_le_html_du_recu_porte_les_informations_essentielles(
    produit, creer_lot, vendeur, settings
):
    from apps.ventes import recus, services

    settings.COMMERCE = {
        "nom": "Veto Sahel",
        "adresse": "Ouagadougou",
        "telephone": "70 00 00 00",
        "mention": "Merci de votre visite",
    }
    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    html = recus.rendre_html(vente)

    assert vente.numero in html
    assert produit.nom in html
    assert "Veto Sahel" in html
    assert "7 000" in html.replace(" ", " ").replace("\xa0", " ")


def test_recu_annule_porte_la_mention(produit, creer_lot, vendeur, admin):
    from apps.ventes import recus, services

    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
    )
    services.annuler_vente(vente=vente, utilisateur=admin)
    vente.refresh_from_db()

    assert "VENTE ANNULÉE" in recus.rendre_html(vente)


@pytest.mark.slow
def test_generation_du_pdf_ticket(api_admin, produit, creer_lot):
    """Génère un vrai PDF avec Chromium : lent, mais c'est le seul test qui
    prouve que la chaîne complète fonctionne."""
    creer_lot(quantite=10)
    creation = api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "2"}]}, format="json"
    )

    reponse = api_admin.get(f"{VENTES}{creation.data['id']}/recu/?gabarit=TICKET")

    assert reponse.status_code == 200
    assert reponse["Content-Type"] == "application/pdf"
    contenu = b"".join(reponse.streaming_content)
    assert contenu.startswith(b"%PDF")
    assert len(contenu) > 1000
    assert Recu.objects.count() == 1


@pytest.mark.slow
def test_le_recu_n_est_genere_qu_une_fois(api_admin, produit, creer_lot):
    """Un reçu déjà remis doit rester le même fichier."""
    creer_lot(quantite=10)
    creation = api_admin.post(
        VENTES, {"articles": [{"produit": produit.pk, "quantite": "1"}]}, format="json"
    )
    url = f"{VENTES}{creation.data['id']}/recu/?gabarit=TICKET"

    api_admin.get(url)
    premier = Recu.objects.get()
    api_admin.get(url)

    assert Recu.objects.count() == 1
    assert Recu.objects.get().fichier.name == premier.fichier.name

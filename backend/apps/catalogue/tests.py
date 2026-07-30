"""Tests de l'API : frontière des permissions et exposition du stock.

Le plan (section 8) impose qu'un vendeur puisse consulter le stock pour vendre
mais ne puisse pas modifier le catalogue. Ces tests figent cette frontière.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.catalogue.models import Produit
from apps.stock.models import Lot, MouvementStock, TypeMouvement

pytestmark = pytest.mark.django_db

PRODUITS = "/api/v1/produits/"
CATEGORIES = "/api/v1/categories/"
RECEPTION = "/api/v1/lots/reception/"


# ---------------------------------------------------------------------------
# Authentification requise
# ---------------------------------------------------------------------------


def test_api_fermee_sans_authentification(api, produit):
    assert api.get(PRODUITS).status_code == 401


# ---------------------------------------------------------------------------
# Frontière admin / vendeur
# ---------------------------------------------------------------------------


def test_vendeur_peut_consulter_le_catalogue(api_vendeur, produit):
    reponse = api_vendeur.get(PRODUITS)

    assert reponse.status_code == 200
    assert reponse.data["count"] == 1


def test_vendeur_ne_peut_pas_creer_de_produit(api_vendeur, categorie):
    reponse = api_vendeur.post(
        PRODUITS,
        {
            "reference": "X-1",
            "nom": "Produit interdit",
            "categorie": categorie.pk,
            "espece_cible": "BOVINS",
            "unite": "UNITE",
            "prix_vente": "1000",
        },
        format="json",
    )

    assert reponse.status_code == 403
    assert not Produit.objects.filter(reference="X-1").exists()


def test_vendeur_ne_peut_pas_modifier_un_prix(api_vendeur, produit):
    reponse = api_vendeur.patch(
        f"{PRODUITS}{produit.pk}/", {"prix_vente": "1"}, format="json"
    )

    assert reponse.status_code == 403
    produit.refresh_from_db()
    assert produit.prix_vente == Decimal("3500.00")


def test_admin_peut_creer_un_produit(api_admin, categorie):
    reponse = api_admin.post(CATEGORIES, {"nom": "Antibiotiques"}, format="json")
    assert reponse.status_code == 201

    reponse = api_admin.post(
        PRODUITS,
        {
            "reference": "ATB-001",
            "nom": "Oxytétracycline 100 ml",
            "categorie": reponse.data["id"],
            "espece_cible": "BOVINS",
            "unite": "FLACON",
            "prix_vente": "4500",
            "seuil_stock_bas": "3",
        },
        format="json",
    )

    assert reponse.status_code == 201
    assert Produit.objects.filter(reference="ATB-001").exists()


def test_suppression_d_un_produit_le_desactive_sans_le_detruire(api_admin, produit):
    reponse = api_admin.delete(f"{PRODUITS}{produit.pk}/")

    assert reponse.status_code == 204
    produit.refresh_from_db()
    assert produit.actif is False


# ---------------------------------------------------------------------------
# Stock exposé, mais jamais modifiable directement
# ---------------------------------------------------------------------------


def test_le_stock_renvoye_est_calcule_depuis_les_lots(api_vendeur, produit, creer_lot):
    creer_lot(quantite=6)
    creer_lot(quantite=4)

    reponse = api_vendeur.get(f"{PRODUITS}{produit.pk}/")

    assert reponse.status_code == 200
    assert Decimal(reponse.data["stock"]) == Decimal("10")


def test_le_stock_ne_peut_pas_etre_ecrit_via_l_api(api_admin, produit, creer_lot):
    creer_lot(quantite=6)

    reponse = api_admin.patch(
        f"{PRODUITS}{produit.pk}/", {"stock": "9999"}, format="json"
    )

    # Le champ est en lecture seule : la requête aboutit mais l'écriture est ignorée.
    assert reponse.status_code == 200
    assert Decimal(reponse.data["stock"]) == Decimal("6")


def test_endpoint_stock_bas_ne_liste_que_les_produits_sous_seuil(
    api_vendeur, produit, creer_lot
):
    produit.seuil_stock_bas = 10
    produit.save(update_fields=["seuil_stock_bas"])
    creer_lot(quantite=2)

    reponse = api_vendeur.get(f"{PRODUITS}stock-bas/")

    assert reponse.status_code == 200
    assert reponse.data["count"] == 1
    assert reponse.data["results"][0]["stock_bas"] is True


# ---------------------------------------------------------------------------
# Réception de stock
# ---------------------------------------------------------------------------


def test_reception_creee_par_admin_genere_lot_et_mouvement(
    api_admin, produit, fournisseur, admin
):
    reponse = api_admin.post(
        RECEPTION,
        {
            "produit": produit.pk,
            "fournisseur": fournisseur.pk,
            "numero_lot": "ARR-42",
            "date_peremption": (timezone.localdate() + timedelta(days=200)).isoformat(),
            "prix_achat": "2000",
            "quantite": "30",
        },
        format="json",
    )

    assert reponse.status_code == 201
    lot = Lot.objects.get(numero_lot="ARR-42")
    assert lot.quantite_restante == Decimal("30")

    mouvement = MouvementStock.objects.get(lot=lot)
    assert mouvement.type == TypeMouvement.ENTREE
    assert mouvement.utilisateur == admin


def test_vendeur_ne_peut_pas_receptionner_de_stock(api_vendeur, produit, fournisseur):
    reponse = api_vendeur.post(
        RECEPTION,
        {
            "produit": produit.pk,
            "fournisseur": fournisseur.pk,
            "numero_lot": "ARR-43",
            "date_peremption": (timezone.localdate() + timedelta(days=200)).isoformat(),
            "prix_achat": "2000",
            "quantite": "30",
        },
        format="json",
    )

    assert reponse.status_code == 403
    assert not Lot.objects.filter(numero_lot="ARR-43").exists()


def test_reception_d_un_lot_deja_perime_refusee(api_admin, produit, fournisseur):
    reponse = api_admin.post(
        RECEPTION,
        {
            "produit": produit.pk,
            "fournisseur": fournisseur.pk,
            "numero_lot": "ARR-44",
            "date_peremption": (timezone.localdate() - timedelta(days=1)).isoformat(),
            "prix_achat": "2000",
            "quantite": "30",
        },
        format="json",
    )

    assert reponse.status_code == 400
    assert "date_peremption" in reponse.data


def test_sortie_pour_vente_refusee_en_saisie_manuelle(api_admin, creer_lot):
    """Une sortie de vente doit venir de la caisse, qui applique le FEFO."""
    lot = creer_lot(quantite=10)

    reponse = api_admin.post(
        f"/api/v1/lots/{lot.pk}/sortie/",
        {"quantite": "2", "motif": "VENTE"},
        format="json",
    )

    assert reponse.status_code == 400
    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("10")


def test_sortie_pour_casse_decremente_et_journalise(api_admin, creer_lot, admin):
    lot = creer_lot(quantite=10)

    reponse = api_admin.post(
        f"/api/v1/lots/{lot.pk}/sortie/",
        {"quantite": "2", "motif": "CASSE", "commentaire": "Chute au dépôt"},
        format="json",
    )

    assert reponse.status_code == 201
    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("8")
    assert MouvementStock.objects.filter(lot=lot, motif="CASSE").exists()


def test_les_mouvements_sont_en_lecture_seule(api_admin, creer_lot, admin):
    lot = creer_lot(quantite=5)
    api_admin.post(
        f"/api/v1/lots/{lot.pk}/sortie/",
        {"quantite": "1", "motif": "CASSE"},
        format="json",
    )
    mouvement = MouvementStock.objects.get(lot=lot, motif="CASSE")

    assert api_admin.delete(f"/api/v1/mouvements/{mouvement.pk}/").status_code == 405
    assert (
        api_admin.patch(
            f"/api/v1/mouvements/{mouvement.pk}/", {"quantite": "99"}, format="json"
        ).status_code
        == 405
    )

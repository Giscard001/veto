"""Tests des rapports.

Le piège principal d'un module de reporting est de compter ce qui ne doit pas
l'être : une vente annulée, une journée hors période, un lot périmé rangé avec
le stock vendable. Ces tests figent ces frontières.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.rapports import services
from apps.ventes import services as services_ventes

pytestmark = pytest.mark.django_db

TABLEAU = "/api/v1/rapports/tableau-de-bord/"
TOP = "/api/v1/rapports/top-produits/"
VALEUR = "/api/v1/rapports/valeur-stock/"
PEREMPTIONS = "/api/v1/rapports/peremptions/"
VENTES = "/api/v1/rapports/ventes/"


@pytest.fixture
def periode_large():
    fin = timezone.localdate()
    return services.periode_depuis_parametres(fin - timedelta(days=30), fin)


# ---------------------------------------------------------------------------
# Les ventes annulées ne comptent jamais
# ---------------------------------------------------------------------------


def test_chiffre_affaires_exclut_les_ventes_annulees(
    produit, creer_lot, vendeur, admin, periode_large
):
    creer_lot(quantite=20)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )
    annulee = services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 5}], utilisateur=vendeur
    )
    services_ventes.annuler_vente(vente=annulee, utilisateur=admin)

    agregat = services.chiffre_affaires(*periode_large)

    assert agregat["total"] == Decimal("7000.00")
    assert agregat["nombre"] == 1


def test_top_produits_exclut_les_ventes_annulees(
    produit, creer_lot, vendeur, admin, periode_large
):
    creer_lot(quantite=20)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )
    annulee = services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 7}], utilisateur=vendeur
    )
    services_ventes.annuler_vente(vente=annulee, utilisateur=admin)

    resultats = services.top_produits(*periode_large)

    assert len(resultats) == 1
    assert resultats[0]["quantite_vendue"] == Decimal("2.000")


# ---------------------------------------------------------------------------
# Bornes de période
# ---------------------------------------------------------------------------


def test_la_borne_de_fin_inclut_toute_la_journee(produit, creer_lot, vendeur):
    """Une vente de 23 h le dernier jour doit entrer dans le rapport."""
    creer_lot(quantite=10)
    aujourdhui = timezone.localdate()
    tard = timezone.make_aware(
        timezone.datetime.combine(aujourdhui, timezone.datetime.min.time()),
        timezone.get_current_timezone(),
    ) + timedelta(hours=23, minutes=30)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 1}],
        utilisateur=vendeur,
        date=tard,
    )

    debut, fin = services.periode_depuis_parametres(aujourdhui, aujourdhui)

    assert services.chiffre_affaires(debut, fin)["nombre"] == 1


def test_vente_hors_periode_exclue(produit, creer_lot, vendeur):
    creer_lot(quantite=10)
    hier = timezone.now() - timedelta(days=1)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur, date=hier
    )

    aujourdhui = timezone.localdate()
    debut, fin = services.periode_depuis_parametres(aujourdhui, aujourdhui)

    assert services.chiffre_affaires(debut, fin)["nombre"] == 0


def test_ventes_par_jour_comble_les_journees_sans_vente(produit, creer_lot, vendeur):
    creer_lot(quantite=10)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
    )
    aujourdhui = timezone.localdate()
    debut, fin = services.periode_depuis_parametres(
        aujourdhui - timedelta(days=4), aujourdhui
    )

    jours = services.ventes_par_jour(debut, fin)

    assert len(jours) == 5
    assert sum(1 for j in jours if j["nombre"] == 0) == 4
    assert jours[-1]["total"] == Decimal("3500.00")


# ---------------------------------------------------------------------------
# Valeur du stock
# ---------------------------------------------------------------------------


def test_valeur_stock_separe_vendable_et_perime(produit, creer_lot):
    creer_lot(quantite=10, jours_avant_peremption=90, prix_achat=2000)
    creer_lot(quantite=4, jours_avant_peremption=-3, prix_achat=2000)

    valeur = services.valeur_stock()

    assert valeur["vendable"]["valeur_achat"] == Decimal("20000.00")
    assert valeur["vendable"]["valeur_vente"] == Decimal("35000.00")
    assert valeur["perime"]["valeur_achat"] == Decimal("8000.00")
    assert valeur["marge_potentielle"] == Decimal("15000.00")


def test_valeur_stock_ignore_les_lots_epuises(produit, creer_lot, vendeur):
    creer_lot(quantite=5, prix_achat=2000)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 5}], utilisateur=vendeur
    )

    valeur = services.valeur_stock()

    assert valeur["vendable"]["valeur_achat"] == Decimal("0")
    assert valeur["vendable"]["nombre_lots"] == 0


def test_lots_a_surveiller_chiffre_la_perte(produit, creer_lot):
    creer_lot(quantite=3, jours_avant_peremption=-1, prix_achat=2000)
    creer_lot(quantite=2, jours_avant_peremption=10, prix_achat=2000)
    creer_lot(quantite=8, jours_avant_peremption=400, prix_achat=2000)

    donnees = services.lots_a_surveiller(jours=30)

    assert len(donnees["perimes"]) == 1
    assert donnees["perimes"][0].valeur_achat == Decimal("6000.00")
    assert len(donnees["proches"]) == 1
    assert donnees["proches"][0].valeur_achat == Decimal("4000.00")


# ---------------------------------------------------------------------------
# Alertes
# ---------------------------------------------------------------------------


def test_comptage_des_alertes(produit, creer_lot):
    produit.seuil_stock_bas = 100
    produit.save(update_fields=["seuil_stock_bas"])
    creer_lot(quantite=5, jours_avant_peremption=-2)
    creer_lot(quantite=5, jours_avant_peremption=10)

    alertes = services.compter_alertes()

    assert alertes["stock_bas"] == 1
    assert alertes["lots_perimes"] == 1
    assert alertes["lots_proches_peremption"] == 1


# ---------------------------------------------------------------------------
# Cloisonnement par rôle
# ---------------------------------------------------------------------------


def test_vendeur_voit_ses_seuls_chiffres_sur_le_tableau_de_bord(
    api_vendeur, api_admin, produit, creer_lot, vendeur, admin
):
    creer_lot(quantite=20)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
    )
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 3}], utilisateur=admin
    )

    vu_par_vendeur = api_vendeur.get(TABLEAU)
    vu_par_admin = api_admin.get(TABLEAU)

    assert vu_par_vendeur.data["portee"] == "PERSONNELLE"
    assert Decimal(vu_par_vendeur.data["jour"]["total"]) == Decimal("3500.00")
    assert vu_par_admin.data["portee"] == "COMMERCE"
    assert Decimal(vu_par_admin.data["jour"]["total"]) == Decimal("14000.00")


@pytest.mark.parametrize("url", [TOP, VALEUR, PEREMPTIONS, VENTES])
def test_rapports_globaux_refuses_au_vendeur(api_vendeur, url):
    """Le plan interdit au vendeur les rapports financiers d'ensemble."""
    assert api_vendeur.get(url).status_code == 403


@pytest.mark.parametrize("url", [TABLEAU, TOP, VALEUR, PEREMPTIONS, VENTES])
def test_rapports_refuses_sans_authentification(api, url):
    assert api.get(url).status_code == 401


# ---------------------------------------------------------------------------
# API et exports
# ---------------------------------------------------------------------------


def test_periode_invalide_refusee(api_admin):
    aujourdhui = timezone.localdate()
    reponse = api_admin.get(
        TOP,
        {
            "debut": aujourdhui.isoformat(),
            "fin": (aujourdhui - timedelta(days=5)).isoformat(),
        },
    )

    assert reponse.status_code == 400


def test_export_csv_des_ventes(api_admin, produit, creer_lot, vendeur):
    creer_lot(quantite=10)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    reponse = api_admin.get(VENTES, {"export": "csv"})

    assert reponse.status_code == 200
    assert "text/csv" in reponse["Content-Type"]
    assert "attachment" in reponse["Content-Disposition"]
    contenu = reponse.content.decode("utf-8-sig")
    # Point-virgule : séparateur attendu par Excel en configuration française.
    assert "Numéro;Date;Vendeur;Client;Lignes;Total (FCFA)" in contenu
    assert "7000.00" in contenu


def test_le_bom_n_est_ecrit_qu_une_fois(api_admin, produit, creer_lot, vendeur):
    """Un BOM par ligne glisserait un caractère invisible dans chaque cellule
    de la première colonne, visible à la moindre comparaison sous Excel."""
    creer_lot(quantite=10)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
    )

    contenu = api_admin.get(VENTES, {"export": "csv"}).content.decode("utf-8")

    assert contenu.startswith("﻿")
    assert contenu.count("﻿") == 1


def test_les_montants_exportes_ont_deux_decimales(api_admin, produit, creer_lot):
    """Quantité à trois décimales × prix à deux : le produit en sort avec cinq."""
    creer_lot(quantite=10, prix_achat=2000)

    contenu = api_admin.get(VALEUR, {"export": "csv"}).content.decode("utf-8-sig")

    assert "20000.00" in contenu
    assert "20000.00000" not in contenu


def test_valeur_stock_arrondie_dans_la_reponse_json(api_admin, produit, creer_lot):
    creer_lot(quantite=10, prix_achat=2000)

    reponse = api_admin.get(VALEUR)

    # DRF sérialise un DecimalField en chaîne, pour ne pas perdre de précision
    # en passant par un float côté client : c'est bien « 20000.00 » qu'on
    # attend, et surtout pas « 20000.00000 ».
    assert reponse.data["vendable"]["valeur_achat"] == "20000.00"


def test_export_csv_du_top_produits(api_admin, produit, creer_lot, vendeur):
    creer_lot(quantite=10)
    services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 3}], utilisateur=vendeur
    )

    reponse = api_admin.get(TOP, {"export": "csv"})

    contenu = reponse.content.decode("utf-8-sig")
    assert reponse.status_code == 200
    assert produit.nom in contenu


def test_tableau_de_bord_sans_donnee_renvoie_zero(api_admin):
    reponse = api_admin.get(TABLEAU)

    assert reponse.status_code == 200
    assert Decimal(reponse.data["jour"]["total"]) == Decimal("0")
    assert reponse.data["jour"]["nombre"] == 0

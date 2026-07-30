"""Tests des règles de vente.

Le plan désigne comme critiques : le déstockage FEFO, le refus de vendre plus
que le stock, le calcul des totaux et l'unicité de la numérotation. S'y ajoute
l'annulation, qui doit réintégrer dans les lots d'origine.
"""

from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal

import pytest
from django.db import connections

from apps.stock import services as services_stock
from apps.stock.models import MotifMouvement, MouvementStock, TypeMouvement
from apps.ventes import services
from apps.ventes.models import LigneVente, StatutVente, Vente

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Déstockage FEFO à la caisse
# ---------------------------------------------------------------------------


def test_vente_consomme_le_lot_qui_perime_en_premier(produit, creer_lot, vendeur):
    lot_tardif = creer_lot(quantite=10, jours_avant_peremption=300)
    lot_proche = creer_lot(quantite=10, jours_avant_peremption=15)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 4}], utilisateur=vendeur
    )

    assert vente.lignes.count() == 1
    assert vente.lignes.first().lot == lot_proche
    lot_proche.refresh_from_db()
    lot_tardif.refresh_from_db()
    assert lot_proche.quantite_restante == Decimal("6")
    assert lot_tardif.quantite_restante == Decimal("10")


def test_une_ligne_par_lot_ponctionne(produit, creer_lot, vendeur):
    """Répartir sur deux lots doit produire deux lignes : c'est la traçabilité."""
    lot_proche = creer_lot(quantite=3, jours_avant_peremption=15)
    lot_tardif = creer_lot(quantite=10, jours_avant_peremption=300)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 8}], utilisateur=vendeur
    )

    lignes = list(vente.lignes.all())
    assert len(lignes) == 2
    assert {ligne.lot for ligne in lignes} == {lot_proche, lot_tardif}
    assert {ligne.quantite for ligne in lignes} == {Decimal("3"), Decimal("5")}


def test_chaque_mouvement_est_rattache_a_sa_vente(produit, creer_lot, vendeur):
    creer_lot(quantite=10)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    mouvements = MouvementStock.objects.filter(type=TypeMouvement.SORTIE)
    assert mouvements.count() == 1
    assert mouvements.first().vente == vente
    assert mouvements.first().motif == MotifMouvement.VENTE


# ---------------------------------------------------------------------------
# Contrôle de stock
# ---------------------------------------------------------------------------


def test_vente_refusee_si_stock_insuffisant(produit, creer_lot, vendeur):
    creer_lot(quantite=3)

    with pytest.raises(services_stock.StockInsuffisant):
        services.creer_vente(
            articles=[{"produit": produit, "quantite": 4}], utilisateur=vendeur
        )


def test_vente_refusee_ne_laisse_ni_vente_ni_mouvement(produit, creer_lot, vendeur):
    """Pas de demi-vente : un échec annule la transaction entière."""
    lot = creer_lot(quantite=3)

    with pytest.raises(services_stock.StockInsuffisant):
        services.creer_vente(
            articles=[{"produit": produit, "quantite": 4}], utilisateur=vendeur
        )

    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("3")
    assert Vente.objects.count() == 0
    assert MouvementStock.objects.filter(type=TypeMouvement.SORTIE).count() == 0


def test_meme_produit_saisi_deux_fois_est_regroupe(produit, creer_lot, vendeur):
    """Deux lignes de 3 sur un stock de 5 doivent échouer, pas passer séparément."""
    creer_lot(quantite=5)

    with pytest.raises(services_stock.StockInsuffisant):
        services.creer_vente(
            articles=[
                {"produit": produit, "quantite": 3},
                {"produit": produit, "quantite": 3},
            ],
            utilisateur=vendeur,
        )

    assert Vente.objects.count() == 0


def test_lot_perime_ne_peut_pas_etre_vendu(produit, creer_lot, vendeur):
    creer_lot(quantite=50, jours_avant_peremption=-1)

    with pytest.raises(services_stock.StockInsuffisant):
        services.creer_vente(
            articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
        )


def test_produit_desactive_ne_peut_pas_etre_vendu(produit, creer_lot, vendeur):
    creer_lot(quantite=10)
    produit.actif = False
    produit.save(update_fields=["actif"])

    with pytest.raises(services.ProduitIndisponible):
        services.creer_vente(
            articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
        )


def test_vente_vide_refusee(vendeur):
    with pytest.raises(services.VenteVide):
        services.creer_vente(articles=[], utilisateur=vendeur)


# ---------------------------------------------------------------------------
# Totaux : calculés par le serveur, à partir du catalogue
# ---------------------------------------------------------------------------


def test_total_calcule_depuis_le_prix_du_catalogue(produit, creer_lot, vendeur):
    creer_lot(quantite=10)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 3}], utilisateur=vendeur
    )

    # 3 × 3 500 FCFA
    assert vente.total == Decimal("10500.00")
    assert vente.lignes.first().prix_unitaire == Decimal("3500.00")


def test_prix_envoye_par_le_client_est_ignore(produit, creer_lot, vendeur):
    creer_lot(quantite=10)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2, "prix_unitaire": "1"}],
        utilisateur=vendeur,
    )

    assert vente.total == Decimal("7000.00")


def test_total_est_la_somme_des_lignes_sur_plusieurs_lots(produit, creer_lot, vendeur):
    creer_lot(quantite=3, jours_avant_peremption=15)
    creer_lot(quantite=10, jours_avant_peremption=300)

    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 8}], utilisateur=vendeur
    )

    assert vente.total == sum(ligne.sous_total for ligne in vente.lignes.all())
    assert vente.total == Decimal("28000.00")


def test_prix_fige_sur_la_ligne_survit_a_un_changement_de_tarif(
    produit, creer_lot, vendeur
):
    """Un reçu déjà remis ne doit pas être réécrit par un changement de prix."""
    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    produit.prix_vente = Decimal("9999")
    produit.save(update_fields=["prix_vente"])

    vente.refresh_from_db()
    assert vente.total == Decimal("7000.00")
    assert vente.lignes.first().prix_unitaire == Decimal("3500.00")


# ---------------------------------------------------------------------------
# Numérotation
# ---------------------------------------------------------------------------


def test_numeros_sequentiels(produit, creer_lot, vendeur):
    creer_lot(quantite=10)

    numeros = [
        services.creer_vente(
            articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
        ).numero
        for _ in range(3)
    ]

    assert numeros == sorted(numeros)
    assert len(set(numeros)) == 3
    assert all(n.startswith("V") and "-" in n for n in numeros)


@pytest.mark.django_db(transaction=True)
def test_numeros_uniques_sous_ventes_simultanees(produit, creer_lot, vendeur):
    """Deux caisses qui encaissent en même temps ne doivent pas partager un numéro.

    `transaction=True` est indispensable : par défaut pytest enferme le test
    dans une transaction jamais validée, que les autres threads — qui ont leur
    propre connexion — ne peuvent pas voir. Ils ne trouveraient ni le produit
    ni le lot. Ici les données sont réellement validées, au prix d'un test plus
    lent.
    """
    creer_lot(quantite=40)

    def encaisser():
        try:
            return services.creer_vente(
                articles=[{"produit": produit, "quantite": 1}], utilisateur=vendeur
            ).numero
        finally:
            # Chaque thread a sa propre connexion : la refermer évite de saturer
            # le pooler et de laisser des connexions ouvertes après le test.
            connections.close_all()

    with ThreadPoolExecutor(max_workers=6) as executeur:
        numeros = [f.result() for f in [executeur.submit(encaisser) for _ in range(6)]]

    assert len(set(numeros)) == 6
    assert Vente.objects.count() == 6


# ---------------------------------------------------------------------------
# Annulation
# ---------------------------------------------------------------------------


def test_annulation_reintegre_dans_les_lots_d_origine(produit, creer_lot, vendeur):
    lot_proche = creer_lot(quantite=3, jours_avant_peremption=15)
    lot_tardif = creer_lot(quantite=10, jours_avant_peremption=300)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 8}], utilisateur=vendeur
    )

    services.annuler_vente(vente=vente, utilisateur=vendeur, motif="Erreur de saisie")

    lot_proche.refresh_from_db()
    lot_tardif.refresh_from_db()
    assert lot_proche.quantite_restante == Decimal("3")
    assert lot_tardif.quantite_restante == Decimal("10")


def test_annulation_marque_la_vente_et_son_auteur(produit, creer_lot, vendeur, admin):
    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    services.annuler_vente(vente=vente, utilisateur=admin, motif="Client parti")

    vente.refresh_from_db()
    assert vente.statut == StatutVente.ANNULEE
    assert vente.annulee_par == admin
    assert vente.motif_annulation == "Client parti"
    assert vente.date_annulation is not None


def test_annulation_conserve_les_lignes(produit, creer_lot, vendeur):
    """Une vente annulée reste lisible : on ne détruit pas la trace comptable."""
    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    services.annuler_vente(vente=vente, utilisateur=vendeur)

    assert LigneVente.objects.filter(vente=vente).count() == 1
    assert vente.total == Decimal("7000.00")


def test_double_annulation_refusee(produit, creer_lot, vendeur):
    """Sans ce garde-fou, réannuler créerait du stock à partir de rien."""
    lot = creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )
    services.annuler_vente(vente=vente, utilisateur=vendeur)

    with pytest.raises(services.VenteDejaAnnulee):
        services.annuler_vente(vente=vente, utilisateur=vendeur)

    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("10")


def test_annulation_journalise_une_entree_rattachee_a_la_vente(
    produit, creer_lot, vendeur
):
    creer_lot(quantite=10)
    vente = services.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    services.annuler_vente(vente=vente, utilisateur=vendeur)

    entree = MouvementStock.objects.get(type=TypeMouvement.ENTREE, vente=vente)
    assert entree.quantite == Decimal("2")
    assert entree.motif == MotifMouvement.RETOUR

"""Tests des règles de stock.

Ce sont les règles que le plan désigne comme critiques : FEFO, refus de vente
sur stock insuffisant, réintégration correcte, et l'invariant selon lequel le
stock est toujours dérivé des lots.
"""

from datetime import timedelta
from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.catalogue.models import Produit
from apps.stock import services
from apps.stock.models import Lot, MotifMouvement, MouvementStock, TypeMouvement

pytestmark = pytest.mark.django_db


# ---------------------------------------------------------------------------
# Le stock dérive des lots
# ---------------------------------------------------------------------------


def test_stock_est_la_somme_des_lots(produit, creer_lot):
    creer_lot(quantite=10)
    creer_lot(quantite=5)

    assert services.stock_disponible(produit) == Decimal("15")


def test_produit_sans_lot_a_un_stock_de_zero_pas_null(produit):
    """Un produit en rupture doit valoir 0 pour rester comparable à un seuil."""
    annote = Produit.objects.avec_stock().get(pk=produit.pk)

    assert annote.stock == 0
    assert services.stock_disponible(produit) == Decimal("0")


def test_lot_perime_ne_compte_pas_dans_le_stock_vendable(produit, creer_lot):
    creer_lot(quantite=10, jours_avant_peremption=30)
    creer_lot(quantite=7, jours_avant_peremption=-1)

    # La quantité périmée existe physiquement mais n'est pas vendable.
    assert services.stock_disponible(produit) == Decimal("10")
    assert Lot.objects.perimes().count() == 1


# ---------------------------------------------------------------------------
# Déstockage FEFO
# ---------------------------------------------------------------------------


def test_fefo_consomme_le_lot_qui_perime_en_premier(produit, creer_lot, vendeur):
    lot_tardif = creer_lot(quantite=10, jours_avant_peremption=200)
    lot_proche = creer_lot(quantite=10, jours_avant_peremption=10)

    prelevements = services.consommer_fefo(
        produit=produit, quantite=4, utilisateur=vendeur
    )

    assert prelevements == [(lot_proche, Decimal("4"))]
    lot_proche.refresh_from_db()
    lot_tardif.refresh_from_db()
    assert lot_proche.quantite_restante == Decimal("6")
    assert lot_tardif.quantite_restante == Decimal("10")


def test_fefo_enchaine_sur_le_lot_suivant_quand_le_premier_est_epuise(
    produit, creer_lot, vendeur
):
    lot_proche = creer_lot(quantite=3, jours_avant_peremption=10)
    lot_tardif = creer_lot(quantite=10, jours_avant_peremption=200)

    prelevements = services.consommer_fefo(
        produit=produit, quantite=8, utilisateur=vendeur
    )

    assert prelevements == [(lot_proche, Decimal("3")), (lot_tardif, Decimal("5"))]
    lot_proche.refresh_from_db()
    lot_tardif.refresh_from_db()
    assert lot_proche.quantite_restante == Decimal("0")
    assert lot_tardif.quantite_restante == Decimal("5")


def test_fefo_ignore_les_lots_perimes(produit, creer_lot, vendeur):
    """Un lot périmé ne doit jamais alimenter une vente, même s'il périme en premier."""
    creer_lot(quantite=50, jours_avant_peremption=-5)
    lot_valide = creer_lot(quantite=10, jours_avant_peremption=30)

    prelevements = services.consommer_fefo(
        produit=produit, quantite=4, utilisateur=vendeur
    )

    assert prelevements == [(lot_valide, Decimal("4"))]


def test_fefo_cree_un_mouvement_par_lot_touche(produit, creer_lot, vendeur):
    creer_lot(quantite=3, jours_avant_peremption=10)
    creer_lot(quantite=10, jours_avant_peremption=200)

    services.consommer_fefo(produit=produit, quantite=8, utilisateur=vendeur)

    sorties = MouvementStock.objects.filter(type=TypeMouvement.SORTIE)
    assert sorties.count() == 2
    assert {m.quantite for m in sorties} == {Decimal("3"), Decimal("5")}
    assert all(m.motif == MotifMouvement.VENTE for m in sorties)
    assert all(m.utilisateur == vendeur for m in sorties)


# ---------------------------------------------------------------------------
# Refus de vente sur stock insuffisant
# ---------------------------------------------------------------------------


def test_vente_refusee_si_stock_insuffisant(produit, creer_lot, vendeur):
    creer_lot(quantite=5)

    with pytest.raises(services.StockInsuffisant):
        services.consommer_fefo(produit=produit, quantite=6, utilisateur=vendeur)


def test_echec_de_vente_ne_laisse_aucune_trace(produit, creer_lot, vendeur):
    """Pas de vente partielle : si la demande dépasse le stock, rien ne bouge."""
    lot_a = creer_lot(quantite=3, jours_avant_peremption=10)
    lot_b = creer_lot(quantite=2, jours_avant_peremption=200)

    with pytest.raises(services.StockInsuffisant):
        services.consommer_fefo(produit=produit, quantite=10, utilisateur=vendeur)

    lot_a.refresh_from_db()
    lot_b.refresh_from_db()
    assert lot_a.quantite_restante == Decimal("3")
    assert lot_b.quantite_restante == Decimal("2")
    assert MouvementStock.objects.filter(type=TypeMouvement.SORTIE).count() == 0


def test_stock_perime_ne_sauve_pas_une_vente_insuffisante(produit, creer_lot, vendeur):
    creer_lot(quantite=100, jours_avant_peremption=-1)
    creer_lot(quantite=2, jours_avant_peremption=30)

    with pytest.raises(services.StockInsuffisant) as echec:
        services.consommer_fefo(produit=produit, quantite=5, utilisateur=vendeur)

    assert echec.value.disponible == Decimal("2")


# ---------------------------------------------------------------------------
# Réception, sorties manuelles, réintégration
# ---------------------------------------------------------------------------


def test_reception_cree_le_lot_et_son_mouvement_entree(produit, fournisseur, admin):
    lot = services.receptionner_lot(
        produit=produit,
        fournisseur=fournisseur,
        numero_lot="ARR-2026-01",
        date_peremption=timezone.localdate() + timedelta(days=365),
        prix_achat=2000,
        quantite=25,
        utilisateur=admin,
    )

    assert lot.quantite_restante == lot.quantite_initiale == Decimal("25")
    mouvement = MouvementStock.objects.get(lot=lot)
    assert mouvement.type == TypeMouvement.ENTREE
    assert mouvement.quantite == Decimal("25")
    assert mouvement.utilisateur == admin
    # Une entrée doit être qualifiée : « Autre » ne dirait rien au lecteur du journal.
    assert mouvement.motif == MotifMouvement.RECEPTION


def test_sortie_manuelle_journalise_son_motif(produit, creer_lot, admin):
    lot = creer_lot(quantite=10)

    services.sortir_du_lot(
        lot=lot,
        quantite=3,
        motif=MotifMouvement.CASSE,
        utilisateur=admin,
        commentaire="Flacon cassé au déchargement",
    )

    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("7")
    mouvement = MouvementStock.objects.get(lot=lot, type=TypeMouvement.SORTIE)
    assert mouvement.motif == MotifMouvement.CASSE
    assert "déchargement" in mouvement.commentaire


def test_sortie_refusee_au_dela_du_restant(produit, creer_lot, admin):
    lot = creer_lot(quantite=4)

    with pytest.raises(services.StockInsuffisant):
        services.sortir_du_lot(
            lot=lot, quantite=5, motif=MotifMouvement.CASSE, utilisateur=admin
        )

    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("4")


def test_sortie_d_un_lot_perime_refusee_sauf_motif_peremption(
    produit, creer_lot, admin
):
    lot = creer_lot(quantite=10, jours_avant_peremption=-3)

    with pytest.raises(services.LotPerime):
        services.sortir_du_lot(
            lot=lot, quantite=1, motif=MotifMouvement.CASSE, utilisateur=admin
        )

    # Sortir un lot périmé pour destruction reste possible, explicitement.
    services.sortir_du_lot(
        lot=lot,
        quantite=10,
        motif=MotifMouvement.PEREMPTION,
        utilisateur=admin,
        autoriser_perime=True,
    )
    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("0")


def test_reintegration_remet_la_quantite_dans_le_bon_lot(produit, creer_lot, vendeur):
    lot = creer_lot(quantite=10)
    services.consommer_fefo(produit=produit, quantite=4, utilisateur=vendeur)

    services.reintegrer_dans_lot(lot=lot, quantite=4, utilisateur=vendeur)

    lot.refresh_from_db()
    assert lot.quantite_restante == Decimal("10")


def test_reintegration_ne_peut_pas_depasser_la_quantite_recue(
    produit, creer_lot, vendeur
):
    lot = creer_lot(quantite=10)

    with pytest.raises(ValueError):
        services.reintegrer_dans_lot(lot=lot, quantite=1, utilisateur=vendeur)


# ---------------------------------------------------------------------------
# Garde-fous en base
# ---------------------------------------------------------------------------


def test_la_base_refuse_une_quantite_restante_negative(produit, creer_lot):
    lot = creer_lot(quantite=5)
    lot.quantite_restante = Decimal("-1")

    with pytest.raises(IntegrityError), transaction.atomic():
        lot.save(update_fields=["quantite_restante"])


def test_la_base_refuse_un_restant_superieur_au_recu(produit, creer_lot):
    lot = creer_lot(quantite=5)
    lot.quantite_restante = Decimal("6")

    with pytest.raises(IntegrityError), transaction.atomic():
        lot.save(update_fields=["quantite_restante"])


# ---------------------------------------------------------------------------
# Alertes
# ---------------------------------------------------------------------------


def test_detection_des_lots_proches_de_la_peremption(produit, creer_lot):
    creer_lot(quantite=5, jours_avant_peremption=15)
    creer_lot(quantite=5, jours_avant_peremption=400)
    creer_lot(quantite=5, jours_avant_peremption=-2)

    proches = Lot.objects.proches_peremption(jours=30)

    assert proches.count() == 1
    assert proches.first().jours_avant_peremption == 15


def test_alerte_de_stock_bas_sur_le_stock_derive(produit, creer_lot):
    produit.seuil_stock_bas = 10
    produit.save(update_fields=["seuil_stock_bas"])
    creer_lot(quantite=4)

    en_alerte = Produit.objects.avec_stock().filter(stock__lt=produit.seuil_stock_bas)

    assert list(en_alerte) == [produit]

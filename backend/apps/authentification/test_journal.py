"""Tests du journal d'activité.

Un journal ne vaut que par deux propriétés : il enregistre les actions qui
comptent, et personne ne peut le retoucher après coup.
"""

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.authentification.journal import ActionJournal, journaliser
from apps.authentification.models import JournalActivite
from apps.stock import services as services_stock
from apps.stock.models import MotifMouvement
from apps.ventes import services as services_ventes

pytestmark = pytest.mark.django_db

JOURNAL = "/api/v1/journal/"
PRODUITS = "/api/v1/produits/"
RECEPTION = "/api/v1/lots/reception/"
VENTES = "/api/v1/ventes/"


# ---------------------------------------------------------------------------
# Les actions sensibles laissent une trace
# ---------------------------------------------------------------------------


def test_reception_de_stock_journalisee(produit, fournisseur, admin):
    services_stock.receptionner_lot(
        produit=produit,
        fournisseur=fournisseur,
        numero_lot="ARR-J1",
        date_peremption=timezone.localdate() + timedelta(days=200),
        prix_achat=2000,
        quantite=15,
        utilisateur=admin,
    )

    entree = JournalActivite.objects.get(action=ActionJournal.RECEPTION_STOCK)
    assert entree.utilisateur == admin
    assert entree.entite == "Lot"
    assert "ARR-J1" in entree.description
    assert entree.details["quantite"] == "15"


def test_sortie_manuelle_journalisee_avec_son_motif(produit, creer_lot, admin):
    lot = creer_lot(quantite=10)

    services_stock.sortir_du_lot(
        lot=lot, quantite=2, motif=MotifMouvement.CASSE, utilisateur=admin
    )

    entree = JournalActivite.objects.get(action=ActionJournal.SORTIE_STOCK)
    assert entree.details["motif"] == MotifMouvement.CASSE
    assert "casse" in entree.description.lower()


def test_annulation_de_vente_journalisee(produit, creer_lot, vendeur, admin):
    creer_lot(quantite=10)
    vente = services_ventes.creer_vente(
        articles=[{"produit": produit, "quantite": 2}], utilisateur=vendeur
    )

    services_ventes.annuler_vente(vente=vente, utilisateur=admin, motif="Erreur")

    entree = JournalActivite.objects.get(action=ActionJournal.ANNULATION_VENTE)
    assert entree.utilisateur == admin
    assert vente.numero in entree.description
    assert entree.details["motif"] == "Erreur"


def test_creation_de_produit_journalisee(api_admin, categorie, admin):
    api_admin.post(
        PRODUITS,
        {
            "reference": "JRN-1",
            "nom": "Produit journalisé",
            "categorie": categorie.pk,
            "espece_cible": "BOVINS",
            "unite": "UNITE",
            "prix_vente": "1000",
        },
        format="json",
    )

    entree = JournalActivite.objects.get(
        action=ActionJournal.CREATION, entite="Produit"
    )
    assert entree.utilisateur == admin
    assert "JRN-1" in entree.description


def test_changement_de_prix_conserve_l_ancienne_valeur(api_admin, produit):
    """C'est la seule information que la mise à jour détruit."""
    api_admin.patch(f"{PRODUITS}{produit.pk}/", {"prix_vente": "4200"}, format="json")

    entree = JournalActivite.objects.get(action=ActionJournal.MODIFICATION)
    assert entree.details["prix_vente"] == {"avant": "3500.00", "apres": "4200.00"}


def test_desactivation_de_produit_journalisee(api_admin, produit):
    api_admin.delete(f"{PRODUITS}{produit.pk}/")

    entree = JournalActivite.objects.get(action=ActionJournal.DESACTIVATION)
    assert produit.reference in entree.description


# ---------------------------------------------------------------------------
# Robustesse : journaliser ne doit jamais casser l'action
# ---------------------------------------------------------------------------


def test_journalisation_sans_utilisateur_est_ignoree(db):
    """Une action sans auteur n'a rien à faire dans un journal de responsabilité."""
    resultat = journaliser(
        utilisateur=None,
        action=ActionJournal.CREATION,
        entite="Produit",
        description="Sans auteur",
    )

    assert resultat is None
    assert JournalActivite.objects.count() == 0


def test_un_echec_de_journalisation_ne_casse_pas_l_action(produit, creer_lot, admin):
    """Perdre une ligne de journal est regrettable ; perdre la vente ne l'est pas."""
    lot = creer_lot(quantite=10)

    # Une description absurdement longue provoquerait une erreur en base si elle
    # n'était pas tronquée ; l'opération doit aboutir quoi qu'il arrive.
    journaliser(
        utilisateur=admin,
        action=ActionJournal.SORTIE_STOCK,
        entite="Lot",
        entite_id=lot.pk,
        description="x" * 5000,
    )

    assert JournalActivite.objects.count() == 1
    assert len(JournalActivite.objects.get().description) == 300


# ---------------------------------------------------------------------------
# Le journal est en lecture seule et réservé à l'administrateur
# ---------------------------------------------------------------------------


def test_journal_refuse_au_vendeur(api_vendeur):
    assert api_vendeur.get(JOURNAL).status_code == 403


def test_journal_refuse_sans_authentification(api):
    assert api.get(JOURNAL).status_code == 401


def test_journal_non_modifiable(api_admin, produit, creer_lot, admin):
    lot = creer_lot(quantite=10)
    services_stock.sortir_du_lot(
        lot=lot, quantite=1, motif=MotifMouvement.CASSE, utilisateur=admin
    )
    entree = JournalActivite.objects.get()

    assert api_admin.post(JOURNAL, {}, format="json").status_code == 405
    assert (
        api_admin.patch(f"{JOURNAL}{entree.pk}/", {}, format="json").status_code == 405
    )
    assert api_admin.delete(f"{JOURNAL}{entree.pk}/").status_code == 405


def test_journal_liste_les_entrees_les_plus_recentes_en_premier(
    api_admin, produit, creer_lot, admin
):
    lot = creer_lot(quantite=10)
    services_stock.sortir_du_lot(
        lot=lot, quantite=1, motif=MotifMouvement.CASSE, utilisateur=admin
    )
    services_stock.sortir_du_lot(
        lot=lot, quantite=1, motif=MotifMouvement.PEREMPTION, utilisateur=admin
    )

    reponse = api_admin.get(JOURNAL)

    assert reponse.status_code == 200
    assert reponse.data["count"] >= 2
    dates = [ligne["date"] for ligne in reponse.data["results"]]
    assert dates == sorted(dates, reverse=True)


def test_journal_filtrable_par_action(api_admin, produit, creer_lot, admin):
    lot = creer_lot(quantite=10)
    services_stock.sortir_du_lot(
        lot=lot, quantite=1, motif=MotifMouvement.CASSE, utilisateur=admin
    )

    reponse = api_admin.get(JOURNAL, {"action": ActionJournal.SORTIE_STOCK})

    assert reponse.data["count"] == 1
    assert reponse.data["results"][0]["action"] == ActionJournal.SORTIE_STOCK

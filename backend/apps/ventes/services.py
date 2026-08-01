"""Encaissement.

Tout ce qui décide d'un montant ou d'une quantité vit ici, côté serveur. Le
client envoie des produits et des quantités ; il n'envoie jamais un prix ni un
total, et ce qu'il enverrait serait ignoré.

Une vente entière est une seule transaction : ou bien toutes les lignes sont
déstockées, la vente numérotée et enregistrée, ou bien rien n'a eu lieu. Il
n'existe pas de demi-vente.
"""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.authentification.journal import ActionJournal, journaliser
from apps.catalogue.models import Produit
from apps.stock import services as services_stock

from .models import (
    CompteurVente,
    LigneVente,
    MethodePaiement,
    StatutVente,
    Vente,
)


class VenteVide(Exception):
    """Une vente doit comporter au moins une ligne."""


class VenteDejaAnnulee(Exception):
    """Annuler deux fois créerait du stock à partir de rien."""


class ProduitIndisponible(Exception):
    def __init__(self, produit):
        self.produit = produit
        super().__init__(
            f"« {produit.nom} » n'est plus au catalogue et ne peut pas être vendu."
        )


def _attribuer_numero(quand):
    """Numéro unique et séquentiel, sûr face aux caisses simultanées.

    La ligne de compteur de l'année est verrouillée le temps de l'incrémenter.
    Deux ventes lancées à la même milliseconde s'attendent ici, et repartent
    avec deux numéros distincts.
    """
    annee = quand.year
    compteur, _ = CompteurVente.objects.get_or_create(annee=annee)
    compteur = CompteurVente.objects.select_for_update().get(pk=compteur.pk)
    compteur.dernier_numero += 1
    compteur.save(update_fields=["dernier_numero"])
    return f"V{annee}-{compteur.dernier_numero:05d}"


@transaction.atomic
def creer_vente(
    *,
    articles,
    utilisateur,
    methode_paiement=MethodePaiement.ESPECES,
    client=None,
    date=None,
):
    """Encaisse une vente.

    `articles` est une liste de `{"produit": <id ou Produit>, "quantite": ...}`.
    `client` est facultatif : une vente sans client est une vente de passage,
    parfaitement valide. Le type du client n'intervient jamais dans le calcul —
    le prix est unique pour tous.
    Chaque article est déstocké en FEFO, ce qui peut le répartir sur plusieurs
    lots ; chaque lot ponctionné donne une ligne de vente distincte, afin de
    savoir plus tard exactement d'où venait ce qui a été vendu.

    Lève `StockInsuffisant` si un seul article manque — auquel cas la
    transaction est annulée et aucun stock n'a bougé.
    """
    if not articles:
        raise VenteVide("Une vente doit comporter au moins un article.")

    quand = date or timezone.now()

    # Les quantités d'un même produit saisi deux fois sont regroupées : sinon
    # deux lignes de 3 pourraient passer le contrôle de stock chacune de leur
    # côté alors que le total de 6 n'est pas disponible.
    demandes = {}
    for article in articles:
        produit = article["produit"]
        if not isinstance(produit, Produit):
            produit = Produit.objects.get(pk=produit)
        quantite = Decimal(str(article["quantite"]))
        if quantite <= 0:
            raise ValueError("Chaque quantité doit être strictement positive.")
        if not produit.actif:
            raise ProduitIndisponible(produit)
        demandes[produit.pk] = demandes.get(produit.pk, (produit, Decimal("0")))
        demandes[produit.pk] = (produit, demandes[produit.pk][1] + quantite)

    vente = Vente.objects.create(
        numero=_attribuer_numero(quand),
        utilisateur=utilisateur,
        client=client,
        date=quand,
        total=Decimal("0"),
        methode_paiement=methode_paiement,
        statut=StatutVente.VALIDEE,
    )

    total = Decimal("0")
    for produit, quantite in demandes.values():
        prelevements = services_stock.consommer_fefo(
            produit=produit,
            quantite=quantite,
            utilisateur=utilisateur,
            commentaire=f"Vente {vente.numero}",
            vente=vente,
        )
        for lot, pris in prelevements:
            # Le prix vient du catalogue, jamais de la requête. Il est ensuite
            # figé sur la ligne : changer le tarif demain ne réécrira pas cette
            # vente.
            sous_total = (produit.prix_vente * pris).quantize(Decimal("0.01"))
            LigneVente.objects.create(
                vente=vente,
                produit=produit,
                lot=lot,
                designation=produit.nom,
                quantite=pris,
                prix_unitaire=produit.prix_vente,
                sous_total=sous_total,
            )
            total += sous_total

    vente.total = total
    vente.save(update_fields=["total"])
    return vente


@transaction.atomic
def annuler_vente(*, vente, utilisateur, motif=""):
    """Annule une vente et remet chaque quantité dans le lot d'où elle venait.

    On ne réinjecte pas « dans le stock » au sens large : le retour va dans le
    lot exact, sans quoi les dates de péremption deviendraient fausses et le
    FEFO déstockerait ensuite dans le mauvais ordre.
    """
    vente = Vente.objects.select_for_update().get(pk=vente.pk)

    if vente.statut == StatutVente.ANNULEE:
        raise VenteDejaAnnulee(f"La vente {vente.numero} est déjà annulée.")

    for ligne in vente.lignes.select_related("lot").all():
        services_stock.reintegrer_dans_lot(
            lot=ligne.lot,
            quantite=ligne.quantite,
            utilisateur=utilisateur,
            commentaire=f"Annulation de la vente {vente.numero}",
            vente=vente,
        )

    vente.statut = StatutVente.ANNULEE
    vente.date_annulation = timezone.now()
    vente.annulee_par = utilisateur
    vente.motif_annulation = motif
    vente.save(
        update_fields=["statut", "date_annulation", "annulee_par", "motif_annulation"]
    )
    journaliser(
        utilisateur=utilisateur,
        action=ActionJournal.ANNULATION_VENTE,
        entite="Vente",
        entite_id=vente.pk,
        description=f"Annulation de la vente {vente.numero} ({vente.total} FCFA)",
        details={"numero": vente.numero, "total": str(vente.total), "motif": motif},
    )
    return vente

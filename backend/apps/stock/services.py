"""Opérations de stock.

Toute écriture sur `Lot.quantite_restante` passe par ce module. Aucune vue,
aucun serializer ne modifie une quantité directement : c'est la seule façon de
garantir qu'un `MouvementStock` accompagne systématiquement la variation.

Concurrence — le plan (section 8) exige que les opérations de stock soient
atomiques. Deux caissiers peuvent encaisser le même produit à la même seconde ;
sans verrou, tous deux liraient `quantite_restante = 1` et la décrémenteraient
chacun, vendant deux fois la même unité. Chaque fonction verrouille donc les
lignes de lot avec `select_for_update()` à l'intérieur d'une transaction.
"""

from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from apps.authentification.journal import ActionJournal, journaliser

from .models import Lot, MotifMouvement, MouvementStock, TypeMouvement


class StockInsuffisant(Exception):
    """Levée quand la demande dépasse le stock vendable du produit."""

    def __init__(self, produit, demande, disponible):
        self.produit = produit
        self.demande = demande
        self.disponible = disponible
        super().__init__(
            f"Stock insuffisant pour « {produit.nom} » : "
            f"{demande} demandé(s), {disponible} disponible(s)."
        )


class LotPerime(Exception):
    """Levée sur toute tentative de vendre un lot dont la date est dépassée."""


@transaction.atomic
def receptionner_lot(
    *,
    produit,
    fournisseur,
    numero_lot,
    date_peremption,
    prix_achat,
    quantite,
    utilisateur,
    date_reception=None,
    commentaire="",
):
    """Enregistre un approvisionnement : crée le lot et son mouvement d'entrée."""
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValueError("La quantité reçue doit être strictement positive.")

    lot = Lot.objects.create(
        produit=produit,
        fournisseur=fournisseur,
        numero_lot=numero_lot,
        date_peremption=date_peremption,
        prix_achat=prix_achat,
        quantite_initiale=quantite,
        quantite_restante=quantite,
        date_reception=date_reception or timezone.localdate(),
    )
    MouvementStock.objects.create(
        lot=lot,
        type=TypeMouvement.ENTREE,
        quantite=quantite,
        motif=MotifMouvement.RECEPTION,
        commentaire=commentaire,
        utilisateur=utilisateur,
    )
    journaliser(
        utilisateur=utilisateur,
        action=ActionJournal.RECEPTION_STOCK,
        entite="Lot",
        entite_id=lot.pk,
        description=(
            f"Réception de {quantite} × {produit.nom} "
            f"(lot {numero_lot}, {fournisseur.nom})"
        ),
        details={
            "produit": produit.pk,
            "fournisseur": fournisseur.pk,
            "numero_lot": numero_lot,
            "quantite": str(quantite),
            "prix_achat": str(prix_achat),
            "date_peremption": str(date_peremption),
        },
    )
    return lot


@transaction.atomic
def sortir_du_lot(
    *, lot, quantite, motif, utilisateur, commentaire="", autoriser_perime=False
):
    """Retire une quantité d'un lot précis et journalise le mouvement.

    Sert aux sorties manuelles justifiées : casse, péremption, inventaire.
    Les sorties liées à une vente passent par `consommer_fefo`.
    """
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValueError("La quantité sortie doit être strictement positive.")

    # Relecture verrouillée : la valeur lue par l'appelant peut être périmée.
    lot_verrouille = Lot.objects.select_for_update().get(pk=lot.pk)

    if lot_verrouille.est_perime and not autoriser_perime:
        raise LotPerime(
            f"Le lot {lot_verrouille.numero_lot} est périmé depuis le "
            f"{lot_verrouille.date_peremption:%d/%m/%Y}."
        )

    if quantite > lot_verrouille.quantite_restante:
        raise StockInsuffisant(
            lot_verrouille.produit, quantite, lot_verrouille.quantite_restante
        )

    lot_verrouille.quantite_restante -= quantite
    lot_verrouille.save(update_fields=["quantite_restante"])

    mouvement = MouvementStock.objects.create(
        lot=lot_verrouille,
        type=TypeMouvement.SORTIE,
        quantite=quantite,
        motif=motif,
        commentaire=commentaire,
        utilisateur=utilisateur,
    )
    journaliser(
        utilisateur=utilisateur,
        action=ActionJournal.SORTIE_STOCK,
        entite="Lot",
        entite_id=lot_verrouille.pk,
        description=(
            f"Sortie de {quantite} × {lot_verrouille.produit.nom} "
            f"(lot {lot_verrouille.numero_lot}) — {MotifMouvement(motif).label.lower()}"
        ),
        details={
            "motif": motif,
            "quantite": str(quantite),
            "commentaire": commentaire,
        },
    )
    return mouvement


@transaction.atomic
def reintegrer_dans_lot(
    *,
    lot,
    quantite,
    utilisateur,
    motif=MotifMouvement.RETOUR,
    commentaire="",
    vente=None,
):
    """Remet de la quantité dans un lot — retour client ou annulation de vente.

    Le plafond `quantite_initiale` est vérifié ici avant que la contrainte CHECK
    ne le fasse en base : on préfère une erreur métier lisible à une
    `IntegrityError`.
    """
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValueError("La quantité réintégrée doit être strictement positive.")

    lot_verrouille = Lot.objects.select_for_update().get(pk=lot.pk)
    nouvelle_quantite = lot_verrouille.quantite_restante + quantite

    if nouvelle_quantite > lot_verrouille.quantite_initiale:
        raise ValueError(
            f"Réintégration impossible : le lot {lot_verrouille.numero_lot} "
            f"contiendrait {nouvelle_quantite} pour {lot_verrouille.quantite_initiale} reçu(s)."
        )

    lot_verrouille.quantite_restante = nouvelle_quantite
    lot_verrouille.save(update_fields=["quantite_restante"])

    return MouvementStock.objects.create(
        lot=lot_verrouille,
        type=TypeMouvement.ENTREE,
        quantite=quantite,
        motif=motif,
        commentaire=commentaire,
        utilisateur=utilisateur,
        vente=vente,
    )


def stock_disponible(produit):
    """Quantité vendable d'un produit : somme de ses lots non périmés et non épuisés.

    Volontairement différent de « tout ce qui est en rayon » : un lot périmé
    occupe de la place mais ne peut pas être vendu.
    """
    agregat = (
        Lot.objects.filter(produit=produit)
        .vendables()
        .aggregate(total=Sum("quantite_restante"))
    )
    return agregat["total"] or Decimal("0")


@transaction.atomic
def consommer_fefo(
    *,
    produit,
    quantite,
    utilisateur,
    motif=MotifMouvement.VENTE,
    commentaire="",
    vente=None,
):
    """Déstocke `quantite` du produit en suivant la règle FEFO.

    Consomme d'abord le lot dont la péremption est la plus proche, puis le
    suivant, jusqu'à couvrir la demande. Renvoie la liste des
    `(lot, quantite_prise)` pour que l'appelant — la vente, en Phase 2 — sache
    de quels lots provient chaque ligne et conserve la traçabilité.

    Ne modifie rien si le stock est insuffisant : la transaction est annulée
    dans son ensemble, il n'y a pas de vente partielle.
    """
    restant = Decimal(quantite)
    if restant <= 0:
        raise ValueError("La quantité à déstocker doit être strictement positive.")

    # `select_for_update()` verrouille les lots candidats pour toute la durée de
    # la transaction : une vente concurrente sur le même produit attend ici.
    lots = list(Lot.objects.select_for_update().filter(produit=produit).fefo())

    disponible = sum((lot.quantite_restante for lot in lots), Decimal("0"))
    if disponible < restant:
        raise StockInsuffisant(produit, restant, disponible)

    prelevements = []
    for lot in lots:
        if restant <= 0:
            break
        pris = min(lot.quantite_restante, restant)

        lot.quantite_restante -= pris
        lot.save(update_fields=["quantite_restante"])
        MouvementStock.objects.create(
            lot=lot,
            type=TypeMouvement.SORTIE,
            quantite=pris,
            motif=motif,
            commentaire=commentaire,
            utilisateur=utilisateur,
            vente=vente,
        )

        prelevements.append((lot, pris))
        restant -= pris

    return prelevements

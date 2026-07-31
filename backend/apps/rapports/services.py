"""Calculs des rapports.

Une règle domine tout ce module : **seules les ventes validées comptent**. Une
vente annulée a été retirée du chiffre d'affaires réel et son stock a été
réintégré ; l'inclure gonflerait le chiffre d'affaires et le classement des
produits avec des achats qui n'ont pas eu lieu.

Les fonctions ici ne font que lire. Aucune n'écrit, aucune n'a d'effet de bord :
un rapport ne doit jamais modifier ce qu'il mesure.
"""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.utils import timezone

from apps.catalogue.models import Produit
from apps.stock.models import Lot
from apps.ventes.models import LigneVente, StatutVente, Vente

MONTANT = DecimalField(max_digits=16, decimal_places=2)
CENTIME = Decimal("0.01")


def _en_montant(valeur):
    """Ramène un agrégat monétaire à deux décimales.

    Une quantité porte trois décimales et un prix deux : leur produit en sort
    avec cinq, que PostgreSQL renvoie telles quelles malgré le type déclaré.
    Sans cet arrondi, un export affiche « 38000.00000 » là où on attend un
    montant en francs.
    """
    return (valeur or Decimal("0")).quantize(CENTIME)


def _ventes_validees():
    return Vente.objects.filter(statut=StatutVente.VALIDEE)


def _bornes_jour(jour):
    """Intervalle [début, fin] d'une journée locale, en datetimes conscients.

    On filtre sur un intervalle plutôt que sur `date__date` : cette dernière
    forme convertit la colonne en date dans la requête, ce qui empêche
    PostgreSQL d'utiliser l'index sur `date`.
    """
    fuseau = timezone.get_current_timezone()
    debut = timezone.make_aware(
        timezone.datetime.combine(jour, timezone.datetime.min.time()), fuseau
    )
    return debut, debut + timedelta(days=1)


def chiffre_affaires(debut, fin):
    """Total encaissé sur `[debut, fin[`, et nombre de ventes correspondant."""
    agregat = (
        _ventes_validees()
        .filter(date__gte=debut, date__lt=fin)
        .aggregate(total=Sum("total"), nombre=Count("id"))
    )
    return {
        "total": agregat["total"] or Decimal("0"),
        "nombre": agregat["nombre"] or 0,
    }


def tableau_de_bord(utilisateur=None):
    """Indicateurs de la page d'accueil.

    Si `utilisateur` est fourni, les chiffres ne portent que sur ses propres
    ventes — c'est ce que voit un vendeur, à qui le plan interdit la vue
    financière globale.
    """
    aujourdhui = timezone.localdate()
    debut_jour, fin_jour = _bornes_jour(aujourdhui)
    debut_semaine, _ = _bornes_jour(aujourdhui - timedelta(days=aujourdhui.weekday()))
    debut_mois, _ = _bornes_jour(aujourdhui.replace(day=1))

    def sur(debut, fin):
        requete = _ventes_validees().filter(date__gte=debut, date__lt=fin)
        if utilisateur is not None:
            requete = requete.filter(utilisateur=utilisateur)
        agregat = requete.aggregate(total=Sum("total"), nombre=Count("id"))
        return {
            "total": agregat["total"] or Decimal("0"),
            "nombre": agregat["nombre"] or 0,
        }

    jour = sur(debut_jour, fin_jour)
    semaine = sur(debut_semaine, fin_jour)
    mois = sur(debut_mois, fin_jour)

    return {
        "date": aujourdhui,
        "jour": jour,
        "semaine": semaine,
        "mois": mois,
        "alertes": compter_alertes(),
    }


def compter_alertes():
    """Nombre de situations demandant une action, sans les détailler."""
    produits_bas = (
        Produit.objects.actifs()
        .avec_stock()
        .filter(stock__lt=F("seuil_stock_bas"))
        .count()
    )
    return {
        "stock_bas": produits_bas,
        "lots_perimes": Lot.objects.perimes().non_epuises().count(),
        "lots_proches_peremption": Lot.objects.proches_peremption()
        .non_epuises()
        .count(),
        "seuil_peremption_jours": settings.SEUIL_ALERTE_PEREMPTION_JOURS,
    }


def top_produits(debut, fin, limite=10):
    """Produits les plus vendus sur la période, par quantité puis par montant.

    Le classement se fait sur les lignes de vente et non sur les mouvements de
    stock : une sortie pour casse n'est pas une vente.
    """
    return list(
        LigneVente.objects.filter(
            vente__statut=StatutVente.VALIDEE,
            vente__date__gte=debut,
            vente__date__lt=fin,
        )
        .values("produit", "produit__nom", "produit__reference", "produit__unite")
        .annotate(
            quantite_vendue=Sum("quantite"),
            montant_vendu=Sum("sous_total"),
            nombre_ventes=Count("vente", distinct=True),
        )
        .order_by("-quantite_vendue", "-montant_vendu")[:limite]
    )


def valeur_stock():
    """Valeur du stock détenu, au prix d'achat et au prix de vente.

    Le stock vendable et le stock périmé sont séparés volontairement : les deux
    occupent de la place en réserve, mais seul le premier peut encore devenir du
    chiffre d'affaires. Les additionner masquerait une perte.
    """
    valeur_achat = ExpressionWrapper(
        F("quantite_restante") * F("prix_achat"), output_field=MONTANT
    )
    valeur_vente = ExpressionWrapper(
        F("quantite_restante") * F("produit__prix_vente"), output_field=MONTANT
    )

    def agreger(requete):
        agregat = requete.aggregate(
            achat=Sum(valeur_achat), vente=Sum(valeur_vente), lots=Count("id")
        )
        return {
            "valeur_achat": _en_montant(agregat["achat"]),
            "valeur_vente": _en_montant(agregat["vente"]),
            "nombre_lots": agregat["lots"] or 0,
        }

    lots = Lot.objects.select_related("produit").filter(quantite_restante__gt=0)
    vendable = agreger(lots.vendables())
    perime = agreger(lots.perimes())

    marge = vendable["valeur_vente"] - vendable["valeur_achat"]
    return {
        "vendable": vendable,
        "perime": perime,
        "marge_potentielle": marge,
    }


def lots_a_surveiller(jours=None):
    """Lots périmés ou proches de la péremption, avec leur valeur d'achat.

    La valeur est ce qui rend le rapport actionnable : elle chiffre la perte
    déjà subie et celle qu'on peut encore éviter en écoulant les lots.
    """
    valeur = ExpressionWrapper(
        F("quantite_restante") * F("prix_achat"), output_field=MONTANT
    )
    base = (
        Lot.objects.select_related("produit", "fournisseur")
        .non_epuises()
        .annotate(valeur_achat=valeur)
    )

    def arrondir(lots):
        for lot in lots:
            lot.valeur_achat = _en_montant(lot.valeur_achat)
        return lots

    return {
        "perimes": arrondir(list(base.perimes().order_by("date_peremption"))),
        "proches": arrondir(
            list(base.proches_peremption(jours=jours).order_by("date_peremption"))
        ),
    }


def ventes_periode(debut, fin, utilisateur=None):
    """Ventes validées de la période, de la plus récente à la plus ancienne."""
    requete = (
        _ventes_validees()
        .filter(date__gte=debut, date__lt=fin)
        .select_related("utilisateur", "client")
        .annotate(nombre_lignes=Count("lignes"))
        .order_by("-date", "-id")
    )
    if utilisateur is not None:
        requete = requete.filter(utilisateur=utilisateur)
    return requete


def ventes_par_jour(debut, fin):
    """Chiffre d'affaires agrégé par journée, pour tracer une courbe.

    Les journées sans vente sont ajoutées à zéro : sans elles, un graphique
    relierait deux points distants et laisserait croire à une activité continue.
    """
    lignes = (
        _ventes_validees()
        .filter(date__gte=debut, date__lt=fin)
        .annotate(jour=F("date__date"))
        .values("jour")
        .annotate(total=Sum("total"), nombre=Count("id"))
        .order_by("jour")
    )
    par_jour = {ligne["jour"]: ligne for ligne in lignes}

    resultat = []
    curseur = timezone.localtime(debut).date()
    dernier = timezone.localtime(fin).date()
    while curseur < dernier:
        ligne = par_jour.get(curseur)
        resultat.append(
            {
                "jour": curseur,
                "total": ligne["total"] if ligne else Decimal("0"),
                "nombre": ligne["nombre"] if ligne else 0,
            }
        )
        curseur += timedelta(days=1)
    return resultat


def periode_depuis_parametres(debut, fin):
    """Convertit deux dates locales en intervalle de datetimes `[debut, fin[`.

    La borne de fin est rendue exclusive en ajoutant un jour : sans cela, les
    ventes du dernier jour après minuit seraient exclues du rapport, ce qui est
    la façon la plus courante de perdre une journée entière dans un total.
    """
    fuseau = timezone.get_current_timezone()
    debut_dt = timezone.make_aware(
        timezone.datetime.combine(debut, timezone.datetime.min.time()), fuseau
    )
    fin_dt = timezone.make_aware(
        timezone.datetime.combine(fin, timezone.datetime.min.time()), fuseau
    ) + timedelta(days=1)
    return debut_dt, fin_dt

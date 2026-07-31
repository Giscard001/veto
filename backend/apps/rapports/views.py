"""API des rapports.

Cloisonnement (section 8 du plan) : un vendeur n'accède pas aux chiffres
financiers globaux. Le tableau de bord lui répond donc avec ses seules ventes,
tandis que les rapports d'ensemble — valeur du stock, top produits, ventes de
la période — sont réservés à l'administrateur.
"""

import csv
from datetime import timedelta

from django.http import HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentification.models import Role
from apps.authentification.permissions import EstAdministrateur

from . import services
from .serializers import (
    LotSurveilleSerializer,
    PeriodeSerializer,
    TableauDeBordSerializer,
    TopProduitSerializer,
    ValeurStockSerializer,
    VentePeriodeSerializer,
)


def _periode(request, jours_par_defaut=30):
    """Lit `debut` et `fin` depuis la requête, ou retient les N derniers jours."""
    parametres = PeriodeSerializer(data=request.query_params)
    parametres.is_valid(raise_exception=True)
    donnees = parametres.validated_data

    fin = donnees.get("fin") or timezone.localdate()
    debut = donnees.get("debut") or fin - timedelta(days=jours_par_defaut - 1)
    if debut > fin:
        raise ValidationError({"debut": "La date de début suit la date de fin."})
    return debut, fin, *services.periode_depuis_parametres(debut, fin)


def _reponse_csv(nom_fichier, entetes, lignes):
    """Renvoie un CSV lisible par Excel en français.

    Séparateur point-virgule et BOM UTF-8 : sans eux, Excel en configuration
    francophone met tout dans une seule colonne et casse les accents.

    Le jeu de caractères déclaré est `utf-8`, pas `utf-8-sig` : avec ce dernier,
    Django réencode chaque appel d'écriture et préfixe donc un BOM à *chaque
    ligne*, ce qui glisse un caractère invisible en tête de la première colonne
    de tout le fichier. Le BOM est écrit une seule fois, à la main.
    """
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="{nom_fichier}"'
    reponse.write("﻿")

    redacteur = csv.writer(reponse, delimiter=";")
    redacteur.writerow(entetes)
    redacteur.writerows(lignes)
    return reponse


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def tableau_de_bord(request):
    """Indicateurs d'accueil. Un vendeur ne voit que ses propres ventes."""
    utilisateur = None if request.user.role == Role.ADMIN else request.user
    donnees = services.tableau_de_bord(utilisateur=utilisateur)
    donnees["portee"] = "COMMERCE" if utilisateur is None else "PERSONNELLE"
    return Response(TableauDeBordSerializer(donnees).data)


@api_view(["GET"])
@permission_classes([EstAdministrateur])
def top_produits(request):
    debut, fin, debut_dt, fin_dt = _periode(request)
    try:
        limite = int(request.query_params.get("limite", 10))
    except ValueError as echec:
        raise ValidationError({"limite": "Doit être un nombre entier."}) from echec

    resultats = services.top_produits(debut_dt, fin_dt, limite=limite)

    if request.query_params.get("export") == "csv":
        return _reponse_csv(
            f"top-produits-{debut}-{fin}.csv",
            ["Référence", "Produit", "Quantité vendue", "Montant (FCFA)", "Ventes"],
            [
                [
                    ligne["produit__reference"],
                    ligne["produit__nom"],
                    ligne["quantite_vendue"],
                    ligne["montant_vendu"],
                    ligne["nombre_ventes"],
                ]
                for ligne in resultats
            ],
        )

    return Response(
        {
            "debut": debut,
            "fin": fin,
            "resultats": TopProduitSerializer(resultats, many=True).data,
        }
    )


@api_view(["GET"])
@permission_classes([EstAdministrateur])
def valeur_stock(request):
    donnees = services.valeur_stock()

    if request.query_params.get("export") == "csv":
        return _reponse_csv(
            f"valeur-stock-{timezone.localdate()}.csv",
            ["Catégorie", "Lots", "Valeur d'achat (FCFA)", "Valeur de vente (FCFA)"],
            [
                [
                    "Stock vendable",
                    donnees["vendable"]["nombre_lots"],
                    donnees["vendable"]["valeur_achat"],
                    donnees["vendable"]["valeur_vente"],
                ],
                [
                    "Stock périmé",
                    donnees["perime"]["nombre_lots"],
                    donnees["perime"]["valeur_achat"],
                    donnees["perime"]["valeur_vente"],
                ],
            ],
        )

    return Response(ValeurStockSerializer(donnees).data)


@api_view(["GET"])
@permission_classes([EstAdministrateur])
def lots_a_surveiller(request):
    jours = request.query_params.get("jours")
    try:
        jours = int(jours) if jours else None
    except ValueError as echec:
        raise ValidationError({"jours": "Doit être un nombre entier."}) from echec

    donnees = services.lots_a_surveiller(jours=jours)

    if request.query_params.get("export") == "csv":
        lignes = [
            [
                etat,
                lot.produit.reference,
                lot.produit.nom,
                lot.numero_lot,
                lot.fournisseur.nom,
                lot.date_peremption,
                lot.quantite_restante,
                lot.valeur_achat,
            ]
            for etat, lots in (
                ("Périmé", donnees["perimes"]),
                ("À écouler", donnees["proches"]),
            )
            for lot in lots
        ]
        return _reponse_csv(
            f"peremptions-{timezone.localdate()}.csv",
            [
                "État",
                "Référence",
                "Produit",
                "Lot",
                "Fournisseur",
                "Péremption",
                "Quantité restante",
                "Valeur d'achat (FCFA)",
            ],
            lignes,
        )

    return Response(
        {
            "perimes": LotSurveilleSerializer(donnees["perimes"], many=True).data,
            "proches": LotSurveilleSerializer(donnees["proches"], many=True).data,
        }
    )


@api_view(["GET"])
@permission_classes([EstAdministrateur])
def ventes_periode(request):
    debut, fin, debut_dt, fin_dt = _periode(request)
    ventes = services.ventes_periode(debut_dt, fin_dt)

    if request.query_params.get("export") == "csv":
        return _reponse_csv(
            f"ventes-{debut}-{fin}.csv",
            ["Numéro", "Date", "Vendeur", "Client", "Lignes", "Total (FCFA)"],
            [
                [
                    vente.numero,
                    timezone.localtime(vente.date).strftime("%d/%m/%Y %H:%M"),
                    vente.utilisateur.nom,
                    vente.client.nom if vente.client else "Passage",
                    vente.nombre_lignes,
                    vente.total,
                ]
                for vente in ventes
            ],
        )

    agregat = services.chiffre_affaires(debut_dt, fin_dt)
    return Response(
        {
            "debut": debut,
            "fin": fin,
            "total": agregat["total"],
            "nombre": agregat["nombre"],
            "par_jour": services.ventes_par_jour(debut_dt, fin_dt),
            "ventes": VentePeriodeSerializer(ventes, many=True).data,
        }
    )

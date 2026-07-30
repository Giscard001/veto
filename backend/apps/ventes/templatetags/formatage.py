"""Filtres de formatage pour les reçus.

Le franc CFA n'a pas de sous-unité : un montant ne s'écrit jamais avec des
décimales. Les quantités, elles, peuvent être fractionnaires (kilos, litres) et
sont affichées sans zéros inutiles.
"""

from decimal import ROUND_HALF_UP, Decimal

from django import template

register = template.Library()

ESPACE_FINE = " "  # espace insécable étroite, séparateur de milliers français


def _milliers(entier):
    chiffres = str(abs(entier))
    groupes = []
    while chiffres:
        groupes.insert(0, chiffres[-3:])
        chiffres = chiffres[:-3]
    signe = "-" if entier < 0 else ""
    return signe + ESPACE_FINE.join(groupes)


@register.filter
def fcfa(valeur):
    """12500 → « 12 500 FCFA »"""
    if valeur is None:
        return "—"
    entier = Decimal(valeur).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return f"{_milliers(int(entier))}{ESPACE_FINE}FCFA"


@register.filter
def montant(valeur):
    """Comme `fcfa` mais sans la devise, pour les colonnes de tableau."""
    if valeur is None:
        return "—"
    entier = Decimal(valeur).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return _milliers(int(entier))


@register.filter
def quantite(valeur):
    """2.000 → « 2 » ; 2.500 → « 2,5 »"""
    if valeur is None:
        return "—"
    nombre = Decimal(valeur).normalize()
    texte = format(nombre, "f")
    return texte.replace(".", ",")

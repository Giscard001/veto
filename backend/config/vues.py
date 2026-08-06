"""Vues techniques du projet, hors API métier."""

from django.http import JsonResponse


def sante(_requete):
    """Sonde de disponibilité interrogée par l'hébergeur.

    Volontairement sans accès à la base : l'hébergeur appelle cette adresse
    toutes les quelques dizaines de secondes, et une requête SQL à chaque appel
    consommerait une connexion du pooler Supabase sans rien prouver de plus
    qu'un `SELECT` déjà fait par le premier écran ouvert.

    Elle ne demande pas le mot de passe d'accès : elle ne divulgue rien.
    """
    return JsonResponse({"statut": "ok"})

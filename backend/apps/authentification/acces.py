"""Mot de passe d'accès unique.

L'application est utilisée par une seule personne, mais elle est hébergée
publiquement : sans protection, quiconque trouve l'adresse voit les marges et
l'historique des ventes, et peut modifier les prix ou annuler des ventes.

Il n'y a donc ni comptes ni rôles — un seul mot de passe ouvre tout. C'est
volontairement modeste : ça ne dit pas *qui* agit, seulement que la personne
connaît le secret. Pour un commerce tenu par une personne, c'est la protection
proportionnée ; le jour où plusieurs vendeurs utilisent l'outil, il faudra de
vrais comptes.

Le jeton est transmis en en-tête plutôt qu'en cookie : le frontend et l'API sont
sur deux domaines différents (Vercel et Render), et un cookie inter-domaines
demande une configuration fragile que rien ne justifie ici.
"""

import secrets

from django.conf import settings
from django.core import signing
from rest_framework import authentication, exceptions

from .operateur import obtenir_operateur

SEL = "veto.acces"
PREFIXE = "Bearer "


class MotDePasseNonConfigure(Exception):
    """Levée quand l'application tourne en production sans mot de passe."""


def verifier_mot_de_passe(propose):
    """Compare le mot de passe proposé à celui configuré.

    La comparaison est à temps constant : une comparaison naïve s'arrête au
    premier caractère différent, et la durée de la réponse laisse alors deviner
    le secret caractère par caractère.
    """
    attendu = settings.ACCES_MOT_DE_PASSE
    if not attendu:
        raise MotDePasseNonConfigure(
            "ACCES_MOT_DE_PASSE n'est pas défini : l'application serait ouverte à tous."
        )
    return secrets.compare_digest(str(propose), str(attendu))


def creer_jeton():
    """Jeton signé, horodaté, sans donnée sensible à l'intérieur."""
    return signing.dumps({"acces": True}, salt=SEL)


def jeton_valide(jeton):
    try:
        signing.loads(jeton, salt=SEL, max_age=settings.ACCES_DUREE_SESSION_SECONDES)
    except signing.BadSignature:
        return False
    return True


class AuthentificationParJeton(authentication.BaseAuthentication):
    """Valide le jeton d'accès et rattache l'opérateur unique à la requête.

    Les vues et services continuent de lire `request.user` : la protection
    s'ajoute sans se propager dans le code métier.
    """

    mot_cle = PREFIXE.strip()

    def authenticate(self, request):
        entete = request.META.get("HTTP_AUTHORIZATION", "")
        if not entete.startswith(PREFIXE):
            return None

        jeton = entete[len(PREFIXE) :].strip()
        if not jeton_valide(jeton):
            raise exceptions.AuthenticationFailed(
                "Session expirée ou invalide. Saisissez à nouveau le mot de passe."
            )

        return (obtenir_operateur(), None)

    def authenticate_header(self, request):
        # Sans cet en-tête, DRF répondrait 403 au lieu de 401 et le frontend ne
        # saurait pas qu'il doit redemander le mot de passe.
        return self.mot_cle

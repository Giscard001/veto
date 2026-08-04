"""Opérateur unique de l'application.

L'application n'a plus d'authentification : elle est utilisée par une seule
personne, sur le poste du commerce. Il reste pourtant un compte en base, et ce
n'est pas un vestige.

Les ventes, les mouvements de stock et le journal d'activité portent tous une
clé étrangère obligatoire vers un utilisateur. Ces liens ne sont pas décoratifs :
ils rendent l'historique cohérent, et ils sont ce qui permettrait de rouvrir
l'application à plusieurs vendeurs plus tard sans reprendre les données déjà
saisies. On conserve donc un compte « opérateur » unique, auquel tout est
rattaché.

Aucun mot de passe utilisable n'est posé sur ce compte : personne ne se connecte,
et un compte sans authentification ne doit pas non plus offrir une porte d'entrée
par l'admin Django.
"""

from django.conf import settings

from .models import Role, Utilisateur

EMAIL_PAR_DEFAUT = "operateur@local"


def obtenir_operateur():
    """Renvoie le compte auquel rattacher toute écriture.

    Réutilise le premier administrateur actif s'il en existe un — c'est le cas
    des installations qui avaient déjà un compte avant le retrait de
    l'authentification, et leurs ventes passées restent ainsi rattachées au même
    utilisateur. Sinon, en crée un.
    """
    existant = (
        Utilisateur.objects.filter(role=Role.ADMIN, is_active=True)
        .order_by("pk")
        .first()
    )
    if existant is not None:
        return existant

    operateur, cree = Utilisateur.objects.get_or_create(
        email=EMAIL_PAR_DEFAUT,
        defaults={
            "nom": settings.COMMERCE.get("nom") or "Opérateur",
            "role": Role.ADMIN,
            "is_active": True,
        },
    )
    if cree:
        operateur.set_unusable_password()
        operateur.save(update_fields=["password"])
    return operateur


# DRF est branché sur cette fonction via `UNAUTHENTICATED_USER` : sans
# authentificateur, c'est elle qui fournit `request.user`. Un middleware ne
# suffirait pas — DRF enveloppe la requête et résout l'utilisateur lui-même, de
# façon paresseuse, en ignorant ce que le middleware a posé.
#
# Les vues et les services continuent donc de lire `request.user` comme avant :
# le retrait de l'authentification ne se propage pas dans le code métier, et le
# journal d'activité garde un auteur.

"""Journalisation des actions sensibles.

L'écriture est **explicite** : chaque appel est posé là où l'action a un sens
métier, plutôt que déduit automatiquement des signaux de sauvegarde. Un journal
branché sur `post_save` enregistrerait aussi les écritures techniques — un
compteur incrémenté, un champ recalculé — et se remplirait de bruit dans lequel
les vraies actions deviendraient introuvables.

Journaliser ne doit jamais faire échouer l'action journalisée : si l'écriture
du journal échoue, l'erreur est tracée dans les logs et l'opération continue.
Perdre une ligne de journal est regrettable ; perdre une vente parce que le
journal n'a pas pu s'écrire ne l'est pas.
"""

import logging

from .models import ActionJournal, JournalActivite

logger = logging.getLogger(__name__)


def journaliser(
    *, utilisateur, action, entite, entite_id=None, description, details=None
):
    """Enregistre une entrée de journal. Ne lève jamais."""
    if utilisateur is None or not getattr(utilisateur, "pk", None):
        # Une action sans auteur identifié n'a rien à faire dans un journal
        # dont l'objet est précisément de désigner un responsable.
        return None

    try:
        return JournalActivite.objects.create(
            utilisateur=utilisateur,
            action=action,
            entite=entite,
            entite_id=str(entite_id) if entite_id is not None else "",
            description=description[:300],
            details=details or {},
        )
    except Exception:
        logger.exception(
            "Échec d'écriture du journal (%s sur %s#%s)", action, entite, entite_id
        )
        return None


__all__ = ["ActionJournal", "journaliser"]

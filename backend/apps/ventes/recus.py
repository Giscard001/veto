"""Génération des reçus PDF.

Le HTML est rendu par Chromium, piloté par Playwright. Le gabarit est donc un
template Django ordinaire : le modifier ne demande aucune connaissance d'une
bibliothèque PDF, et ce qu'on voit dans un navigateur est ce qui sort à
l'impression.

Un reçu déjà généré n'est jamais refabriqué : le fichier remis au client doit
rester identique même si le gabarit ou les coordonnées du commerce changent
ensuite.
"""

from django.conf import settings
from django.core.files.base import ContentFile
from django.template.loader import render_to_string

from .models import FormatRecu, Recu

# Le ticket s'imprime sur un rouleau : la hauteur suit le contenu, seule la
# largeur est contrainte. L'A5 a un format fixe.
GABARITS = {
    FormatRecu.TICKET: {
        "template": "recus/ticket.html",
        "options_pdf": {
            "width": "80mm",
            "print_background": True,
            "margin": {"top": "0", "bottom": "0", "left": "0", "right": "0"},
        },
    },
    FormatRecu.A5: {
        "template": "recus/a5.html",
        "options_pdf": {
            "format": "A5",
            "print_background": True,
        },
    },
}


def rendre_html(vente, format_recu=FormatRecu.TICKET):
    """HTML du reçu. Exposé séparément pour pouvoir le relire sans lancer Chromium."""
    return render_to_string(
        GABARITS[format_recu]["template"],
        {
            "vente": vente,
            "lignes": vente.lignes.select_related("lot", "produit").all(),
            "commerce": settings.COMMERCE,
        },
    )


def _html_vers_pdf(html, options_pdf):
    # Import différé : Chromium ne doit se charger que si un reçu est demandé,
    # pas au démarrage de Django.
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navigateur = p.chromium.launch()
        try:
            page = navigateur.new_page()
            # `set_content` plutôt qu'un fichier temporaire : le HTML est
            # autonome, sans ressource externe à résoudre.
            page.set_content(html, wait_until="load")
            return page.pdf(**options_pdf)
        finally:
            navigateur.close()


def generer_recu(vente, format_recu=FormatRecu.TICKET):
    """Renvoie le `Recu` de cette vente et de ce format, en le créant au besoin."""
    existant = Recu.objects.filter(vente=vente, format=format_recu).first()
    if existant:
        # Le fichier peut avoir disparu sans que la ligne en base ne bouge :
        # sur un hébergement au disque éphémère (Render, Fly…), tout ce qui a
        # été écrit s'efface à chaque redéploiement. Plutôt que de renvoyer une
        # erreur au commerçant qui réimprime un reçu, on le refabrique.
        #
        # La conséquence assumée : si le gabarit ou les coordonnées du commerce
        # ont changé entre-temps, le reçu réimprimé ne sera pas identique à
        # celui remis au client. C'est préférable à un reçu introuvable — et
        # l'argument disparaît dès que les fichiers vont sur un stockage objet.
        try:
            present = bool(existant.fichier) and existant.fichier.storage.exists(
                existant.fichier.name
            )
        except NotImplementedError:
            # Certains stockages ne savent pas dire si un fichier existe : on
            # fait confiance à la ligne en base plutôt que de regénérer.
            present = True
        except ValueError:
            present = True

        if present:
            return existant

    html = rendre_html(vente, format_recu)
    pdf = _html_vers_pdf(html, GABARITS[format_recu]["options_pdf"])

    # `existant` est réutilisé quand le fichier a disparu : la contrainte
    # d'unicité (vente, format) interdit d'en créer un second.
    recu = existant or Recu(vente=vente, format=format_recu)
    recu.fichier.save(
        f"{vente.numero}-{format_recu.lower()}.pdf", ContentFile(pdf), save=True
    )
    return recu

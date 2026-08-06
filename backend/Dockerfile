# Image de l'API Veto.
#
# On part de l'image officielle Playwright plutôt que d'un `python:slim` :
# la génération des reçus lance un vrai Chromium, qui réclame une trentaine de
# bibliothèques système (polices, X11, NSS…). Les installer à la main sur un
# hébergeur qui n'accorde pas les droits `apt` est impossible ; cette image les
# porte déjà, avec le navigateur préinstallé dans /ms-playwright.
#
# La version de l'image doit rester alignée sur celle de `playwright` dans
# requirements.txt : Playwright refuse de démarrer un navigateur qu'il n'a pas
# lui-même installé.
FROM mcr.microsoft.com/playwright/python:v1.61.0-noble

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Les dépendances sont copiées seules d'abord : tant que requirements.txt ne
# change pas, Docker réutilise cette couche et le déploiement ne réinstalle rien.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# `collectstatic` importe les réglages, qui exigent une base et une clé. Aucune
# des deux n'est disponible — ni souhaitable — au moment du build : on passe des
# valeurs jetables, uniquement le temps de cette commande. DEBUG=True évite le
# garde-fou qui refuse de démarrer sans mot de passe d'accès ; il ne subsiste
# rien de tout cela dans l'image, ces variables ne valent que pour ce RUN.
RUN SECRET_KEY=build-uniquement \
    DEBUG=True \
    DATABASE_URL=postgresql://build:build@localhost:5432/build \
    python manage.py collectstatic --noinput

# Chromium refuse de démarrer en root sans désactiver son bac à sable. Plutôt
# que de le désactiver — l'application fait rendre du HTML par le navigateur —
# on bascule sur l'utilisateur non privilégié fourni par l'image.
RUN chown -R pwuser:pwuser /app
USER pwuser

# `migrate` au démarrage : l'hébergement gratuit de Render n'offre pas d'étape
# de pré-déploiement, et l'application tourne en un seul exemplaire — deux
# instances jouant les migrations en même temps seraient un autre sujet.
#
# Un seul worker, plusieurs threads : Chromium occupe déjà 200 à 300 Mo pendant
# la génération d'un reçu, et l'offre gratuite plafonne à 512 Mo.
CMD python manage.py migrate --noinput && \
    exec gunicorn config.wsgi:application \
    --bind 0.0.0.0:${PORT:-8000} \
    --workers 1 \
    --threads 4 \
    --timeout 120 \
    --access-logfile -

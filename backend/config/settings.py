"""Configuration Django du projet Veto.

Toutes les valeurs sensibles ou dépendantes de l'environnement sont lues
depuis des variables d'environnement (fichier `.env`, jamais versionné).
Voir `.env.example` pour la liste attendue.
"""

from pathlib import Path

import environ
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, ["http://localhost:5173"]),
)
environ.Env.read_env(BASE_DIR / ".env")

# --------------------------------------------------------------------------
# Sécurité
# --------------------------------------------------------------------------

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

# Mot de passe unique donnant accès à toute l'application.
ACCES_MOT_DE_PASSE = env("ACCES_MOT_DE_PASSE", default="")
ACCES_DUREE_SESSION_SECONDES = env.int(
    "ACCES_DUREE_SESSION_SECONDES", default=60 * 60 * 12
)

# Hors développement, démarrer sans mot de passe reviendrait à publier les
# marges, l'historique des ventes et les fiches clients à qui trouve l'adresse.
# Mieux vaut un déploiement qui échoue bruyamment qu'un site ouvert à tous.
if not DEBUG and not ACCES_MOT_DE_PASSE:
    raise ImproperlyConfigured(
        "ACCES_MOT_DE_PASSE doit être défini quand DEBUG=False : sans lui, "
        "l'application serait accessible à tout le monde."
    )

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    # La sonde de disponibilité de l'hébergeur est émise en HTTP depuis son
    # réseau interne. Sans exemption, elle reçoit une redirection 301 et le
    # service est déclaré en panne alors qu'il répond correctement.
    SECURE_REDIRECT_EXEMPT = [r"^sante/$"]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# --------------------------------------------------------------------------
# Applications
# --------------------------------------------------------------------------

DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

THIRD_PARTY_APPS = [
    "rest_framework",
    "django_filters",
    "corsheaders",
]

LOCAL_APPS = [
    "apps.authentification",
    "apps.catalogue",
    "apps.stock",
    "apps.ventes",
    "apps.clients",
    "apps.rapports",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --------------------------------------------------------------------------
# Base de données
# --------------------------------------------------------------------------
#
# PostgreSQL (Supabase) en développement comme en production.
# Aucune bascule silencieuse vers SQLite : les règles de stock reposent sur
# des transactions et des verrous que SQLite ne reproduit pas fidèlement.
# Pour un usage ponctuel hors-ligne, poser explicitement
# DATABASE_URL=sqlite:///db.sqlite3 en connaissance de cause.

DATABASES = {"default": env.db("DATABASE_URL")}

# Connexions non persistantes par défaut.
#
# Le session pooler de Supabase plafonne à 15 clients simultanés. Une connexion
# gardée ouverte (`CONN_MAX_AGE > 0`) est retenue même inactive : avec un serveur
# multi-thread et un écran qui lance plusieurs requêtes en parallèle, le pool
# sature et l'API répond 500 « max clients reached ».
#
# Repasser à une valeur non nulle uniquement en visant le transaction pooler
# (port 6543), qui accepte beaucoup plus de clients — voir les options ci-dessous.
DATABASES["default"]["CONN_MAX_AGE"] = env.int("CONN_MAX_AGE", default=0)

# Une connexion gardée ouverte peut être fermée sans préavis par le pooler, ou
# par une coupure réseau. Sans ce contrôle, Django réutilise le socket mort et
# la requête échoue sur « server closed the connection unexpectedly ». Le
# contrôle vérifie que la connexion répond avant de la réutiliser, et se
# reconnecte sinon — le coût est négligeable devant une requête perdue.
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

# Le transaction pooler ne conserve aucun état entre deux requêtes : ni
# prepared statements, ni curseurs serveur. Ces deux réglages les désactivent.
if env.bool("POOLER_TRANSACTION", default=False):
    DATABASES["default"].setdefault("OPTIONS", {})["prepare_threshold"] = None
    DISABLE_SERVER_SIDE_CURSORS = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------------
# Authentification
# --------------------------------------------------------------------------

AUTH_USER_MODEL = "authentification.Utilisateur"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --------------------------------------------------------------------------
# API REST
# --------------------------------------------------------------------------

REST_FRAMEWORK = {
    # Un seul mot de passe protège l'application : ni comptes, ni rôles. Le
    # jeton signé qu'il délivre est validé ici, et rattache l'opérateur unique
    # à la requête — les vues et services continuent de lire `request.user`.
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "apps.authentification.acces.AuthentificationParJeton",
    ),
    "DEFAULT_PERMISSION_CLASSES": ("rest_framework.permissions.IsAuthenticated",),
    #
    # `UNAUTHENTICATED_USER` reste au défaut de DRF, `AnonymousUser`. Le pointer
    # sur l'opérateur — comme c'était le cas quand l'application n'avait aucune
    # authentification — rendrait toute requête sans jeton « authentifiée » aux
    # yeux de `IsAuthenticated`, et laisserait l'API grande ouverte tout en
    # paraissant protégée.
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 25,
    "DATETIME_FORMAT": "%Y-%m-%dT%H:%M:%S%z",
}

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = False

# --------------------------------------------------------------------------
# Localisation — français, contexte sahélien, FCFA
# --------------------------------------------------------------------------

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = env("TIME_ZONE", default="Africa/Ouagadougou")
USE_I18N = True
USE_TZ = True

DEVISE = "FCFA"

# --------------------------------------------------------------------------
# Fichiers statiques et médias
# --------------------------------------------------------------------------

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# En développement, `staticfiles/` n'existe pas tant qu'on n'a pas lancé
# `collectstatic`. WhiteNoise sert alors les fichiers via les finders de Django
# plutôt que d'avertir à chaque requête.
if DEBUG:
    WHITENOISE_USE_FINDERS = True
    WHITENOISE_AUTOREFRESH = True

# --------------------------------------------------------------------------
# Règles métier configurables
# --------------------------------------------------------------------------

# Nombre de jours avant péremption à partir duquel un lot est signalé.
SEUIL_ALERTE_PEREMPTION_JOURS = env.int("SEUIL_ALERTE_PEREMPTION_JOURS", default=60)

# Coordonnées imprimées sur les reçus. Aucune valeur par défaut plausible :
# mieux vaut un champ visiblement vide qu'un faux nom sur un document remis
# au client.
COMMERCE = {
    "nom": env("COMMERCE_NOM", default=""),
    "adresse": env("COMMERCE_ADRESSE", default=""),
    "telephone": env("COMMERCE_TELEPHONE", default=""),
    "mention": env("COMMERCE_MENTION", default=""),
}

# --------------------------------------------------------------------------
# Journalisation
# --------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "{levelname} {asctime} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}

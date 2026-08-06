"""Routage racine.

L'API est versionnée sous `/api/v1/` : le mobile Flutter (phase 6) consommera
la même surface, une version explicite évite de casser un client déployé.
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from .vues import sante

API = "api/v1/"

urlpatterns = [
    path("sante/", sante, name="sante"),
    path("admin/", admin.site.urls),
    path(API, include("apps.authentification.urls")),
    path(API, include("apps.catalogue.urls")),
    path(API, include("apps.stock.urls")),
    path(API, include("apps.ventes.urls")),
    path(API, include("apps.clients.urls")),
    path(API, include("apps.rapports.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "Veto — administration"
admin.site.site_title = "Veto"
admin.site.index_title = "Gestion"

from django.contrib import admin

from .models import CompteurVente, LigneVente, Recu, Vente


class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0
    can_delete = False
    readonly_fields = [
        "produit",
        "lot",
        "designation",
        "quantite",
        "prix_unitaire",
        "sous_total",
    ]

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = ["numero", "date", "utilisateur", "client", "total", "statut"]
    list_filter = ["statut", "methode_paiement", "date"]
    search_fields = ["numero", "utilisateur__nom", "client__nom"]
    date_hierarchy = "date"
    inlines = [LigneVenteInline]

    # Document comptable : consultable, jamais retouché à la main. L'annulation
    # se fait par l'API, qui réintègre le stock au passage.
    readonly_fields = [
        "numero",
        "utilisateur",
        "client",
        "date",
        "total",
        "methode_paiement",
        "statut",
        "date_annulation",
        "annulee_par",
        "motif_annulation",
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Recu)
class RecuAdmin(admin.ModelAdmin):
    list_display = ["vente", "format", "date_generation"]
    list_filter = ["format"]
    search_fields = ["vente__numero"]

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(CompteurVente)
class CompteurVenteAdmin(admin.ModelAdmin):
    list_display = ["annee", "dernier_numero"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

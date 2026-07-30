from django.contrib import admin

from .models import Fournisseur, Lot, MouvementStock


@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ["nom", "contact", "actif"]
    list_filter = ["actif"]
    search_fields = ["nom", "contact"]


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = [
        "numero_lot",
        "produit",
        "fournisseur",
        "date_peremption",
        "quantite_restante",
        "quantite_initiale",
    ]
    list_filter = ["fournisseur", "date_peremption"]
    search_fields = ["numero_lot", "produit__nom", "produit__reference"]
    autocomplete_fields = ["produit", "fournisseur"]
    date_hierarchy = "date_peremption"

    # Les quantités ne se corrigent pas à la main : passer par une sortie ou un
    # ajustement, pour que le mouvement correspondant existe.
    readonly_fields = ["quantite_initiale", "quantite_restante"]


@admin.register(MouvementStock)
class MouvementStockAdmin(admin.ModelAdmin):
    list_display = ["date", "type", "quantite", "motif", "lot", "utilisateur"]
    list_filter = ["type", "motif", "date"]
    search_fields = ["lot__numero_lot", "lot__produit__nom", "commentaire"]
    date_hierarchy = "date"

    # Journal d'audit : consultable, jamais modifiable.
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

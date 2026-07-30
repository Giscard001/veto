from django.contrib import admin

from .models import Categorie, Produit


@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ["nom", "description"]
    search_fields = ["nom"]


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = [
        "reference",
        "nom",
        "categorie",
        "espece_cible",
        "prix_vente",
        "stock_actuel",
        "actif",
    ]
    list_filter = ["actif", "categorie", "espece_cible", "unite"]
    search_fields = ["nom", "reference"]
    autocomplete_fields = ["categorie"]

    def get_queryset(self, request):
        return super().get_queryset(request).avec_stock()

    @admin.display(description="stock", ordering="stock")
    def stock_actuel(self, produit):
        return produit.stock

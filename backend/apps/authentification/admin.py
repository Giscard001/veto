from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Utilisateur


@admin.register(Utilisateur)
class UtilisateurAdmin(UserAdmin):
    list_display = ["nom", "email", "role", "is_active", "date_creation"]
    list_filter = ["role", "is_active"]
    search_fields = ["nom", "email"]
    ordering = ["nom"]

    fieldsets = [
        (None, {"fields": ["email", "password"]}),
        ("Identité", {"fields": ["nom"]}),
        (
            "Rôle et accès",
            {"fields": ["role", "is_active", "is_staff", "is_superuser"]},
        ),
        ("Dates", {"fields": ["date_creation", "last_login"]}),
    ]
    add_fieldsets = [
        (
            None,
            {
                "classes": ["wide"],
                "fields": ["email", "nom", "role", "password1", "password2"],
            },
        ),
    ]
    readonly_fields = ["date_creation", "last_login"]

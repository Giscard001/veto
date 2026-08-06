from rest_framework import serializers

from .models import JournalActivite, Utilisateur


class UtilisateurSerializer(serializers.ModelSerializer):
    """Lecture d'un utilisateur. Le mot de passe n'est jamais exposé."""

    role_libelle = serializers.CharField(source="get_role_display", read_only=True)

    class Meta:
        model = Utilisateur
        fields = [
            "id",
            "nom",
            "email",
            "role",
            "role_libelle",
            "is_active",
            "date_creation",
        ]
        read_only_fields = ["id", "date_creation"]


class JournalActiviteSerializer(serializers.ModelSerializer):
    utilisateur_nom = serializers.CharField(source="utilisateur.nom", read_only=True)
    action_libelle = serializers.CharField(source="get_action_display", read_only=True)

    class Meta:
        model = JournalActivite
        fields = [
            "id",
            "date",
            "utilisateur",
            "utilisateur_nom",
            "action",
            "action_libelle",
            "entite",
            "entite_id",
            "description",
            "details",
        ]
        # Tout est en lecture seule : un journal qu'on peut retoucher ne prouve
        # rien.
        read_only_fields = fields

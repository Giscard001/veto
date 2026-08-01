from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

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


class CreationUtilisateurSerializer(serializers.ModelSerializer):
    mot_de_passe = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={"input_type": "password"},
    )

    class Meta:
        model = Utilisateur
        fields = ["id", "nom", "email", "role", "is_active", "mot_de_passe"]

    def create(self, donnees_validees):
        mot_de_passe = donnees_validees.pop("mot_de_passe")
        return Utilisateur.objects.create_user(
            password=mot_de_passe, **donnees_validees
        )


class ChangementMotDePasseSerializer(serializers.Serializer):
    mot_de_passe_actuel = serializers.CharField(write_only=True)
    nouveau_mot_de_passe = serializers.CharField(
        write_only=True, validators=[validate_password]
    )

    def validate_mot_de_passe_actuel(self, valeur):
        if not self.context["request"].user.check_password(valeur):
            raise serializers.ValidationError("Mot de passe actuel incorrect.")
        return valeur

    def save(self, **kwargs):
        utilisateur = self.context["request"].user
        utilisateur.set_password(self.validated_data["nouveau_mot_de_passe"])
        utilisateur.save(update_fields=["password"])
        return utilisateur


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


class ConnexionSerializer(TokenObtainPairSerializer):
    """Renvoie l'utilisateur avec les jetons.

    Évite au frontend un aller-retour supplémentaire juste après la connexion
    pour savoir qui est connecté et avec quel rôle afficher la navigation.
    """

    @classmethod
    def get_token(cls, utilisateur):
        jeton = super().get_token(utilisateur)
        jeton["role"] = utilisateur.role
        jeton["nom"] = utilisateur.nom
        return jeton

    def validate(self, attrs):
        donnees = super().validate(attrs)
        donnees["utilisateur"] = UtilisateurSerializer(self.user).data
        return donnees

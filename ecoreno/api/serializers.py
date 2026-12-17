"""Sérializer DRF pour l'API d'EcoRéno."""

from typing import Any

from rest_framework import serializers

from ecoreno.models import Client, Demande, StatutDemandeRef, TypeRenovationRef


class LoginRequestSerializer(serializers.Serializer[dict[str, str]]):
    """Corps attendu par POST /api/auth/login."""

    email = serializers.EmailField()
    motDePasse = serializers.CharField(write_only=True)


class LoginResponseSerializer(serializers.Serializer[dict[str, str]]):
    """Réponse 200 de POST /api/auth/login."""

    token = serializers.CharField()


class ClientSerializer(serializers.ModelSerializer[Client]):
    """Sérialiseur Client conforme au contrat JSON du DAT."""

    adresseLogement = serializers.CharField(source="adresse_logement", max_length=255)

    class Meta:
        model = Client
        fields = ["id", "nom", "email", "telephone", "adresseLogement"]
        read_only_fields = ["id"]


class DemandeCreateSerializer(serializers.Serializer[dict[str, Any]]):
    clientId = serializers.UUIDField()
    description = serializers.CharField()
    type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=TypeRenovationRef.objects.filter(est_actif=True),
    )
    montantEstime = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, allow_null=True
    )


class DemandeSerializer(serializers.ModelSerializer[Demande]):
    """Représentation JSON d'une demande de rénovation."""

    type = serializers.CharField(source="type_renovation.code", read_only=True)
    statut = serializers.CharField(source="statut.code", read_only=True)
    montantEstime = serializers.DecimalField(
        source="montant_estime",
        max_digits=10,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )
    dateCreation = serializers.DateTimeField(source="date_creation", read_only=True)
    dateMaj = serializers.DateTimeField(source="date_maj", read_only=True)
    clientId = serializers.UUIDField(source="client_id", read_only=True)
    clientNom = serializers.CharField(source="client.nom", read_only=True)
    employeId = serializers.UUIDField(source="employe_id", read_only=True)
    employeNom = serializers.CharField(source="employe.nom", read_only=True)

    class Meta:
        model = Demande
        fields = [
            "id",
            "reference",
            "description",
            "type",
            "statut",
            "montantEstime",
            "dateCreation",
            "dateMaj",
            "clientId",
            "clientNom",
            "employeId",
            "employeNom",
        ]


class DemandeUpdateSerializer(serializers.Serializer[dict[str, Any]]):
    description = serializers.CharField(required=False)
    type = serializers.SlugRelatedField(
        slug_field="code",
        queryset=TypeRenovationRef.objects.filter(est_actif=True),
        required=False,
    )
    statut = serializers.SlugRelatedField(
        slug_field="code",
        queryset=StatutDemandeRef.objects.filter(est_actif=True),
        required=False,
    )
    montantEstime = serializers.DecimalField(
        max_digits=10, decimal_places=2, required=False, allow_null=True
    )
    employeId = serializers.UUIDField(required=False)

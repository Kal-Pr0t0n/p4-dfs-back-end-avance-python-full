"""Sérializer DRF pour l'API d'EcoRéno."""

from rest_framework import serializers


class LoginRequestSerializer(serializers.Serializer[dict[str, str]]):
    """Corps attendu par POST /api/auth/login."""

    email = serializers.EmailField()
    motDePasse = serializers.CharField(write_only=True)


class LoginResponseSerializer(serializers.Serializer[dict[str, str]]):
    """Réponse 200 de POST /api/auth/login."""

    token = serializers.CharField()

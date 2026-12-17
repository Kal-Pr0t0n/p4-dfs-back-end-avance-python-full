"""Modèle Demande de rénovation relié aux référentiels dynamiques."""

import uuid

from django.conf import settings
from django.db import models

from .clients import Client
from .referentiels import StatutDemandeRef, TypeRenovationRef


class Demande(models.Model):
    """Demande de rénovation rattachée à un client, un employé et des référentiels."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=32, unique=True, editable=False)
    description = models.TextField()
    type_renovation = models.ForeignKey(
        TypeRenovationRef,
        on_delete=models.PROTECT,
        related_name="demandes",
    )
    statut = models.ForeignKey(
        StatutDemandeRef,
        on_delete=models.PROTECT,
        related_name="demandes",
    )
    montant_estime = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_maj = models.DateTimeField(auto_now=True)
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="demandes")
    employe = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="demandes",
    )

    class Meta:
        ordering = ["-date_creation"]

    def __str__(self) -> str:
        return f"{self.reference} - {self.client.nom} ({self.statut.libelle})"

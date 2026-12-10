"""Modèle Demande de rénovation et enum associés."""

import uuid

from django.conf import settings
from django.db import models

from .clients import Client


class TypeRenovation(models.TextChoices):
    ISOLATION = "ISOLATION", "Isolation"
    CHAUFFAGE = "CHAUFFAGE", "Chauffage"
    VENTILATION = "VENTILATION", "Ventilation"
    MENUISERIES = "MENUISERIES", "Menuiseries"
    AUTRE = "AUTRE", "Autre"


class StatutDemande(models.TextChoices):
    RECUE = "RECUE", "Reçue"
    EN_QUALIFICATION = "EN_QUALIFICATION", "En qualification"
    DEVIS_ENVOYE = "DEVIS_ENVOYE", "Devis envoyé"
    PLANIFIEE = "PLANIFIEE", "Planifiée"
    TERMINEE = "TERMINEE", "Terminée"
    REFUSEE = "REFUSEE", "Refusée"


class Demande(models.Model):
    """Demande de rénovation rattachée à un client et à un employé."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=32, unique=True, editable=False)
    description = models.TextField()
    type_renovation = models.CharField(max_length=20, choices=TypeRenovation)
    statut = models.CharField(max_length=20, choices=StatutDemande, default=StatutDemande.RECUE)
    montant_estime = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    date_creation = models.DateTimeField(auto_now=True)
    date_maj = models.DateTimeField(auto_now=True)
    # Relation avec les autres tables
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="demandes")
    employe = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="demandes"
    )

    class Meta:
        ordering = ["-date_creation"]

    def __str__(self) -> str:
        return f"{self.reference} - {self.client.nom} ({self.get_statut_display()})"

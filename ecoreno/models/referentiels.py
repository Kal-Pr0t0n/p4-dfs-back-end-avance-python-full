"""Référentiels métier dynamiques : types de rénovation, statuts et transitions."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import models


class TypeRenovationRef(models.Model):
    """Type de rénovation administrable avec son barème d'estimation (RG2)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=32, unique=True)
    libelle = models.CharField(max_length=100)
    bareme_estimation = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("3000.00"),
    )
    est_actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["libelle"]

    def __str__(self) -> str:
        return self.libelle


class StatutDemandeRef(models.Model):
    """Statut du cycle de vie administrable sans redéploiement."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=32, unique=True)
    libelle = models.CharField(max_length=100)
    icone = models.CharField(max_length=10, default="●")
    est_initial = models.BooleanField(default=False)
    est_final = models.BooleanField(default=False)
    applique_bareme = models.BooleanField(default=False)
    ordre = models.PositiveSmallIntegerField(default=0)
    est_actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["ordre", "libelle"]

    def __str__(self) -> str:
        return self.libelle


class TransitionStatut(models.Model):
    """Transition autorisée dans le graphe de workflow (remplace ALLOWED_TRANSITIONS)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    statut_source = models.ForeignKey(
        StatutDemandeRef,
        on_delete=models.CASCADE,
        related_name="transitions_sortantes",
    )
    statut_cible = models.ForeignKey(
        StatutDemandeRef,
        on_delete=models.CASCADE,
        related_name="transitions_entrantes",
    )
    est_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["statut_source", "statut_cible"],
                name="unique_transition_source_cible",
            )
        ]

    def __str__(self) -> str:
        return f"{self.statut_source.code} -> {self.statut_cible.code}"

    def clean(self) -> None:
        if self.statut_source_id == self.statut_cible_id:
            raise ValidationError("Une transition ne peut pas pointer vers le même statut.")
        if self.statut_source.est_final:
            raise ValidationError("Un statut final ne peut pas avoir de transition sortante.")

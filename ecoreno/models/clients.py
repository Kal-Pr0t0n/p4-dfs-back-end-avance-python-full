"""Modèle Client pour EcoRéno."""

import uuid

from django.db import models


class Client(models.Model):
    """Client particulier ou professionnel demandant une rénovation."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nom = models.CharField(max_length=150)
    email = models.EmailField()
    telephone = models.CharField(max_length=30, blank=True, default="")
    adresse_logement = models.CharField(max_length=255)

    class Meta:
        ordering = ["nom"]

    def __str__(self) -> str:
        return self.nom

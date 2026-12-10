"""Couche service metiers EcoRéno."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import QuerySet
from django.utils.timezone import now

from ecoreno.exceptions import BusinessRuleError, ResourceNotFoundError
from ecoreno.models import Client, Demande, StatutDemande, TypeRenovation, User


def generate_reference() -> str:
    """Génère une référence unique lisible de type ECO-2026-A1B2C3."""
    year = now().year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"ECO-{year}-{suffix}"


@transaction.atomic
def create_demande(
    *,
    client: Client,
    employe: User,
    description: str,
    type_renovation: str,
    montant_estime: Decimal | None = None,
) -> Demande:
    """Cré une nouvelle demande au statut=RECU."""
    if type_renovation not in TypeRenovation.values:
        raise BusinessRuleError("Type de rénovation invalide.")
    if not description.strip():
        raise BusinessRuleError("La description est obligatoire.")
    if montant_estime is not None and montant_estime < 0:
        raise BusinessRuleError("Le montant estimé ne peut pas être négatif.")

    return Demande.objects.create(
        reference=generate_reference(),
        client=client,
        employe=employe,
        description=description.strip(),
        type_renovation=type_renovation,
        statut=StatutDemande.RECUE,
        montant_estime=montant_estime,
    )


def list_demandes(
    *,
    statut: str | None = None,
    type_renovation: str | None = None,
) -> QuerySet[Demande]:
    """Liste les demandes select_related (anti-N+1). et filtre optionnel"""
    qs = Demande.objects.select_related("client", "employe")
    if statut:
        if statut not in StatutDemande.values:
            raise BusinessRuleError(f"Statut invalide : {statut}")
        qs = qs.filter(statut=statut)
    if type_renovation:
        if type_renovation not in TypeRenovation.values:
            raise BusinessRuleError(f"Type de rénovation invalide : {type_renovation}")
        qs = qs.filter(type_renovation=type_renovation)
    return qs


def get_demande_by_id(demande_id: uuid.UUID) -> Demande:
    """Récupère le détail d'une demande à partir d'un id communiqué."""
    demande = Demande.objects.select_related("client", "employe").filter(id=demande_id).first()
    if demande is None:
        raise ResourceNotFoundError("Demande introuvable.")
    return demande

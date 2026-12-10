"""Couche service metiers EcoRéno."""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.db import transaction
from django.db.models import QuerySet
from django.utils.timezone import now

from ecoreno.exceptions import (
    BusinessRuleError,
    InvalidTransitionError,
    PermissionDeniedError,
    ResourceNotFoundError,
)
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


# RG3. Transitions autorisés par le Workflow
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    StatutDemande.RECUE: {StatutDemande.EN_QUALIFICATION},
    StatutDemande.EN_QUALIFICATION: {StatutDemande.DEVIS_ENVOYE, StatutDemande.REFUSEE},
    StatutDemande.DEVIS_ENVOYE: {StatutDemande.PLANIFIEE, StatutDemande.REFUSEE},
    StatutDemande.PLANIFIEE: {StatutDemande.TERMINEE},
    StatutDemande.TERMINEE: set(),
    StatutDemande.REFUSEE: set(),
}

# RG2 : Barème indicatif par type de rénovation (en euros)
BAREME_ESTIMATION: dict[str, Decimal] = {
    TypeRenovation.ISOLATION: Decimal("8500.00"),
    TypeRenovation.CHAUFFAGE: Decimal("12000.00"),
    TypeRenovation.VENTILATION: Decimal("4500.00"),
    TypeRenovation.MENUISERIES: Decimal("6500.00"),
    TypeRenovation.AUTRE: Decimal("3000.00"),
}


def get_allowed_next_statuts(statut_actuel: str) -> list[str]:
    """Retourne la liste des statuts attégnable depuis le canal actuel."""
    return sorted(ALLOWED_TRANSITIONS.get(statut_actuel, set()))


def assert_can_edit_demande(user: User, demande: Demande) -> None:
    """RG4 : Seul l'employé responsable ou un admin peut modifier une demande."""
    if not user.is_admin and demande.employe_id != user.id:
        raise PermissionDeniedError(
            "Vous n'êtes pas autorisé à modifier une demande dont vous n'êtes pas responsable."
        )


@transaction.atomic
def update_demande(
    *,
    user: User,
    demande: Demande,
    description: str | None = None,
    type_renovation: str | None = None,
    nouveau_statut: str | None = None,
    montant_estime: Decimal | None = None,
    nouvel_employe: User | None = None,
) -> Demande:
    """Met à jour une demande en appliquant RG2, RG3,RG4 et US6."""
    assert_can_edit_demande(user, demande)

    if nouvel_employe is not None and nouvel_employe.id != demande.employe_id:
        if not user.is_admin:
            raise PermissionDeniedError("Seul un administrateur peut réassigner une demande.")
        demande.employe = nouvel_employe

    if description is not None:
        if not description.strip():
            raise BusinessRuleError("La description ne peut pas être vide.")
        demande.description = description.strip()

    if type_renovation is not None:
        if type_renovation not in TypeRenovation.values:
            raise BusinessRuleError("Type de rénovation invalide.")
        demande.type_renovation = type_renovation

    if montant_estime is not None:
        if montant_estime < 0:
            raise BusinessRuleError("Le montant estimé ne peut pas être négatif.")
        demande.montant_estime = montant_estime

    if nouveau_statut is not None and nouveau_statut != demande.statut:
        allowed = ALLOWED_TRANSITIONS.get(demande.statut, set())
        if nouveau_statut not in allowed:
            raise InvalidTransitionError(
                f"Transition interdite de '{demande.statut}' vers '{nouveau_statut}'."
            )
        if nouveau_statut == StatutDemande.EN_QUALIFICATION and demande.montant_estime is None:
            demande.montant_estime = BAREME_ESTIMATION.get(
                demande.type_renovation, Decimal("3000.00")
            )
        demande.statut = nouveau_statut
    demande.save()
    return demande

"""Couche services métier EcoRéno — Workflow et barèmes pilotés par la base."""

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
from ecoreno.models import (
    Client,
    Demande,
    StatutDemandeRef,
    TransitionStatut,
    TypeRenovationRef,
    User,
)


def generate_reference() -> str:
    year = now().year
    suffix = uuid.uuid4().hex[:6].upper()
    return f"ECO-{year}-{suffix}"


def get_initial_statut() -> StatutDemandeRef:
    """Retourne le statut initial configuré en base (ex. RECUE)."""
    statut = StatutDemandeRef.objects.filter(est_initial=True, est_actif=True).first()
    if statut is None:
        raise BusinessRuleError("Aucun statut initial actif n'est configuré.")
    return statut


def get_allowed_next_statuts(statut_actuel: StatutDemandeRef) -> list[StatutDemandeRef]:
    """Retourne les statuts atteignables depuis statut_actuel via TransitionStatut."""
    if statut_actuel.est_final:
        return []
    return list(
        StatutDemandeRef.objects.filter(
            transitions_entrantes__statut_source=statut_actuel,
            transitions_entrantes__est_active=True,
            est_actif=True,
        ).order_by("ordre", "libelle")
    )


@transaction.atomic
def create_demande(
    *,
    client: Client,
    employe: User,
    description: str,
    type_renovation: TypeRenovationRef,
    montant_estime: Decimal | None = None,
) -> Demande:
    """Crée une nouvelle demande au statut initial configuré (RG1)."""
    if not type_renovation.est_actif:
        raise BusinessRuleError("Ce type de rénovation n'est plus actif.")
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
        statut=get_initial_statut(),
        montant_estime=montant_estime,
    )


def list_demandes(
    *,
    statut: str | None = None,
    type_renovation: str | None = None,
) -> QuerySet[Demande]:
    """Liste les demandes avec 1 seule requête SQL (anti-N+1) et filtres par code."""
    qs = Demande.objects.select_related("client", "employe", "type_renovation", "statut")
    if statut:
        if not StatutDemandeRef.objects.filter(code=statut).exists():
            raise BusinessRuleError(f"Statut invalide : {statut}")
        qs = qs.filter(statut__code=statut)
    if type_renovation:
        if not TypeRenovationRef.objects.filter(code=type_renovation).exists():
            raise BusinessRuleError(f"Type de rénovation invalide : {type_renovation}")
        qs = qs.filter(type_renovation__code=type_renovation)
    return qs


def get_demande_by_id(demande_id: uuid.UUID) -> Demande:
    demande = (
        Demande.objects.select_related("client", "employe", "type_renovation", "statut")
        .filter(id=demande_id)
        .first()
    )
    if demande is None:
        raise ResourceNotFoundError("Demande introuvable.")
    return demande


def assert_can_edit_demande(user: User, demande: Demande) -> None:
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
    type_renovation: TypeRenovationRef | None = None,
    nouveau_statut: StatutDemandeRef | None = None,
    montant_estime: Decimal | None = None,
    nouvel_employe: User | None = None,
) -> Demande:
    """Met à jour une demande en appliquant les règles dynamiques en base (RG2–RG4, US6)."""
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
        if not type_renovation.est_actif:
            raise BusinessRuleError("Ce type de rénovation n'est plus actif.")
        demande.type_renovation = type_renovation

    if montant_estime is not None:
        if montant_estime < 0:
            raise BusinessRuleError("Le montant estimé ne peut pas être négatif.")
        demande.montant_estime = montant_estime

    if nouveau_statut is not None and nouveau_statut.id != demande.statut_id:
        is_allowed = (
            not demande.statut.est_final
            and TransitionStatut.objects.filter(
                statut_source=demande.statut,
                statut_cible=nouveau_statut,
                est_active=True,
            ).exists()
        )
        if not is_allowed:
            raise InvalidTransitionError(
                f"Transition interdite de '{demande.statut.code}' vers '{nouveau_statut.code}'."
            )
        if nouveau_statut.applique_bareme and demande.montant_estime is None:
            demande.montant_estime = demande.type_renovation.bareme_estimation
        demande.statut = nouveau_statut

    demande.save()
    return demande

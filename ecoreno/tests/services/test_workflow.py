"""Tests métier - Workflow RG3, Barème RG2, Accès RG4 & Réassignation US6 (ecoreno.services)"""

from decimal import Decimal

import pytest

from ecoreno.exceptions import InvalidTransitionError, PermissionDeniedError
from ecoreno.models import Client, StatutDemande, TypeRenovation, User
from ecoreno.services import (
    BAREME_ESTIMATION,
    create_demande,
    get_allowed_next_statuts,
    update_demande,
)


@pytest.mark.django_db
def test_workflow_rg2_applies_default_bareme_on_qualification_and_follows_valid_path() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    client = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )
    demande = create_demande(
        client=client,
        employe=alice,
        description="Isolation combles.",
        type_renovation=TypeRenovation.ISOLATION,
    )

    # RECU -> EN_QUALIFICATION applique le barème RG2 automatiquement
    demande = update_demande(
        user=alice, demande=demande, nouveau_statut=StatutDemande.EN_QUALIFICATION
    )

    assert demande.statut == StatutDemande.EN_QUALIFICATION
    assert demande.montant_estime == BAREME_ESTIMATION[TypeRenovation.ISOLATION]

    # EN_QUALIFICATION -> DEVIS_ENVOYE -> PLANIFIEE -> TERMINEE
    demande = update_demande(
        user=alice,
        demande=demande,
        nouveau_statut=StatutDemande.DEVIS_ENVOYE,
        montant_estime=Decimal("9200.00"),
    )
    demande = update_demande(user=alice, demande=demande, nouveau_statut=StatutDemande.PLANIFIEE)
    demande = update_demande(user=alice, demande=demande, nouveau_statut=StatutDemande.TERMINEE)

    assert demande.statut == StatutDemande.TERMINEE
    assert demande.montant_estime == Decimal("9200.00")
    assert get_allowed_next_statuts(demande.statut) == []


@pytest.mark.django_db
def test_workflow_rg3_rejects_invalid_and_terminal_transitions() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    client = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )
    demande = create_demande(
        client=client,
        employe=alice,
        description="Pompe à chaleur.",
        type_renovation=TypeRenovation.CHAUFFAGE,
    )
    # Impossible de sauter directement RECUE -> PLANIFIEE
    with pytest.raises(InvalidTransitionError):
        update_demande(user=alice, demande=demande, nouveau_statut=StatutDemande.PLANIFIEE)

    # Passage vers état terminal REFUSEE depuis EN_QUALIFICATION
    demande = update_demande(
        user=alice, demande=demande, nouveau_statut=StatutDemande.EN_QUALIFICATION
    )
    demande = update_demande(user=alice, demande=demande, nouveau_statut=StatutDemande.REFUSEE)
    # État terminal REFUSEE bloqué
    with pytest.raises(InvalidTransitionError):
        update_demande(user=alice, demande=demande, nouveau_statut=StatutDemande.DEVIS_ENVOYE)


@pytest.mark.django_db
def test_rg4_and_us6_access_control_and_admin_reassignment() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    bob = User.objects.create_user(
        email="bob@ecoreno.fr", nom="Bob Durand", password="SuperPassword2026!"
    )
    admin = User.objects.create_superuser(
        email="admin@ecoreno.fr", nom="Lead Dev", password="AdminPassword2026!"
    )
    client = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )
    demande = create_demande(
        client=client,
        employe=alice,
        description="VMC double flux.",
        type_renovation=TypeRenovation.VENTILATION,
    )

    # RG4 : Bob ne peut pas modifier la demande d'Alice
    with pytest.raises(PermissionDeniedError):
        update_demande(user=bob, demande=demande, description="Tentative non autorisée")

    # US6 : Alice (employé) ne peut pas réassigner sa demande à Bob
    with pytest.raises(PermissionDeniedError):
        update_demande(user=alice, demande=demande, nouvel_employe=bob)

    # US6 : Admin peut réassigner à Bob
    demande = update_demande(user=admin, demande=demande, nouvel_employe=bob)
    assert demande.employe == bob

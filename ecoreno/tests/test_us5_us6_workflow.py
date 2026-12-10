"""Test TDD - Tranche 4 (US5 & US6) : Workflow RG3, Barème RG2, Accès RG4 & Réassignations"""

from decimal import Decimal

import pytest
from django.test import Client as DjangoTestClient
from rest_framework.test import APIClient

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


@pytest.mark.django_db
def test_api_put_demande_allows_owner_and_blocks_other_employe_with_403() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    bob = User.objects.create_user(
        email="bob@ecoreno.fr", nom="Bob Durand", password="SuperPassword2026!"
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

    api_client = APIClient()

    # RG4 : Bob -> 403 FORBIDDEN
    api_client.force_authenticate(user=bob)
    forbidden_resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": StatutDemande.EN_QUALIFICATION},
        format="json",
    )
    assert forbidden_resp.status_code == 403
    assert forbidden_resp.data["code"] == "FORBIDDEN"

    # US5 : Alice (responsable) -> 200 OK + barème RG2 appliqué
    api_client.force_authenticate(user=alice)
    ok_resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": StatutDemande.EN_QUALIFICATION},
        format="json",
    )

    assert ok_resp.status_code == 200
    assert ok_resp.data["statut"] == StatutDemande.EN_QUALIFICATION
    assert Decimal(ok_resp.data["montantEstime"]) == BAREME_ESTIMATION[TypeRenovation.ISOLATION]


@pytest.mark.django_db
def test_api_put_demande_invalid_transition_returns_400() -> None:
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
    api_client = APIClient()
    api_client.force_authenticate(user=alice)

    resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": StatutDemande.TERMINEE},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "INVALID_TRANSITION"


@pytest.mark.django_db
def test_api_put_demande_admin_can_reassign_employe() -> None:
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
        description="VMC.",
        type_renovation=TypeRenovation.VENTILATION,
    )
    api_client = APIClient()
    api_client.force_authenticate(user=admin)

    resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"employeId": str(bob.id)},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["employeId"] == str(bob.id)


@pytest.mark.django_db
def test_web_demande_detail_post_updates_status_for_owner_and_returns_403_for_other() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    bob = User.objects.create_user(
        email="bob@ecoreno.fr", nom="Bob Durand", password="SuperPassword2026!"
    )
    client_obj = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )
    demande = create_demande(
        client=client_obj,
        employe=alice,
        description="Isolation combles.",
        type_renovation=TypeRenovation.ISOLATION,
    )
    # Bob tente un POST direct -> 403 serveur (RG4)
    bob_client = DjangoTestClient()
    bob_client.force_login(bob)
    forbidden = bob_client.post(
        f"/demandes/{demande.id}/",
        {"statut": StatutDemande.EN_QUALIFICATION, "description": "Hack"},
    )
    assert forbidden.status_code == 403

    # Alice (responsable) met à jour -> 302 + statut EN_QUALIFICATION + barème RG2
    alice_client = DjangoTestClient()
    alice_client.force_login(alice)
    ok = alice_client.post(
        f"/demandes/{demande.id}/",
        {"statut": StatutDemande.EN_QUALIFICATION, "description": "Isolation combles 80m2"},
    )
    assert ok.status_code == 302
    demande.refresh_from_db()
    assert demande.statut == StatutDemande.EN_QUALIFICATION
    assert demande.montant_estime == BAREME_ESTIMATION[TypeRenovation.ISOLATION]


@pytest.mark.django_db
def test_web_demande_detail_post_allows_admin_reassignment() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    bob = User.objects.create_user(
        email="bob@ecoreno.fr", nom="Bob Durand", password="SuperPassword2026!"
    )
    admin = User.objects.create_superuser(
        email="admin@ecoreno.fr", nom="Lead Dev", password="AdminPassword2026!"
    )
    client_obj = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )
    demande = create_demande(
        client=client_obj,
        employe=alice,
        description="VMC.",
        type_renovation=TypeRenovation.VENTILATION,
    )

    admin_client = DjangoTestClient()
    admin_client.force_login(admin)
    resp = admin_client.post(
        f"/demandes/{demande.id}/",
        {
            "statut": demande.statut,
            "description": demande.description,
            "employe": str(bob.id),
        },
    )
    assert resp.status_code == 302
    demande.refresh_from_db()
    assert demande.employe == bob

"""Tests API - Endpoints Demandes (ecoreno.api)"""

import uuid
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from ecoreno.models import Client, StatutDemande, TypeRenovation, User
from ecoreno.services import BAREME_ESTIMATION, create_demande


@pytest.mark.django_db
def test_api_create_demande_returns_201_with_authentificated_employe() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        nom="Jean Dupont",
        email="jean.dupont@example.com",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    response = api_client.post(
        "/api/demandes",
        {
            "clientId": str(client.id),
            "description": "Remplacement fenêtres double vitrage.",
            "type": TypeRenovation.MENUISERIES,
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["statut"] == StatutDemande.RECUE
    assert response.data["type"] == TypeRenovation.MENUISERIES
    assert response.data["clientId"] == str(client.id)
    assert response.data["employeId"] == str(employe.id)


@pytest.mark.django_db
def test_api_list_demandes_supports_statut_and_type_filters() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    create_demande(
        client=client,
        employe=employe,
        description="Isolation combles.",
        type_renovation=TypeRenovation.ISOLATION,
    )
    create_demande(
        client=client,
        employe=employe,
        description="Chauffage PAC.",
        type_renovation=TypeRenovation.CHAUFFAGE,
    )

    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    response = api_client.get("/api/demandes?statut=RECUE&type=ISOLATION")

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["type"] == TypeRenovation.ISOLATION
    assert response.data[0]["clientNom"] == "Alice Martin"


@pytest.mark.django_db
def test_api_list_demandes_invalid_filter_returns_400_dat_format() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    response = api_client.get("/api/demandes?statut=INVALIDE")

    assert response.status_code == 400
    assert response.data["code"] == "BUSINESS_RULE_VIOLATION"
    assert "message" in response.data


@pytest.mark.django_db
def test_api_get_demande_detail_returns_200_or_404() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    demande = create_demande(
        client=client,
        employe=employe,
        description="Menuiseries salon.",
        type_renovation=TypeRenovation.MENUISERIES,
    )

    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    ok_resp = api_client.get(f"/api/demandes/{demande.id}")
    assert ok_resp.status_code == 200
    assert ok_resp.data["id"] == str(demande.id)

    not_found_resp = api_client.get(f"/api/demandes/{uuid.uuid4()}")
    assert not_found_resp.status_code == 404
    assert not_found_resp.data["code"] == "NOT_FOUND"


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

"""Tests TDD - Tranche 4 (US5 & US6) : Workflow RG3, Barème RG2, Accès RG4 & Réassignation."""

from decimal import Decimal

import pytest
from django.test import Client as DjangoTestClient
from rest_framework.test import APIClient

from ecoreno.exceptions import InvalidTransitionError, PermissionDeniedError
from ecoreno.models import Client, StatutDemandeRef, TypeRenovationRef, User
from ecoreno.services import create_demande, get_allowed_next_statuts, update_demande


@pytest.mark.django_db
def test_workflow_rg2_applies_default_bareme_on_qualification_and_follows_valid_path(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, statuts_map = refs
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
        type_renovation=types_map["ISOLATION"],
    )

    # RECUE -> EN_QUALIFICATION applique le barème RG2 depuis TypeRenovationRef
    demande = update_demande(
        user=alice, demande=demande, nouveau_statut=statuts_map["EN_QUALIFICATION"]
    )
    assert demande.statut == statuts_map["EN_QUALIFICATION"]
    assert demande.montant_estime == types_map["ISOLATION"].bareme_estimation

    # EN_QUALIFICATION -> DEVIS_ENVOYE -> PLANIFIEE -> TERMINEE
    demande = update_demande(
        user=alice,
        demande=demande,
        nouveau_statut=statuts_map["DEVIS_ENVOYE"],
        montant_estime=Decimal("9200.00"),
    )
    demande = update_demande(user=alice, demande=demande, nouveau_statut=statuts_map["PLANIFIEE"])
    demande = update_demande(user=alice, demande=demande, nouveau_statut=statuts_map["TERMINEE"])

    assert demande.statut == statuts_map["TERMINEE"]
    assert demande.montant_estime == Decimal("9200.00")
    assert get_allowed_next_statuts(demande.statut) == []


@pytest.mark.django_db
def test_workflow_rg3_rejects_invalid_and_terminal_transitions(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, statuts_map = refs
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
        type_renovation=types_map["CHAUFFAGE"],
    )

    with pytest.raises(InvalidTransitionError):
        update_demande(user=alice, demande=demande, nouveau_statut=statuts_map["PLANIFIEE"])

    demande = update_demande(
        user=alice, demande=demande, nouveau_statut=statuts_map["EN_QUALIFICATION"]
    )
    demande = update_demande(user=alice, demande=demande, nouveau_statut=statuts_map["REFUSEE"])

    with pytest.raises(InvalidTransitionError):
        update_demande(user=alice, demande=demande, nouveau_statut=statuts_map["DEVIS_ENVOYE"])


@pytest.mark.django_db
def test_rg4_and_us6_access_control_and_admin_reassignment(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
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
        type_renovation=types_map["VENTILATION"],
    )

    with pytest.raises(PermissionDeniedError):
        update_demande(user=bob, demande=demande, description="Tentative non autorisée")

    with pytest.raises(PermissionDeniedError):
        update_demande(user=alice, demande=demande, nouvel_employe=bob)

    demande = update_demande(user=admin, demande=demande, nouvel_employe=bob)
    assert demande.employe == bob


@pytest.mark.django_db
def test_api_put_demande_allows_owner_and_blocks_other_employe_with_403(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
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
        type_renovation=types_map["ISOLATION"],
    )

    api_client = APIClient()

    api_client.force_authenticate(user=bob)
    forbidden_resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": "EN_QUALIFICATION"},
        format="json",
    )
    assert forbidden_resp.status_code == 403
    assert forbidden_resp.data["code"] == "FORBIDDEN"

    api_client.force_authenticate(user=alice)
    ok_resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": "EN_QUALIFICATION"},
        format="json",
    )

    assert ok_resp.status_code == 200
    assert ok_resp.data["statut"] == "EN_QUALIFICATION"
    assert Decimal(ok_resp.data["montantEstime"]) == types_map["ISOLATION"].bareme_estimation


@pytest.mark.django_db
def test_api_put_demande_invalid_transition_returns_400(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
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
        type_renovation=types_map["ISOLATION"],
    )
    api_client = APIClient()
    api_client.force_authenticate(user=alice)

    resp = api_client.put(
        f"/api/demandes/{demande.id}",
        {"statut": "TERMINEE"},
        format="json",
    )
    assert resp.status_code == 400
    assert resp.data["code"] == "INVALID_TRANSITION"


@pytest.mark.django_db
def test_api_put_demande_admin_can_reassign_employe(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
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
        type_renovation=types_map["VENTILATION"],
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
def test_web_demande_detail_post_updates_status_for_owner_and_returns_403_for_other(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, statuts_map = refs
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
        type_renovation=types_map["ISOLATION"],
    )
    bob_client = DjangoTestClient()
    bob_client.force_login(bob)
    forbidden = bob_client.post(
        f"/demandes/{demande.id}/",
        {"statut": "EN_QUALIFICATION", "description": "Hack"},
    )
    assert forbidden.status_code == 403

    alice_client = DjangoTestClient()
    alice_client.force_login(alice)
    ok = alice_client.post(
        f"/demandes/{demande.id}/",
        {"statut": "EN_QUALIFICATION", "description": "Isolation combles 80m2"},
    )
    assert ok.status_code == 302
    demande.refresh_from_db()
    assert demande.statut == statuts_map["EN_QUALIFICATION"]
    assert demande.montant_estime == types_map["ISOLATION"].bareme_estimation


@pytest.mark.django_db
def test_web_demande_detail_post_allows_admin_reassignment(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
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
        type_renovation=types_map["VENTILATION"],
    )

    admin_client = DjangoTestClient()
    admin_client.force_login(admin)
    resp = admin_client.post(
        f"/demandes/{demande.id}/",
        {
            "statut": demande.statut.code,
            "description": demande.description,
            "employe": str(bob.id),
        },
    )
    assert resp.status_code == 302
    demande.refresh_from_db()
    assert demande.employe == bob

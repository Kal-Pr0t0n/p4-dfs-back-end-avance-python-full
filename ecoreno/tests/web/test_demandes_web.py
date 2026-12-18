"""Tests Web - Vues Demandes (ecoreno.web)"""

import uuid

import pytest
from django.test import Client as DjangoTestClient

from ecoreno.models import Client, Demande, StatutDemande, TypeRenovation, User
from ecoreno.services import BAREME_ESTIMATION, create_demande


@pytest.mark.django_db
def test_web_create_demande_creates_record_and_redirects() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client_obj = Client.objects.create(
        nom="Jean Dupont",
        email="jean.dupont@example.com",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    web_client = DjangoTestClient()
    web_client.force_login(employe)

    response = web_client.post(
        "/demandes/nouvelle/",
        {
            "client": str(client_obj.id),
            "type_renovation": TypeRenovation.ISOLATION,
            "description": "Isolation murs par l'extérieur.",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == "/demandes/"
    assert Demande.objects.filter(client=client_obj, employe=employe).count() == 1


@pytest.mark.django_db
def test_web_demande_list_displays_and_filters_demandes() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client_obj = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    d1 = create_demande(
        client=client_obj,
        employe=employe,
        description="Isolation combles.",
        type_renovation=TypeRenovation.ISOLATION,
    )
    d2 = create_demande(
        client=client_obj,
        employe=employe,
        description="Chauffage PAC.",
        type_renovation=TypeRenovation.CHAUFFAGE,
    )
    web_client = DjangoTestClient()
    web_client.force_login(employe)

    response = web_client.get("/demandes/?type=ISOLATION")
    body = response.content.decode("utf-8")

    assert response.status_code == 200
    assert d1.reference in body
    assert d2.reference not in body


@pytest.mark.django_db
def test_web_demande_detail_displays_info_or_404() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client_obj = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    demande = create_demande(
        client=client_obj,
        employe=employe,
        description="Remplacement VMC double flux.",
        type_renovation=TypeRenovation.VENTILATION,
    )
    web_client = DjangoTestClient()
    web_client.force_login(employe)

    ok_resp = web_client.get(f"/demandes/{demande.id}/")
    assert ok_resp.status_code == 200
    assert demande.reference in ok_resp.content.decode("utf-8")
    assert "Remplacement VMC double flux." in ok_resp.content.decode("utf-8")

    not_found_resp = web_client.get(f"/demandes/{uuid.uuid4()}/")
    assert not_found_resp.status_code == 404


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

"""Tests TDD - Tranche 2 (US2) : Modèles Client/Demande et service create_demande."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.test import Client as DjangoTestClient
from rest_framework.test import APIClient

from ecoreno.exceptions import BusinessRuleError
from ecoreno.models import Client, Demande, StatutDemandeRef, TypeRenovationRef, User
from ecoreno.services import create_demande


@pytest.mark.django_db
def test_create_demandes_links_client_and_employe_with_recue_status(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, statuts_map = refs
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="jean@example.com",
        nom="Jean Dupont",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    demande = create_demande(
        client=client,
        employe=employe,
        description="Isolation des combles perdus (80 m²).",
        type_renovation=types_map["ISOLATION"],
    )
    assert demande.client == client
    assert demande.employe == employe
    assert demande.statut == statuts_map["RECUE"]
    assert demande.reference.startswith("ECO-")
    assert demande.montant_estime is None


@pytest.mark.django_db
def test_create_demande_rejects_empty_description_and_negative_amount(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="jean@example.com",
        nom="Jean Dupont",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    with pytest.raises(BusinessRuleError):
        create_demande(
            client=client,
            employe=employe,
            description="   ",
            type_renovation=types_map["CHAUFFAGE"],
        )
    with pytest.raises(BusinessRuleError):
        create_demande(
            client=client,
            employe=employe,
            description="Remplacement chaudière gaz par PAC.",
            type_renovation=types_map["CHAUFFAGE"],
            montant_estime=Decimal("-100.00"),
        )


@pytest.mark.django_db
def test_api_client_requires_authentification() -> None:
    api_client = APIClient()
    response = api_client.get("/api/clients")

    assert response.status_code == 401
    assert response.data["code"] == "UNAUTHORIZED"


@pytest.mark.django_db
def test_api_client_create_and_list_client() -> None:
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    create_resp = api_client.post(
        "/api/clients",
        {
            "nom": "Claire Bernard",
            "email": "claire.bernard@example.com",
            "telephone": "0611223344",
            "adresseLogement": "5 avenue Jean Jaurès, 45100 Orléans",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    assert create_resp.data["nom"] == "Claire Bernard"

    list_resp = api_client.get("/api/clients")
    assert list_resp.status_code == 200
    assert len(list_resp.data) == 1


@pytest.mark.django_db
def test_api_create_demande_returns_201_with_authentificated_employe(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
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
            "type": "MENUISERIES",
        },
        format="json",
    )

    assert response.status_code == 201
    assert response.data["statut"] == "RECUE"
    assert response.data["type"] == "MENUISERIES"
    assert response.data["clientId"] == str(client.id)
    assert response.data["employeId"] == str(employe.id)


@pytest.mark.django_db
def test_web_create_demande_creates_record_and_redirects(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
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
            "type_renovation": str(types_map["ISOLATION"].id),
            "description": "Isolation murs par l'extérieur.",
        },
    )

    assert response.status_code == 302
    assert response["Location"] == "/demandes/"
    assert Demande.objects.filter(client=client_obj, employe=employe).count() == 1


@pytest.mark.django_db
def test_seed_demo_command_is_idempotent() -> None:
    call_command("seed_demo")
    users_count = User.objects.count()
    clients_count = Client.objects.count()
    demandes_count = Demande.objects.count()
    types_count = TypeRenovationRef.objects.count()
    statuts_count = StatutDemandeRef.objects.count()

    # Relancer une 2e fois ne doit créer aucun doublon
    call_command("seed_demo")

    assert users_count >= 3
    assert clients_count >= 3
    assert demandes_count >= 5
    assert types_count >= 5
    assert statuts_count >= 6
    assert User.objects.count() == users_count
    assert Client.objects.count() == clients_count
    assert Demande.objects.count() == demandes_count
    assert TypeRenovationRef.objects.count() == types_count
    assert StatutDemandeRef.objects.count() == statuts_count

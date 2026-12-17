"""Tests TDD - Tranche 3 (US3 & US4) : Liste, filtres, anti-N+1 et détails."""

import uuid
from typing import Any

import pytest
from django.test import Client as DjangoTestClient
from rest_framework.test import APIClient

from ecoreno.exceptions import BusinessRuleError, ResourceNotFoundError
from ecoreno.models import Client, Demande, StatutDemandeRef, TypeRenovationRef, User
from ecoreno.services import create_demande, get_demande_by_id, list_demandes


@pytest.mark.django_db
def test_list_demandes_filters_by_statut_and_type_without_n_plus_1(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
    django_assert_num_queries: Any,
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
    d1 = create_demande(
        client=client,
        employe=employe,
        description="Isolation combles.",
        type_renovation=types_map["ISOLATION"],
    )
    d2 = create_demande(
        client=client,
        employe=employe,
        description="Pompe à chaleur.",
        type_renovation=types_map["CHAUFFAGE"],
    )
    Demande.objects.filter(id=d2.id).update(statut=statuts_map["EN_QUALIFICATION"])

    # 2 vérifications EXISTS sur les référentiels + 1 SELECT JOIN constant (0 N+1)
    with django_assert_num_queries(3):
        demandes = list(list_demandes(statut="RECUE", type_renovation="ISOLATION"))
        noms = [
            (d.client.nom, d.employe.nom, d.type_renovation.libelle, d.statut.libelle)
            for d in demandes
        ]

    assert len(demandes) == 1
    assert demandes[0].id == d1.id
    assert noms == [("Jean Dupont", "Alice Martin", "Isolation", "Reçue")]


@pytest.mark.django_db
def test_list_demandes_rejects_invalid_filter_values(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    with pytest.raises(BusinessRuleError):
        list_demandes(statut="INCONNU")

    with pytest.raises(BusinessRuleError):
        list_demandes(type_renovation="TOITURE_INVALIDE")


@pytest.mark.django_db
def test_get_demande_by_id_returns_demande_or_raises_not_found(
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
    created = create_demande(
        client=client,
        employe=employe,
        description="Ventilation VMC.",
        type_renovation=types_map["VENTILATION"],
    )

    found = get_demande_by_id(created.id)
    assert found.id == created.id

    with pytest.raises(ResourceNotFoundError):
        get_demande_by_id(uuid.uuid4())


@pytest.mark.django_db
def test_api_list_demandes_supports_statut_and_type_filters(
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
    create_demande(
        client=client,
        employe=employe,
        description="Isolation combles.",
        type_renovation=types_map["ISOLATION"],
    )
    create_demande(
        client=client,
        employe=employe,
        description="Chauffage PAC.",
        type_renovation=types_map["CHAUFFAGE"],
    )

    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    response = api_client.get("/api/demandes?statut=RECUE&type=ISOLATION")

    assert response.status_code == 200
    assert len(response.data) == 1
    assert response.data[0]["type"] == "ISOLATION"
    assert response.data[0]["clientNom"] == "Jean Dupont"


@pytest.mark.django_db
def test_api_list_demandes_invalid_filter_returns_400_dat_format(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    api_client = APIClient()
    api_client.force_authenticate(user=employe)

    response = api_client.get("/api/demandes?statut=INVALIDE")

    assert response.status_code == 400
    assert response.data["code"] == "BUSINESS_RULE_VIOLATION"
    assert "message" in response.data


@pytest.mark.django_db
def test_api_get_demande_detail_returns_200_or_404(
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
    demande = create_demande(
        client=client,
        employe=employe,
        description="Menuiseries salon.",
        type_renovation=types_map["MENUISERIES"],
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
def test_web_demande_list_displays_and_filters_demandes(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    client_obj = Client.objects.create(
        email="jean@example.com",
        nom="Jean Dupont",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    d1 = create_demande(
        client=client_obj,
        employe=employe,
        description="Isolation combles.",
        type_renovation=types_map["ISOLATION"],
    )
    d2 = create_demande(
        client=client_obj,
        employe=employe,
        description="Chauffage PAC.",
        type_renovation=types_map["CHAUFFAGE"],
    )
    web_client = DjangoTestClient()
    web_client.force_login(employe)

    response = web_client.get("/demandes/?type=ISOLATION")
    body = response.content.decode("utf-8")

    assert response.status_code == 200
    assert d1.reference in body
    assert d2.reference not in body


@pytest.mark.django_db
def test_web_demande_detail_displays_info_or_404(
    refs: tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]],
) -> None:
    types_map, _ = refs
    employe = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="monSuperPassword1234!"
    )
    client_obj = Client.objects.create(
        email="jean@example.com",
        nom="Jean Dupont",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    demande = create_demande(
        client=client_obj,
        employe=employe,
        description="Remplacement VMC double flux.",
        type_renovation=types_map["VENTILATION"],
    )
    web_client = DjangoTestClient()
    web_client.force_login(employe)

    ok_resp = web_client.get(f"/demandes/{demande.id}/")
    assert ok_resp.status_code == 200
    assert demande.reference in ok_resp.content.decode("utf-8")
    assert "Remplacement VMC double flux." in ok_resp.content.decode("utf-8")

    not_found_resp = web_client.get(f"/demandes/{uuid.uuid4()}/")
    assert not_found_resp.status_code == 404

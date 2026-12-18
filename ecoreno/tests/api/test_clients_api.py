"""Tests API - Endpoints Clients (ecoreno.api)"""

import pytest
from rest_framework.test import APIClient

from ecoreno.models import User


@pytest.mark.django_db
def test_api_client_requires_authentification() -> None:
    api_client = APIClient()
    response = api_client.get("/api/clients")

    assert response.status_code == 401
    assert response.data["code"] == "UNAUTHORIZED"


@pytest.mark.django_db
def test_api_client_create_and_list_client() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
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

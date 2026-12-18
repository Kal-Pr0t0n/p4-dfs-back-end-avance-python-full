"""Tests API - Authentification JWT (ecoreno.api)"""

import pytest
from rest_framework.test import APIClient

from ecoreno.models import User


@pytest.mark.django_db
def test_api_login_success_return_jwt_token() -> None:
    User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = APIClient()

    response = client.post(
        "/api/auth/login",
        {"email": "ducon.jay-paye@ecoreno.fr", "motDePasse": "monSuperPassword1234!"},
        format="json",
    )

    assert response.status_code == 200
    assert "token" in response.data
    assert isinstance(response.data["token"], str)
    assert len(response.data["token"]) > 20


@pytest.mark.django_db
def test_api_login_invalid_credentials_return_401_dat_format() -> None:
    User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = APIClient()

    response = client.post(
        "/api/auth/login",
        {"email": "ducon.jay-paye@ecoreno.fr", "motDePasse": "MauvaisMotDePasse!"},
        format="json",
    )

    assert response.status_code == 401
    assert response.data["code"] == "UNAUTHORIZED"
    assert "message" in response.data

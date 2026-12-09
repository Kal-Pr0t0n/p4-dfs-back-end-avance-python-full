"""Tests TDD - Tranche1 (US1): Authentification et modèle Utilisateur"""

import pytest
from django.test import Client as DjangoTestClient
from rest_framework.test import APIClient

from ecoreno.models import RoleUtilisateur, User


@pytest.mark.django_db
def test_create_employe_hash_password_and_sets_default_role() -> None:
    user = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )

    assert user.email == "ducon.jay-paye@ecoreno.fr"
    assert user.nom == "Jay-Payé DUCON"
    assert user.role == RoleUtilisateur.EMPLOYE
    assert user.is_admin is False
    assert user.password != "monSuperPassword1234!"
    assert user.check_password("monSuperPassword1234!") is True


@pytest.mark.django_db
def test_create_superuser_sets_admin_role() -> None:
    admin = User.objects.create_superuser(
        email="admin@ecoreno.fr",
        nom="Fabrice MAILLOT",
        password="AdminPassword2026!",
    )

    assert admin.role == RoleUtilisateur.ADMIN
    assert admin.is_admin is True
    assert admin.is_staff is True
    assert admin.is_superuser is True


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


@pytest.mark.django_db
def test_web_login_page_renders_form() -> None:
    client = DjangoTestClient()
    response = client.get("/login/")

    assert response.status_code == 200
    assert b"csrfmiddlewaretoken" in response.content
    assert b'name="email"' in response.content
    assert b'name="password"' in response.content


@pytest.mark.django_db
def tesst_web_login_success_redirect_authentificated_user() -> None:
    User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = DjangoTestClient()
    response = client.post(
        "/login/",
        {"email": "ducon.jay-paye@ecoreno.fr", "password": "monSuperPassword1234!"},
    )

    assert response.status_code == 302
    assert response["Location"] == "/demandes/"


@pytest.mark.django_db
def test_web_login_invalid_credentials_shows_error() -> None:
    client = DjangoTestClient()
    response = client.post(
        "/login/",
        {"email": "alice@ecoreno.fr", "password": "wrong"},
    )
    assert response.status_code == 200
    assert "Identifiants invalides" in response.content.decode("utf-8")

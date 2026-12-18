"""Tests Web - Authentification (ecoreno.web)"""

import pytest
from django.test import Client as DjangoTestClient

from ecoreno.models import User


@pytest.mark.django_db
def test_web_login_page_renders_form() -> None:
    client = DjangoTestClient()
    response = client.get("/login/")

    assert response.status_code == 200
    assert b"csrfmiddlewaretoken" in response.content
    assert b'name="email"' in response.content
    assert b'name="password"' in response.content


@pytest.mark.django_db
def test_web_login_success_redirect_authentificated_user() -> None:
    # Note : renommer en test_... pour que pytest exécute ce test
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

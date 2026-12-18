"""Tests - Commande de management seed_demo"""

import pytest
from django.core.management import call_command

from ecoreno.models import Client, Demande, User


@pytest.mark.django_db
def test_seed_demo_command_is_idempotent() -> None:
    call_command("seed_demo")
    users_count = User.objects.count()
    clients_count = Client.objects.count()
    demandes_count = Demande.objects.count()

    # Relancer une 2e fois ne doit créer aucun doublon
    call_command("seed_demo")

    assert users_count >= 3
    assert clients_count >= 3
    assert demandes_count >= 5
    assert User.objects.count() == users_count
    assert Client.objects.count() == clients_count
    assert Demande.objects.count() == demandes_count

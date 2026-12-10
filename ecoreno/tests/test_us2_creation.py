"""Test TDD - Tranche 2 (US2) : Modèles Clients/Demandeset service create demande."""

from decimal import Decimal

import pytest

from ecoreno.exceptions import BusinessRuleError
from ecoreno.models import Client, StatutDemande, TypeRenovation, User
from ecoreno.services import create_demande


@pytest.mark.django_db
def test_create_demandes_links_client_and_employe_with_recue_status() -> None:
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
        description="Isolation des combles perdus (80 m²).",
        type_renovation=TypeRenovation.ISOLATION,
    )
    assert demande.client == client
    assert demande.employe == employe
    assert demande.statut == StatutDemande.RECUE
    assert demande.reference.startswith("ECO-")
    assert demande.montant_estime is None


@pytest.mark.django_db
def test_create_demande_rejects_empty_description_and_negative_amount() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    with pytest.raises(BusinessRuleError):
        create_demande(
            client=client,
            employe=employe,
            description="   ",
            type_renovation=TypeRenovation.CHAUFFAGE,
        )
    with pytest.raises(BusinessRuleError):
        create_demande(
            client=client,
            employe=employe,
            description="Remplacement chaudière gaz par PAC.",
            type_renovation=TypeRenovation.CHAUFFAGE,
            montant_estime=Decimal("-100.00"),
        )

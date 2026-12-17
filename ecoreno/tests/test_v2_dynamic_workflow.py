"""Tests V2 — Workflow et référentiels 100 % pilotés par la base de données."""

from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from ecoreno.models import (
    Client,
    StatutDemandeRef,
    TransitionStatut,
    TypeRenovationRef,
    User,
)
from ecoreno.services import create_demande, update_demande


@pytest.mark.django_db
def test_new_type_and_status_added_in_db_work_via_service_and_api_without_code_change() -> None:
    alice = User.objects.create_user(
        email="alice@ecoreno.fr", nom="Alice Martin", password="SuperPassword2026!"
    )
    client = Client.objects.create(
        nom="Jean Dupont", email="jean@example.com", adresse_logement="12 rue des Lilas"
    )

    # Ajout 100 % dynamique en base (zéro modification de code)
    statut_initial = StatutDemandeRef.objects.create(
        code="RECUE", libelle="Reçue", icone="●", est_initial=True, ordre=1
    )
    statut_aides = StatutDemandeRef.objects.create(
        code="ATTENTE_AIDES",
        libelle="En attente MaPrimeRénov'",
        icone="⏳",
        applique_bareme=True,
        ordre=2,
    )
    TransitionStatut.objects.create(statut_source=statut_initial, statut_cible=statut_aides)
    type_pv = TypeRenovationRef.objects.create(
        code="PHOTOVOLTAIQUE",
        libelle="Panneaux photovoltaïques",
        bareme_estimation=Decimal("15000.00"),
    )

    # 1. Vérification via la couche service
    demande = create_demande(
        client=client,
        employe=alice,
        description="Pose 6 kWc en toiture.",
        type_renovation=type_pv,
    )
    demande = update_demande(user=alice, demande=demande, nouveau_statut=statut_aides)
    assert demande.statut.code == "ATTENTE_AIDES"
    assert demande.montant_estime == Decimal("15000.00")

    # 2. Vérification via l'API REST (POST + PUT avec les nouveaux codes dynamiques)
    api_client = APIClient()
    api_client.force_authenticate(user=alice)
    create_resp = api_client.post(
        "/api/demandes",
        {
            "clientId": str(client.id),
            "type": "PHOTOVOLTAIQUE",
            "description": "Panneaux solaires autoconsommation.",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    assert create_resp.data["type"] == "PHOTOVOLTAIQUE"
    assert create_resp.data["statut"] == "RECUE"

    demande_id = create_resp.data["id"]
    put_resp = api_client.put(
        f"/api/demandes/{demande_id}",
        {"statut": "ATTENTE_AIDES"},
        format="json",
    )
    assert put_resp.status_code == 200
    assert put_resp.data["statut"] == "ATTENTE_AIDES"
    assert Decimal(put_resp.data["montantEstime"]) == Decimal("15000.00")

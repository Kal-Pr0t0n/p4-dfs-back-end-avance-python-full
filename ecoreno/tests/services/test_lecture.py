"""Tests métier - Liste, filtres, anti-N+1 et détail (ecoreno.services)"""

import uuid
from typing import Any

import pytest

from ecoreno.exceptions import BusinessRuleError, ResourceNotFoundError
from ecoreno.models import Client, Demande, StatutDemande, TypeRenovation, User
from ecoreno.services import create_demande, get_demande_by_id, list_demandes


@pytest.mark.django_db
def test_list_demandes_filters_by_statut_and_type_without_n_plus_1(
    django_assert_num_queries: Any,
) -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    d1 = create_demande(
        client=client,
        employe=employe,
        description="Isolation combles.",
        type_renovation=TypeRenovation.ISOLATION,
    )
    d2 = create_demande(
        client=client,
        employe=employe,
        description="Pompe à chaleur.",
        type_renovation=TypeRenovation.CHAUFFAGE,
    )
    Demande.objects.filter(id=d2.id).update(statut=StatutDemande.EN_QUALIFICATION)

    with django_assert_num_queries(1):
        demandes = list(
            list_demandes(statut=StatutDemande.RECUE, type_renovation=TypeRenovation.ISOLATION)
        )
        noms = [(d.client.nom, d.employe.nom) for d in demandes]

    assert len(demandes) == 1
    assert demandes[0].id == d1.id
    assert noms == [("Alice Martin", "Jay-Payé DUCON")]


@pytest.mark.django_db
def test_list_demandes_rejects_invalid_filter_values() -> None:
    with pytest.raises(BusinessRuleError):
        list_demandes(statut="INCONNU")

    with pytest.raises(BusinessRuleError):
        list_demandes(type_renovation="TOITURE_INVALIDE")


@pytest.mark.django_db
def test_get_demande_by_id_returns_demande_or_raises_not_found() -> None:
    employe = User.objects.create_user(
        email="ducon.jay-paye@ecoreno.fr", nom="Jay-Payé DUCON", password="monSuperPassword1234!"
    )
    client = Client.objects.create(
        email="alice@ecoreno.fr",
        nom="Alice Martin",
        telephone="0601020304",
        adresse_logement="12 rue des Lilas, 45000 Orléans",
    )
    created = create_demande(
        client=client,
        employe=employe,
        description="Ventilation VMC.",
        type_renovation=TypeRenovation.VENTILATION,
    )

    found = get_demande_by_id(created.id)
    assert found.id == created.id

    with pytest.raises(ResourceNotFoundError):
        get_demande_by_id(uuid.uuid4())

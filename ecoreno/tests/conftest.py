"""Fixtures partagées pour les tests EcoRéno (référentiels dynamiques)."""

import pytest

from ecoreno.management.commands.seed_demo import seed_referentiels
from ecoreno.models import StatutDemandeRef, TypeRenovationRef


@pytest.fixture
def refs(
    db: None,
) -> tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]]:
    """Charge les référentiels par défaut (types, statuts, transitions) pour un test."""
    return seed_referentiels()

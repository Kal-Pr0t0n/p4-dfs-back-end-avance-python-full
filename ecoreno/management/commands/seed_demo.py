"""Commande Django idempotente pour charger des données de démonstration EcoRéno."""

from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand

from ecoreno.models import (
    Client,
    Demande,
    RoleUtilisateur,
    StatutDemande,
    TypeRenovation,
    User,
)


class Command(BaseCommand):
    """Charge des utilisateurs, clients et demandes de démonstration sans doublons."""

    help = "Charge les données de démonstration EcoRéno (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        # 1. Utilisateurs (1 Admin + 2 Employés)
        admin, created = User.objects.get_or_create(
            email="admin@ecoreno.fr",
            defaults={
                "nom": "Lead Dev EcoRéno",
                "role": RoleUtilisateur.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin.set_password("AdminEcoReno2026!")  # noqa: S106 (compte de démo local)
            admin.save()

        alice, created = User.objects.get_or_create(
            email="alice@ecoreno.fr",
            defaults={"nom": "Alice Martin", "role": RoleUtilisateur.EMPLOYE},
        )
        if created:
            alice.set_password("EmployeEcoReno2026!")  # noqa: S106 (compte de démo local)
            alice.save()

        bob, created = User.objects.get_or_create(
            email="bob@ecoreno.fr",
            defaults={"nom": "Bob Durand", "role": RoleUtilisateur.EMPLOYE},
        )
        if created:
            bob.set_password("EmployeEcoReno2026!")  # noqa: S106 (compte de démo local)
            bob.save()

        # 2. Clients
        client_dupont, _ = Client.objects.get_or_create(
            email="jean.dupont@example.com",
            defaults={
                "nom": "Jean Dupont",
                "telephone": "0601020304",
                "adresse_logement": "12 rue des Lilas, 45000 Orléans",
            },
        )
        client_bernard, _ = Client.objects.get_or_create(
            email="claire.bernard@example.com",
            defaults={
                "nom": "Claire Bernard",
                "telephone": "0611223344",
                "adresse_logement": "5 avenue Jean Jaurès, 45100 Orléans",
            },
        )
        client_moreau, _ = Client.objects.get_or_create(
            email="paul.moreau@example.com",
            defaults={
                "nom": "Paul Moreau",
                "telephone": "0655667788",
                "adresse_logement": "28 rue de Bourgogne, 45000 Orléans",
            },
        )

        # 3. Demandes (5 statuts variés identifiés par référence unique)
        demandes_demo = [
            {
                "reference": "ECO-DEMO-001",
                "client": client_dupont,
                "employe": alice,
                "type_renovation": TypeRenovation.ISOLATION,
                "statut": StatutDemande.RECUE,
                "montant_estime": None,
                "description": "Isolation thermique des combles perdus (85 m²).",
            },
            {
                "reference": "ECO-DEMO-002",
                "client": client_bernard,
                "employe": alice,
                "type_renovation": TypeRenovation.CHAUFFAGE,
                "statut": StatutDemande.EN_QUALIFICATION,
                "montant_estime": Decimal("12000.00"),
                "description": "Remplacement chaudière fioul par pompe à chaleur air/eau.",
            },
            {
                "reference": "ECO-DEMO-003",
                "client": client_moreau,
                "employe": bob,
                "type_renovation": TypeRenovation.MENUISERIES,
                "statut": StatutDemande.DEVIS_ENVOYE,
                "montant_estime": Decimal("6800.00"),
                "description": "Pose de 6 fenêtres double vitrage haute performance.",
            },
            {
                "reference": "ECO-DEMO-004",
                "client": client_dupont,
                "employe": bob,
                "type_renovation": TypeRenovation.VENTILATION,
                "statut": StatutDemande.PLANIFIEE,
                "montant_estime": Decimal("4500.00"),
                "description": "Installation VMC double flux dans maison individuelle.",
            },
            {
                "reference": "ECO-DEMO-005",
                "client": client_bernard,
                "employe": alice,
                "type_renovation": TypeRenovation.AUTRE,
                "statut": StatutDemande.REFUSEE,
                "montant_estime": Decimal("3200.00"),
                "description": "Audit énergétique complémentaire (projet reporté par le client).",
            },
        ]

        for data in demandes_demo:
            Demande.objects.get_or_create(
                reference=data["reference"],
                defaults=data,
            )

        self.stdout.write(self.style.SUCCESS("Données de démonstration EcoRéno chargées ✅"))

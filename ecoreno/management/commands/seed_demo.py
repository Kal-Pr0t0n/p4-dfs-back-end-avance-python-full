"""Commande Django idempotente pour charger référentiels et données de démonstration EcoRéno."""

from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand

from ecoreno.models import (
    Client,
    Demande,
    RoleUtilisateur,
    StatutDemandeRef,
    TransitionStatut,
    TypeRenovationRef,
    User,
)


def seed_referentiels() -> tuple[dict[str, TypeRenovationRef], dict[str, StatutDemandeRef]]:
    """Initialise idempotemment les types de rénovation, statuts et transitions par défaut."""
    types_spec: list[tuple[str, str, Decimal]] = [
        ("ISOLATION", "Isolation", Decimal("8500.00")),
        ("CHAUFFAGE", "Chauffage", Decimal("12000.00")),
        ("VENTILATION", "Ventilation", Decimal("4500.00")),
        ("MENUISERIES", "Menuiseries", Decimal("6500.00")),
        ("AUTRE", "Autre", Decimal("3000.00")),
    ]
    types_map: dict[str, TypeRenovationRef] = {}
    for code, libelle, bareme in types_spec:
        obj, _ = TypeRenovationRef.objects.get_or_create(
            code=code,
            defaults={"libelle": libelle, "bareme_estimation": bareme, "est_actif": True},
        )
        types_map[code] = obj

    statuts_spec: list[tuple[str, str, str, bool, bool, bool, int]] = [
        ("RECUE", "Reçue", "●", True, False, False, 1),
        ("EN_QUALIFICATION", "En qualification", "◐", False, False, True, 2),
        ("DEVIS_ENVOYE", "Devis envoyé", "✉", False, False, False, 3),
        ("PLANIFIEE", "Planifiée", "📅", False, False, False, 4),
        ("TERMINEE", "Terminée", "✔", False, True, False, 5),
        ("REFUSEE", "Refusée", "✖", False, True, False, 6),
    ]
    statuts_map: dict[str, StatutDemandeRef] = {}
    for code, libelle, icone, is_init, is_final, bareme_flag, ordre in statuts_spec:
        statut_obj, _ = StatutDemandeRef.objects.get_or_create(
            code=code,
            defaults={
                "libelle": libelle,
                "icone": icone,
                "est_initial": is_init,
                "est_final": is_final,
                "applique_bareme": bareme_flag,
                "ordre": ordre,
                "est_actif": True,
            },
        )
        statuts_map[code] = statut_obj

    transitions_spec: list[tuple[str, str]] = [
        ("RECUE", "EN_QUALIFICATION"),
        ("EN_QUALIFICATION", "DEVIS_ENVOYE"),
        ("EN_QUALIFICATION", "REFUSEE"),
        ("DEVIS_ENVOYE", "PLANIFIEE"),
        ("DEVIS_ENVOYE", "REFUSEE"),
        ("PLANIFIEE", "TERMINEE"),
    ]
    for src_code, dst_code in transitions_spec:
        TransitionStatut.objects.get_or_create(
            statut_source=statuts_map[src_code],
            statut_cible=statuts_map[dst_code],
            defaults={"est_active": True},
        )

    return types_map, statuts_map


class Command(BaseCommand):
    """Charge référentiels, utilisateurs, clients et demandes de démo sans doublons."""

    help = "Charge les référentiels et données de démonstration EcoRéno (idempotent)."

    def handle(self, *args: Any, **options: Any) -> None:
        # 0. Référentiels dynamiques (types, statuts, transitions)
        types_map, statuts_map = seed_referentiels()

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
                "type_renovation": types_map["ISOLATION"],
                "statut": statuts_map["RECUE"],
                "montant_estime": None,
                "description": "Isolation thermique des combles perdus (85 m²).",
            },
            {
                "reference": "ECO-DEMO-002",
                "client": client_bernard,
                "employe": alice,
                "type_renovation": types_map["CHAUFFAGE"],
                "statut": statuts_map["EN_QUALIFICATION"],
                "montant_estime": Decimal("12000.00"),
                "description": "Remplacement chaudière fioul par pompe à chaleur air/eau.",
            },
            {
                "reference": "ECO-DEMO-003",
                "client": client_moreau,
                "employe": bob,
                "type_renovation": types_map["MENUISERIES"],
                "statut": statuts_map["DEVIS_ENVOYE"],
                "montant_estime": Decimal("6800.00"),
                "description": "Pose de 6 fenêtres double vitrage haute performance.",
            },
            {
                "reference": "ECO-DEMO-004",
                "client": client_dupont,
                "employe": bob,
                "type_renovation": types_map["VENTILATION"],
                "statut": statuts_map["PLANIFIEE"],
                "montant_estime": Decimal("4500.00"),
                "description": "Installation VMC double flux dans maison individuelle.",
            },
            {
                "reference": "ECO-DEMO-005",
                "client": client_bernard,
                "employe": alice,
                "type_renovation": types_map["AUTRE"],
                "statut": statuts_map["REFUSEE"],
                "montant_estime": Decimal("3200.00"),
                "description": "Audit énergétique complémentaire (projet reporté par le client).",
            },
        ]

        for data in demandes_demo:
            Demande.objects.get_or_create(
                reference=data["reference"],
                defaults=data,
            )

        self.stdout.write(self.style.SUCCESS("Référentiels et données de démo EcoRéno chargés ✅"))

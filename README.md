# EcoRéno — Suivi interne des demandes de rénovation énergétique

Application full-stack interne développée en **Python / Django** permettant à l'équipe d'EcoRéno de centraliser et suivre les demandes de rénovation énergétique (de la réception jusqu'à la clôture), en remplacement d'un tableur partagé.

---

## 1. Périmètre fonctionnel (MVP)

**Inclus :**
- **US1** — Authentification sécurisée des employés et administrateurs (session web + JWT API, mots de passe hachés).
- **US2** — Création d'une demande rattachée à un client et à l'employé responsable (**RG1**), gestion des clients.
- **US3 & US4** — Liste filtrable des demandes (par `statut` et `type`, sans requêtes N+1) et consultation du détail.
- **US5 & US6** — Mise à jour d'une demande avec workflow strict (**RG3**), barème d'estimation automatique en qualification (**RG2**), contrôle d'accès serveur (**RG4**) et réassignation réservée aux administrateurs.
- **API REST JSON** documentée via OpenAPI / Swagger + **4 écrans Django Templates** responsives et accessibles (**RGAA 4.1.2 / WCAG 2.1 AA**).

**Volontairement hors périmètre (pas de sur-ingénierie) :** paiement/facturation, GED/upload de fichiers, notifications e-mail/SMS, tableaux de bord analytiques, portail client externe, framework JavaScript (React/Vue).

---

## 2. Choix techniques & Architecture (« le pourquoi »)

| Choix | Justification |
| --- | --- |
| **Python 3.12 + `uv`** | Gestion rapide et 100 % reproductible de la version Python et des dépendances via `uv.lock` et `pyproject.toml`. |
| **Django + Django Templates (sans React)** | Respect du cadrage back-end avancé : rendu serveur natif, protection CSRF intégrée, zéro dette front-end inutile pour 4 écrans internes. |
| **Application unique `ecoreno` structurée en couches** | Évite la sur-ingénierie pour 3 entités (`User`, `Client`, `Demande`) tout en maintenant une séparation stricte des responsabilités : la logique métier (RG1–RG4) vit dans `ecoreno/services.py`, jamais dans les vues API ou web. |
| **DRF + SimpleJWT + `drf-spectacular`** | Contrats JSON conformes au DAT, erreurs unifiées `{"code", "message"}` via `config/exceptions.py`, et documentation OpenAPI/Swagger générée automatiquement depuis le code. |
| **TDD par tranches verticales** | Chaque User Story (US1 → US6) est développée en cycles *Red → Green → Refactor* de bout en bout (modèle → service → API → vue web) sur une branche Git dédiée. |
| **Qualité verrouillée par `pre-commit`** | Chaque commit exécute automatiquement `ruff format`, `ruff check` (dont règles sécurité Bandit `S` et Django `DJ`), `mypy --strict` (`django-stubs` / `drf-stubs`) et `manage.py check`. |

### Arborescence principale

```text
├── config/                         # Configuration Django (settings, urls, exceptions.py)
├── ecoreno/
│   ├── models/                     # Package modèles : users.py, clients.py, demandes.py
│   ├── services.py                 # Couche métier isolée (RG1–RG4, workflow, anti-N+1)
│   ├── exceptions.py               # Exceptions métier découplées d'HTTP
│   ├── api/                        # Endpoints REST DRF (serializers, views, urls)
│   ├── web/                        # Vues et formulaires serveur Django Templates
│   ├── templates/ecoreno/          # 4 écrans + base.html
│   ├── static/ecoreno/css/         # Feuille de style responsive & WCAG AA
│   ├── management/commands/        # Commande idempotente seed_demo
│   └── tests/                      # Suite TDD (unitaires, API, anti-N+1, web)
├── docs/audits/                    # Audits RGAA 4.1.2 (Avant / Après remédiation)
├── .env.example                    # Variables d'environnement d'exemple (sans secret)
├── .pre-commit-config.yaml         # Hooks qualité locaux
└── pyproject.toml                  # Dépendances, ruff, mypy, pytest & coverage
```

---

## 3. Installation & Lancement rapide (dépôt fraîchement cloné)

### Prérequis
- **Git**
- **`uv`** ([installation](https://docs.astral.sh/uv/getting-started/installation/)) — `uv` gère automatiquement Python 3.12 et l'environnement virtuel `.venv`.

### Étapes d'installation

```powershell
# 1. Cloner le dépôt
git clone <url-du-depot>
cd <nom-du-dossier>

# 2. Copier la configuration locale (aucun secret n'est versionné)
copy .env.example .env

# 3. Installer toutes les dépendances (runtime + dev)
uv sync

# 4. Créer la base de données et charger les données de démonstration
uv run python manage.py migrate
uv run python manage.py seed_demo

# 5. Lancer le serveur de développement
uv run python manage.py runserver
```

*(Sous macOS / Linux, remplacez `copy` par `cp`.)*

---

## 4. Comptes de démonstration & URLs

La commande `uv run python manage.py seed_demo` est **idempotente** (vous pouvez la relancer sans créer de doublons). Elle crée 3 utilisateurs, 3 clients et 5 demandes réparties sur le workflow :

| Rôle | E-mail | Mot de passe | Droits (RG4 / US6) |
| --- | --- | --- | --- |
| **Admin** | `admin@ecoreno.fr` | `AdminEcoReno2026!` | Modifie et réassigne toutes les demandes |
| **Employé** | `alice@ecoreno.fr` | `EmployeEcoReno2026!` | Modifie uniquement ses demandes (`ECO-DEMO-001`, `002`, `005`) |
| **Employé** | `bob@ecoreno.fr` | `EmployeEcoReno2026!` | Modifie uniquement ses demandes (`ECO-DEMO-003`, `004`) |

### Accès web & API en local
- **Connexion** : http://127.0.0.1:8000/login/
- **Liste des demandes (filtres statut/type)** : http://127.0.0.1:8000/demandes/
- **Nouvelle demande** : http://127.0.0.1:8000/demandes/nouvelle/
- **Documentation interactive Swagger UI** : http://127.0.0.1:8000/api/docs/
- **Documentation ReDoc** : http://127.0.0.1:8000/api/redoc/
- **Schéma OpenAPI brut** : http://127.0.0.1:8000/api/schema/

---

## 5. Contrats d'interface API REST & Workflow

| Méthode | Endpoint | Accès | Réponses principales |
| --- | --- | --- | --- |
| `POST` | `/api/auth/login` | Public | `200 {"token"}` ; `401` |
| `GET` | `/api/clients` | Authentifié | `200 [Client]` ; `401` |
| `POST` | `/api/clients` | Authentifié | `201 Client` ; `400` ; `401` |
| `GET` | `/api/demandes?statut=&type=` | Authentifié | `200 [Demande]` ; `400` ; `401` |
| `POST` | `/api/demandes` | Authentifié | `201 Demande` ; `400` ; `401` ; `404` |
| `GET` | `/api/demandes/{id}` | Authentifié | `200 Demande` ; `404` |
| `PUT` | `/api/demandes/{id}` | Responsable / Admin | `200 Demande` ; `400` ; `403` ; `404` |

Toutes les erreurs API respectent le format JSON `{"code": "...", "message": "..."}`.

**Transitions de statut autorisées (RG3) :**
- `RECUE` → `EN_QUALIFICATION` *(applique le barème RG2 si `montant_estime` absent)*
- `EN_QUALIFICATION` → `DEVIS_ENVOYE` | `REFUSEE`
- `DEVIS_ENVOYE` → `PLANIFIEE` | `REFUSEE`
- `PLANIFIEE` → `TERMINEE`
- `TERMINEE` et `REFUSEE` sont des **états finaux** (aucune transition autorisée).

---

## 6. Commandes de tests, qualité et autodocumentation

```powershell
# Lancer toute la suite de tests TDD + couverture automatique (seuil ≥ 85 %, rapport HTML dans htmlcov/)
uv run pytest -v

# Lancement rapide d'un test ciblé sans contrôle de couverture
uv run pytest -k test_workflow --no-cov

# Analyse statique, sécurité (Bandit/Django) et formatage (Ruff)
uv run ruff check .
uv run ruff format --check .

# Vérification stricte des types (Mypy + django-stubs + drf-stubs)
uv run mypy ecoreno config

# Vérification complète (équivalent exact du hook git pre-commit)
uv run pre-commit run --all-files

# Exporter le schéma OpenAPI au format YAML
uv run python manage.py spectacular --color --file docs/api-schema.yaml

# Générer l'autodocumentation HTML du code Python (pdoc)
$env:DJANGO_SETTINGS_MODULE="config.settings"
uv run pdoc ecoreno -o docs/code --docformat google
```

---

## 7. Accessibilité (RGAA 4.1.2 / WCAG 2.1 AA)

L'accessibilité est traitée en démarche **Avant → Remédiation → Après** :
- **Audit initial (baseline)** : [docs/audits/rgaa-initial/audit-rgaa-initial.html](docs/audits/rgaa-initial/audit-rgaa-initial.html)
- **Audit final (après remédiation HTML/CSS)** : `docs/audits/rgaa-final/audit-rgaa-final.html` *(généré à l'issue de l'étape 7B)*.

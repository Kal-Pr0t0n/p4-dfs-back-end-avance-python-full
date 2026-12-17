# EcoRéno — Suivi interne des demandes de rénovation énergétique *(Branche V2 : Workflow & Référentiels Dynamiques)*

> **Dépôt GitHub distant :** https://github.com/Kal-Pr0t0n/p4-dfs-back-end-avance-python-full  
> **Branche active :** `feat/v2-dynamic-workflow`

Application full-stack interne développée en **Python 3.12 / Django** permettant à l'équipe d'EcoRéno de centraliser et suivre les demandes de rénovation énergétique (de la réception jusqu'à la clôture), en remplacement d'un tableur partagé.

---

## 0. Feature déployée sur cette branche (`feat/v2-dynamic-workflow`)

Sur `main`, les types de rénovation (`TypeRenovation`), les statuts (`StatutDemande`), les barèmes (RG2) et les transitions autorisées (RG3) sont figés dans le code Python (`TextChoices` + dictionnaires).

Cette branche **V2 (piste d'évolution)** rend **100 % du métier administrable en base de données, sans aucune modification de code ni redéploiement** :

- **3 nouveaux modèles de référentiels (`ecoreno/models/referentiels.py`)** :
  - **`TypeRenovationRef`** : `code`, `libelle`, `bareme_estimation` (RG2 en base), `est_actif` (désactivation douce sans casser l'historique).
  - **`StatutDemandeRef`** : `code`, `libelle`, `icone` (badge RGAA dynamique), `est_initial`, `est_final`, `applique_bareme`, `ordre`, `est_actif`.
  - **`TransitionStatut`** : matrice d'adjacence (`statut_source` → `statut_cible`, `est_active`) remplaçant `ALLOWED_TRANSITIONS`, avec contrainte d'unicité et interdiction de transition sortante depuis un statut `est_final=True`.
- **Pilotage sans code via Django Admin (`/admin/`)** : un administrateur (`admin@ecoreno.fr` / `AdminEcoReno2026!`) peut ajouter un nouveau type (ex. `PHOTOVOLTAIQUE` à `15 000 €`), un nouveau statut (ex. `ATTENTE_AIDES`) et ses transitions autorisées en 30 secondes.
- **100 % rétrocompatible avec le contrat API DAT** : `SlugRelatedField(slug_field="code")` dans `ecoreno/api/serializers.py` conserve exactement les échanges JSON `"type": "ISOLATION"`, `"statut": "RECUE"`.
- **Templates simplifiés** : suppression de toute logique conditionnelle `{% if d.statut == ... %}` au profit de `{{ d.statut.icone }} {{ d.statut.libelle }}`.
- **Validation TDD dédiée (`ecoreno/tests/test_v2_dynamic_workflow.py`)** : **30 / 30 tests verts**, **91,75 %** de couverture, prouvant qu'un nouveau type + statut + transition créés uniquement en base fonctionnent immédiatement via `services.py` et l'API REST (`POST` + `PUT`).

> **Lancement en parallèle de `main` pour la démo mentorat :**
> ```powershell
> uv run python manage.py runserver 8001
> # App V2 : http://127.0.0.1:8001/login/  |  Admin sans code : http://127.0.0.1:8001/admin/
> ```

---

## 1. Présentation globale & Périmètre fonctionnel (MVP)

**Inclus dans le périmètre (conforme au DAT EcoRéno) :**
- **US1** — Authentification sécurisée des employés et administrateurs (session web + JWT API, mots de passe hachés).
- **US2** — Création d'une demande rattachée à un client et à l'employé responsable (**RG1**), gestion des clients (`GET/POST /api/clients`).
- **US3 & US4** — Liste filtrable des demandes (par `statut` et `type`, sans requêtes N+1) et consultation du détail.
- **US5 & US6** — Mise à jour d'une demande avec workflow strict (**RG3**), barème d'estimation automatique en qualification (**RG2**), contrôle d'accès serveur (**RG4**) et réassignation réservée aux administrateurs.
- **API REST JSON** documentée automatiquement via OpenAPI / Swagger + **4 écrans Django Templates** responsives et accessibles (**RGAA 4.1.2 : 100 %**, **Lighthouse Accessibilité : 100/100**).

**Volontairement hors périmètre (pas de sur-ingénierie) :** paiement/facturation, GED/upload de fichiers, notifications e-mail/SMS, tableaux de bord analytiques, portail client externe, framework JavaScript (React/Vue).

---

## 2. Méthodologie — Développement par Tranche Verticale (*Vertical Slicing*) & TDD

Plutôt qu'un développement en couches horizontales (coder tous les modèles, puis toutes les vues, puis tester à la fin), le projet a été mené en **Développement par Tranche Verticale** piloté par les tests (**TDD : Red → Green → Refactor**) :

- Chaque **User Story** est livrée **de bout en bout** sur sa propre branche Git (`feat/*`), en traversant toutes les couches applicatives :
  `Test TDD` → `Modèle (ecoreno/models/)` → `Service métier (ecoreno/services.py)` → `API REST (ecoreno/api/)` → `Écran Web (ecoreno/web/ + templates)` → `Validation qualité` → `Merge --no-ff dans main`.
- **Avantages concrets :**
  - L'application reste **constamment fonctionnelle et démontrable** à chaque merge sur `main`.
  - Chaque règle de gestion (**RG1–RG4**) est isolée dans `ecoreno/services.py` et partagée à l'identique entre l'API REST et les vues web (zéro duplication métier).
  - L'historique Git est lisible par fonctionnalité et par étape qualité.

### Actions réalisées (par tranche et jalon)

| Phase / Branche | Réalisations clés |
| --- | --- |
| **Socle (`feat/setup-django`)** | Environnement reproductible `uv` (Python 3.12, `uv.lock`), configuration Django externalisée (`django-environ`), gestionnaire d'erreurs API `{code, message}`, 4 hooks `pre-commit`. |
| **Tranche 1 (`feat/us1-auth`)** | Modèle `User` personnalisé (e-mail + rôle `EMPLOYE`/`ADMIN`), `POST /api/auth/login` (JWT), Swagger `/api/docs/`, écran `/login/` et `base.html`. |
| **Tranche 2 (`feat/us2-creation-clients`)** | Modèles `Client` & `Demande` (`on_delete=PROTECT`), service `create_demande` (RG1), `GET/POST /api/clients`, `POST /api/demandes`, écran `/demandes/nouvelle/`, commande `seed_demo` idempotente. |
| **Tranche 3 (`feat/us3-us4-liste-detail`)** | Services `list_demandes` (`select_related` anti-N+1) & `get_demande_by_id`, `GET /api/demandes?statut=&type=` & `GET /api/demandes/{id}`, écrans Liste filtrable & Détail. |
| **Tranche 4 (`feat/us5-us6-workflow`)** | Service `update_demande` (workflow RG3, barème RG2, accès RG4, réassignation US6), `PUT /api/demandes/{id}`, formulaire d'édition web conditionnel. |
| **Accessibilité, Autodoc & CI (`fix/rgaa-remediation`)** | Démarche RGAA 4.1.2 en 3 temps (**58,3 % → 91,7 % → 100,0 %**, 0 NC), simulation vidéo multi-résolutions (`simulation-ecoreno.mp4`), Lighthouse **100/100**, export `docs/api-schema.yaml`, `pdoc`, CI GitHub Actions. |
| **Revue de code IA C8 (`ai/peer-review-sample`)** | Revue critique de l'échantillon IA défectueux, preuves `ruff` & `mypy`, rapport `docs/PEER_REVIEW_IA.md`, rejet/suppression du brouillon avant merge, `JOURNALAI.md`. |

---

## 3. Choix techniques & Architecture (« le pourquoi »)

| Choix | Justification |
| --- | --- |
| **Python 3.12 + `uv`** | Gestion rapide et 100 % reproductible de Python et des dépendances via `uv.lock` et `pyproject.toml`. |
| **Django + Django Templates (sans React)** | Respect du cadrage back-end avancé : rendu serveur natif, protection CSRF intégrée, zéro dette front-end inutile pour 4 écrans internes. |
| **Application unique `ecoreno` en couches** | Évite la sur-ingénierie pour 3 entités (`User`, `Client`, `Demande`) tout en maintenant une séparation stricte : la logique métier vit dans `ecoreno/services.py`, jamais dans les vues. |
| **DRF + SimpleJWT + `drf-spectacular`** | Contrats JSON conformes au DAT, erreurs unifiées `{"code", "message"}` via `config/exceptions.py`, et documentation OpenAPI/Swagger générée automatiquement depuis le code. |
| **Qualité verrouillée (`pre-commit` + CI)** | Empêche tout commit non formaté, non typé ou présentant un risque de sécurité (Bandit/Django). |

### Arborescence principale

```text
├── .github/workflows/ci.yml        # CI GitHub Actions (ruff, mypy, OpenAPI, pytest-cov)
├── config/                         # Configuration Django (settings, urls, exceptions.py)
├── ecoreno/
│   ├── models/                     # Package modèles : users.py, clients.py, demandes.py
│   ├── services.py                 # Couche métier isolée (RG1–RG4, workflow, anti-N+1)
│   ├── exceptions.py               # Exceptions métier découplées d'HTTP
│   ├── api/                        # Endpoints REST DRF (serializers, views, urls)
│   ├── web/                        # Vues et formulaires serveur Django Templates
│   ├── templates/ecoreno/          # 4 écrans + base.html (RGAA 4.1.2 : 100 %)
│   ├── static/ecoreno/css/         # Feuille de style responsive & WCAG AA
│   ├── management/commands/        # Commande idempotente seed_demo
│   └── tests/                      # Suite TDD (29 tests, 92,44 % de couverture)
├── docs/
│   ├── PEER_REVIEW_IA.md           # Rapport de revue de code C8 (+ preuves ruff/mypy)
│   ├── api-schema.yaml             # Schéma OpenAPI exporté et validé
│   └── audits/                     # Audits RGAA (initial, intermédiaire, final), Lighthouse & vidéo
├── JOURNALAI.md                    # Journal des échanges clés avec l'agent IA
├── .env.example                    # Variables d'environnement d'exemple (sans secret)
├── .pre-commit-config.yaml         # Hooks qualité locaux
└── pyproject.toml                  # Dépendances, ruff, mypy, pytest & coverage
```

---

## 4. Tests réguliers & Assurance Qualité

Les contrôles suivants sont exécutés **en continu à chaque cycle TDD, à chaque `git commit` (`pre-commit`) et sur GitHub Actions (`.github/workflows/ci.yml`)** :

- **Suite TDD `pytest` + `pytest-django` + `pytest-cov`** : **29 / 29 tests verts**, couverture globale **92,44 %** (seuil minimal bloquant configuré à **85 %** dans `pyproject.toml`, rapport HTML dans `htmlcov/`).
  - Tests unitaires métier (`services.py` : RG1, barème RG2, transitions valides/invalides RG3, permissions RG4, réassignation US6).
  - Test de performance SQL anti-N+1 (`django_assert_num_queries(1)`).
  - Tests d'intégration API REST (7 endpoints, codes `200`, `201`, `400`, `401`, `403`, `404`, format `{code, message}`).
  - Tests fonctionnels des vues web et de l'idempotence de `seed_demo`.
- **Ruff (`ruff check` + `ruff format --check`)** : lint Python + règles sécurité **Bandit (`S`)** (détection SQLi, secrets en dur) + bonnes pratiques **Django (`DJ`)**.
- **Mypy (`mypy --strict`)** : vérification statique stricte avec `django-stubs` et `djangorestframework-stubs`.
- **Django & OpenAPI** : `manage.py check` + `manage.py spectacular --validate --fail-on-warn`.

---

## 5. Installation & Lancement rapide (dépôt fraîchement cloné)

### Prérequis
- **Git**
- **`uv`** ([installation](https://docs.astral.sh/uv/getting-started/installation/)) — `uv` gère automatiquement Python 3.12 et l'environnement virtuel `.venv`.

### Étapes d'installation

```powershell
# 1. Cloner le dépôt
git clone https://github.com/Kal-Pr0t0n/p4-dfs-back-end-avance-python-full.git
cd p4-dfs-back-end-avance-python-full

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

## 6. Comptes de démonstration & URLs

La commande `uv run python manage.py seed_demo` est **idempotente** (relançable sans créer de doublons) :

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

## 7. Contrats d'interface API REST & Workflow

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

## 8. Commandes de tests, qualité et autodocumentation

```powershell
# Lancer toute la suite de tests TDD + couverture automatique (seuil ≥ 85 %, rapport HTML dans htmlcov/)
uv run pytest -v

# Analyse statique, sécurité (Bandit/Django) et formatage (Ruff)
uv run ruff check .
uv run ruff format --check .

# Vérification stricte des types (Mypy + django-stubs + drf-stubs)
uv run mypy ecoreno config

# Vérification complète (équivalent exact du hook git pre-commit)
uv run pre-commit run --all-files

# Exporter et valider le schéma OpenAPI au format YAML
uv run python manage.py spectacular --color --validate --fail-on-warn --file docs/api-schema.yaml

# Générer l'autodocumentation HTML du code Python (pdoc)
uv run python -c "import os, django, pdoc; from pathlib import Path; os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings'); django.setup(); pdoc.render.configure(docformat='google'); pdoc.pdoc('ecoreno', '!ecoreno.migrations', '!ecoreno.tests', output_directory=Path('docs/code'))"
```

---

## 9. Accessibilité (RGAA 4.1.2 / WCAG 2.1 AA)

Démarche mesurée en 3 temps (**58,3 % → 91,7 % → 100,0 %**) avec preuves archivées :
- **Audit initial (baseline — 58,3 %)** : [docs/audits/rgaa-initial/audit-rgaa-initial.html](docs/audits/rgaa-initial/audit-rgaa-initial.html)
- **Audit intermédiaire (91,7 %)** : [docs/audits/rgaa-intermediaire/rapport_intermediaire_20261216-1512.html](docs/audits/rgaa-intermediaire/rapport_intermediaire_20261216-1512.html)
- **Audit final (100,0 % — 0 NC)** : [docs/audits/rgaa-final/audit-rgaa-final.html](docs/audits/rgaa-final/audit-rgaa-final.html)
- **Preuves complémentaires** : [Lighthouse Desktop (Accessibilité 100/100)](docs/audits/rgaa-final/lighthouse-desktop.html) · [Vidéo de simulation multi-résolutions](docs/audits/rgaa-final/simulation-ecoreno.mp4).

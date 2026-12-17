# Journal des échanges IA — Projet EcoRéno

Ce journal consigne les échanges clés (prompts envoyés, réponses de l'agent IA et validations effectuées) lors de la vérification fonctionnelle, de la démarche d'accessibilité RGAA 4.1.2 et du contrôle final de conformité du projet **EcoRéno**.

---

## Échange 1 — Vérification fonctionnelle globale & cohérence des endpoints API (avant RGAA)
**Date :** 11/12/2026 · **Branche / Commit :** `main` (`189e62c`)

> **Moi (Prompt) :**
> « La partie fonctionnelle métier brute (modèles, services RG1–RG4, API REST et 4 écrans Django avec CSS minimal) est terminée. Peux-tu vérifier le bon fonctionnement global du projet, la cohérence de tous les endpoints API par rapport au DAT, et me fournir les commandes de test (`pytest`, `seed_demo`) ainsi que le détail des requêtes Postman à jouer avant d'attaquer la mise aux normes RGAA ? »

**Réponse & vérifications de l'Agent IA :**
- Exécution de la suite complète `uv run pytest -v` : **29 / 29 tests passés**, couverture de **92,44 %** (seuil configuré ≥ 85 %), **4 / 4 hooks `pre-commit`** (`ruff format`, `ruff check`, `mypy --strict`, `manage.py check`) au vert.
- Contrôle de l'idempotence de `uv run python manage.py seed_demo` (1 admin `admin@ecoreno.fr`, 2 employés `alice@ecoreno.fr` / `bob@ecoreno.fr`, 3 clients, 5 demandes).
- Validation de cohérence des **7 endpoints du DAT** et génération de la fiche Postman prête à l'emploi :
  - `POST /api/auth/login` (`200 {"token"}` / `401 UNAUTHORIZED`) ;
  - `GET` & `POST /api/clients` (`200` / `201` / `401`) ;
  - `GET /api/demandes?statut=&type=` & `POST /api/demandes` (`200` / `201` / `400 BUSINESS_RULE_VIOLATION` / `404`) ;
  - `GET` & `PUT /api/demandes/{id}` (`200` / `400 INVALID_TRANSITION` / `403 FORBIDDEN` RG4 / `404 NOT_FOUND`, réassignation Admin US6, barème RG2).
- Vérification de la documentation interactive OpenAPI sur `/api/docs/` et `/api/schema/`.

**Ma validation :**
- J'ai lancé `seed_demo`, testé manuellement les 4 écrans dans le navigateur et rejoué les requêtes clés dans Postman (dont les cas d'erreur `401`, `400 INVALID_TRANSITION` et `403 FORBIDDEN`) : tous les contrats DAT sont cohérents.

---

## Échange 2 — Génération du rapport d'audit RGAA 4.1.2 initial (Baseline)
**Date :** 10/12/2026 · **Branche / Commit :** `fix/rgaa-remediation` (`25b1d2e`)

> **Moi (Prompt) :**
> « Maintenant que toute la partie fonctionnelle est déployée avec un `style.css` minimal responsive, réalise un audit RGAA initial complet des 4 écrans et génère le rapport HTML de référence dans `docs/audits/rgaa-initial/` avant que je n'effectue les adaptations HTML et CSS. »

**Réponse & livrable de l'Agent IA :**
- Vérification préalable de la version réglementaire officielle sur `accessibilite.numerique.gouv.fr` : **RGAA 4.1.2** (WCAG 2.1 niveaux A & AA, 106 critères sur 13 thématiques).
- Génération du rapport visuel `docs/audits/rgaa-initial/audit-rgaa-initial.html` :
  - **Score initial : `58,3 %`** (*Non conforme* — `14 C`, `10 NC`, `6 AV`, `76 NA`).
  - **3 P0 (Bloquants)** : absence de `skip-link` (RGAA 12.7), absence de `:focus-visible` contrasté (RGAA 10.7), erreurs de formulaire sans `role="alert"` / `aria-invalid` / `aria-describedby` (RGAA 11.10 / 11.11).
  - **5 P1 (Majeurs)** : contraste bordure `#ddd/#fff` = `1,35:1` (RGAA 3.3), tableau sans `<caption>` ni `scope="col"` (RGAA 5.4 / 5.7), liens `Voir` non explicites hors contexte (RGAA 6.1), landmarks `<nav>` et `<footer>` absents (RGAA 9.2), absence d'`autocomplete` et de mention des champs obligatoires (RGAA 11.13).
  - **2 P2 (Mineurs)** : statuts sans badge icône + texte (RGAA 3.1) et `style="display:inline;"` / cibles tactiles `< 44px` (RGAA 10.11 / WCAG 2.2).

**Ma validation :**
- J'ai archivé et commité le rapport baseline (`25b1d2e`), puis appliqué les remédiations HTML et CSS sur les 5 templates (`base.html`, `login.html`, `demande_list.html`, `demande_form.html`, `demande_detail.html`) et `style.css` en reprenant une palette WCAG AA contrastée (`#163126`, `#2f7d5b`, `#5f7a6d`, `min-height: 44px`).

---

## Échange 3 — Simulation live en vidéo & rapport RGAA intermédiaire avec préconisations
**Date :** 16/12/2026 · **Branche / Commit :** `fix/rgaa-remediation` (`03931ac`)

> **Moi (Prompt) :**
> « Les fichiers HTML et CSS ont été mis à jour. Lance une simulation dans un navigateur externe sur plusieurs résolutions, parcours les différentes fenêtres (création de demande, changement d'état), effectue une lecture assistée avec les outils RGAA, enregistre la simulation en vidéo, puis génère un rapport intermédiaire daté avec les éventuelles préconisations restantes. »

**Réponse & résultats de l'Agent IA :**
- Simulation complète enregistrée en vidéo dans `docs/audits/rgaa-final/simulation-ecoreno.mp4` : connexion employé, test multi-résolutions (`1280×800`, `768×1024`, `375×812`, `320×640`), création de la demande `ECO-2026-FB1DD7`, transition `Reçue → En qualification` avec application automatique du barème RG2 (`12000,00 €`).
- Exécution de Lighthouse (`docs/audits/rgaa-final/lighthouse-desktop.html`) : **Accessibilité `100 / 100`**, Bonnes pratiques `96 / 100`, SEO `90 / 100`.
- Génération du rapport intermédiaire archivé dans `docs/audits/rgaa-intermediaire/rapport_intermediaire_20261216-1512.html` :
  - **Score RGAA intermédiaire : `91,7 %`** (`22 C`, `2 NC`).
  - **Préconisations identifiées grâce à l'Arbre d'Accessibilité Chrome** (non détectées par Lighthouse) :
    1. `demande_list.html` ligne 32 (**P0 — RGAA 8.2 / 11.9**) : fermer la balise `</div` en `</div>` afin que `<button type="submit">Filtrer</button>` soit bien reconnu comme bouton.
    2. `demande_list.html` ligne 37 (**P1 — RGAA 9.1 / 9.2**) : ajouter `<h2 id="titre-tableau">Résultats</h2>` référencé par `aria-labelledby="titre-tableau"`.
    3. `base.html` (**P2 — SEO**) : ajouter `<meta name="description" ... />`.

**Ma validation :**
- Cette passe intermédiaire m'a permis de constater concrètement qu'un `100/100` Lighthouse ne remplace pas un audit RGAA sur l'arbre d'accessibilité. J'ai immédiatement corrigé les 3 points dans `demande_list.html` et `base.html`.

---

## Échange 4 — Relance de l'audit RGAA 4.1.2 final
**Date :** 16/12/2026 · **Branche / Commit :** `fix/rgaa-remediation` (`03931ac`, mergé dans `main` en `db13aef`)

> **Moi (Prompt) :**
> « J'ai procédé aux corrections dans `demande_list.html` et `base.html`. Conserve le rapport précédent en rapport intermédiaire daté, puis relance l'audit RGAA final pour vérifier le résultat. »

**Réponse & livrable de l'Agent IA :**
- Archivage du rapport précédent sous `docs/audits/rgaa-intermediaire/rapport_intermediaire_20261216-1512.html`.
- Vérification des corrections dans `demande_list.html` (L32 `</div>`, L38 `<h2 id="titre-tableau">Résultats</h2>`) et `base.html` (`<meta name="description">`).
- Génération du rapport final `docs/audits/rgaa-final/audit-rgaa-final.html` :
  - **Score RGAA 4.1.2 Final : `100,0 %`** (`24 C`, `0 NC`, `4 AV` manuels, `78 NA`).
  - Progression complète documentée : **`58,3 %` → `91,7 %` → `100,0 %`**.
- Rejeu de la suite de tests `uv run pytest -q` : **29 / 29 passés**, couverture **92,44 %**.

**Ma validation :**
- J'ai vérifié le rapport final et commité l'ensemble des preuves (3 rapports RGAA + Lighthouse + vidéo), suivi de l'export OpenAPI (`docs/api-schema.yaml`) et du workflow CI GitHub Actions (`.github/workflows/ci.yml`), avant de fusionner dans `main`.

---

## Échange 5 — Vérification finale de l'intégralité du projet face aux attentes initiales
**Date :** 17/12/2026 · **Branche / Commit :** `main` (post-`7d4919e`)

> **Moi (Prompt) :**
> « Peux-tu vérifier l'intégralité du projet EcoRéno (code, tests, qualité, accessibilité, revue de code C8 et documentation) et confirmer s'il répond bien à toutes les attentes initiales du DAT et de la fiche d'autoévaluation ? »

**Réponse & synthèse de contrôle de l'Agent IA :**

| Attente initiale (DAT & Fiche d'autoévaluation) | Statut | Vérification / Preuve |
| --- | :---: | --- |
| Environnement reproductible (`uv`, `.env.example`, aucun secret versionné) | **Conforme ✔** | `pyproject.toml`, `uv.lock`, `.env.example`, `.gitignore` |
| Stratégie de branches lisible (`main`, `feat/*`, `fix/*`, `ai/*`) | **Conforme ✔** | Historique Git propre avec merges `--no-ff` (`befe8c0` → `7d4919e`) |
| Modèle MLD 3 entités (`User`, `Client`, `Demande`), mots de passe hachés & `seed_demo` | **Conforme ✔** | `ecoreno/models/`, `ecoreno/management/commands/seed_demo.py` |
| Règles métier RG1–RG4 & US1–US6 isolées hors des vues | **Conforme ✔** | `ecoreno/services.py` + `ecoreno/exceptions.py` |
| 7 endpoints API REST conformes + erreurs `{"code", "message"}` + OpenAPI | **Conforme ✔** | `ecoreno/api/`, `config/exceptions.py`, `/api/docs/`, `docs/api-schema.yaml` |
| 4 écrans Django Templates (sans framework JS), responsives & RGAA 4.1.2 | **Conforme ✔** | Audits `58,3 % → 91,7 % → 100 %`, Lighthouse `100/100`, `simulation-ecoreno.mp4` |
| Tests automatisés, couverture, analyse statique & CI | **Conforme ✔** | 29/29 tests (`92,44 %`), 4/4 `pre-commit` (`ruff`, `mypy --strict`, `django check`), `.github/workflows/ci.yml` |
| Revue de code IA (compétence C8) & journal de l'IA | **Conforme ✔** | Branche `ai/peer-review-sample`, `docs/PEER_REVIEW_IA.md`, preuves `ruff`/`mypy`, `JOURNALAI.md` |

**Ma validation :**
- L'ensemble des exigences du DAT et de la fiche d'autoévaluation est couvert, testé et documenté. Le dépôt est prêt pour le test d'installation sur clone vierge et la remise en soutenance.

---

## Échange 6 — Création du dépôt GitHub distant, mise à jour du `README.md` et publication
**Date :** 17/12/2026 · **Branche :** `main`

> **Moi (Prompt) :**
> « Le commit est réalisé. Crée le dépôt `p4-dfs-back-end-avance-python-full` sur mon GitHub, pousse tout le projet actuel dessus, et mets à jour mon `README.md` avec la présentation globale, l'URL GitHub distante, les actions réalisées, les tests réguliers et le process de Développement par Tranche Verticale. »

**Réponse & actions de l'Agent IA :**
- Mise à jour complète de `README.md` avec l'URL distante `https://github.com/Kal-Pr0t0n/p4-dfs-back-end-avance-python-full`, la présentation du process **Développement par Tranche Verticale**, le tableau des actions réalisées, le détail des tests réguliers (`pytest-cov`, `ruff`, `mypy`, `pre-commit`, CI) et les preuves RGAA 4.1.2.
- Création du dépôt GitHub distant `Kal-Pr0t0n/p4-dfs-back-end-avance-python-full`, configuration du remote `origin` et push de l'historique complet (`main` et `ai/peer-review-sample`).

**Ma validation :**
- Dépôt distant synchronisé, CI GitHub Actions prête à s'exécuter et documentation alignée avec le code livré.

---

## Échange 7 — Déploiement production VPS (Ansible) & vérification des accès en ligne
**Date :** 17/12/2026 · **URL :** `https://foc-p04.fscale.fr/login/`

> **Moi (Prompt) :**
> « Procède à la vérification des accès en ligne déployés en production sur `https://foc-p04.fscale.fr/login/` et enregistre les résultats dans `docs/` du projet `P4-DFS-Back-end-avanc-Python`. »

**Réponse & vérifications de l'Agent IA :**
- Exécution de **12 contrôles de bout en bout** sur `https://foc-p04.fscale.fr` (sans modification de données en base) :
  - Redirection `HTTP → HTTPS` (`301`), certificat TLS Let's Encrypt actif ;
  - `GET /login/` (`200`, `csrfmiddlewaretoken` présent) et `GET /static/ecoreno/css/style.css` (`200`, WhiteNoise) ;
  - Connexion Web `POST /login/` avec le compte mentor `sofiyan@ecoreno.fr` (`ADMIN`) → redirection `/demandes/` avec affichage des 5 demandes de démo ;
  - `GET /api/docs/` (`200` Swagger UI) et `GET /api/schema/` (`200` OpenAPI) ;
  - `POST /api/auth/login` (`200` JWT + `401 UNAUTHORIZED` sur mauvais mot de passe), `GET /api/demandes` (`401` anonyme, `200` authentifié = 5 demandes, `400 BUSINESS_RULE_VIOLATION` sur filtre invalide), `GET /api/clients` (`200` = 3 clients).
- Enregistrement du rapport complet (sans mot de passe en clair) dans `docs/VERIFICATION_PROD.md`.

**Ma validation :**
- **12 / 12 contrôles de production au vert** : l'environnement en ligne `https://foc-p04.fscale.fr` est validé et prêt à être partagé avec Sofiyan.

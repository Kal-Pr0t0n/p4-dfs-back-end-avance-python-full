# Analyse des fichiers de code mis à disposition par le « collègue » Agent IA (Revue C8)

Revue ligne à ligne des fichiers `views.py` et `demande_form.html` générés par le « collègue » Agent IA sur la branche dédiée `ai/peer-review-sample` pour le projet **EcoRéno**.

> **Preuves d'analyse automatique associées :**
> - Sortie `ruff` (lint + sécurité Bandit/Django) : `docs/ai_sample_ruff_result.txt`
> - Sortie `mypy --strict` : `docs/ai_sample_mypy_result.txt`

---

## 1. Fichier `views.py` (6 défauts détectés)

### 1.1 Clé API en dur dans le code — Sécurité (Critique / P0)
- **Défaut** : présence d'une variable secrète en dur dans le code : `API_KEY = "sk-live-9f2b7c1a"`.
- **Risque** : exposition directe d'un secret en clair dans le code source et dans l'historique **Git**, permettant une compromission immédiate du service associé.
- **Correctif** : supprimer cette constante (inutilisée dans le projet) ; tout secret ou clé applicative doit être externalisé dans `.env` (non versionné, lu via `django-environ` dans `config/settings.py`) et révoqué/rotaté s'il a été exposé.

### 1.2 Absence de sérialisation et non-respect de l'architecture en couches — Maintenabilité / Contrat DAT (Majeur / P1)
- **Défaut** : construction manuelle des dictionnaires JSON dans les vues, absence de `Serializer` DRF, logique d'accès aux données directement dans les vues, et route `/search` hors contrat DAT.
- **Risque** : couplage fort, non-respect du contrat d'interface JSON du DAT (`GET /api/demandes?statut=&type=`, format camelCase et erreurs `{"code", "message"}`) et difficulté de maintenance.
- **Correctif** : déléguer la logique métier à `ecoreno/services.py` (`list_demandes`) et utiliser `DemandeSerializer` dans `ecoreno/api/serializers.py`, sur l'endpoint conforme `GET /api/demandes`.

### 1.3 Injection SQL critique — Sécurité (Critique / P0)
- **Défaut** : concaténation directe du paramètre utilisateur `type_renovation` via une f-string dans une requête SQL brute (`f"SELECT * FROM demande WHERE type_renovation = '{type_renovation}'"`).
- **Risque** : **injection SQL** permettant à un attaquant d'exécuter des requêtes arbitraires (exfiltration de toute la base, suppression ou altération de données).
- **Correctif** : remplacer le SQL brut par l'ORM Django paramétré (`Demande.objects.filter(type_renovation=...)`) via `list_demandes()` et valider la valeur contre l'énumération `TypeRenovation.values`.

### 1.4 Exposition de données & absence d'authentification / autorisation — Sécurité (Critique / P0)
- **Défaut** : `SELECT *` renvoie toutes les colonnes de la table sans filtrage, combiné à des vues DRF sans `permission_classes` ni `authentication_classes`.
- **Risque** : fuite de données métiers et clients auprès d'utilisateurs non authentifiés (violation directe de **US1** et du DAT).
- **Correctif** : imposer `IsAuthenticated` par défaut dans `REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]` (`config/settings.py`) avec authentification JWT (`JWTAuthentication`) et n'exposer que les champs déclarés dans `DemandeSerializer`.

### 1.5 Problème de performance (requêtes N+1) — Performance (Majeur / P1)
- **Défaut** : dans `DemandeListView` (ligne 26), `Client.objects.get(id=demande.client_id)` est exécuté à chaque itération de la boucle `for`.
- **Risque** : génération de `1 + N` requêtes SQL (problème **N+1**), entraînant de très fortes latences et une saturation de la base de données dès que le nombre de demandes augmente.
- **Correctif** : utiliser `Demande.objects.select_related("client", "employe")` dans `ecoreno/services.py` (1 seule requête SQL avec `JOIN`, vérifiée automatiquement par `django_assert_num_queries(1)` dans `ecoreno/tests/test_us3_us4_liste_detail.py`).

### 1.6 Manque de gestion des erreurs — Fiabilité (Majeur / P1)
- **Défaut** : aucune validation des paramètres d'entrée ni gestion d'exception.
- **Risque** : erreurs `500 Internal Server Error` non maîtrisées (par exemple si `type_renovation` est absent/`None` ou invalide, ou si `Client.objects.get(...)` lève `Client.DoesNotExist`).
- **Correctif** : valider les filtres dans `list_demandes()` (en levant `BusinessRuleError` → HTTP `400 {"code": "BUSINESS_RULE_VIOLATION", "message": "..."}` via `config/exceptions.py`) et s'appuyer sur l'intégrité référentielle `on_delete=models.PROTECT`.

---

## 2. Fichier `demande_form.html` (5 défauts détectés)

### 2.1 Absence de gabarit parent / structure HTML complète — Architecture Templates (Mineur / P2)
- **Défaut** : le fichier est un fragment isolé sans héritage `{% extends "ecoreno/base.html" %}` (ni `<!DOCTYPE html>`, `<html lang="fr">`, `<head>`, `<main>`, `<footer>`).
- **Risque** : page non valide W3C, absence de titre de page, de langue déclarée (`RGAA 8.3`) et de régions landmarks (`RGAA 9.2`).
- **Correctif** : faire hériter le gabarit de `ecoreno/base.html` via `{% extends "ecoreno/base.html" %}` et `{% block content %}`.

### 2.2 Faille CSRF — Sécurité (Critique / P0)
- **Défaut** : absence de la balise `{% csrf_token %}` dans le `<form method="post">`.
- **Risque** : vulnérabilité aux attaques **CSRF** (*Cross-Site Request Forgery*) et rejet systématique en `403 Forbidden` par le middleware Django `CsrfViewMiddleware`.
- **Correctif** : insérer `{% csrf_token %}` immédiatement après l'ouverture de `<form method="post">`.

### 2.3 Mauvais routage et absence de formulaire Django — Architecture / RG1 (Majeur / P1)
- **Défaut** : `action="/api/demandes/"` codé en dur vers l'API JSON (au lieu d'une vue web via `{% url %}`), champ `type` en `<input type="text">` libre au lieu d'une liste déroulante contrainte par `TypeRenovation`, et **champ `client` totalement absent** (violation de **RG1**).
- **Risque** : formulaire inutilisable en session web, saisie libre incohérente avec l'enum du DAT, et impossibilité de rattacher la demande à un client.
- **Correctif** : utiliser `{% url 'ecoreno_web:demande_create' %}` et le formulaire serveur `DemandeCreateForm` (`ecoreno/web/forms.py`) avec `<select>` pour `client` et `type_renovation`.

### 2.4 Accessibilité RGAA / WCAG fortement dégradée — Accessibilité (Critique / P0)
- **Défauts** :
  - Utilisation de `<div>` au lieu de balises `<label for="...">` associées aux attributs `id="..."` des champs (**RGAA 11.1**).
  - Contraste très insuffisant sur « Description » : `color:#bbbbbb` sur fond blanc donne un ratio d'environ **1,9:1**, très en dessous du seuil minimum **4,5:1** (**RGAA 3.2**).
  - Bouton d'envoi implémenté via `<div onclick="submitForm()">Envoyer</div>` : non focusable au clavier, non reconnu comme bouton par les lecteurs d'écran (**RGAA 11.9 / 12.8**), et la fonction JS `submitForm()` n'est même pas définie.
  - Aucune zone d'affichage d'erreurs reliée aux champs (`role="alert"`, `aria-invalid`, `aria-describedby` — **RGAA 11.10**).
- **Correctif** : utiliser de vrais `<label for="...">`, un `<button type="submit">Créer la demande</button>`, la palette WCAG AA de `ecoreno/static/ecoreno/css/style.css` (`≥ 4,5:1` et `:focus-visible`), et l'affichage des erreurs Django avec `role="alert"` (comme dans notre `ecoreno/templates/ecoreno/demande_form.html` validé à **100 % RGAA 4.1.2**).

---

## 3. Décision de revue (Peer-Review)

**Statut : REJETÉ en l'état → remplacé par l'implémentation sécurisée et testée.**

Le dossier brouillon `ecoreno/ai_sample/` est supprimé avant fusion dans `main` : l'ensemble des fonctionnalités concernées est couvert par l'implémentation conforme au DAT (`ecoreno/services.py`, `ecoreno/api/views.py`, `ecoreno/templates/ecoreno/demande_form.html`), validée par **29 tests automatisés (`92,44 %` de couverture)**, `ruff`, `mypy --strict` et un **audit RGAA 4.1.2 à 100 %**.

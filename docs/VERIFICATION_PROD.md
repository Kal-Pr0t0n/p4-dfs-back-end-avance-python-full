# Rapport de vérification des accès en production — EcoRéno

- **URL de production** : https://foc-p04.fscale.fr/login/
- **Documentation API (Swagger UI)** : https://foc-p04.fscale.fr/api/docs/
- **Date de vérification** : 17/12/2026 (20h18)
- **Infrastructure** : VPS Debian 13 (`91.134.43.26`) · Ansible + Gunicorn (`127.0.0.1:7700`, `systemd`) + Nginx + TLS Let's Encrypt (Certbot) + WhiteNoise
- **Compte vérifié** : `sofiyan@ecoreno.fr` (rôle `ADMIN`, mot de passe stocké hors dépôt)

---

## Résultats des 12 contrôles de production (12 / 12 ✔)

| # | Contrôle effectué | Code HTTP | Statut | Détail vérifié |
| :---: | --- | :---: | :---: | --- |
| 1 | Redirection HTTP → HTTPS (`http://foc-p04.fscale.fr/login/`) | `301` | **OK ✔** | `Location: https://foc-p04.fscale.fr/login/` |
| 2 | Accès formulaire de connexion (`GET /login/`) | `200` | **OK ✔** | Page servie en HTTPS, jeton `csrfmiddlewaretoken` présent |
| 3 | Feuille de style statique (`GET /static/ecoreno/css/style.css`) | `200` | **OK ✔** | Servie par WhiteNoise (`5 682` octets, WCAG AA) |
| 4 | Connexion Web (`POST /login/` — `sofiyan@ecoreno.fr`) | `200` | **OK ✔** | Redirection vers `/demandes/`, profil Sofiyan + `ECO-DEMO-001` visibles |
| 5 | Documentation interactive (`GET /api/docs/`) | `200` | **OK ✔** | Swagger UI opérationnel |
| 6 | Schéma OpenAPI (`GET /api/schema/`) | `200` | **OK ✔** | Schéma OpenAPI 3.0 servi (`9 598` octets) |
| 7 | Authentification API JWT (`POST /api/auth/login`) | `200` | **OK ✔** | Jeton JWT retourné au format `{"token": "..."}` |
| 8 | Rejet mauvais mot de passe API (`POST /api/auth/login`) | `401` | **OK ✔** | Format DAT respecté : `code = "UNAUTHORIZED"` |
| 9 | Protection endpoint anonyme (`GET /api/demandes`) | `401` | **OK ✔** | Format DAT respecté : `code = "UNAUTHORIZED"` |
| 10 | Listing demandes authentifié (`GET /api/demandes` + JWT) | `200` | **OK ✔** | `5` demandes de démonstration retournées |
| 11 | Listing clients authentifié (`GET /api/clients` + JWT) | `200` | **OK ✔** | `3` clients de démonstration retournés |
| 12 | Validation filtre invalide (`GET /api/demandes?statut=INVALIDE`) | `400` | **OK ✔** | Format DAT respecté : `code = "BUSINESS_RULE_VIOLATION"` |

---

## Conclusion

L'ensemble de la chaîne de production (DNS OVH `foc-p04.fscale.fr`, TLS Let's Encrypt, reverse-proxy Nginx, Gunicorn sous `systemd`, fichiers statiques WhiteNoise, session Web CSRF, API REST JWT, règles d'accès et données `seed_demo`) est **100 % opérationnel** et prêt pour les tests du mentor.

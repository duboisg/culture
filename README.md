# Culture

Culture est un catalogue bilingue d’événements culturels montréalais, alimenté directement par des sources officielles. Il aide les personnes qui veulent sortir sans devoir consulter plusieurs agendas : chaque fiche conserve sa source, son URL officielle et l’état connu de l’événement.

Le projet commence par la partie la plus difficile à rendre fiable : collecter, normaliser et surveiller les données. Les recommandations personnalisées, les comptes et les notifications viendront seulement si ce socle tient ses promesses.

## Ce qui fonctionne aujourd’hui

- catalogue web bilingue français/anglais, avec recherche et filtres par période, arrondissement, source, prix et statut;
- fiches événement avec occurrences, traductions, tarification, lieu, billetterie et lien officiel;
- connecteurs pour le jeu de données officiel des événements publics de la Ville de Montréal et la programmation de Piknic Électronik;
- connecteur Quartier des spectacles disponible en exécution explicite et activable dans la synchronisation planifiée;
- pipeline commun de collecte, validation, normalisation et persistance PostgreSQL;
- conservation temporaire des réponses brutes, provenance de chaque champ, quarantaine des données invalides et métriques de conformité;
- détection conservatrice des événements devenus indisponibles, sans transformer une disparition en annulation;
- audit interne des exécutions, erreurs, chevauchements entre sources et coûts estimés.

Le catalogue ne prétend pas couvrir tous les événements de Montréal. La priorité est la qualité, la traçabilité et la capacité à diagnostiquer un connecteur défaillant.

## Démonstration

- Interface : <https://culture-web-q1vc.onrender.com>
- API : <https://culture-api-wmrx.onrender.com/health>

L’API de santé est publique. Les routes de données nécessitent `X-API-Key` et les routes d’audit nécessitent `X-Admin-API-Key`.

## Architecture

```text
Sources officielles
        │
        ▼
Connecteurs HTTP / Scrapy
        │
        ▼
Réponses brutes → validation → normalisation → quarantaine si nécessaire
                                             │
                                             ▼
                                      PostgreSQL
                                       /       \
                                      ▼         ▼
                                  API FastAPI  Next.js
```

Le backend Python/FastAPI partage le modèle de domaine avec les jobs d’ingestion. Le frontend Next.js consomme une API privée côté serveur. Les collectes peuvent être lancées localement ou par GitHub Actions; le déploiement cible utilise Render pour les services web et Supabase pour PostgreSQL.

## Démarrage local

Prérequis : Python 3.13+, Node.js 22+ et une base SQLite locale (par défaut) ou PostgreSQL. Docker n’est pas requis.

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
npm install
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\culture-sync sync-all
```

Lancer ensuite l’API et l’interface dans deux terminaux :

```powershell
.\.venv\Scripts\uvicorn app.main:app --reload
```

```powershell
npm run dev
```

L’interface est disponible sur `http://localhost:3000` et l’API sur `http://localhost:8000`. En développement, la documentation FastAPI est disponible sur `http://localhost:8000/docs`.

Pour lancer une source précise :

```powershell
.\.venv\Scripts\culture-sync sync-montreal
.\.venv\Scripts\culture-sync sync-piknic
.\.venv\Scripts\culture-sync sync-quartier-spectacles
```

Le connecteur Quartier des spectacles est désactivé par défaut dans `sync-all`; il nécessite `QDS_INGESTION_ENABLED=true` et sa clé de recherche configurée pour une collecte réelle.

## Vérifications

```powershell
.\.venv\Scripts\python -m pytest
npm run typecheck
npm run build
```

Les fixtures locales couvrent notamment les contrats de connecteurs, la normalisation bilingue, la tarification, les statuts d’événement, la sécurité de l’API et le kernel d’ingestion.

## Structure du dépôt

```text
backend/              API, modèle de données, migrations et ingestion
frontend/             application Next.js bilingue
docs/OPERATIONS.md    procédures locales et déploiement
docs/PROJECT_DIRECTION.md
                       vision, périmètre et critères du MVP
docs/SOURCE_ROADMAP.md
                       registre priorisé des sources à ajouter
.github/workflows/    CI et synchronisation quotidienne
```

## Limites et prochaines étapes

Le prototype n’inclut pas encore de recommandations personnalisées, comptes, collections, notifications, application mobile, paiement ou promesse d’exhaustivité. Les rapprochements entre sources restent volontairement prudents : les candidats exacts sont audités, mais aucune fusion automatique agressive n’est publiée.

La feuille de route vise d’abord l’élargissement contrôlé de la couverture, la console d’observabilité des connecteurs et une validation continue de la fraîcheur, des doublons et du coût d’exploitation. Voir [docs/PROJECT_DIRECTION.md](docs/PROJECT_DIRECTION.md) et [docs/OPERATIONS.md](docs/OPERATIONS.md) pour le détail.

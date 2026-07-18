# Operations du prototype

## Developpement local

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
npm install
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\culture-sync sync-all
```

Lancer ensuite l'API et le frontend dans deux terminaux :

```powershell
.\.venv\Scripts\uvicorn app.main:app --reload
npm run dev
```

L'interface est disponible sur `http://localhost:3000`, l'API sur `http://localhost:8000` et sa documentation sur `http://localhost:8000/docs`. SQLite est utilise par defaut en developpement; Docker n'est pas requis ni utilise pour ce projet.

## Contrat du job distant

Le job distant installe le projet et l'extra de crawling depuis `pyproject.toml` avec `pip install ".[crawler]"`, puis execute :

```text
culture-sync sync-all
```

Variables requises :

- `DATABASE_URL`;
- `CULTURE_API_KEY`, partage uniquement entre le serveur Next.js et l'API;
- `CULTURE_ADMIN_API_KEY`, reserve aux controles operationnels;
- `JOB_COST_PER_SECOND_CAD`;
- `JOB_COST_PER_GB_CAD`;
- `RAW_RETENTION_DAYS` (14 en production).

Le job retourne un code non nul en cas d'echec. Son execution cree toujours un `CrawlRun`, conserve toutes les reponses brutes en cas de succes et calcule son cout estime. Les reponses brutes de plus de 14 jours sont supprimees apres une ingestion reussie; les enregistrements extraits, les evenements normalises et l'historique des executions restent conserves.

## Deploiement

Le deploiement cible doit fournir quatre composants natifs ou geres :

1. PostgreSQL;
2. service Python pour l'API avec `uvicorn app.main:app --host 0.0.0.0 --port $PORT`;
3. service Node pour le frontend avec `npm ci`, `npm run build` et `npm run start`;
4. job Python planifie quotidien avec la commande de synchronisation.

Les migrations sont lancees avec `alembic upgrade head` avant le demarrage de l'API. Une verification apres deploiement doit appeler `/health`, confirmer que les routes `/api/*` refusent les appels anonymes, executer le job et verifier les routes de donnees avec leur secret approprie.

La configuration distante est decrite dans `render.yaml` : deux services web Render connectes a un projet Supabase dedie. `DATABASE_URL` et les secrets API sont geres manuellement dans Render avec `sync: false`. Le job quotidien est defini dans `.github/workflows/sync.yml`; le secret GitHub `CULTURE_DATABASE_URL` contient la meme connexion Supabase.

Deploiement MVP actif :

- frontend : `https://culture-web-q1vc.onrender.com`;
- API : `https://culture-api-wmrx.onrender.com`;
- base active : Supabase Free, region Canada Central, projet `culture`;
- parsing : GitHub Actions, tous les jours a `09:17 UTC`, lancement manuel et test lors d'une modification du workflow;
- region Render : Ohio;
- plans : gratuits, sans carte ni achat.

Le projet Supabase Free n'a pas d'echeance fixe connue et fournit actuellement 500 Mo de base par projet. Apres migration, la base occupe environ 13,1 Mo. Supabase peut suspendre un projet gratuit inactif; la synchronisation quotidienne maintient une activite reguliere et le projet peut sinon etre restaure depuis le tableau de bord.

L'ancienne base PostgreSQL Render a ete supprimee le 18 juillet 2026. Supabase est l'unique base active et le Blueprint Render ne contient que les services `culture-api` et `culture-web`.

## Crawlers

Les sources HTML utilisent Scrapy. Les reglages communs se trouvent dans `backend/app/crawlers/settings.py` : respect de `robots.txt`, delai inter-requetes, concurrence par domaine, retries, timeout et AutoThrottle. `sync-all` planifie tous les `SpiderJob` dans un seul reactor Twisted et separe leurs sorties par source; ajouter un spider ne redemarre donc jamais le reactor. Scrapy est un moteur de collecte; chaque collecteur produit un `CollectionBatch` commun contenant les reponses, les enregistrements extraits et leurs anomalies. La validation, la quarantaine, la provenance par champ, la transaction Supabase et les metriques restent dans le kernel d'ingestion.

Chaque connecteur declare ses capacites : langues, niveau de prix, pagination, frequence, methode de collecte, volume minimal et seuils d'anomalie. La CI exige une fixture de contrat pour chaque entree du registre `CONNECTORS`. Une nouvelle entree sans fixture, sans reponse brute, avec une langue manquante ou sous son volume minimal fait echouer les tests ou degrade son crawl.

Le connecteur Quartier des spectacles est désactivé dans `sync-all` par défaut. Son smoke test live peut être lancé explicitement avec `culture-sync sync-quartier-spectacles`; le workflow de production l’active avec `QDS_INGESTION_ENABLED=true`. Sa clé Algolia Search-only publique est injectée par le secret GitHub Actions `QDS_ALGOLIA_SEARCH_KEY` et ne doit pas être inscrite dans le dépôt.

Piknic Electronik lit les pages FR et EN et leur donne d'hydratation JSON. Cette derniere contient les mois non rendus dans le HTML initial. Le connecteur fusionne les scenes d'une meme session et publie la saison a venir avec sa billetterie, son image, sa programmation et son statut gratuit ou payant.

Les evenements ne sont jamais supprimes parce qu'ils disparaissent d'un crawl. Les titres Montreal explicitement prefixes ou suffixes par `annule` et ceux prefixes par `reporte` alimentent le statut structure correspondant. Une disparition sans signal explicite produit `unavailable`, ce qui conserve la fiche sans conclure a tort a une annulation. Une erreur d'extraction, une langue manquante, une mise en quarantaine ou une chute de volume au-dela du seuil suspend cette detection pour le crawl concerne.

Une occurrence conserve toujours `starts_on` et `ends_on` pour les evenements a la journee. Elle peut aussi conserver `starts_at` et `ends_at` avec fuseau horaire. Son `occurrence_key` permet plusieurs representations le meme jour. `Event.canonical_key` prepare le rapprochement multisource, mais aucune fusion automatique agressive n'est encore activee.

## Audit interne

Les routes suivantes exigent `X-Admin-API-Key` :

- `GET /api/quality/sources` : capacites, derniere execution, variation de volume, anomalies et conformite native de chaque champ par source;
- `GET /api/quality/overlaps` : role, priorite, couverture incrementale et candidats exacts au chevauchement par source; cette route ne fusionne jamais les evenements;
- `GET /api/crawls/{id}/records` : donnees extraites, origine de chaque champ et anomalies;
- `GET /api/crawls/{id}/records?validation_status=quarantined` : elements refuses;
- `GET /api/crawls/{id}/responses` : URL, langue, empreinte et apercu des reponses brutes;
- `GET /api/costs` : consommation mensuelle estimee.

Les origines possibles sont `native`, `missing`, `inferred`, `enriched` et `unparsed`. Une execution contenant un enregistrement invalide le met en quarantaine et suspend la detection des disparitions pour ce crawl afin d'eviter des changements de statut provoques par un parseur casse.

Chaque connecteur actif doit aussi posseder une politique dans `app/ingestion/source_policy.py`. Une source directe a priorite sur un agregateur territorial. L'audit d'overlap est volontairement conservateur : il ne signale automatiquement que les evenements ayant exactement la meme cle canonique (titre normalise, date de debut et lieu). Les rapprochements approximatifs restent hors publication et doivent d'abord etre inspectes.

## Contrainte d'entreprise

Docker est inutilisable dans l'environnement de l'entreprise. Les fournisseurs capables de construire directement depuis le depot avec des runtimes Python et Node sont donc privilegies. D'autres mecanismes d'isolation ou d'execution distante restent admissibles s'ils sont accessibles et conformes aux politiques de l'entreprise.

## Cout

Les tarifs du fournisseur doivent etre convertis en cout CAD par seconde d'execution et par gigaoctet transfere. Le cumul est accessible aux operations par `/api/costs` avec `X-Admin-API-Key`; les frais fixes de base de donnees et d'hebergement doivent etre suivis separement dans le tableau de facturation du fournisseur.

Mesure du 18 juillet 2026 : 1 010 evenements extraits depuis 2,363 Mo et migres vers Supabase. Le premier import non optimise a pris 374,905 s; l'import groupe de validation a pris 4,284 s et le workflow complet 24 s. GitHub Actions, Supabase et les deux services Render restent sous leurs offres gratuites, donc le cout variable enregistre est `0,000000 $ CA`; le budget experimental expose reste fixe a `50 $ CA` par mois.

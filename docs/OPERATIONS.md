# Operations du prototype

## Developpement local

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
npm install
.\.venv\Scripts\alembic upgrade head
.\.venv\Scripts\culture-sync sync-montreal
```

Lancer ensuite l'API et le frontend dans deux terminaux :

```powershell
.\.venv\Scripts\uvicorn app.main:app --reload
npm run dev
```

L'interface est disponible sur `http://localhost:3000`, l'API sur `http://localhost:8000` et sa documentation sur `http://localhost:8000/docs`. SQLite est utilise par defaut en developpement; Docker n'est pas requis ni utilise pour ce projet.

## Contrat du job distant

Le service distant installe le projet Python depuis `pyproject.toml` avec `pip install .`, puis execute :

```text
culture-sync sync-montreal
```

Variables requises :

- `DATABASE_URL`;
- `CULTURE_API_KEY`, partage uniquement entre le serveur Next.js et l'API;
- `CULTURE_ADMIN_API_KEY`, reserve aux controles operationnels;
- `JOB_COST_PER_SECOND_CAD`;
- `JOB_COST_PER_GB_CAD`;
- `RAW_RETENTION_DAYS` (14 en production).

Le job retourne un code non nul en cas d'echec. Son execution cree toujours un `CrawlRun`, conserve la reponse brute en cas de succes et calcule son cout estime. Les reponses brutes de plus de 14 jours sont supprimees apres une ingestion reussie; les evenements normalises et l'historique des executions restent conserves.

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

L'ancienne base PostgreSQL Render gratuite expire le 16 aout 2026. Elle n'est plus utilisee par l'API ni par GitHub Actions, mais reste disponible temporairement comme solution de repli jusqu'a validation durable de Supabase. Son expiration ne menace donc plus les donnees de production actives.

## Contrainte d'entreprise

Docker est inutilisable dans l'environnement de l'entreprise. Les fournisseurs capables de construire directement depuis le depot avec des runtimes Python et Node sont donc privilegies. D'autres mecanismes d'isolation ou d'execution distante restent admissibles s'ils sont accessibles et conformes aux politiques de l'entreprise.

## Cout

Les tarifs du fournisseur doivent etre convertis en cout CAD par seconde d'execution et par gigaoctet transfere. Le cumul est accessible aux operations par `/api/costs` avec `X-Admin-API-Key`; les frais fixes de base de donnees et d'hebergement doivent etre suivis separement dans le tableau de facturation du fournisseur.

Mesure du 18 juillet 2026 : 1 010 evenements extraits depuis 2,363 Mo et migres vers Supabase. Le premier import non optimise a pris 374,905 s; l'import groupe de validation a pris 4,284 s et le workflow complet 24 s. GitHub Actions, Supabase et les deux services Render restent sous leurs offres gratuites, donc le cout variable enregistre est `0,000000 $ CA`; le budget experimental expose reste fixe a `50 $ CA` par mois.

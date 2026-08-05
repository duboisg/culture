# Culture

Culture is a bilingual catalog of Montreal cultural events, populated directly from official sources. It helps people find worthwhile events without checking multiple calendars: every listing keeps its source, official URL, and known event status.

The project starts with the hardest part to make trustworthy: collecting, normalizing, and monitoring event data. Personalized recommendations, accounts, and notifications will come only after this foundation proves reliable.

## What works today

- bilingual French/English web catalog with search and filters for date range, borough, source, price, and status;
- event pages with occurrences, translations, pricing, venue, ticketing, and official links;
- connectors for the City of Montreal’s official public-events dataset and Piknic Électronik’s programming;
- a Quartier des spectacles connector available for explicit runs and activatable in scheduled synchronization;
- shared collection, validation, normalization, and PostgreSQL persistence pipeline;
- temporary raw-response retention, field-level provenance, invalid-data quarantine, and compliance metrics;
- conservative detection of events that become unavailable, without interpreting a disappearance as a cancellation;
- internal audits for crawl runs, errors, source overlap, and estimated costs.
- GitHub Actions automation that runs the source sync daily, applies database migrations, and writes the refreshed catalog directly to Supabase.

The catalog does not claim to cover every event in Montreal. Its priority is data quality, traceability, and the ability to diagnose a broken connector.

## Demo

- Web interface: <https://culture-web-q1vc.onrender.com>
- API health check: <https://culture-api-wmrx.onrender.com/health>

The health endpoint is public. Data routes require `X-API-Key`; audit routes require `X-Admin-API-Key`.

## Architecture

```text
Official sources
        │
        ▼
HTTP / Scrapy connectors
        │
        ▼
Raw responses → validation → normalization → quarantine when needed
                                             │
                                             ▼
                                      PostgreSQL
                                       ▲         │
                                       │         ▼
                         GitHub Actions sync  FastAPI API
                         (scheduled/manual)        │
                                                   ▼
                                               Next.js
```

The Python/FastAPI backend shares its domain model with the ingestion jobs. The daily GitHub Actions workflow checks out the repository, installs the crawler, applies migrations, and runs `culture-sync sync-all` against the Supabase database. It can also be triggered manually or automatically when ingestion code changes. The Next.js frontend consumes a server-side private API; the deployed web services run on Render.

## Local development

Requirements: Python 3.13+, Node.js 22+, and either the default local SQLite database or PostgreSQL. Docker is not required.

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\\.venv\\Scripts\\python -m pip install -e ".[dev]"
npm install
.\\.venv\\Scripts\\alembic upgrade head
.\\.venv\\Scripts\\culture-sync sync-all
```

Start the API and frontend in separate terminals:

```powershell
.\\.venv\\Scripts\\uvicorn app.main:app --reload
```

```powershell
npm run dev
```

The frontend runs at `http://localhost:3000` and the API at `http://localhost:8000`. During development, FastAPI documentation is available at `http://localhost:8000/docs`.

To run one source explicitly:

```powershell
.\\.venv\\Scripts\\culture-sync sync-montreal
.\\.venv\\Scripts\\culture-sync sync-piknic
.\\.venv\\Scripts\\culture-sync sync-quartier-spectacles
```

The Quartier des spectacles connector is disabled by default in `sync-all`; a live run requires `QDS_INGESTION_ENABLED=true` and its search key to be configured.

## Verification

```powershell
.\\.venv\\Scripts\\python -m pytest
npm run typecheck
npm run build
```

The local fixtures cover connector contracts, bilingual normalization, pricing, event statuses, API security, and the ingestion kernel.

## Repository structure

```text
backend/                 API, data model, migrations, and ingestion
frontend/                bilingual Next.js application
docs/OPERATIONS.md       local and deployment procedures
docs/PROJECT_DIRECTION.md
                         product direction, scope, and MVP criteria
docs/SOURCE_ROADMAP.md
                         prioritized source register
.github/workflows/       CI and daily synchronization
```

## Limits and next steps

The prototype does not yet include personalized recommendations, accounts, collections, notifications, a native mobile app, payments, or a promise of completeness. Cross-source matching remains deliberately conservative: exact candidates are audited, but no aggressive automatic merge is published.

The roadmap focuses first on controlled coverage expansion, connector observability, and continuous measurement of freshness, duplicates, and operating cost. See [docs/PROJECT_DIRECTION.md](docs/PROJECT_DIRECTION.md) and [docs/OPERATIONS.md](docs/OPERATIONS.md) for details.

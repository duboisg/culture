# Culture

Culture is an open-source, bilingual catalog of Montreal cultural events collected from official sources. It helps people discover worthwhile events without checking many calendars, while keeping each listing's source, official URL, and known status visible.

Before an event reaches the catalog, its source response is normalized into a shared model, checked for validation problems, and retained with provenance. Missing source records are not automatically marked as cancelled.

## What works today

- French/English web catalog with search and filters for dates, borough, source, price, and status
- Event pages with occurrences, translations, pricing, venues, ticketing, and official links
- Connectors for the City of Montreal open-data events dataset and Piknic Électronik
- Quartier des spectacles connector available for explicit runs and scheduled synchronization
- Shared ingestion pipeline with validation, normalization, provenance, quarantine, and PostgreSQL persistence
- Conservative unavailable-event detection that does not interpret disappearance as cancellation
- Daily GitHub Actions synchronization, database migrations, and deployed Render services

The catalog does not claim complete coverage of Montreal. Its current priority is data quality, traceability, and diagnosable connectors.

## Demo

- Web app: <https://culture-web-q1vc.onrender.com>
- API health check: <https://culture-api-wmrx.onrender.com/health>

The health endpoint is public. Data and audit routes require API keys in the deployed environment.

## Architecture

```text
Official sources
        |
        v
HTTP / Scrapy connectors
        |
        v
Raw responses -> validation -> normalization -> quarantine when needed
                                             |
                                             v
                                      PostgreSQL
                                       ^       |
                                       |       v
                         GitHub Actions sync  FastAPI API
                         (scheduled/manual)        |
                                                   v
                                               Next.js
```

Connectors produce a shared domain model rather than writing directly to the database. Raw responses, field-level provenance, validation issues, crawl runs, and source overlap remain available for diagnosis.

## Local development

Requirements: Python 3.13+, Node.js 22+, and SQLite or PostgreSQL. Docker is not required.

```powershell
Copy-Item .env.example .env
python -m venv .venv
.\.venv\Scripts\python -m pip install -e ".[dev]"
npm install
.\.venv\Scripts\alembic upgrade head
```

Start the API and frontend in separate terminals:

```powershell
.\.venv\Scripts\uvicorn app.main:app --reload
npm run dev
```

The frontend runs at `http://localhost:3000`, the API at `http://localhost:8000`, and FastAPI documentation at `http://localhost:8000/docs`.

To run ingestion locally, configure the required environment variables and use:

```powershell
.\.venv\Scripts\culture-sync sync-all
.\.venv\Scripts\culture-sync sync-montreal
.\.venv\Scripts\culture-sync sync-piknic
```

The Quartier des spectacles connector requires `QDS_INGESTION_ENABLED=true` and its search key.

## Verification

```powershell
.\.venv\Scripts\ruff check backend
.\.venv\Scripts\python -m pytest
npm run typecheck
npm run build
```

Fixtures cover connector contracts, bilingual normalization, pricing, event statuses, API security, and the ingestion kernel.

## Scope and limitations

This prototype does not include accounts, personalized recommendations, collections, notifications, a native mobile app, payments, or a promise of completeness. Cross-source matching remains deliberately conservative and ambiguous cases stay auditable.

See [the project direction](docs/PROJECT_DIRECTION.md), [the technical brief](docs/TECHNICAL_BRIEF.md), [the source roadmap](docs/SOURCE_ROADMAP.md), and [operations documentation](docs/OPERATIONS.md) for more detail.

## Contributing and license

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). The code is licensed under the [MIT License](LICENSE); data obtained from third-party sources remains subject to the terms and licenses of those sources.

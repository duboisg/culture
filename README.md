# Culture

Culture is an open-source bilingual catalog of Montreal cultural events collected from official sources. It replaces the need to check many calendars while keeping provenance and known availability visible on every listing.

Before an event reaches the catalog, its source response is normalized and validated while provenance is retained. Missing source records are not automatically marked as cancelled.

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

Connectors produce a shared domain model rather than writing directly to the database. Their raw responses and provenance remain available alongside crawl diagnostics.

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
npm run verify
```

The repository-owned verification entry point runs Ruff, pytest, the frontend typecheck, and the production frontend build without formatting or changing source files. Fixtures exercise connector and ingestion contracts, including bilingual normalization and API security.

## Scope and limitations

This prototype deliberately omits several product layers:

- **Personal use:** there are no accounts, saved collections, or personalized recommendations.
- **Distribution:** there are no notifications or native mobile application.
- **Commerce:** the catalog does not process payments.
- **Coverage:** it does not claim to list every Montreal event.

Cross-source matching remains deliberately conservative and ambiguous cases stay auditable.

More detail is organized by concern:

- [Project direction](docs/PROJECT_DIRECTION.md) describes product intent and scope.
- [Technical brief](docs/TECHNICAL_BRIEF.md) explains the implementation.
- [Source roadmap](docs/SOURCE_ROADMAP.md) tracks connector coverage.
- [Operations documentation](docs/OPERATIONS.md) covers deployment and synchronization.

## Contributing and license

Contributions are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). The code is licensed under the [MIT License](LICENSE); data obtained from third-party sources remains subject to the terms and licenses of those sources.

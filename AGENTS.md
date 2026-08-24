# Repository guidance for coding agents

## Architecture

- `backend/app/connectors/` retrieves and normalizes official source data into the shared ingestion contracts. Connectors must not write directly to the database.
- `backend/app/ingestion/` owns validation, identity, source policy, and connector contracts. Preserve raw-source provenance and quarantine invalid records rather than silently discarding them.
- `backend/app/services/` coordinates persistence; `backend/app/main.py` exposes the FastAPI application; `backend/app/cli.py` exposes synchronization commands.
- `backend/migrations/` contains the ordered Alembic schema history. Database model changes and migrations must stay in sync.
- `frontend/app/` is the Next.js catalog. Keep French and English content, explicit fallback behavior, source attribution, availability, pricing, and event status visible where the existing UI exposes them.
- `backend/tests/` and its fixtures cover ingestion, connector, API security, and lifecycle behavior. Repository-level Python and Node configuration lives in `pyproject.toml` and `package.json`.

## Working guardrails

- Keep changes focused on the requested objective. Do not broaden product scope or change documented behavior without explicit direction.
- Treat official-source provenance and raw responses as durable data. Do not infer cancellation from a missing source record or weaken conservative event matching.
- Route new connectors through the shared contracts and ingestion service. Respect source terms, rate limits, retries, and feature flags.
- Never commit credentials, `.env` files, local databases, private source data, build output, caches, or dependency directories.
- Do not edit generated files such as `frontend/next-env.d.ts` unless the generating tool intentionally changes them. Review lockfile changes and commit them only when dependencies change.
- Add or update tests and fixtures when behavior changes. Use Alembic for schema changes; do not rewrite migration history that may already be deployed.
- Preserve API authentication boundaries. Do not expose protected data or log secrets, API keys, or sensitive request headers.
- Do not run ingestion against live services or production data during verification unless the task explicitly requires and authorizes it.
- Automated delivery may push a verified commit directly to the requested base branch. Never force-push. Immediately before delivery, refetch the remote base and stop if its SHA differs from the SHA resolved at the start of the run.

## Verification

Install the Python development dependencies and Node dependencies described in `README.md`, then run the repository-owned, non-mutating verification entry point from the repository root:

```powershell
npm run verify
```

This runs Ruff, the backend test suite, the frontend typecheck, and the frontend production build. It must not format files, update snapshots, apply migrations, or contact production services.

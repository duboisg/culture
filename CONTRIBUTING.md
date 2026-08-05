# Contributing

Thanks for helping improve Culture.

## Before you start

Please open an issue for a substantial feature or a new data source before submitting a pull request. Connector changes should explain the source's official URL, access method, update frequency, and any relevant terms of use.

## Development

1. Copy `.env.example` to `.env` and configure only local credentials.
2. Install the Python and Node.js dependencies described in the [README](README.md).
3. Run the checks before opening a pull request:

```powershell
.\.venv\Scripts\ruff check backend
.\.venv\Scripts\python -m pytest
npm run typecheck
npm run build
```

Keep changes focused, preserve source attribution, and add or update fixtures and tests for ingestion behavior. Never commit secrets, local databases, raw private data, or credentials.

## Pull requests

Describe the user-visible or operational outcome, the sources affected, and how you verified the change. Pull requests should pass CI and keep the documented limits of the project explicit.

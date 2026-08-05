# Security policy

## Reporting a vulnerability

Please do not report security vulnerabilities in a public issue. Contact the repository owner privately through [GitHub](https://github.com/duboisg) and include the affected component, reproduction steps, and potential impact.

Do not include live credentials or personal data in a report. The project does not currently promise a formal response-time SLA, but reports will be reviewed as soon as possible.

## Deployment guidance

Keep `.env` files, database URLs, API keys, and provider credentials outside version control. Rotate any credential that may have been exposed and use GitHub Actions or hosting-provider secrets for deployed jobs.

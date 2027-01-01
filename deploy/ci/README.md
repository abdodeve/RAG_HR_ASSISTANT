# deploy/ci

The CI workflow lives in `.github/workflows/ci.yml` (GitHub only looks for workflows there). It runs on every push to `main` and every pull request:

1. **test**: starts PostgreSQL + pgvector as a service, `uv sync --frozen`, `ruff check`, `ruff format --check`, `pytest` (no API key needed: the LLM is faked).
2. **security**: `pip-audit` (dependency vulnerabilities; one documented ignore, see `docs/SECURITY.md`) and gitleaks (secrets in git history).

> Status: implemented (phase 9). Build/deploy jobs come in phase 10.

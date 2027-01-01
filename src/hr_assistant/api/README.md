# src/hr_assistant/api

The HTTP service (phases 8 and 9, decision D-013).

- `app.py`: `create_app(settings, store, client, metrics)` with `GET /health`, `POST /ask`, `GET /documents`, `GET /metrics`, API-key roles, rate limiting, request IDs, JSON request logs, consistent errors.

Run: `uv run uvicorn hr_assistant.api.app:create_app --factory --port 8000`, then open http://127.0.0.1:8000/docs. Needs `API_KEYS` in `.env` (see `docs/SETUP.md` step 12).

> Status: implemented.

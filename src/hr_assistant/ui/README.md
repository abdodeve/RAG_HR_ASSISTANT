# src/hr_assistant/ui

A small Streamlit chat screen **for testing the API by hand** (decision D-015). It is not a product UI: no login, no streaming, one user.

| File | Purpose |
|---|---|
| `client.py` | Calls the running FastAPI service (`/ask`, `/health`). Turns every failure into a readable `ApiReply`. No Streamlit inside, so it is unit-tested alone. |
| `streamlit_app.py` | The screen itself (chat, role switch, sources, details). |

The screen imports none of the retrieval or generation code: it tests the real API, including keys, roles, rate limits and error messages. API keys are read on the server side from `.env` (`API_KEYS`) and never shown in the page.

Run (two terminals): see `docs/SETUP.md`.

> Status: client implemented; screen in progress.

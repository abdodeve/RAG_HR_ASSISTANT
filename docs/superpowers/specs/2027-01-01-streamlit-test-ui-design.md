# Streamlit test chat screen: design

Short design (small change). Agreed in conversation on 2027-01-01.

## Intent
A chat screen **for the project owner only, for testing**. It lets them ask questions like a user would and see exactly what the FastAPI service returns, including the employee/HR role difference. It replaces typing `curl` commands or using `/docs`.

## Goals
- Chat box with on-screen history, calling `POST /ask` of the running API over HTTP (the UI imports none of the RAG code, so it tests the real API: auth, roles, rate limit, validation, error shapes).
- Sidebar: API URL, role switch (`employee` / `hr`), "New chat" button, API health indicator.
- Under each answer: cited sources (file, section, location, score) and a collapsible "Details" box (request ID, role, refused flag, latency).
- API errors (401, 422, 429, 5xx, API not running) are shown as readable messages with the request ID, never as a crash.

## Non-goals and anti-goals
- No login, no deployment, no streaming, no multi-user use.
- **Anti-goal:** the API key must never reach the browser or the page. The keys are read on the server side from `.env` (`API_KEYS`).
- No change to the API. Showing retrieved-but-uncited chunks would need an API change: left out (my call, revisit if testing shows a need).
- The API has no conversation memory, so each question is independent. The history is display only, and the screen says so.

## Constraints
- `AGENTS.md`: a new front-end framework needs a logged decision → `docs/DECISIONS.md` D-015.
- Keep the UI file thin; put HTTP logic in a separate module that is unit-tested without Streamlit.
- Streamlit goes in the **dev** dependency group (it is a testing tool; CI's `uv sync --frozen` already installs dev, so the UI tests run in CI). `httpx` becomes a runtime dependency.

## Approaches
| Option | Trade-off |
|---|---|
| **Streamlit calling the API (chosen)** | One Python file, built-in chat widgets, API key stays server-side, no CORS. Plain look. |
| Gradio | Equally easy, less flexible for citations and details. |
| React/Vue/HTML+JS | Needs Node, CORS, and the API key would sit in the browser. Too heavy for a test screen. |
| Streamlit importing `ask()` directly | Simpler, but would test the RAG code and skip the API, which is the point of the screen. |

## Left to the builder
Exact layout and wording, how the history is stored in `st.session_state`, and the test method for the UI (Streamlit's `AppTest` is the suggested one).

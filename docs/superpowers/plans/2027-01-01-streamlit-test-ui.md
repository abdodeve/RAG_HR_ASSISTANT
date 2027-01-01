# Streamlit Test Chat Screen Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Streamlit chat screen, for the owner's testing only, that calls the running FastAPI service (`POST /ask`) and shows answers, cited sources and request details for an `employee` or `hr` API key.

**Architecture:** `hr_assistant/ui/client.py` holds all HTTP logic (pure Python, unit-tested with `httpx.MockTransport`). `hr_assistant/ui/streamlit_app.py` is a thin Streamlit script that only draws widgets and calls the client through the module attribute (`client.ask_api`) so tests can patch it. Keys are read server-side from `.env` via `load_settings()`; the UI imports none of the retrieval/generation code.

**Tech Stack:** Python 3.11+, Streamlit (dev dependency group), httpx (runtime), pytest with `streamlit.testing.v1.AppTest`.

**Spec:** `docs/superpowers/specs/2027-01-01-streamlit-test-ui-design.md`

## Global Constraints

- Streamlit goes in the **dev** group: `uv add --dev streamlit`. `httpx` becomes runtime: `uv add httpx` (it is currently dev-only). Commit `pyproject.toml` and `uv.lock` together.
- Use `UV_LINK_MODE=copy` for `uv` commands (OneDrive locks files); if `uv run` fails, call `.venv/Scripts/python -m pytest` directly.
- The API key must never be rendered in the page, written to `st.session_state` display text, or logged. Show the role name only.
- No change to any file under `src/hr_assistant/api/`.
- Ruff must pass: `ruff check .` and `ruff format --check .` (line length 100).
- `AGENTS.md`: record the framework choice as **D-015** in `docs/DECISIONS.md`; add new terms to `docs/GLOSSARY.md`; every new directory gets a `README.md`; do not commit unless asked.
- The screen must say that each question is independent (the API has no conversation memory).

## Review Focus

- API not running (connection refused / timeout): a readable "API unreachable" message, no traceback.
- Wrong or missing key (401) and rate limit (429): show the API's `error.code`, `error.message` and `request_id`.
- Question over 1000 characters (API answers 422): shown as an error, the chat keeps working.
- No key configured in `.env` for the selected role: the role is not selectable; if no key exists at all, a warning replaces the chat box.
- Answer text containing `$`, `<script>` or markdown characters: rendered as plain text, HTML never enabled.
- A refused answer ("I don't know…") is visibly marked and has no sources.

---

### Task 1: API client module

**Files:**
- Modify: `pyproject.toml`, `uv.lock` (via `uv add`), `src/hr_assistant/core/settings.py`, `.env.example`
- Create: `src/hr_assistant/ui/__init__.py` (empty), `src/hr_assistant/ui/client.py`, `src/hr_assistant/ui/README.md`
- Test: `tests/unit/ui/test_client.py`, `tests/unit/core/test_settings.py` (one added test)

**Interfaces:**
- Produces (later tasks rely on these exact names):
  ```python
  @dataclass(frozen=True)
  class ApiReply:
      ok: bool
      answer: str = ""
      refused: bool = False
      sources: list[dict] = field(default_factory=list)  # as returned: file_name, section, location, score
      request_id: str = ""
      error_code: str = ""      # API's error.code, or "unreachable" / "bad_response"
      error_message: str = ""
      latency_ms: int = 0

  def ask_api(base_url: str, api_key: str, question: str, category: str | None = None,
              timeout: float = 60.0, transport: httpx.BaseTransport | None = None) -> ApiReply
  def check_health(base_url: str, timeout: float = 3.0,
                   transport: httpx.BaseTransport | None = None) -> bool
  def pick_keys(api_keys: dict[str, str]) -> dict[str, str]   # role -> first key configured for it
  ```
- `Settings` gains `api_url: str = "http://127.0.0.1:8000"`, read from env var `API_URL` in `load_settings()`.

- [ ] **Step 1: Add dependencies.** Run `UV_LINK_MODE=copy uv add httpx` then `UV_LINK_MODE=copy uv add --dev streamlit`. Check `.venv/Scripts/python -c "import httpx, streamlit; print(streamlit.__version__)"` prints a version. (If httpx stays listed under the dev group too, remove the duplicate entry.)

- [ ] **Step 2: Write the failing tests** in `tests/unit/ui/test_client.py`, using `httpx.MockTransport` handlers:
  - `test_ask_api_returns_answer_and_sources`: handler returns 200 with `{"answer": "25 days [1].", "refused": false, "sources": [{"file_name": "01_employee_handbook.pdf", "section": "3. Leave Policy", "location": "page 1", "score": 0.8}], "request_id": "abc12345"}`; assert `reply.ok`, `reply.answer`, `reply.sources[0]["file_name"]`, `reply.request_id == "abc12345"`, `reply.latency_ms >= 0`.
  - `test_ask_api_sends_key_header_and_json_body`: handler records the request; assert header `x-api-key == "k"`, path `/ask`, JSON body `{"question": "hi there", "category": None}` sent with `category` omitted when `None` (assert `"category" not in body`).
  - `test_ask_api_maps_api_errors` (parametrize 401 `unauthorized`, 422 `invalid_request`, 429 `rate_limited`): handler returns `{"error": {"code": ..., "message": "m", "request_id": "r1234567"}}`; assert `not reply.ok`, `error_code`, `error_message == "m"`, `request_id == "r1234567"`.
  - `test_ask_api_unreachable`: handler raises `httpx.ConnectError("boom")`; assert `error_code == "unreachable"` and `"boom"` not required in the message, no exception escapes. Same for `httpx.ReadTimeout`.
  - `test_ask_api_non_json_response`: handler returns 502 with text `<html>`; assert `error_code == "bad_response"`.
  - `test_base_url_trailing_slash_is_ignored`: `base_url="http://x/"` still requests `/ask` (no `//ask`).
  - `test_check_health`: 200 → `True`; 503 → `False`; `ConnectError` → `False`.
  - `test_pick_keys_takes_the_first_key_per_role`: `{"a": "hr", "b": "employee", "c": "hr"}` → `{"hr": "a", "employee": "b"}`; `{}` → `{}`.
  - In `tests/unit/core/test_settings.py` add `test_api_url_has_a_local_default`: `Settings().api_url == "http://127.0.0.1:8000"`.

- [ ] **Step 3: Run to verify failure.** `.venv/Scripts/python -m pytest tests/unit/ui tests/unit/core/test_settings.py -q`. Expected: FAIL (module `hr_assistant.ui.client` not found; `api_url` missing).

- [ ] **Step 4: Implement** `client.py` per the Interfaces block. One `httpx.Client(transport=transport, timeout=timeout)` per call; time the call with `time.perf_counter()`; catch `httpx.HTTPError` → `unreachable`; a non-2xx response whose JSON has `error` maps to that error's fields, any other non-JSON or unexpected body → `bad_response`. Add `api_url` to `Settings` and `load_settings()` (env `API_URL`), and add `API_URL=http://127.0.0.1:8000` with a one-line comment to `.env.example` (`test_env_example_lists_every_setting_the_code_reads` enforces this). Add `src/hr_assistant/ui/README.md` (purpose, how to run, "test tool, not production").

- [ ] **Step 5: Run tests.** `.venv/Scripts/python -m pytest tests/unit -q` then `.venv/Scripts/python -m ruff check . && .venv/Scripts/python -m ruff format --check .`. Expected: all pass, ruff clean.

- [ ] **Step 6: Commit** (only if the owner asks): `git add -A && git commit -m "Add API client for the Streamlit test screen"`.

---

### Task 2: Streamlit chat screen, docs, manual check

**Files:**
- Create: `src/hr_assistant/ui/streamlit_app.py`
- Test: `tests/unit/ui/test_streamlit_app.py`
- Modify: `docs/DECISIONS.md` (D-015), `docs/GLOSSARY.md`, `docs/SETUP.md` (new step "Chat screen"), `README.md` (one line), `tests/unit/README.md` (ui row)

**Interfaces:**
- Consumes: `hr_assistant.ui.client` (`ApiReply`, `ask_api`, `check_health`, `pick_keys`) and `hr_assistant.core.settings.load_settings`. The script must call `client.ask_api(...)` and `client.check_health(...)` via the module (`from hr_assistant.ui import client`), so tests can `monkeypatch.setattr(client, "ask_api", fake)`.
- Produces: a runnable app: `uv run streamlit run src/hr_assistant/ui/streamlit_app.py`.

- [ ] **Step 1: Write the failing tests** in `tests/unit/ui/test_streamlit_app.py` with `streamlit.testing.v1.AppTest.from_file(<path to streamlit_app.py>)`. Fixture sets env `API_KEYS=hr-key:hr,emp-key:employee`, `OPENROUTER_API_KEY=x` is not needed, and patches `client.check_health` → `True` and `client.ask_api` → a fake that records `(api_key, question)` and returns an `ApiReply` (`ok=True`, answer `"25 days [1]."`, one source, `request_id="abc12345"`). Assert, using `at.chat_input[0].set_value("How many days?").run()`:
  - `test_question_shows_answer_and_source`: a chat message contains `"25 days [1]."`; page text contains `"01_employee_handbook.pdf"` and `"3. Leave Policy"`; `at.exception` is empty.
  - `test_role_switch_changes_the_key_used`: default role is `employee` → fake saw `"emp-key"`; after `at.sidebar.radio[0].set_value("hr").run()` and another question → `"hr-key"`. Assert `"hr-key"` and `"emp-key"` appear nowhere in the rendered page text.
  - `test_api_error_is_shown_not_raised`: fake returns `ApiReply(ok=False, error_code="rate_limited", error_message="Too many requests", request_id="r1234567")`; `at.error` has one entry containing `rate_limited` and `r1234567`; no exception; a second question still works.
  - `test_unreachable_api_message`: `error_code="unreachable"` → an error mentioning the API URL/`uvicorn`.
  - `test_refused_answer_is_marked`: `refused=True`, no sources → page shows a "refused"/"I don't know" marker and no source list.
  - `test_no_keys_configured`: `API_KEYS=""` → `at.warning` present and `at.chat_input` empty.
  - `test_only_configured_roles_are_selectable`: `API_KEYS=emp-key:employee` → radio options are `["employee"]`.
  - `test_new_chat_clears_history`: after one question, clicking the sidebar "New chat" button leaves zero chat messages.
  - `test_markdown_characters_are_plain_text`: answer `"Costs $5 and $10 <script>x</script>"` renders with no exception, and the script tag is not executed (AppTest exposes the text; assert the raw string is present in a markdown/text element).

- [ ] **Step 2: Run to verify failure.** `.venv/Scripts/python -m pytest tests/unit/ui/test_streamlit_app.py -q`. Expected: FAIL (file not found).

- [ ] **Step 3: Implement `streamlit_app.py`.** Before writing Streamlit code, invoke the `developing-with-streamlit` skill to use the reference docs of the installed version. Layout: `st.set_page_config(page_title="HR Assistant (test)")`; title; caption "Test screen. Each question is independent: the API has no conversation memory." Sidebar: `st.text_input("API URL", value=settings.api_url)`, `st.radio("Role", options=sorted(keys))` (only roles with a key), `st.button("New chat")` (clears `st.session_state.messages`), and a health line from `client.check_health` (`st.success`/`st.error`). Keys come from `pick_keys(load_settings().api_keys)`; never displayed. History in `st.session_state.messages` as dicts `{"role", "content", "reply"}`; re-render all messages each run, each assistant message showing the answer (plain `st.markdown`, `unsafe_allow_html` never set; escape `$` so it is not read as math), a "refused" caption when `reply.refused`, a bullet list `file_name, section, location (score)` for sources, and `st.expander("Details")` with request ID, role name, refused flag and latency. Errors use `st.error(f"{error_code}: {error_message} (request {request_id})")`; `unreachable` also says to start the API with `uvicorn hr_assistant.api.app:create_app --factory --port 8000`. No key at all → `st.warning` pointing to `API_KEYS` in `.env` and no chat input.

- [ ] **Step 4: Run the UI tests, then the whole suite and lint.** `.venv/Scripts/python -m pytest -q` and `.venv/Scripts/python -m ruff check . && .venv/Scripts/python -m ruff format --check .`. Expected: all pass (previously 144 tests plus the new ones), ruff clean.

- [ ] **Step 5: Docs.** Add D-015 to `docs/DECISIONS.md` (context, decision, alternatives from the spec's table, consequences: dev-group dependency, UI tests run in CI, no conversation memory). Add glossary rows: Streamlit, AppTest, session state. Add a `docs/SETUP.md` step: set `API_KEYS` in `.env`, start the API, then `uv run streamlit run src/hr_assistant/ui/streamlit_app.py`, open http://localhost:8501. One line in `README.md` and a `ui/` row in `tests/unit/README.md`.

- [ ] **Step 6: Manual check (real services).** In one terminal: `uv run uvicorn hr_assistant.api.app:create_app --factory --port 8000`; in another: `uv run streamlit run src/hr_assistant/ui/streamlit_app.py`. Ask "What is the salary band for a Senior employee?" as `employee` (expect refusal, no sources) and as `hr` (expect an answer citing `04_compensation_and_benefits.pdf`). Stop the API and ask again (expect the "unreachable" message). Stop both processes you started.

- [ ] **Step 7: Commit** (only if the owner asks), as the owner's git user with no Claude attribution: `git add -A && git commit -m "Add Streamlit test chat screen"`.

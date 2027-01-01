# Setup

Verified on Windows 11 (PowerShell) during Phase 0.

## Tools to install

1. Python 3.11+ (tested with 3.13)
2. Git
3. [uv](https://docs.astral.sh/uv/) (dependency and virtual-environment manager, see D-003 in DECISIONS.md)
4. Docker Desktop (needed from Phase 5)
5. VS Code (or another editor); optionally Jupyter
6. An [OpenRouter](https://openrouter.ai) account and API key

## Steps

1. Clone the repository and `cd` into it.
2. Install dependencies. This creates `.venv/` and installs the exact versions pinned in `uv.lock`:
   ```
   uv sync
   ```
3. Create your secrets file and fill it in. Never commit `.env`:
   ```
   cp .env.example .env        # PowerShell: Copy-Item .env.example .env
   ```
   Set `OPENROUTER_API_KEY`. For the smoke test, also set `CHAT_MODEL` and `EMBEDDING_MODEL`
   (for example `deepseek/deepseek-v4.1-flash-1214` and `cohere/embed-multilingual-v3.0`;
   an embedding model must be a real *embedding* model, not a chat model).
   If left empty, `scripts/hello_openrouter.py` falls back to cheap defaults.
4. Check that OpenRouter works (one chat call and one embeddings call):
   ```
   uv run python scripts/hello_openrouter.py
   ```
   Expected: `OK: both calls worked.`
5. Run the tests and the linter:
   ```
   uv run pytest
   uv run ruff check .
   uv run ruff format --check .
   ```
6. Build the Phase 2 output (parse and clean every source file). This writes 7 JSON files to
   `data/interim/` and is safe to run again:
   ```
   uv run python scripts/build_interim.py
   ```
   `uv sync` also installs the project itself in editable mode, so `import hr_assistant` works.
7. Build the Phase 3 output (chunks, from the files made in step 6). This writes 7 JSON files and
   a `manifest.json` to `data/processed/` and is safe to run again:
   ```
   uv run python scripts/build_chunks.py
   ```
   Optional experiment: `uv run python scripts/compare_chunk_sizes.py`.
8. Start PostgreSQL + pgvector (Phase 5). Set `POSTGRES_PASSWORD` in `.env` first, then:
   ```
   docker compose -f deploy/docker/docker-compose.yml --env-file .env up -d db
   ```
   If port 5432 is already used on your machine (a local PostgreSQL), set `POSTGRES_PORT` in
   `.env` to a free one, for example 5433. Use `POSTGRES_HOST=127.0.0.1`, not `localhost`.
   *No Docker?* Any PostgreSQL 15+ with the pgvector extension works: create the user and the
   database named in `.env`; the code runs `CREATE EXTENSION IF NOT EXISTS vector` itself.
9. Embed the chunks and load the database (Phases 4 and 5). Both are safe to run again:
   ```
   uv run python scripts/embed_chunks.py        # optional: embeds and caches, prints the cost
   uv run python scripts/load_vectorstore.py    # embeds (cached) and loads the table
   uv run python scripts/similarity_demo.py     # optional: see similarity with your own eyes
   ```
10. Ask a question from the command line (Phase 6). `--hr` allows sensitive documents, `--debug`
    shows the retrieved chunks and scores:
    ```
    uv run python scripts/ask.py "How many days of annual leave do I get?"
    uv run python scripts/ask.py --hr --debug "What is the salary band for a Senior employee?"
    ```
11. Score the assistant (Phase 7). About 60 model calls; the report goes to `evaluation/results/`:
    ```
    uv run python scripts/build_eval_set.py      # only after editing questions_draft.md
    uv run python scripts/run_eval.py baseline
    ```
12. Run the API (Phases 8 and 9). Create two keys and put them in `.env`
    (`python -c "import secrets; print(secrets.token_urlsafe(32))"`), for example
    `API_KEYS=<key1>:hr,<key2>:employee`, then:
    ```
    uv run uvicorn hr_assistant.api.app:create_app --factory --port 8000
    curl http://127.0.0.1:8000/health
    curl -X POST http://127.0.0.1:8000/ask -H "X-API-Key: <key2>" -H "Content-Type: application/json" \
         -d '{"question": "How many days a week can I work remotely?"}'
    ```
    Interactive documentation: http://127.0.0.1:8000/docs (click "Authorize" and paste a key).
13. Chat screen for testing (optional). It needs the API from step 12 running, and the same
    `API_KEYS` in `.env`. In a second terminal:
    ```
    uv run streamlit run src/hr_assistant/ui/streamlit_app.py
    ```
    Open http://localhost:8501. Use the sidebar to switch between the `employee` and `hr` role and
    ask the same question twice. Each question is independent (the API has no memory). The API URL
    defaults to `API_URL` in `.env` (http://127.0.0.1:8000).

## Running the app (after the one-time setup)

Two programs, two terminals, both from the repository root. The frontend needs the backend.

| | Command | Address | Stop |
|---|---|---|---|
| **Database** (once per boot) | `docker compose -f deploy/docker/docker-compose.yml --env-file .env up -d db`, or your local PostgreSQL with pgvector | port `POSTGRES_PORT` | `docker compose -f deploy/docker/docker-compose.yml down` |
| **Backend** (FastAPI) | `uv run uvicorn hr_assistant.api.app:create_app --factory --port 8000` | http://127.0.0.1:8000 (`/health`, `/docs`) | `Ctrl+C` |
| **Frontend** (Streamlit test screen) | `uv run streamlit run src/hr_assistant/ui/streamlit_app.py` | http://localhost:8501 | `Ctrl+C` |

**Getting the API keys.** They are not issued by anyone: you invent them. Generate two random strings
(`python -c "import secrets; print(secrets.token_urlsafe(32))"`, twice) and put them in `.env` as
`API_KEYS=<key1>:hr,<key2>:employee` (no spaces, comma between entries). `hr` may read sensitive
documents such as salaries; `employee` may not. Keep them private; to rotate one, edit `.env` and restart
the backend.

**What reads what.**
- The backend reads `.env` at startup, so restart it after any change (keys, models, database).
- The frontend reads the same `API_KEYS` from `.env`, so you never paste a key into the page. The API address
  comes from `API_URL` (default `http://127.0.0.1:8000`) and can also be changed in the sidebar.
- With no keys in `.env` the frontend shows a warning and no chat box; the backend refuses every request.

**Quick checks when something does not work**
- Sidebar says "API not reachable": the backend is not running (or not on that address). Start terminal 1.
- `401 unauthorized`: the key is not in the backend's `API_KEYS`; restart the backend after editing `.env`.
- `429 rate_limited`: more than 30 requests per minute for one key (`RATE_LIMIT_PER_MINUTE`).
- `/health` says `"database": false`: the database is not running or `.env` points to the wrong host/port/password.
- Always "I don't know": the database may be empty; run `uv run python scripts/load_vectorstore.py`.
- A port is busy: add `--port 8001` (backend) or `--server.port 8502` (frontend), and update `API_URL` or the sidebar.

## Adding a dependency

```
uv add <package>          # runtime dependency
uv add --dev <package>    # development-only (tests, linting)
```
Commit both `pyproject.toml` and `uv.lock`.

## Windows notes

- Prefer `pathlib` in code for paths.
- The repository sits inside a OneDrive folder, and `.venv/` contains thousands of small files.
  If OneDrive sync becomes slow or reports errors, exclude `.venv/` from sync, or move the
  venv elsewhere by setting the `UV_PROJECT_ENVIRONMENT` environment variable (see D-003).

## Troubleshooting

- `uv run` says "failed to remove directory ... Access is denied" (OneDrive locks files while
  syncing): set `UV_LINK_MODE=copy`, run `uv sync` again, and as a fallback call the tools
  directly: `.venv/Scripts/python -m pytest`.
- `password authentication failed`: `POSTGRES_PASSWORD`/`POSTGRES_PORT` in `.env` do not match the
  server you are connecting to (another PostgreSQL may own port 5432).
- Image pull from Docker Hub times out (corporate network or proxy): configure the proxy in Docker
  Desktop, or use a local PostgreSQL with pgvector (see step 8).
- An empty answer or "I don't know" for everything: check `CHAT_MODEL`; reasoning models need a
  large `max_tokens` (see D-011).

- `400 ... model ... does not exist`: the model ID in `.env` is wrong. IDs must match
  OpenRouter exactly; list them at https://openrouter.ai/models.
- `401`: the API key is wrong or missing from `.env`.

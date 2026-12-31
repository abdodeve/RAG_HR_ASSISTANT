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
8. Start PostgreSQL + pgvector with docker-compose (Phase 5, not yet available).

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

- `400 ... model ... does not exist`: the model ID in `.env` is wrong. IDs must match
  OpenRouter exactly; list them at https://openrouter.ai/models.
- `401`: the API key is wrong or missing from `.env`.

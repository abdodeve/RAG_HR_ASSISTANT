# Setup

> Placeholder. Completed during **Phase 0**. Do not treat the list below as final instructions.

## Tools to install

1. Python 3.11+
2. Git
3. Docker Desktop (needed from Phase 5)
4. VS Code (or another editor); optionally Jupyter
5. An OpenRouter account and API key

## Planned steps (to be written and verified in Phase 0)

1. Clone the repository.
2. Create and activate a virtual environment.
3. Install dependencies (tool and file chosen in Phase 0; see DECISIONS.md).
4. Copy `.env.example` to `.env` and fill in your values. Never commit `.env`.
5. Start PostgreSQL + pgvector with docker-compose (Phase 5).
6. Run the tests.

## Windows notes

The project is developed on Windows. Prefer forward-slash-safe paths in code (`pathlib`), and note that the repository sits inside a OneDrive folder; consider whether OneDrive syncing of `.venv/` and database volumes is a problem (see DECISIONS.md when decided).

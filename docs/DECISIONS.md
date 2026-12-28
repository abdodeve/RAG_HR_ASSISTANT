# Decision Log

Record each significant choice: what, why, alternatives. Newest at the bottom. Format:

```
## D-00X: Title (date) · Status: proposed | accepted | superseded
Context: ...
Decision: ...
Alternatives considered: ...
Consequences: ...
```

## D-001: Planned stack (2026-12-24) · Status: accepted
Context: Beginner learning RAG end to end, wants a production-ready outcome.
Decision: Python, LangChain, FastAPI, PostgreSQL + pgvector, OpenRouter for LLM/embeddings.
Alternatives considered: dedicated vector DBs (Qdrant, Chroma), other frameworks (LlamaIndex). Not chosen: user's explicit preference; Postgres is also production-familiar.
Consequences: Must verify OpenRouter embedding model availability in Phase 4.

## D-002: Documentation-first start (2026-12-24) · Status: accepted
Decision: Only architecture and docs are created initially; no application code until requested. See AGENTS.md.

## D-003: Dependency tool = uv, venv inside repo (2026-12-28) · Status: accepted
Context: Phase 0 needs a reproducible way to install pinned dependencies. Repo lives in OneDrive on Windows.
Decision: Use `uv` with `pyproject.toml` + `uv.lock`. The virtual environment is `.venv/` in the repo root (gitignored).
Alternatives considered: pip + requirements.txt (no lockfile by default), poetry (heavier). Venv outside OneDrive (avoids sync issues) was also considered.
Consequences: Exact versions are pinned in `uv.lock` (committed). OneDrive may sync `.venv/`; if it causes slowness or errors, exclude the folder from sync or move the venv outside OneDrive via `UV_PROJECT_ENVIRONMENT`.

## Pending decisions
- Excel handling strategy (Phases 1-2)
- PDF parsing library (Phase 2)
- Chunking parameters (Phase 3)
- Embedding and chat models (Phases 4, 6)
- LangChain pgvector vs. plain SQL (Phase 5)
- Auth method and deployment target (Phases 9-10)

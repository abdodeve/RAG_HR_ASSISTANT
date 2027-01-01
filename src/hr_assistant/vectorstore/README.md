# src/hr_assistant/vectorstore

PostgreSQL + pgvector (phase 5, decisions D-009 and D-010).

- `store.py`: `VectorStore` with `init_schema` (table + HNSW + GIN indexes, safe to repeat), `upsert_chunks` (insert/update, and remove chunks that no longer exist), `search` (cosine, optional category and sensitive filters, `exact=True` to bypass the index), `list_documents`, `ping`.

Start the database: see `docs/SETUP.md` step 8. Load it: `uv run python scripts/load_vectorstore.py`. Tests: `tests/integration/test_vectorstore.py` (temporary database, skipped if none is reachable).

> Status: implemented.

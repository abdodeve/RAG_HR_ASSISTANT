# tests/integration

Tests that use several parts together, or real data. Database and API tests come from phase 5 onward.

| File | Tests |
|---|---|
| `test_pipeline_real_files.py` | Phase 2 acceptance test: the whole parse-and-clean pipeline on the 7 real files (counts, no leftover junk, metadata, sensitive flags, idempotent output). Needs `knowledge_base/` but no network. |

Run: `uv run pytest tests/integration`

> Status: phase 2 test in place; database tests are not written yet.

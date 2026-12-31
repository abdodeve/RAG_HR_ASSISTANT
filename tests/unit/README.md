# tests/unit

Fast tests for single functions, no network or database. The sub-folders mirror `src/hr_assistant/`. Shared fixtures (a tiny Excel workbook and PDF built on the fly) are in `tests/conftest.py`.

| Path | Tests |
|---|---|
| `cleaning/` | each cleaning rule |
| `ingestion/` | file discovery, category, sensitive flag |
| `parsing/` | PDF table text and page parsing; Excel row sentences |
| `chunking/` | headings, tables, section paths, sizes, IDs, metadata, statistics |
| `test_pipeline.py` | parse + clean + metadata + save, and chunking + manifest, on a tiny generated knowledge base |
| `test_samples.py` | the committed examples in `data/samples/` |
| `test_project_setup.py` | phase 0 checks of the environment files |

Run: `uv run pytest tests/unit`

> Status: phase 3 tests in place.

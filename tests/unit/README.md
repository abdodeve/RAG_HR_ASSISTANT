# tests/unit

Fast tests for single functions, no network or database. The sub-folders mirror `src/hr_assistant/`. Shared fixtures (a tiny Excel workbook and PDF built on the fly) are in `tests/conftest.py`.

| Path | Tests |
|---|---|
| `cleaning/` | each cleaning rule |
| `ingestion/` | file discovery, category, sensitive flag |
| `parsing/` | PDF table text and page parsing; Excel row sentences |
| `chunking/` | headings, tables, section paths, sizes, IDs, metadata, statistics |
| `core/` | settings parsing (secrets hidden), JSON logging, metrics |
| `embeddings/` | batching, order safety, cache, duplicates, cosine |
| `retrieval/` | score filter, sensitive filter, k and category |
| `generation/` | prompt shape, citations, refusals, labels |
| `evaluation/` | metrics, judge parsing, question parsing |
| `api/` | the real FastAPI app with fakes: auth, roles, validation, rate limit, logs, errors |
| `ui/` | the API client (fake HTTP transport) and the Streamlit screen (AppTest with a fake client) |
| `test_security.py` | no committed secrets, `.env.example` complete, DB port on localhost |
| `test_pipeline.py` | parse + clean + metadata + save, and chunking + manifest, on a tiny generated knowledge base |
| `test_samples.py` | the committed examples in `data/samples/` |
| `test_project_setup.py` | phase 0 checks of the environment files |

Run: `uv run pytest tests/unit`

Shared fakes (`FakeOpenAI`, `FakeStore`) are in `tests/conftest.py`.
`tests/integration/test_vectorstore.py` needs PostgreSQL + pgvector and skips itself without one.

> Status: tests for phases 0 to 9 in place.

# Roadmap

The journey from raw PDF/Excel files to a production RAG service. Each phase has a **goal**, **what you will learn**, **planned work**, and a **done when** checklist. Work through the phases in order. Status values: ⬜ not started · 🟨 in progress · ✅ done.

| # | Phase | Status |
|---|---|---|
| 0 | Foundations and project setup | ✅ |
| 1 | Data inspection | ⬜ |
| 2 | Document parsing and cleaning | ⬜ |
| 3 | Chunking | ⬜ |
| 4 | Embeddings | ⬜ |
| 5 | Vector storage (PostgreSQL + pgvector) | ⬜ |
| 6 | Retrieval and answer generation | ⬜ |
| 7 | Evaluation | ⬜ |
| 8 | API development (FastAPI) | ⬜ |
| 9 | Testing, monitoring, security | ⬜ |
| 10 | Production deployment | ⬜ |

(Documentation and architecture, the current stage, is complete once this repo is reviewed.)

---

## Phase 0: Foundations and project setup

**Goal:** a working, reproducible development environment.
**Learn:** virtual environments, dependency management, secrets handling, what RAG is.
**Work:**
- Install Python, Git, Docker; create a virtual environment.
- Choose a dependency tool (e.g. `pip` + `requirements.txt` or `uv`/`poetry`) and record it in `DECISIONS.md`.
- Create an OpenRouter account and key; store it in `.env`.
- Make a "hello" call to OpenRouter to confirm access (chat and embeddings).
- Set up Ruff and pytest.

**Done when:** `docs/SETUP.md` is accurate, a fresh clone can be set up by following it, and one test call to OpenRouter works.

## Phase 1: Data inspection

**Goal:** know exactly what is in the 7 files before touching them.
**Learn:** why RAG quality starts with data quality; differences between prose and tabular sources.
**Work:**
- Inventory the files (size, pages, sheets, rows/columns).
- Open every PDF: text-based or scanned? Headings, tables, headers/footers, multi-column layout, images?
- Open every Excel file: sheets, header rows, merged cells, empty rows, formulas, data types, hidden sheets.
- Write findings into `docs/DATA_OVERVIEW.md`.
- Draft 20-30 realistic questions an employee would ask, with the source file that answers each (seed of the evaluation set).
- Decide how each source type will be handled (see "key decision" below).

**Done when:** `DATA_OVERVIEW.md` has per-file notes and risks, and a draft question list exists in `evaluation/datasets/`.

> **Key decision (made here):** PDFs hold policy text → retrieval over chunks. Excel files hold numbers → either convert rows/summaries to text chunks, or answer via structured queries. Start simple (text), evaluate, then reconsider.

## Phase 2: Document parsing and cleaning

**Goal:** reliable, clean text (and tables) from every file with its source metadata.
**Learn:** PDF extraction pitfalls, table handling, normalization, metadata.
**Work:**
- Try 1-2 PDF loaders (LangChain loaders / PyMuPDF / pdfplumber) and compare on the real files.
- Read Excel with pandas/openpyxl; decide the text representation of rows (e.g. "Employee X, Department Y, ...").
- Clean: remove repeated headers/footers and page numbers, fix hyphenation and whitespace, normalize encoding and dates.
- Attach metadata: file name, folder/category, page or sheet, row range, title/section when available.
- Save to `data/interim/` and review samples by eye.

**Done when:** every file produces clean, inspected output with metadata; a small sample is saved in `data/samples/`; unit tests cover the cleaning rules.

## Phase 3: Chunking

**Goal:** split documents into pieces that are small enough to retrieve precisely and big enough to be meaningful.
**Learn:** chunk size/overlap trade-offs, structure-aware splitting, why chunking is the biggest quality lever.
**Work:**
- Start with LangChain `RecursiveCharacterTextSplitter`; try heading-aware splitting for PDFs.
- Experiment with sizes (e.g. 300/500/800 tokens) and overlap.
- Chunk Excel-derived text separately (e.g. one chunk per logical row group or summary).
- Keep metadata on every chunk; give each chunk a stable ID (so re-runs don't duplicate).
- Record parameters in `config/`.

**Done when:** chunks saved in `data/processed/`, with statistics (count, size distribution) and a manual review of samples; chosen parameters logged in `DECISIONS.md`.

## Phase 4: Embeddings

**Goal:** turn each chunk into a vector that captures its meaning.
**Learn:** what embeddings are, dimensions, cosine similarity, cost and batching.
**Work:**
- Pick an embedding model available through OpenRouter; record its name and dimension.
- Embed a few sentences and compare similarity by hand to build intuition (notebook).
- Embed all chunks in batches with retry and rate-limit handling; cache results to avoid paying twice.
- Track model name/version with the vectors.

**Done when:** all chunks have embeddings, total cost is noted, and a notebook demonstrates that similar questions land near the right chunks.

> Note: confirm which embedding models OpenRouter offers when you reach this phase; model availability changes. If embeddings are not available there, record the alternative in `DECISIONS.md`.

## Phase 5: Vector storage (PostgreSQL + pgvector)

**Goal:** persist chunks and vectors and search them efficiently.
**Learn:** pgvector, SQL basics, distance operators, indexes (HNSW / IVFFlat), metadata filtering.
**Work:**
- Run PostgreSQL with pgvector via docker-compose.
- Design the schema (chunks table: id, content, metadata JSONB, embedding `vector(N)`, source info, timestamps).
- Write an idempotent loader (upsert by chunk ID).
- Add a vector index; compare exact vs approximate search.
- Add migrations (e.g. Alembic) once the schema stabilizes.
- Use LangChain's pgvector integration, or plain SQL if clearer for learning; log the choice.

**Done when:** one command (re)loads the database, and a similarity query returns sensible chunks for sample questions.

## Phase 6: Retrieval and answer generation

**Goal:** answer a question using retrieved chunks, with citations.
**Learn:** top-k retrieval, prompt design, grounding, hallucination control, optional hybrid search and re-ranking.
**Work:**
- Basic retriever: embed question → top-k from pgvector (+ optional metadata filter such as category).
- Prompt template: answer only from context, cite sources, say "I don't know" when unsure.
- LangChain chain calling a chat model through OpenRouter.
- Handle follow-up questions (conversation history / question rewriting), later.
- Improvements to try one at a time: hybrid keyword + vector search, MMR, re-ranking, query rewriting, handling Excel questions.

**Done when:** a command-line demo answers questions with citations; unanswerable questions get a refusal.

## Phase 7: Evaluation

**Goal:** measure quality objectively so changes can be judged.
**Learn:** retrieval metrics vs. generation metrics, LLM-as-judge and its limits, regression testing.
**Work:**
- Build the evaluation set (question, expected answer, expected source) from phase 1; include unanswerable and tricky questions.
- Retrieval metrics: hit rate / recall@k, MRR.
- Generation metrics: faithfulness (grounded in context), answer correctness, relevance (manual review + optional LLM judge, e.g. RAGAS or a simple custom judge).
- Store results in `evaluation/results/`; compare runs after each change (chunk size, model, k, prompt).

**Done when:** one command produces a score report, and a baseline is recorded in the docs.

## Phase 8: API development (FastAPI)

**Goal:** expose the assistant as a clean HTTP service.
**Learn:** FastAPI, Pydantic schemas, dependency injection, async, error handling.
**Work:**
- Endpoints (planned): `POST /ask` (question → answer + sources), `GET /health`, optionally `POST /ingest` (admin) and `GET /documents`.
- Request/response models, input validation, consistent errors.
- Configuration via environment; connection pooling to PostgreSQL.
- Optional: streaming responses; conversation sessions.
- Auto-generated docs at `/docs`.

**Done when:** the API runs locally, answers via `curl`/Swagger UI, and has API tests.

## Phase 9: Testing, monitoring, security

**Goal:** make the system trustworthy and observable.
**Learn:** test pyramids for ML apps, observability, threat modeling for LLM apps.
**Work:**
- *Testing:* unit tests (cleaning, chunking), integration tests (DB, API), evaluation as regression gate, CI pipeline (lint + tests).
- *Monitoring:* structured logs with request IDs, latency per stage, token usage and cost, error rates, retrieval diagnostics (scores, chunks returned), health checks; optionally tracing (LangSmith/OpenTelemetry) and metrics (Prometheus/Grafana).
- *Security:* see [SECURITY.md](SECURITY.md): secrets management, authentication (API keys/JWT) and rate limiting, input validation, prompt-injection awareness, access control on sensitive HR content (e.g. salary data), PII-safe logging, dependency scanning.

**Done when:** CI is green, key metrics are visible, and the security checklist is reviewed.

## Phase 10: Production deployment

**Goal:** run the system reliably outside your laptop.
**Learn:** containers, environments, configuration, backups, release practices.
**Work:**
- Dockerfile for the API; docker-compose for API + PostgreSQL/pgvector.
- Choose a target (single VM, container platform, or managed cloud); managed PostgreSQL with pgvector is an option.
- Separate dev/staging/prod configuration and secrets.
- HTTPS via reverse proxy; CORS; rate limits.
- Database backups and restore test; ingestion as a repeatable job.
- CI/CD: build image, run tests/evaluation, deploy; rollback plan.
- Document an operations runbook (start/stop, re-ingest, rotate keys, what to do when it breaks).

**Done when:** the service runs in the chosen environment, a new document can be added and becomes searchable, and the runbook exists.

---

## Beyond the roadmap (ideas)

- Simple chat front-end (Streamlit or web)
- Per-role document access
- Re-ranking models, query routing between text search and structured (SQL) queries for Excel data
- Scheduled re-ingestion and document versioning

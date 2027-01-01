# Architecture

> Planned design. Nothing here is implemented yet. Details will be refined, and every change logged in [DECISIONS.md](DECISIONS.md).

## 1. The big picture

A RAG system has two flows that share one database.

### A. Ingestion flow (offline, run when documents change)

```mermaid
flowchart LR
    KB[knowledge_base/<br/>PDF + XLSX] --> P[Parse]
    P --> C[Clean]
    C --> CH[Chunk<br/>+ metadata]
    CH --> E[Embed<br/>OpenRouter]
    E --> DB[(PostgreSQL<br/>+ pgvector)]
```

### B. Query flow (online, on every question)

```mermaid
flowchart LR
    U[User] --> API[FastAPI]
    API --> QE[Embed question<br/>OpenRouter]
    QE --> R[Retrieve top-k<br/>pgvector]
    R --> G[Prompt + LLM<br/>LangChain + OpenRouter]
    G --> API
    API --> U
    DB[(PostgreSQL<br/>+ pgvector)] --> R
```

The same embedding model must be used in both flows; otherwise vectors are not comparable.

## 2. Components

| Component | Package (planned) | Responsibility |
|---|---|---|
| Ingestion | `hr_assistant.ingestion` | Discover files, build an inventory, detect changes. |
| Parsing | `hr_assistant.parsing` | PDF → text/tables; Excel → rows/tables; keep page/sheet info. |
| Cleaning | `hr_assistant.cleaning` | Remove noise, normalize text, keep structure. |
| Chunking | `hr_assistant.chunking` | Split into chunks, attach metadata and stable IDs. |
| Embeddings | `hr_assistant.embeddings` | Call OpenRouter in batches, retry, cache. |
| Vector store | `hr_assistant.vectorstore` | Schema, upsert, similarity search in pgvector. |
| Retrieval | `hr_assistant.retrieval` | Question → relevant chunks (filters, optional hybrid/re-rank). |
| Generation | `hr_assistant.generation` | Prompts, LLM call, citations, refusal behavior, Markdown answer format, self-description (`ABOUT_ME`). |
| Evaluation | `hr_assistant.evaluation` | Metrics over the question set. |
| API | `hr_assistant.api` | HTTP endpoints, validation, auth, errors. |
| Core | `hr_assistant.core` | Settings, logging, shared types. |

**Dependency rule:** a stage may use earlier stages and `core`, never later ones. `api` sits on top and wires things together.

## 3. Data model (draft)

Table `chunks` (names may change):

| Column | Type | Meaning |
|---|---|---|
| `id` | text/uuid | Stable ID derived from source + position (makes re-runs idempotent). |
| `content` | text | The chunk text shown to the LLM. |
| `embedding` | `vector(N)` | N = embedding model dimension. |
| `metadata` | jsonb | `file_name`, `category`, `doc_type`, `title`, `section`, `sensitive`, `ordinal`; PDF: `page_start`, `page_end`, `part`, `parts`; Excel: `sheet`, `row_start`, `row_end`. (Final names from phase 3, see D-007.) |
| `embedding_model` | text | Which model produced the vector. |
| `created_at` | timestamptz | Ingestion time. |

Indexes: vector index (HNSW or IVFFlat) on `embedding`; optional GIN index on `metadata` and a full-text index for hybrid search.

## 4. API surface (draft)

| Method & path | Purpose |
|---|---|
| `POST /ask` | `{question}` → `{answer, sources[], ...}` |
| `GET /health` | Liveness/readiness (including DB reachability). |
| `POST /ingest` (admin, later) | Trigger re-ingestion. |
| `GET /documents` (later) | List indexed documents. |

## 5. Cross-cutting concerns

- **Configuration:** `.env` for secrets, `config/` for tunable parameters; loaded once in `core`.
- **Logging/monitoring:** structured logs with request IDs; per-stage latency; token/cost tracking.
- **Security:** see [SECURITY.md](SECURITY.md).
- **Reproducibility:** deterministic chunk IDs, pinned dependencies, parameters stored with results.
- **Failure behavior:** LLM or DB errors return clear API errors; when no relevant context is found, the assistant says so.

## 6. Open questions (resolve during the phases)

1. How to treat the Excel files: text chunks vs. structured queries (phase 1-2, revisit in 6).
2. Which OpenRouter embedding and chat models (phase 4 and 6).
3. LangChain's pgvector integration vs. plain SQL with `psycopg` (phase 5).
4. Hybrid search and re-ranking: worth the complexity? Decide using evaluation (phase 7).
5. Authentication method for the API (phase 9).
6. Deployment target (phase 10).

## 7. As built (end of Phase 9)

- **Offline:** `scripts/build_interim.py` → `build_chunks.py` → `load_vectorstore.py` (embeds with a disk cache, upserts into pgvector).
- **Online:** `POST /ask` → authenticate + rate limit → `retrieve()` (embed question, SQL top-k with the sensitive/category filter) → `generate_answer()` (one chat call) → answer + cited sources.
- **Not built, on purpose:** hybrid search, re-ranking, conversation history, async/streaming, per-user identity. Each is justified or rejected in `docs/DECISIONS.md` (D-011, D-013) and can be added when `docs/EVALUATION.md` shows a need.
- **Deployment (Phase 10)** is not part of this stage: no Dockerfile for the API yet; `deploy/docker/docker-compose.yml` runs the database only.

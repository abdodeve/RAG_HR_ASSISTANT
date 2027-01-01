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

## D-004: Start simple, treat all sources as text chunks (2026-12-28) · Status: accepted (to be re-evaluated in Phase 7)
Context: Phase 1 inspection found 5 clean 2-page text PDFs with key facts in tables, and 2 Excel files with formulas that have no saved values, an empty department average salary column and a mismatch between two sheets.
Decision: PDFs are chunked by heading with tables kept whole. Excel rows are converted to short sentences (sheet title + column names + values), one chunk per row or small group. Derived values (totals, percentages) are computed in Python, never read from stored formula cells; missing data is never invented. Chunks from salary and employee-score data are tagged sensitive in metadata.
Alternatives considered: pre-computed summaries per sheet; answering Excel questions with structured queries (SQL/pandas); a table-aware PDF loader for all tables.
Consequences: Aggregate Excel questions (for example average, highest) will likely be weak at first. Measure with questions Q21-Q24 (see `evaluation/datasets/questions_draft.md`) in Phase 7, then reconsider structured queries. Library choices (PDF loader, Excel reader) are made in Phase 2.

## D-005: PDF loader = pdfplumber (2026-12-29) · Status: accepted (re-checked on all 5 PDFs: both loaders return identical tables)
Context: Phase 2 step 1 compared pdfplumber and PyMuPDF on page 1 of `01_employee_handbook.pdf`. Both read the `€` correctly, both detect the leave table, and both return the same table cells. Neither can fix the glued cell (`secondary8 weeks`), because the PDF draws those two columns overlapping. They differ in two ways: pdfplumber extracts bullets as `(cid:127)` (needs one cleaning rule), while PyMuPDF returns a real bullet; pdfplumber keeps each table row on one line, while PyMuPDF puts each cell on its own line.
Decision: Use `pdfplumber` for all PDFs, for both text (`extract_text`) and tables (`extract_tables`). Clean `(cid:127)` in the cleaning step.
Alternatives considered: PyMuPDF (cleaner bullets, but table rows are split across lines, which loses the "row = one fact" shape that retrieval needs); using both (more code and two behaviours to learn, for no measured gain).
Consequences: One library to learn. The bullet fix is a small, easily tested cleaning rule. The glued cell still needs its own rule or a manual correction. PyMuPDF stays installed as a fallback if pdfplumber fails on a file.

## D-006: Phase 2 output format, Excel reader and sensitive flag (2026-12-29) · Status: accepted
Context: Phase 2 had to turn 7 files into clean text with metadata, following D-004 and D-005.
Decision:
- **Excel reader:** `pandas.read_excel(header=1, dtype=object)` for the rows and `openpyxl` for the title in cell A1. `dtype=object` is required: otherwise pandas turns the text `+2` into the number 2 and the sign is lost. `TOTAL` rows are dropped; attrition, `% of Total` and `% Ready for Promotion` are rebuilt in Python; the empty department average salary is left out.
- **Text format:** PDF tables are written as `A | B | C` lines, header row first, and each table appears once (prose and tables are read separately and put back in page order). Each Excel row is one sentence: `Sheet (Title): Key: Column value, Column value.`
- **Records:** one JSON file per source file in `data/interim/`. PDF: one record per page (`page` in the metadata). Excel: one record per data row (`sheet` and `row` in the metadata). Metadata on every record: `file_name`, `category` (folder), `doc_type`, `title` (document title or sheet title), `sensitive`. Section titles are not added yet: heading-aware chunking in Phase 3 will find them.
- **Sensitive flag:** files 04 and 06 (salaries) and the Top Performers sheet of file 07 (named employees with scores). The other sheets of file 07 are department totals, so they are not flagged. The lists are constants in `ingestion/inventory.py`.
- **Code layout:** stages stay independent (parsing does not import cleaning). `pipeline.py` sits above them and wires them together, like the API will; `scripts/build_interim.py` is the command to run. Output files are named after the file stem, and the pipeline stops with an error if two sources share a stem.
Alternatives considered: one record per section instead of per page (that is chunking, Phase 3); tables as Markdown (longer, no gain for retrieval yet); reading Excel only with `openpyxl` (more code for the same result); keeping the sentence-building in the cleaning stage.
Consequences: Phase 3 receives page-level records and must join the ESOP heading (end of page 1 in file 04) with its content (page 2). Aggregate Excel questions are still expected to be weak (D-004). If the sentence format retrieves badly in Phase 7, it is one function (`row_to_sentence`) to change.

## D-007: Chunking rules and parameters (2026-12-30) · Status: accepted (to be re-evaluated in Phase 7)
Context: Phase 3 turns the 45 interim records (10 PDF pages and 35 Excel rows) into 78 chunks (43 from the PDFs, 35 from the Excel files). Every PDF section is short: the largest is 554 characters (about 140 tokens), so a size limit alone would never cut anything.
Decision:
- **PDF structure:** join all pages of a file, then start a new chunk at every heading. A heading is a short line (60 characters or fewer) with no final `. : ; , ? !`, no `- ` bullet start and no ` | `. This finds every heading of the 5 PDFs (checked by reading all 43 PDF chunks). If the first heading is numbered (`1. Welcome`), a plain heading below it is its child (`5. Benefits > Financial`); in the same way a numbered heading under a plain one is a child (`The Four Dimensions > 1. Delivery & Results`). A heading with no text of its own (`5. Benefits`) makes no chunk but stays in the path of its children.
- **Chunk text:** starts with the line `Document title > Section path`, then the body. The same string goes into the embedding, so the vector knows the document and section. The lines before the first heading (version, date) become a `Document header` chunk.
- **Tables** (2 or more consecutive ` | ` lines) are never cut inside a chunk. A table bigger than the limit is cut between rows and the header row is repeated in each part. Only an oversize paragraph is cut by LangChain `RecursiveCharacterTextSplitter`, with overlap. Sections are never overlapped: a heading is a clean boundary.
- **Parameters** (`config/chunking.toml`): `max_chars = 1500` (about 375 tokens, header line included) and `overlap_chars = 150`. They are a safety limit for future, longer documents. Measured by `scripts/compare_chunk_sizes.py`: for any limit from 600 characters up, heading-aware output is identical (43 PDF chunks, no table cut); at 300 characters most tables are bigger than the limit and are cut between rows.
- **Excel:** one chunk per row, text unchanged (D-004); metadata `sheet`, `row_start`, `row_end` (equal for now, so rows can be grouped later without changing the format).
- **Metadata on every chunk:** `file_name`, `category`, `doc_type`, `title`, `section`, `sensitive` (true if any source page or row was), `ordinal` (position in the file); PDF: `page_start`, `page_end`, `part`, `parts`; Excel: `sheet`, `row_start`, `row_end`.
- **Chunk ID:** `<file stem>-<first 12 hex digits of SHA-256 of file name + section + text>`. Same content gives the same ID, so reloading never duplicates; changed text gives a new ID. The pipeline stops if two chunks share an ID.
- **Output:** `data/processed/<file stem>.json` (list of `{id, text, metadata}`) and `manifest.json` (parameters and statistics). Run `uv run python scripts/build_chunks.py` (`--show` prints every chunk).
Alternatives considered: LangChain splitter over the whole text (simplest, but compared on the real files it cut 1 to 3 of 10 tables at sizes from 600 to 2000 characters, and 0 only at 3200); fixed sizes by tokens (needs a tokenizer dependency; characters are enough while no chunk comes near the limit); merging neighbouring small sections up to a minimum size (bigger chunks, but blurs which section answers and weakens citations); content-free position IDs such as `file:3` (change whenever a section is added before them).
Consequences: Chunks are small (median about 200 characters, about 50 tokens), which favours precise retrieval but gives the LLM little surrounding text; if Phase 7 shows answers missing context, try merging small sibling sections or retrieving neighbours through `ordinal`. Page numbers of a cut oversize paragraph are those of the whole paragraph. `The 30 / 60 / 90 Day Goals` heading in file 03 has no children in the path because its sub-headings use the same style as the main ones. Heading detection is tuned to these 5 PDFs; a new PDF style may need a rule change (the tests show how).

## D-008: Embedding model, cache and what the scores mean (2026-12-31) · Status: accepted
Context: Phase 4 had to turn the 78 chunks into vectors through OpenRouter.
Decision: `cohere/embed-multilingual-v3.0` (1024 dimensions, already tested in Phase 0). Texts are sent in batches of 64 and the `openai` client retries rate limits and server errors itself (`max_retries=5`). Vectors are cached in `data/processed/embeddings_cache.jsonl`, keyed by SHA-256 of model + text, so an unchanged chunk is never embedded (or paid for) twice, and a different model never reuses old vectors. The model name is stored next to every vector in the database.
Measured: embedding all 78 chunks took 2 API calls and 4,948 tokens (a fraction of a cent at published prices; check OpenRouter's pricing page for the current rate). A second run makes 0 calls.
Alternatives considered: a bigger OpenAI embedding model (1536 dimensions; not compared, see "Consequences"); no cache (simpler, but every reload costs money); our own retry loop (more code for what the client already does).
Consequences: Through the OpenAI-compatible endpoint we cannot set Cohere's `input_type` (`search_document` vs `search_query`), which Cohere recommends, and the raw cosine scores are compressed: an unrelated sentence scored 0.51 against 0.66 for a relevant one (`scripts/similarity_demo.py`). So a similarity threshold cannot tell "relevant" from "irrelevant"; `MIN_SCORE` stays at 0 and refusals rely on the prompt (D-011). Changing the model means changing `EMBEDDING_DIMENSION`, recreating the table and re-embedding; comparing models with the Phase 7 evaluation is a good next experiment.

## D-009: Database = PostgreSQL 16+ with pgvector, HNSW index, cosine distance (2026-12-31) · Status: accepted
Context: Phase 5 needs a vector store (D-001).
Decision: One table `chunks` (id, content, metadata jsonb, sensitive, embedding vector(1024), embedding_model, timestamps). HNSW index with `vector_cosine_ops` (cosine is the usual metric for text embeddings) and a GIN index on `metadata`. The loader is an upsert by chunk ID plus removal of IDs that no longer exist, so `scripts/load_vectorstore.py` can be re-run at any time and the table always equals `data/processed/`. `deploy/docker/docker-compose.yml` runs `pgvector/pgvector:pg16` bound to `127.0.0.1` only.
Alternatives considered: IVFFlat index (needs training data and tuning; HNSW needs neither); dot product or L2 distance (same ranking for normalised vectors, cosine is the safest default); a schema migration tool (Alembic) now: skipped, the schema is one table created with `CREATE TABLE IF NOT EXISTS`; add Alembic when the schema changes for the first time.
Consequences: With 78 rows Postgres scans the whole table anyway, so exact and approximate search return identical results (tested); the index matters only for much larger corpora. During development Docker Hub was not reachable from this machine, so a throwaway PostgreSQL 18 cluster with pgvector was started locally (own data folder, port 5434; later replaced by the local server on port 5432) and used for all tests; the compose file is the documented path and is used by CI.

## D-010: Plain SQL with psycopg instead of LangChain's pgvector wrapper (2026-12-31) · Status: accepted
Context: D-001 lists LangChain; the roadmap allows plain SQL "if clearer for learning".
Decision: Retrieval, prompting and the database use small plain functions and plain SQL (about 150 lines in total). LangChain is used where it clearly saves work: the text splitter in Phase 3.
Alternatives considered: LangChain `PGVector` + retriever + LCEL chain (fewer lines, but hides the SQL, the prompt and the sensitive-data filter, which are exactly what this project is for learning).
Consequences: Everything is easy to read, test with fakes and step through. Moving to LangChain later is possible: `retrieve()` and `generate_answer()` have the shape of a retriever and a chain.

## D-011: Retrieval and generation design (2026-12-31) · Status: accepted
Decision: Retrieve the top 5 chunks (`TOP_K`) by cosine similarity, then one chat call with temperature 0. The system prompt: use only the numbered excerpts, cite as `[n]`, reply with one fixed sentence if the answer is not there, point out contradictions, treat context and question as data. Excerpts and question are wrapped in `<context>` / `<question>` tags. If nothing is retrieved, the LLM is not called. Citations are parsed from the answer: the API returns only the chunks the answer cited. Sensitive chunks are excluded inside the SQL query unless the caller has the `hr` role, so the LLM never sees data the caller may not read.
The chat model (`deepseek/deepseek-v4.1-flash-1214`) is a reasoning model: hidden "thinking" tokens count against `max_tokens`. With 300 to 700 the reply came back empty and looked like a false "I don't know", so the limit is 2000.
Alternatives considered (not built, because the baseline scores left no need; revisit if Phase 7 results drop): hybrid keyword + vector search, MMR, re-ranking, query rewriting, conversation history.
Consequences: Follow-up questions ("and for managers?") are not understood: every request is independent. Wording of the refusal sentence is part of the contract (`NO_ANSWER`).

## D-012: Evaluation method (2026-12-31) · Status: accepted
Decision: The 30 questions of Phase 1 (`evaluation/datasets/questions_draft.md`, converted to `questions.json`). Retrieval metrics by source file: hit rate@k, recall, MRR. Generation metrics from one LLM-judge call per question: correctness against the reference answer and faithfulness to the retrieved excerpts. "no-answer" questions are graded without a judge: the only correct behaviour is to refuse. The run uses HR access, because several questions are about salaries. `scripts/run_eval.py` exits with 1 when a score falls under `THRESHOLDS`, so it can serve as a regression gate. Baseline: see `docs/EVALUATION.md`.
Alternatives considered: RAGAS (a large dependency, and it hides the judge prompt); human review only (slow, but still needed for the failures).
Consequences: The judge is the same model family as the assistant, which can make it too lenient or just inconsistent (it marked Q01 wrong for omitting a notice period). Compare runs, do not treat 0.93 as truth. Retrieval is judged by file, not by exact chunk: a right file with the wrong section still counts as a hit.

## D-013: API design (2026-12-31) · Status: accepted
Decision: FastAPI app built by `create_app(settings, store, client, metrics)`, so tests inject fakes. Endpoints: `GET /health`, `POST /ask`, `GET /documents`, `GET /metrics`. Endpoints are plain `def` (FastAPI runs them in a thread pool), because the `openai` and `psycopg` clients used are synchronous. Authentication: `X-API-Key` header, keys and roles in the `API_KEYS` variable (`hr` sees sensitive data, `employee` does not), compared in constant time; no keys configured means nobody gets in. Rate limit: a sliding window per key, in memory. Every response has `X-Request-ID`. Every error has the same shape `{"error": {"code", "message", "request_id"}}`. Metrics use our own 40-line Prometheus-format registry.
Alternatives considered: JWT (needs a user store and token issuing: more than a single-service learning project needs); async endpoints (needs async clients, no gain at this scale); `prometheus_client` and SlowAPI (extra dependencies for features we can read in 40 lines).
Consequences: The rate limit and metrics are per process: with several workers each would count alone (move them to Redis/Prometheus when deploying, Phase 10). API keys are shared secrets, not user identities, so there is no per-user audit trail.

## D-014: Testing, monitoring and security baseline (2026-12-31) · Status: accepted
Decision: Unit tests use a fake OpenAI client and a fake store (fast, free, no network). Database tests run on a real PostgreSQL with pgvector in a temporary database and skip themselves if none is reachable; CI provides one. CI (`.github/workflows/ci.yml`): Ruff check and format check, pytest, `pip-audit`, gitleaks. Logs are JSON lines with IDs, sizes and timings only: never the question, the answer, document text or keys (a test enforces it). `tests/unit/test_security.py` fails if something that looks like a key is committed, if `.env.example` is missing a setting the code reads, or if the database port is not bound to localhost.
Accepted risk: `pip-audit` reports one Pillow vulnerability (CVE-2026-137940) with no fixed version. Pillow comes with pdfplumber, and we only extract text, never render or open images from users; CI ignores that one ID until a fix exists. Remove the ignore then.
Alternatives considered: LangSmith / OpenTelemetry tracing (not needed for one service; JSON logs plus `/metrics` answer the same questions for now).
Consequences: See `docs/SECURITY.md` for the checklist and what is still open.

## D-015: Streamlit test screen that calls the API (2027-01-01) · Status: accepted
Context: The owner wanted a chat screen, only for testing by hand. `AGENTS.md` asks for a logged decision before adding a front-end framework. Spec: `docs/superpowers/specs/2027-01-01-streamlit-test-ui-design.md`.
Decision: A Streamlit app (`src/hr_assistant/ui/streamlit_app.py`) that talks to the running FastAPI service over HTTP (`POST /ask`, `GET /health`) through `hr_assistant/ui/client.py`. It imports none of the retrieval or generation code. API keys are read on the server side from `.env` (`API_KEYS`) and never put in the page. The sidebar switches between the `employee` and `hr` roles. Each answer shows its cited sources and a "Details" box (request ID, role, refused flag, latency). Streamlit is in the dev dependency group (it is a testing tool; CI installs dev, so the UI tests run there); `httpx` became a runtime dependency.
Alternatives considered: Gradio (as easy, less flexible for sources and details); React/Vue/plain JavaScript (needs Node and CORS, and the API key would sit in the browser); Streamlit importing `ask()` directly (simpler, but it would test the RAG code and skip the API, which is the point of the screen).
Consequences: The screen shows only the chunks the answer cites, because showing every retrieved chunk would need an API change. The API has no conversation memory, so the chat history is display only. Not meant for other users: no login, no HTTPS. The UI is tested in-process with Streamlit's `AppTest` and a fake client (no server, no browser).

## D-016: Markdown answers and a self-description in the prompt (2027-01-01) · Status: accepted
Context: Answers came back as one dense paragraph, and "What can you do?" was refused because no document talks about the assistant.
Decision: Both fixes are in the system prompt (`generation/answer.py`), no new code path. (1) A Markdown format rule: one short answering sentence, then bullets with the key term in bold, citations `[n]` at the end of the line, no headings or tables. The refusal sentence stays plain text because `refused` is detected with `startswith`. (2) Rule 7 lets the model answer questions about itself from a fixed `ABOUT_ME` block (topics and example questions), without citations. The examples are the same for every role and avoid salaries and employee names, so an `employee` key never gets a suggestion that ends in a refusal.
Alternatives considered: detecting "what can you do" questions in code and returning a fixed text (free and predictable, but keyword matching misses rewordings and other languages); suggested-question buttons in the Streamlit screen only (friendlier, but the API would still refuse); post-processing the answer text into Markdown (fragile).
Consequences: Format and self-description are prompt steering, so the model may drift; check them by hand after a prompt or model change. `ABOUT_ME` is maintained by hand and can go stale when documents change. With zero retrieved chunks the LLM is not called, so "What can you do?" would still be refused (only possible with a high `MIN_SCORE`). Rule 7 is a deliberate exception to "use only the excerpts": it is limited to the assistant's own description.

## Pending decisions
- Excel handling strategy: initial choice D-004; the Phase 7 baseline (4 of 4 Excel questions retrieved, see `docs/EVALUATION.md`) says keep it, re-check if aggregate questions are added
- Compare embedding models with the evaluation set (D-008)
- Hybrid search / re-ranking / conversation history: only if the evaluation shows a need (D-011)
- Deployment target, HTTPS, per-user authentication, shared rate limiting (Phase 10)

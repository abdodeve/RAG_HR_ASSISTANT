# Learning Log

A personal notebook: after each phase, write a few lines on what you learned, what surprised you, and what you would do differently. Agents may help summarize when asked.

## Template

### Phase N: Title (date)
- What I built:
- What I learned:
- What surprised me:
- Questions still open:

## Entries

### Phase 0: Foundations and project setup (2026-12-28)
- What I built: uv-managed environment, `.env` for secrets, an OpenRouter smoke test (chat + embeddings), pytest and Ruff.
- What I learned: OpenRouter is OpenAI-compatible, so the `openai` client works with a different base URL; chat and embedding models are different things; model IDs must match exactly; embeddings come back as vectors (1024 numbers for the model tested).
- What surprised me: a wrong model ID gives a clear 400 error rather than a silent failure.
- Questions still open: which chat and embedding models to settle on (phases 4 and 6).

### Phase 1: Data inspection (2026-12-28)
- What I built: a full inventory and notes for the 7 files in `docs/DATA_OVERVIEW.md`, a draft set of 30 questions in `evaluation/datasets/questions_draft.md`, and the handling decision D-004.
- What I learned: the 5 PDFs are clean 2-page text files, but key facts sit in tables, so chunking must keep tables whole; Excel files can hold formulas with no saved results, which Python reads as empty; looking at the data first reveals problems (glued table cells, `(cid:127)` bullets, an empty column, a 10 vs 9 mismatch) before they break later steps.
- What surprised me: the Excel totals and percentages were invisible to `pandas`; and opening and saving a file in Excel silently changes a "read-only" source.
- Questions still open: will row-to-sentence text answer the Excel questions well enough, or do we need structured queries (Phase 7)?

### Phase 4: Embeddings (2026-12-31)
- What I built: `embeddings/client.py` (batching, disk cache, cosine similarity), `scripts/embed_chunks.py` and `scripts/similarity_demo.py`.
- What I learned: an embedding turns text into 1024 numbers, and meaning becomes distance ("vacation days" is 0.77 close to "annual leave entitlement"); a cache keyed by model + text makes re-runs free; all 78 chunks cost 4,948 tokens, so embedding is cheap and the chat calls are what costs.
- What surprised me: raw scores are squeezed into a narrow band (an unrelated pizza sentence scored 0.51), so a similarity threshold cannot detect "not in the documents". Two bugs only a real run or a test found: an empty cache object is falsy in Python (`if cache:` skipped it), and duplicate texts were being embedded twice.
- Questions still open: would another embedding model (or Cohere's `input_type`) separate relevant from irrelevant better? The evaluation set can answer that.

### Phase 5: Vector storage (2026-12-31)
- What I built: the `chunks` table with an HNSW index, an idempotent loader (`scripts/load_vectorstore.py`), similarity search with sensitive/category filters, and real-database tests in a temporary database.
- What I learned: `<=>` is cosine distance and similarity is `1 - distance`; an upsert plus "remove what is gone" makes the table always equal the files; a metadata filter belongs in the SQL `WHERE`, not after the search; with 78 rows the index is irrelevant (exact and approximate agree).
- What surprised me: Docker Hub was unreachable from this machine, so I ran a separate local PostgreSQL 18 cluster that already shipped pgvector. Also `localhost` cost 2 seconds per connection (IPv6 tried first): use `127.0.0.1`.
- Questions still open: what changes at 100,000 chunks (index tuning, `ef_search`)?

### Phase 6: Retrieval and answer generation (2026-12-31)
- What I built: `retrieve()`, `generate_answer()` / `ask()`, the grounded prompt, and `scripts/ask.py`.
- What I learned: grounding is mostly prompt + citations + a fixed refusal sentence; the sensitive filter must happen before the LLM sees anything; the model correctly says "3.5 is ambiguous" when two ranges overlap.
- What surprised me: the chat model is a reasoning model, and with a small `max_tokens` its hidden thinking used the whole budget and returned an empty answer, which looked like "I don't know".
- Questions still open: follow-up questions (conversation history) are not handled.

### Phase 7: Evaluation (2026-12-31)
- What I built: the 30-question set as JSON, retrieval metrics (hit rate, recall, MRR), an LLM judge for correctness and faithfulness, `scripts/run_eval.py` with thresholds. Baseline in `docs/EVALUATION.md`.
- What I learned: retrieval and generation are measured separately so you know which one failed; "no-answer" questions are graded by whether the assistant refused; the judge is a model too: read the failures.
- What surprised me: retrieval was perfect (30 of 30) on this tiny corpus, so most remaining errors are in the answer or in the judge, not in search.
- Questions still open: does the baseline hold with more or longer documents? Is the judge too strict (Q01) or too kind elsewhere?

### Phase 8: API (2026-12-31)
- What I built: `create_app()` with `/ask`, `/health`, `/documents`, `/metrics`, validation, consistent errors, and tests with fakes (no network).
- What I learned: build the app from a function that takes its dependencies, so tests pass fakes; validation errors should not echo the input; `/docs` comes for free from the type hints.
- What surprised me: how much of an "API" is not the endpoint: auth, limits, IDs, error shapes.
- Questions still open: async endpoints and streaming answers.

### Phase 9: Testing, monitoring, security (2026-12-31)
- What I built: API-key roles and constant-time comparison, rate limiting, request IDs, JSON logs without content, Prometheus-format metrics, a secret-scan test, CI with a pgvector service, `pip-audit` and gitleaks. `docs/SECURITY.md` has the checklist.
- What I learned: a test can enforce a security rule (no question text in logs); "fail closed" (no keys = no access) is a safer default; every scanner finding needs an explicit decision (the Pillow CVE is ignored, with a written reason).
- What surprised me: the rate limiter and metrics only work for one process, which matters when deploying.
- Questions still open: per-user identity instead of shared keys; where to keep secrets in production (Phase 10).

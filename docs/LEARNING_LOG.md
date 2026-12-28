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


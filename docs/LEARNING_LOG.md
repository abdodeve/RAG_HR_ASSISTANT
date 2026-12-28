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

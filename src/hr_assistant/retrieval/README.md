# src/hr_assistant/retrieval

Question to relevant chunks (phase 6, decision D-011).

- `retriever.py`: `retrieve(question, store, client, settings, k, category, include_sensitive)` embeds the question with the same model as the chunks, asks pgvector for the top k, drops chunks under `MIN_SCORE`. Sensitive chunks are filtered in SQL unless `include_sensitive=True`.

Not built (yet): hybrid keyword + vector search, MMR, re-ranking, query rewriting. The baseline in `docs/EVALUATION.md` does not call for them.

> Status: implemented.

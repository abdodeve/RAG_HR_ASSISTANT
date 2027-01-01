# src/hr_assistant/embeddings

Turn text into vectors through OpenRouter (phase 4, decision D-008).

- `client.py`: `make_client` (OpenAI-compatible client with retries), `embed_texts` (batches of 64, order-safe, duplicates sent once), `EmbeddingCache` (JSON lines in `data/processed/embeddings_cache.jsonl`, keyed by model + text), `cosine_similarity`.

Run `uv run python scripts/embed_chunks.py` to embed all chunks and see the token count; run it twice to see the cache work. `scripts/similarity_demo.py` shows similarity by hand.

> Status: implemented.

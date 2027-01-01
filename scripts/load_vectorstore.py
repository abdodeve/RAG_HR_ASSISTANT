"""Phase 5: (re)load the database from data/processed/. One command, safe to repeat.

Run from the repo root:  uv run python scripts/load_vectorstore.py
Needs the database running (see docs/SETUP.md). Chunks that changed are re-embedded
(the cache is keyed by text), and chunks that no longer exist are removed from the table.
"""

from hr_assistant.core.settings import load_settings
from hr_assistant.embeddings.client import EmbeddingCache, embed_texts, make_client
from hr_assistant.pipeline import read_processed_chunks
from hr_assistant.vectorstore.store import VectorStore


def main() -> None:
    settings = load_settings()
    chunks = read_processed_chunks()
    result = embed_texts(
        make_client(settings),
        settings.embedding_model,
        [c["text"] for c in chunks],
        EmbeddingCache(),
    )
    store = VectorStore(settings)
    store.init_schema()
    summary = store.upsert_chunks(chunks, result.vectors, settings.embedding_model)
    print(f"Embedded now: {result.texts_embedded}. {summary}. Rows in table: {store.count()}")


if __name__ == "__main__":
    main()

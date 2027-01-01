"""Phase 4: embed every chunk of data/processed/ (cached) and report what it cost.

Run from the repo root:  uv run python scripts/embed_chunks.py
Safe to run again: vectors are cached on disk, so a second run makes zero API calls.
"""

from hr_assistant.core.settings import load_settings
from hr_assistant.embeddings.client import EmbeddingCache, embed_texts, make_client
from hr_assistant.pipeline import read_processed_chunks


def main() -> None:
    settings = load_settings()
    chunks = read_processed_chunks()
    cache = EmbeddingCache()
    result = embed_texts(
        make_client(settings), settings.embedding_model, [c["text"] for c in chunks], cache
    )
    dimension = len(result.vectors[0])
    print(f"Model: {settings.embedding_model} ({dimension} dimensions)")
    print(
        f"{len(chunks)} chunks: {result.texts_embedded} embedded now, "
        f"{len(chunks) - result.texts_embedded} from cache, {result.api_calls} API calls"
    )
    print(f"Tokens billed this run: {result.tokens}; cache now holds {len(cache)} vectors")
    if dimension != settings.embedding_dimension:
        raise SystemExit(
            f"EMBEDDING_DIMENSION is {settings.embedding_dimension} but the model returns {dimension}"
        )


if __name__ == "__main__":
    main()

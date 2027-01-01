"""Retrieval: question -> the most relevant chunks.

Steps: embed the question with the SAME model as the chunks (vectors from different models
cannot be compared), ask pgvector for the k nearest chunks, drop weak matches.

Sensitive chunks (salaries, named scores) are only returned when the caller is allowed to see
them. The filter is applied inside the SQL query, so a forbidden chunk never reaches the LLM.
"""

from openai import OpenAI

from hr_assistant.core.settings import Settings
from hr_assistant.embeddings.client import embed_texts
from hr_assistant.vectorstore.store import VectorStore


def retrieve(
    question: str,
    store: VectorStore,
    client: OpenAI,
    settings: Settings,
    k: int | None = None,
    category: str | None = None,
    include_sensitive: bool = False,
) -> list[dict]:
    """Top-k chunks for a question, best first, each with a `score` (cosine similarity)."""
    query_vector = embed_texts(client, settings.embedding_model, [question]).vectors[0]
    chunks = store.search(
        query_vector,
        k=k or settings.top_k,
        category=category,
        include_sensitive=include_sensitive,
    )
    return [chunk for chunk in chunks if chunk["score"] >= settings.min_score]

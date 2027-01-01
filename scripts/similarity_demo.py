"""Phase 4 demo: see with your own eyes that embeddings capture meaning.

Run from the repo root:  uv run python scripts/similarity_demo.py
Part 1 compares a few sentences by hand (cosine similarity: 1 = same meaning, 0 = unrelated).
Part 2 embeds questions and shows the 3 closest chunks, with no database involved.
"""

from hr_assistant.core.settings import load_settings
from hr_assistant.embeddings.client import (
    EmbeddingCache,
    cosine_similarity,
    embed_texts,
    make_client,
)
from hr_assistant.pipeline import read_processed_chunks

SENTENCES = [
    "How many vacation days do I get?",
    "What is my annual leave entitlement?",
    "Employees receive 25 days of annual leave per year.",
    "The gym allowance is 50 euros per month.",
    "Which pizza topping is the best?",
]
QUESTIONS = [
    "How many days a week can I work from home?",
    "When do stock options vest?",
    "Who do I contact about payroll?",
    "Combien de jours de congés ai-je par an ?",  # French: the model is multilingual
]


def main() -> None:
    settings, client = load_settings(), make_client(load_settings())
    model = settings.embedding_model

    print("PART 1: sentence similarity\n")
    vectors = embed_texts(client, model, SENTENCES).vectors
    for i in range(1, len(SENTENCES)):
        score = cosine_similarity(vectors[0], vectors[i])
        print(f"  {score:5.2f}  '{SENTENCES[0]}'  vs  '{SENTENCES[i]}'")

    print("\nPART 2: closest chunks\n")
    chunks = read_processed_chunks()
    chunk_vectors = embed_texts(
        client, model, [c["text"] for c in chunks], EmbeddingCache()
    ).vectors
    question_vectors = embed_texts(client, model, QUESTIONS).vectors
    for question, qv in zip(QUESTIONS, question_vectors, strict=True):
        ranked = sorted(
            zip(chunks, chunk_vectors, strict=True), key=lambda p: -cosine_similarity(qv, p[1])
        )
        print(f"Q: {question}")
        for chunk, vector in ranked[:3]:
            meta = chunk["metadata"]
            print(
                f"   {cosine_similarity(qv, vector):.2f}  {meta['file_name']} > {meta['section']}"
            )
        print()


if __name__ == "__main__":
    main()

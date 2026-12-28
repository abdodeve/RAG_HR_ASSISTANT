"""Phase 0 smoke test: can we reach OpenRouter for chat and embeddings?

Run from the repo root:  uv run python scripts/hello_openrouter.py

OpenRouter speaks the same protocol as OpenAI, so we use the `openai` client
and only change the base URL and the API key.
"""

import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

# Fallbacks used only for this test; real models are chosen in phases 4 and 6.
DEFAULT_CHAT_MODEL = "meta-llama/llama-3.1-8b-instruct"
DEFAULT_EMBEDDING_MODEL = "cohere/embed-multilingual-v3.0"


def main() -> int:
    load_dotenv()  # reads .env into environment variables

    api_key = os.getenv("OPENROUTER_API_KEY", "")
    if not api_key or api_key == "your-key-here":
        print("OPENROUTER_API_KEY is missing: copy .env.example to .env and set it.")
        return 1

    base_url = os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1"
    chat_model = os.getenv("CHAT_MODEL") or DEFAULT_CHAT_MODEL
    embedding_model = os.getenv("EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL

    client = OpenAI(api_key=api_key, base_url=base_url)  # never print the key

    print(f"1) Chat call with {chat_model} ...")
    reply = client.chat.completions.create(
        model=chat_model,
        messages=[{"role": "user", "content": "Reply with exactly: hello from OpenRouter"}],
        max_tokens=20,
    )
    print("   answer:", reply.choices[0].message.content)

    print(f"2) Embedding call with {embedding_model} ...")
    result = client.embeddings.create(
        model=embedding_model,
        input=["How many vacation days do I get?"],
    )
    vector = result.data[0].embedding
    print(f"   got a vector of {len(vector)} numbers; first 3: {vector[:3]}")

    print("OK: both calls worked.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

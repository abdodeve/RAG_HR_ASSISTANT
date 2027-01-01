"""Embeddings through OpenRouter, with batching and a disk cache.

OpenRouter speaks the OpenAI protocol, so we use the `openai` client with a different base URL.
Retries on rate limits (HTTP 429) and server errors are done by the client itself
(`max_retries`, exponential back-off), so we do not write our own retry loop.

The cache (a JSON-lines file) means a chunk whose text did not change is never embedded, and
never paid for, twice. The cache key includes the model name: another model, another vectors.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from openai import OpenAI

from hr_assistant.core.settings import REPO_ROOT, Settings

DEFAULT_CACHE_PATH = REPO_ROOT / "data" / "processed" / "embeddings_cache.jsonl"
BATCH_SIZE = 64  # texts per API call
MAX_RETRIES = 5


def make_client(settings: Settings) -> OpenAI:
    """An OpenAI-compatible client pointed at OpenRouter."""
    if not settings.openrouter_api_key or settings.openrouter_api_key == "your-key-here":
        raise RuntimeError("OPENROUTER_API_KEY is missing: copy .env.example to .env and set it.")
    return OpenAI(
        api_key=settings.openrouter_api_key,
        base_url=settings.openrouter_base_url,
        max_retries=MAX_RETRIES,
        timeout=60,
    )


def cache_key(model: str, text: str) -> str:
    return hashlib.sha256(f"{model}\n{text}".encode()).hexdigest()


class EmbeddingCache:
    """Vectors on disk: one JSON object per line, {"key": ..., "vector": [...]}."""

    def __init__(self, path: Path = DEFAULT_CACHE_PATH) -> None:
        self.path = Path(path)
        self._vectors: dict[str, list[float]] = {}
        if self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                entry = json.loads(line)
                self._vectors[entry["key"]] = entry["vector"]

    def __len__(self) -> int:
        return len(self._vectors)

    def get(self, key: str) -> list[float] | None:
        return self._vectors.get(key)

    def put_many(self, items: dict[str, list[float]]) -> None:
        """Remember new vectors in memory and append them to the file."""
        if not items:
            return
        self._vectors.update(items)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.writelines(
                json.dumps({"key": key, "vector": vector}) + "\n" for key, vector in items.items()
            )


@dataclass
class EmbedResult:
    vectors: list[list[float]]  # same order as the input texts
    api_calls: int = 0
    texts_embedded: int = 0  # texts that were NOT in the cache
    tokens: int = 0  # tokens billed by the provider for this run (0 if not reported)


def embed_texts(
    client: OpenAI,
    model: str,
    texts: list[str],
    cache: EmbeddingCache | None = None,
    batch_size: int = BATCH_SIZE,
) -> EmbedResult:
    """Embed texts in batches, asking the API only for those missing from the cache."""
    keys = [cache_key(model, t) for t in texts]
    found = {k: cache.get(k) for k in keys} if cache is not None else {}
    # One index per distinct missing text, so identical texts are embedded (and paid) once.
    first_index = {}
    for i, key in enumerate(keys):
        if found.get(key) is None:
            first_index.setdefault(key, i)
    missing = list(first_index.values())
    result = EmbedResult(vectors=[])

    for start in range(0, len(missing), batch_size):
        indices = missing[start : start + batch_size]
        response = client.embeddings.create(model=model, input=[texts[i] for i in indices])
        # The API returns one item per input; `index` says which one, so we do not rely on order.
        new = {keys[indices[item.index]]: item.embedding for item in response.data}
        found.update(new)
        if cache is not None:
            cache.put_many(new)
        result.api_calls += 1
        result.texts_embedded += len(indices)
        result.tokens += getattr(response.usage, "total_tokens", 0) or 0

    result.vectors = [found[k] for k in keys]
    return result


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """cos(angle) between two vectors: 1 = same direction (similar meaning), 0 = unrelated."""
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = (sum(x * x for x in a) ** 0.5) * (sum(y * y for y in b) ** 0.5)
    return dot / norm if norm else 0.0

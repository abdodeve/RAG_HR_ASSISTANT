import pytest

from hr_assistant.core.settings import Settings
from hr_assistant.embeddings.client import (
    EmbeddingCache,
    cosine_similarity,
    embed_texts,
    make_client,
)


def test_vectors_come_back_in_input_order_even_if_the_api_shuffles(fake_openai):
    result = embed_texts(fake_openai, "m", ["a", "bb", "ccc"])

    assert [v[0] for v in result.vectors] == [2.0, 3.0, 4.0]  # len(text) % 7 + 1


def test_texts_are_sent_in_batches(fake_openai):
    result = embed_texts(fake_openai, "m", ["a", "b", "c", "d", "e"], batch_size=2)

    assert result.api_calls == 3
    assert [len(call) for call in fake_openai.calls["embeddings"]] == [2, 2, 1]
    assert result.tokens == 50


def test_cache_avoids_paying_twice(fake_openai, tmp_path):
    cache = EmbeddingCache(tmp_path / "cache.jsonl")  # an EMPTY cache must still be used
    first = embed_texts(fake_openai, "m", ["a", "bb"], cache)
    second = embed_texts(fake_openai, "m", ["a", "bb"], cache)

    assert first.texts_embedded == 2
    assert second.texts_embedded == 0 and second.api_calls == 0
    assert second.vectors == first.vectors


def test_cache_survives_a_restart_and_is_keyed_by_model(fake_openai, tmp_path):
    path = tmp_path / "cache.jsonl"
    embed_texts(fake_openai, "model-a", ["a"], EmbeddingCache(path))

    reloaded = EmbeddingCache(path)
    assert embed_texts(fake_openai, "model-a", ["a"], reloaded).texts_embedded == 0
    assert embed_texts(fake_openai, "model-b", ["a"], reloaded).texts_embedded == 1


def test_duplicate_texts_are_embedded_once(fake_openai):
    embed_texts(fake_openai, "m", ["same", "same", "same"])

    assert fake_openai.calls["embeddings"] == [["same"]]


def test_cosine_similarity():
    assert cosine_similarity([1, 0], [2, 0]) == pytest.approx(1.0)
    assert cosine_similarity([1, 0], [0, 1]) == pytest.approx(0.0)
    assert cosine_similarity([0, 0], [1, 1]) == 0.0


def test_make_client_refuses_a_missing_key():
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        make_client(Settings(openrouter_api_key=""))

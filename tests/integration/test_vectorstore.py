"""Vector store tests against a real PostgreSQL + pgvector (skipped if none is reachable).

Each test module gets its own temporary database, so the real `hr_assistant` data is never
touched. The vectors have 3 dimensions to keep the tests readable.
"""

import dataclasses
import uuid

import psycopg
import pytest

from hr_assistant.core.settings import load_settings
from hr_assistant.vectorstore.store import VectorStore


@pytest.fixture(scope="module")
def store():
    base = load_settings()
    name = f"hr_test_{uuid.uuid4().hex[:8]}"
    try:
        admin = psycopg.connect(
            base.database_url.rsplit("/", 1)[0] + "/postgres", autocommit=True, connect_timeout=3
        )
    except psycopg.Error:
        pytest.skip("PostgreSQL not reachable (see docs/SETUP.md)")
    with admin:
        admin.execute(f'CREATE DATABASE "{name}"')
        settings = dataclasses.replace(base, postgres_db=name, embedding_dimension=3)
        try:
            store = VectorStore(settings)
            store.init_schema()
        except psycopg.Error:
            admin.execute(f'DROP DATABASE "{name}"')
            pytest.skip("pgvector extension not available")
        yield store
        admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')


def chunk(id, category="cat_a", sensitive=False, file="f.pdf"):
    meta = {"file_name": file, "category": category, "title": "T", "sensitive": sensitive}
    return {"id": id, "text": f"text of {id}", "metadata": meta}


CHUNKS = [chunk("x"), chunk("y", category="cat_b"), chunk("z", sensitive=True, file="s.pdf")]
VECTORS = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.9, 0.1, 0.0]]


def test_schema_can_be_created_twice(store):
    store.init_schema()


def test_upsert_is_idempotent_and_removes_stale_rows(store):
    store.upsert_chunks(CHUNKS, VECTORS, "m")
    again = store.upsert_chunks(CHUNKS, VECTORS, "m")
    assert store.count() == 3 and again == {"upserted": 3, "removed": 0}

    result = store.upsert_chunks(CHUNKS[:2], VECTORS[:2], "m")
    assert store.count() == 2 and result["removed"] == 1
    store.upsert_chunks(CHUNKS, VECTORS, "m")


def test_upsert_updates_a_changed_chunk_in_place(store):
    changed = [{**CHUNKS[0], "text": "new text"}, *CHUNKS[1:]]
    store.upsert_chunks(changed, VECTORS, "m")

    top = store.search([1.0, 0.0, 0.0], k=1)[0]
    assert top["content"] == "new text" and store.count() == 3
    store.upsert_chunks(CHUNKS, VECTORS, "m")


def test_search_orders_by_similarity_and_scores_are_cosine(store):
    store.upsert_chunks(CHUNKS, VECTORS, "m")

    hits = store.search([1.0, 0.0, 0.0], k=5, include_sensitive=True)

    assert [h["id"] for h in hits] == ["x", "z", "y"]
    assert hits[0]["score"] == pytest.approx(1.0)
    assert hits[2]["score"] == pytest.approx(0.0)


def test_sensitive_rows_are_hidden_by_default(store):
    store.upsert_chunks(CHUNKS, VECTORS, "m")

    assert "z" not in [h["id"] for h in store.search([0.9, 0.1, 0.0], k=5)]
    assert "z" in [h["id"] for h in store.search([0.9, 0.1, 0.0], k=5, include_sensitive=True)]


def test_category_filter_and_exact_mode(store):
    store.upsert_chunks(CHUNKS, VECTORS, "m")

    only_b = store.search([1.0, 0.0, 0.0], category="cat_b")
    assert [h["id"] for h in only_b] == ["y"]
    approximate = store.search([1.0, 0.0, 0.0], k=3, include_sensitive=True)
    exact = store.search([1.0, 0.0, 0.0], k=3, include_sensitive=True, exact=True)
    assert [h["id"] for h in approximate] == [h["id"] for h in exact]


def test_vector_and_chunk_count_must_match(store):
    with pytest.raises(ValueError):
        store.upsert_chunks(CHUNKS, VECTORS[:1], "m")


def test_list_documents_and_ping(store):
    store.upsert_chunks(CHUNKS, VECTORS, "m")

    assert {d["file_name"] for d in store.list_documents()} == {"f.pdf"}
    assert {d["file_name"] for d in store.list_documents(include_sensitive=True)} == {
        "f.pdf",
        "s.pdf",
    }
    assert store.ping() is True

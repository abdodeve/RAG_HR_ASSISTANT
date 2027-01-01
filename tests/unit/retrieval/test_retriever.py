from conftest import FakeStore, make_chunk

from hr_assistant.core.settings import Settings
from hr_assistant.retrieval.retriever import retrieve


def test_weak_matches_are_dropped():
    store = FakeStore([make_chunk(), {**make_chunk(section="B"), "score": 0.2}])

    chunks = retrieve("q", store, FakeOpenAI_(), Settings(min_score=0.5))

    assert [c["metadata"]["section"] for c in chunks] == ["3. Leave Policy"]


def test_sensitive_chunks_are_filtered_unless_allowed():
    secret = make_chunk(file="04_compensation.pdf", section="Salary", sensitive=True)
    store = FakeStore([secret, make_chunk()])

    assert len(retrieve("q", store, FakeOpenAI_(), Settings())) == 1
    assert len(retrieve("q", store, FakeOpenAI_(), Settings(), include_sensitive=True)) == 2
    assert store.searches[0]["include_sensitive"] is False


def test_k_and_category_are_passed_to_the_store():
    store = FakeStore()

    retrieve("q", store, FakeOpenAI_(), Settings(top_k=7), category="recruitment_talent")
    retrieve("q", store, FakeOpenAI_(), Settings(top_k=7), k=2)

    assert store.searches[0] == {
        "k": 7,
        "category": "recruitment_talent",
        "include_sensitive": False,
    }
    assert store.searches[1]["k"] == 2


def FakeOpenAI_():
    from conftest import FakeOpenAI

    return FakeOpenAI()

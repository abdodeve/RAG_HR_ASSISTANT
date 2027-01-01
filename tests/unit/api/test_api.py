"""API tests: the real FastAPI app with a fake store and a fake LLM (no network, no database)."""

import json
import logging

import pytest
from conftest import FakeOpenAI, FakeStore, make_chunk
from fastapi.testclient import TestClient

from hr_assistant.api.app import RateLimiter, create_app
from hr_assistant.core.metrics import Metrics
from hr_assistant.core.settings import Settings

HR = {"X-API-Key": "hr-key"}
EMPLOYEE = {"X-API-Key": "emp-key"}
SALARY = make_chunk(file="04_comp.pdf", section="Salary Bands", sensitive=True)


def build(chunks=None, limit=100, reply="25 days [1].", healthy=True):
    settings = Settings(
        api_keys={"hr-key": "hr", "emp-key": "employee"},
        rate_limit_per_minute=limit,
        chat_model="m",
    )
    store = FakeStore(chunks or [make_chunk()], healthy=healthy)
    metrics = Metrics()
    app = create_app(settings, store, FakeOpenAI(reply=reply), metrics)
    return TestClient(app, raise_server_exceptions=False), store, metrics


def test_health_is_open_and_reports_the_database():
    client, _, _ = build()
    assert client.get("/health").json() == {"status": "ok", "database": True}

    client, _, _ = build(healthy=False)
    response = client.get("/health")
    assert response.status_code == 503 and response.json()["status"] == "degraded"


def test_ask_returns_answer_sources_and_request_id():
    client, _, _ = build()

    response = client.post("/ask", json={"question": "How many days of leave?"}, headers=EMPLOYEE)

    body = response.json()
    assert response.status_code == 200
    assert body["answer"] == "25 days [1]."
    assert body["sources"][0]["file_name"] == "01_employee_handbook.pdf"
    assert body["sources"][0]["location"] == "page 1"
    assert body["request_id"] == response.headers["X-Request-ID"]


def test_missing_or_wrong_key_is_rejected_with_a_consistent_error():
    client, _, metrics = build()

    for headers in ({}, {"X-API-Key": "nope"}):
        response = client.post("/ask", json={"question": "hello there"}, headers=headers)
        assert response.status_code == 401
        error = response.json()["error"]
        assert error["code"] == "unauthorized" and error["request_id"]
    assert metrics.get("auth_failures_total") == 2


def test_no_configured_keys_means_nobody_gets_in():
    settings = Settings(api_keys={}, chat_model="m")
    client = TestClient(create_app(settings, FakeStore(), FakeOpenAI()))

    assert client.get("/documents", headers={"X-API-Key": ""}).status_code == 401


def test_employees_never_get_sensitive_chunks_but_hr_does():
    client, store, _ = build(chunks=[SALARY])

    employee = client.post(
        "/ask", json={"question": "salary band senior?"}, headers=EMPLOYEE
    ).json()
    hr = client.post("/ask", json={"question": "salary band senior?"}, headers=HR).json()

    assert employee["refused"] is True and employee["sources"] == []
    assert hr["refused"] is False and hr["sources"][0]["file_name"] == "04_comp.pdf"
    assert [s["include_sensitive"] for s in store.searches] == [False, True]


def test_documents_list_follows_the_same_access_rule():
    client, _, _ = build()

    assert client.get("/documents", headers=EMPLOYEE).status_code == 200
    assert client.get("/documents").status_code == 401


@pytest.mark.parametrize(
    "payload",
    [{}, {"question": ""}, {"question": "x" * 1001}, {"question": "ok question", "category": 5}],
)
def test_invalid_input_gives_422_without_echoing_the_input(payload):
    client, _, _ = build()

    response = client.post("/ask", json=payload, headers=EMPLOYEE)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"
    assert "xxxxxxxx" not in response.text


def test_rate_limit_returns_429_after_the_allowed_requests():
    client, _, metrics = build(limit=2)
    codes = [client.get("/documents", headers=EMPLOYEE).status_code for _ in range(3)]

    assert codes == [200, 200, 429]
    assert metrics.get("rate_limited_total") == 1
    # another key has its own budget
    assert client.get("/documents", headers=HR).status_code == 200


def test_rate_limiter_forgets_old_requests():
    limiter = RateLimiter(limit_per_minute=1, window_seconds=60)

    assert limiter.allow("k", now=0) and not limiter.allow("k", now=10)
    assert limiter.allow("k", now=61)


def test_metrics_endpoint_is_hr_only_and_counts_requests():
    client, _, _ = build()
    client.post("/ask", json={"question": "How many days?"}, headers=EMPLOYEE)

    assert client.get("/metrics", headers=EMPLOYEE).status_code == 403
    text = client.get("/metrics", headers=HR).text
    assert 'http_requests_total{path="/ask",status="200"} 1' in text
    assert 'ask_total{outcome="answered"} 1' in text
    assert 'llm_tokens_total{kind="prompt_tokens"} 100' in text


def test_a_client_supplied_request_id_is_kept_only_if_it_looks_safe():
    client, _, _ = build()

    good = client.get("/health", headers={"X-Request-ID": "abc-12345678"})
    bad = client.get("/health", headers={"X-Request-ID": "x\ninjected log line"})

    assert good.headers["X-Request-ID"] == "abc-12345678"
    assert bad.headers["X-Request-ID"] != "x\ninjected log line"


def test_logs_contain_sizes_but_never_the_question_or_answer(caplog):
    client, _, _ = build(reply="SECRET-ANSWER-TEXT [1]")
    with caplog.at_level(logging.INFO, logger="hr_assistant.api"):
        client.post("/ask", json={"question": "my private question"}, headers=EMPLOYEE)

    record = next(r for r in caplog.records if r.getMessage() == "request")
    fields = record.fields
    assert fields["question_chars"] == len("my private question")
    assert fields["status"] == 200 and fields["path"] == "/ask" and "latency_ms" in fields
    logged = json.dumps(fields)
    assert "private" not in logged and "SECRET-ANSWER-TEXT" not in logged
    assert "emp-key" not in logged


def test_provider_and_database_failures_become_clean_errors():
    import psycopg
    from openai import OpenAIError

    class BrokenStore(FakeStore):
        def __init__(self, error):
            super().__init__()
            self.error = error

        def search(self, *args, **kwargs):
            raise self.error

    for error, status, code in [
        (OpenAIError("boom with secret details"), 502, "llm_unavailable"),
        (psycopg.OperationalError("password=hunter2"), 503, "database_unavailable"),
        (RuntimeError("unexpected"), 500, "internal_error"),
    ]:
        settings = Settings(api_keys={"k": "hr"}, chat_model="m")
        app = create_app(settings, BrokenStore(error), FakeOpenAI())
        response = TestClient(app, raise_server_exceptions=False).post(
            "/ask", json={"question": "hello there"}, headers={"X-API-Key": "k"}
        )
        assert response.status_code == status and response.json()["error"]["code"] == code
        assert "hunter2" not in response.text and "secret details" not in response.text

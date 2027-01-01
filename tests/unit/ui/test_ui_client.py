import json

import httpx
import pytest

from hr_assistant.ui.client import ask_api, check_health, pick_keys

SOURCE = {
    "file_name": "01_employee_handbook.pdf",
    "section": "3. Leave Policy",
    "location": "page 1",
    "score": 0.8,
}
OK_BODY = {
    "answer": "25 days [1].",
    "refused": False,
    "sources": [SOURCE],
    "request_id": "abc12345",
}


def transport(handler):
    return httpx.MockTransport(handler)


def test_ask_api_returns_answer_and_sources():
    reply = ask_api(
        "http://api",
        "k",
        "How many days?",
        transport=transport(lambda r: httpx.Response(200, json=OK_BODY)),
    )

    assert reply.ok
    assert reply.answer == "25 days [1]."
    assert reply.sources[0]["file_name"] == "01_employee_handbook.pdf"
    assert reply.request_id == "abc12345"
    assert reply.latency_ms >= 0


def test_ask_api_sends_key_header_and_json_body():
    seen = {}

    def handler(request):
        seen["key"] = request.headers["x-api-key"]
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=OK_BODY)

    ask_api("http://api", "k", "hi there", transport=transport(handler))

    assert seen["key"] == "k" and seen["path"] == "/ask"
    assert seen["body"] == {"question": "hi there"}  # category omitted when None


def test_category_is_sent_when_given():
    seen = {}

    def handler(request):
        seen["body"] = json.loads(request.content)
        return httpx.Response(200, json=OK_BODY)

    ask_api(
        "http://api", "k", "hi there", category="recruitment_talent", transport=transport(handler)
    )

    assert seen["body"]["category"] == "recruitment_talent"


@pytest.mark.parametrize(
    ("status", "code"), [(401, "unauthorized"), (422, "invalid_request"), (429, "rate_limited")]
)
def test_ask_api_maps_api_errors(status, code):
    body = {"error": {"code": code, "message": "m", "request_id": "r1234567"}}

    reply = ask_api(
        "http://api",
        "k",
        "hi there",
        transport=transport(lambda r: httpx.Response(status, json=body)),
    )

    assert not reply.ok
    assert (reply.error_code, reply.error_message, reply.request_id) == (code, "m", "r1234567")


@pytest.mark.parametrize("error", [httpx.ConnectError("boom"), httpx.ReadTimeout("slow")])
def test_ask_api_unreachable(error):
    def handler(request):
        raise error

    reply = ask_api("http://api", "k", "hi there", transport=transport(handler))

    assert not reply.ok and reply.error_code == "unreachable"


def test_ask_api_non_json_response():
    reply = ask_api(
        "http://api",
        "k",
        "hi there",
        transport=transport(lambda r: httpx.Response(502, text="<html>")),
    )

    assert not reply.ok and reply.error_code == "bad_response"


def test_base_url_trailing_slash_is_ignored():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        return httpx.Response(200, json=OK_BODY)

    ask_api("http://api/", "k", "hi there", transport=transport(handler))

    assert seen["path"] == "/ask"


def test_check_health():
    assert (
        check_health("http://api", transport=transport(lambda r: httpx.Response(200, json={})))
        is True
    )
    assert (
        check_health("http://api", transport=transport(lambda r: httpx.Response(503, json={})))
        is False
    )

    def refuse(request):
        raise httpx.ConnectError("down")

    assert check_health("http://api", transport=transport(refuse)) is False


def test_pick_keys_takes_the_first_key_per_role():
    assert pick_keys({"a": "hr", "b": "employee", "c": "hr"}) == {"hr": "a", "employee": "b"}
    assert pick_keys({}) == {}


def test_a_malformed_api_url_is_an_error_reply_not_a_crash():
    reply = ask_api("http://[::1", "k", "hi there")

    assert not reply.ok and reply.error_code == "unreachable"
    assert check_health("http://[::1") is False

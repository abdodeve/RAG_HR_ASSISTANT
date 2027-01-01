"""UI tests for the Streamlit test screen, run in-process with Streamlit's AppTest.

The API client is replaced by a fake, so no server, network or browser is involved.
"""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from hr_assistant.ui import client
from hr_assistant.ui.client import ApiReply

APP = Path(__file__).resolve().parents[3] / "src" / "hr_assistant" / "ui" / "streamlit_app.py"
SOURCE = {
    "file_name": "01_employee_handbook.pdf",
    "section": "3. Leave Policy",
    "location": "page 1",
    "score": 0.8,
}
GOOD = ApiReply(
    ok=True, answer="25 days [1].", sources=[SOURCE], request_id="abc12345", latency_ms=12
)


class FakeApi:
    """Records the (key, question) pairs it receives and returns a canned reply."""

    def __init__(self, reply=GOOD):
        self.reply = reply
        self.calls = []

    def __call__(self, base_url, api_key, question, **kwargs):
        self.calls.append((api_key, question))
        return self.reply


@pytest.fixture
def api(monkeypatch):
    fake = FakeApi()
    monkeypatch.setattr(client, "ask_api", fake)
    monkeypatch.setattr(client, "check_health", lambda *args, **kwargs: True)
    monkeypatch.setenv("API_KEYS", "hr-key:hr,emp-key:employee")
    return fake


def open_app() -> AppTest:
    return AppTest.from_file(str(APP), default_timeout=10).run()


def page_text(at: AppTest) -> str:
    """Every text the page shows (markdown, captions, alerts, expander contents)."""
    parts = []
    for name in ("markdown", "caption", "text", "error", "warning", "success"):
        parts += [str(element.value) for element in getattr(at, name)]
    return "\n".join(parts)


def ask(at: AppTest, question: str) -> AppTest:
    return at.chat_input[0].set_value(question).run()


def test_question_shows_answer_and_source(api):
    at = ask(open_app(), "How many days?")

    assert not at.exception
    assert len(at.chat_message) == 2  # the question and the answer
    text = page_text(at)
    assert "25 days [1]." in text
    assert "01_employee_handbook.pdf" in text and "3. Leave Policy" in text
    assert "abc12345" in text  # request ID in the details


def test_role_switch_changes_the_key_used(api):
    at = open_app()
    assert at.sidebar.radio[0].value == "employee"
    at = ask(at, "first question")
    at.sidebar.radio[0].set_value("hr").run()
    at = ask(at, "second question")

    assert [key for key, _ in api.calls] == ["emp-key", "hr-key"]
    assert "hr-key" not in page_text(at) and "emp-key" not in page_text(at)


def test_api_error_is_shown_not_raised(api):
    api.reply = ApiReply(
        ok=False,
        error_code="rate_limited",
        error_message="Too many requests",
        request_id="r1234567",
    )
    at = ask(open_app(), "hello there")

    assert not at.exception
    assert len(at.error) == 1
    assert "rate_limited" in at.error[0].value and "r1234567" in at.error[0].value

    api.reply = GOOD
    at = ask(at, "and now?")
    assert not at.exception and "25 days [1]." in page_text(at)


def test_unreachable_api_message_explains_how_to_start_it(api):
    api.reply = ApiReply(
        ok=False, error_code="unreachable", error_message="Could not reach the API."
    )
    at = ask(open_app(), "hello there")

    assert "uvicorn" in at.error[0].value and "unreachable" in at.error[0].value


def test_refused_answer_is_marked_and_has_no_sources(api):
    api.reply = ApiReply(ok=True, answer="I don't know based on the HR documents.", refused=True)
    at = ask(open_app(), "CEO colour?")

    text = page_text(at)
    assert "Refused" in text and "I don't know" in text
    assert "Sources" not in text


def test_no_keys_configured_shows_a_warning_and_no_chat_box(api, monkeypatch):
    monkeypatch.setenv("API_KEYS", "")
    at = open_app()

    assert at.warning and "API_KEYS" in at.warning[0].value
    assert not at.chat_input


def test_only_configured_roles_are_selectable(api, monkeypatch):
    monkeypatch.setenv("API_KEYS", "emp-key:employee")
    at = open_app()

    assert at.sidebar.radio[0].options == ["employee"]


def test_new_chat_clears_history(api):
    at = ask(open_app(), "How many days?")
    assert len(at.chat_message) == 2

    at.sidebar.button[0].click().run()

    assert len(at.chat_message) == 0


def test_markdown_characters_are_plain_text(api):
    api.reply = ApiReply(
        ok=True, answer="Costs $5 and $10 <script>x</script>", request_id="abc12345"
    )
    at = ask(open_app(), "price?")

    assert not at.exception
    answer = next(m for m in at.markdown if "<script>" in str(m.value))
    assert "\\$5" in answer.value  # dollar signs escaped so they are not read as LaTeX
    assert not answer.allow_html  # HTML stays switched off


def test_a_long_question_error_from_the_api_keeps_the_chat_working(api):
    api.reply = ApiReply(
        ok=False,
        error_code="invalid_request",
        error_message="Invalid input: question",
        request_id="r7654321",
    )
    at = ask(open_app(), "x" * 1500)

    assert not at.exception and "invalid_request" in at.error[0].value

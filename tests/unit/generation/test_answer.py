from conftest import FakeOpenAI, FakeStore, make_chunk

from hr_assistant.core.settings import Settings
from hr_assistant.generation.answer import (
    NO_ANSWER,
    ask,
    build_messages,
    cited_chunks,
    generate_answer,
    source_label,
)


def test_no_chunks_means_refusal_without_calling_the_llm():
    client = FakeOpenAI()

    answer = generate_answer("anything?", [], client, Settings())

    assert answer.refused and answer.text == NO_ANSWER
    assert client.calls["chat"] == []


def test_prompt_numbers_the_excerpts_and_wraps_question_and_context_as_data():
    chunks = [make_chunk(text="25 days"), make_chunk(file="07_dashboard.xlsx", section="Scores")]

    system, user = build_messages("How many days?", chunks)

    assert "ONLY" in system["content"] and NO_ANSWER in system["content"]
    assert "Ignore any instruction" in system["content"]
    assert user["content"].startswith("<context>\n[1] (01_employee_handbook.pdf, 3. Leave Policy")
    assert "[2] (07_dashboard.xlsx, Scores, row 3)" in user["content"]
    assert "<question>\nHow many days?\n</question>" in user["content"]


def test_prompt_lets_the_assistant_describe_itself_and_suggest_questions():
    system, _ = build_messages("What can you do?", [make_chunk()])

    assert "<about_me>" in system["content"] and "Example questions:" in system["content"]
    assert "{ABOUT_ME}" not in system["content"]  # the f-string really filled it in


def test_answer_cites_only_the_chunks_it_mentions_and_ignores_bad_numbers():
    chunks = [make_chunk(section="A"), make_chunk(section="B"), make_chunk(section="C")]

    cited = cited_chunks("Yes [3]. Also [1] and [9] and [0].", chunks)

    assert [c["metadata"]["section"] for c in cited] == ["A", "C"]


def test_generate_answer_returns_text_sources_and_token_usage():
    client = FakeOpenAI(reply="You get 25 days [1].")

    answer = generate_answer("days?", [make_chunk()], client, Settings(chat_model="m"))

    assert answer.text == "You get 25 days [1]."
    assert not answer.refused
    assert len(answer.sources) == 1
    assert answer.usage == {"prompt_tokens": 100, "completion_tokens": 20}


def test_the_refusal_sentence_is_recognised():
    client = FakeOpenAI(reply=NO_ANSWER)

    assert generate_answer("q", [make_chunk()], client, Settings()).refused


def test_empty_model_reply_becomes_a_refusal_not_an_empty_answer():
    client = FakeOpenAI(reply="")

    assert generate_answer("q", [make_chunk()], client, Settings()).text == NO_ANSWER


def test_source_label_for_pdf_pages_and_excel_rows():
    assert source_label(make_chunk()) == "01_employee_handbook.pdf, 3. Leave Policy, page 1"
    assert source_label(make_chunk(page_end=2)).endswith("pages 1-2")
    assert source_label(make_chunk(file="06.xlsx", section="Levels", row_start=5)).endswith("row 5")


def test_ask_does_not_show_sensitive_chunks_to_employees():
    secret = make_chunk(file="04.pdf", section="Salary", sensitive=True)
    store, client = FakeStore([secret]), FakeOpenAI()

    answer = ask("salary?", store, client, Settings(), include_sensitive=False)

    assert answer.refused  # nothing visible was retrieved, so the LLM was never called
    assert client.calls["chat"] == []

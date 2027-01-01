import json
from pathlib import Path

import pytest

from hr_assistant.evaluation.dataset import parse_questions_markdown
from hr_assistant.evaluation.judge import parse_verdict
from hr_assistant.evaluation.metrics import retrieval_scores, summarize

DRAFT = Path(__file__).resolve().parents[3] / "evaluation" / "datasets" / "questions_draft.md"


def test_retrieval_scores_hit_recall_and_rank():
    scores = retrieval_scores(["x", "b", "a"], ["a", "b"], k=3)

    assert scores == {"hit": True, "recall": 1.0, "reciprocal_rank": 0.5}


def test_retrieval_scores_only_look_at_the_top_k():
    scores = retrieval_scores(["x", "y", "a"], ["a"], k=2)

    assert scores == {"hit": False, "recall": 0.0, "reciprocal_rank": 0.0}


def test_summarize_separates_answerable_and_no_answer_questions():
    results = [
        {
            "type": "single",
            "expected_sources": ["a"],
            "hit": True,
            "recall": 1.0,
            "reciprocal_rank": 1.0,
            "correct": True,
            "faithful": True,
            "refused": False,
        },
        {
            "type": "single",
            "expected_sources": ["a"],
            "hit": False,
            "recall": 0.0,
            "reciprocal_rank": 0.0,
            "correct": False,
            "faithful": True,
            "refused": True,
        },
        {
            "type": "no-answer",
            "expected_sources": [],
            "hit": False,
            "recall": 0.0,
            "reciprocal_rank": 0.0,
            "correct": True,
            "faithful": None,
            "refused": True,
        },
    ]

    summary = summarize(results)

    assert summary["retrieval_hit_rate"] == 0.5
    assert summary["answer_correctness"] == 0.5  # no-answer questions are not graded here
    assert summary["correct_refusals"] == 1.0
    assert summary["false_refusals"] == 0.5


def test_parse_questions_markdown_reads_rows_and_sources():
    text = (
        "| ID | Question | Expected | Source | Type |\n|---|---|---|---|---|\n"
        "| Q01 | How many days? | 25 | 01_a, 04_b | tricky / multi |\n"
        "| Q02 | Colour? | Unknown | none | no-answer |\n"
    )

    first, second = parse_questions_markdown(text)

    assert first["sources"] == ["01_a", "04_b"] and first["type"] == "tricky"
    assert second["sources"] == [] and second["type"] == "no-answer"


def test_the_real_question_set_parses_to_30_questions_and_matches_the_json():
    parsed = parse_questions_markdown(DRAFT.read_text(encoding="utf-8"))
    committed = json.loads(DRAFT.with_name("questions.json").read_text(encoding="utf-8"))

    assert len(parsed) == 30
    assert parsed == committed  # run scripts/build_eval_set.py if this fails


def test_parse_verdict_finds_json_inside_chatty_text():
    verdict = parse_verdict('Sure! {"correct": true, "faithful": false, "reason": "x"} Done.')

    assert verdict == {"correct": True, "faithful": False, "reason": "x"}


def test_parse_verdict_rejects_replies_without_json():
    with pytest.raises(ValueError):
        parse_verdict("")

"""Run the evaluation set through the real pipeline and collect per-question results."""

import json
from datetime import UTC, datetime
from pathlib import Path

from openai import OpenAI

from hr_assistant.core.settings import Settings
from hr_assistant.evaluation.judge import judge_answer
from hr_assistant.evaluation.metrics import retrieval_scores, summarize
from hr_assistant.generation.answer import format_context, generate_answer, source_label
from hr_assistant.retrieval.retriever import retrieve
from hr_assistant.vectorstore.store import VectorStore


def evaluate_question(
    item: dict, store: VectorStore, client: OpenAI, settings: Settings, k: int
) -> dict:
    """Retrieve, answer and grade one question.

    The evaluation runs with HR access (include_sensitive=True) because several questions are
    about salaries; access control itself is tested separately.
    """
    chunks = retrieve(item["question"], store, client, settings, k=k, include_sensitive=True)
    files = [c["metadata"]["file_name"].rsplit(".", 1)[0] for c in chunks]
    answer = generate_answer(item["question"], chunks, client, settings)

    result = {
        "id": item["id"],
        "type": item["type"],
        "question": item["question"],
        "expected_sources": item["sources"],
        "retrieved": [source_label(c) for c in chunks],
        "answer": answer.text,
        "refused": answer.refused,
        **(
            retrieval_scores(files, item["sources"], k)
            if item["sources"]
            else {"hit": False, "recall": 0.0, "reciprocal_rank": 0.0}
        ),
    }
    if item["type"] == "no-answer":
        result["correct"] = answer.refused  # the only right behaviour is to refuse
        result["faithful"] = None
    else:
        verdict = judge_answer(
            client,
            settings.chat_model,
            item["question"],
            item["expected_answer"],
            answer.text,
            format_context(chunks),
        )
        result.update(
            correct=verdict["correct"], faithful=verdict["faithful"], reason=verdict["reason"]
        )
    return result


def run_evaluation(
    questions: list[dict], store: VectorStore, client: OpenAI, settings: Settings, k: int = 5
) -> dict:
    results = [evaluate_question(q, store, client, settings, k) for q in questions]
    return {
        "parameters": {
            "k": k,
            "embedding_model": settings.embedding_model,
            "chat_model": settings.chat_model,
            "min_score": settings.min_score,
        },
        "summary": summarize(results),
        "results": results,
    }


def save_report(report: dict, results_dir: Path, label: str) -> Path:
    """Write evaluation/results/<date>_<label>.json so runs can be compared later."""
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / f"{datetime.now(UTC):%Y-%m-%d}_{label}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path

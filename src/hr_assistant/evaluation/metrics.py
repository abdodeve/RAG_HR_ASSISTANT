"""Retrieval metrics (pure functions, no network).

For one question, `retrieved_files` is the list of source file stems of the retrieved chunks,
best first. `expected` is the list of files that contain the answer.

- hit: did at least one expected file appear in the top k? (hit rate / recall@k, per question)
- recall: what fraction of the expected files appeared? (matters for multi-document questions)
- reciprocal rank: 1 / rank of the first chunk from an expected file (0 if none). The mean over
  all questions is the MRR: 1.0 = right file always first, 0.5 = on average second.
"""


def retrieval_scores(retrieved_files: list[str], expected: list[str], k: int) -> dict:
    top = retrieved_files[:k]
    found = set(top) & set(expected)
    reciprocal_rank = 0.0
    for rank, name in enumerate(top, start=1):
        if name in expected:
            reciprocal_rank = 1 / rank
            break
    return {
        "hit": bool(found),
        "recall": len(found) / len(expected) if expected else 0.0,
        "reciprocal_rank": reciprocal_rank,
    }


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def summarize(results: list[dict]) -> dict:
    """Aggregate per-question results into the numbers of the report."""
    answerable = [r for r in results if r["expected_sources"]]
    unanswerable = [r for r in results if not r["expected_sources"] or r["type"] == "no-answer"]
    graded = [r for r in results if r["type"] != "no-answer" and r.get("correct") is not None]
    by_type: dict[str, list[float]] = {}
    for r in answerable:
        by_type.setdefault(r["type"], []).append(float(r["hit"]))
    return {
        "questions": len(results),
        "retrieval_hit_rate": mean([float(r["hit"]) for r in answerable]),
        "retrieval_recall": mean([r["recall"] for r in answerable]),
        "retrieval_mrr": mean([r["reciprocal_rank"] for r in answerable]),
        "hit_rate_by_type": {kind: mean(values) for kind, values in sorted(by_type.items())},
        "answer_correctness": mean([float(r["correct"]) for r in graded]),
        "faithfulness": mean(
            [float(r["faithful"]) for r in graded if r.get("faithful") is not None]
        ),
        "correct_refusals": mean(
            [float(r["refused"]) for r in unanswerable if r["type"] == "no-answer"]
        ),
        "false_refusals": mean(
            [float(r["refused"]) for r in answerable if r["type"] != "no-answer"]
        ),
    }

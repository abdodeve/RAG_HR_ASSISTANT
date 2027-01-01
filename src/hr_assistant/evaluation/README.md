# src/hr_assistant/evaluation

Measure quality (phase 7, decision D-012). Results and the baseline: `docs/EVALUATION.md`.

| File | Purpose |
|---|---|
| `dataset.py` | Read the Markdown question table into dicts |
| `metrics.py` | Hit rate, recall, reciprocal rank, and the summary (pure functions) |
| `judge.py` | LLM-as-judge: correctness and faithfulness, JSON verdict, one retry |
| `runner.py` | Retrieve, answer and grade every question; save the report |

Run: `uv run python scripts/run_eval.py <label>`.

> Status: implemented.

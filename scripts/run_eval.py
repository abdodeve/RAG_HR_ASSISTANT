"""Phase 7: score the assistant on the question set. One command, one report.

Run from the repo root:  uv run python scripts/run_eval.py [label] [--k 5]
Needs the database loaded (scripts/load_vectorstore.py). Costs ~30 chat answers + 30 judge calls.
The report goes to evaluation/results/ (not committed); the baseline is copied to the docs.
Exit code 1 if a regression gate fails (used by CI/regression checks, see THRESHOLDS).
"""

import json
import sys

from hr_assistant.core.settings import REPO_ROOT, load_settings
from hr_assistant.embeddings.client import make_client
from hr_assistant.evaluation.runner import run_evaluation, save_report
from hr_assistant.vectorstore.store import VectorStore

DATASET = REPO_ROOT / "evaluation" / "datasets" / "questions.json"
RESULTS_DIR = REPO_ROOT / "evaluation" / "results"
# Minimum acceptable scores: a change that drops below these is a regression.
THRESHOLDS = {"retrieval_hit_rate": 0.85, "answer_correctness": 0.60, "correct_refusals": 0.60}


def main() -> int:
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    k = int(sys.argv[sys.argv.index("--k") + 1]) if "--k" in sys.argv else 5
    label = next((a for a in args if not a.isdigit()), "baseline")
    settings = load_settings()
    questions = json.loads(DATASET.read_text(encoding="utf-8"))
    report = run_evaluation(questions, VectorStore(settings), make_client(settings), settings, k)
    path = save_report(report, RESULTS_DIR, label)

    print("Parameters:", report["parameters"])
    for name, value in report["summary"].items():
        print(f"  {name:22} {value if isinstance(value, (int, dict)) else round(value, 3)}")
    print("\nWrong answers or misses:")
    for r in report["results"]:
        if not r["correct"] or (r["expected_sources"] and not r["hit"]):
            print(
                f"  {r['id']} [{r['type']}] hit={r['hit']} correct={r['correct']} :: {r['question']}"
            )
            print(f"      answer: {r['answer'][:150]!r}")
    print(f"\nFull report: {path}")
    failed = {n: report["summary"][n] for n, t in THRESHOLDS.items() if report["summary"][n] < t}
    if failed:
        print(f"REGRESSION: below threshold -> {failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

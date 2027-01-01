"""Phase 7: turn the Markdown question table (phase 1) into evaluation/datasets/questions.json.

Run from the repo root:  uv run python scripts/build_eval_set.py
The Markdown file stays the place where you edit questions; the JSON is what the code reads.
"""

import json

from hr_assistant.core.settings import REPO_ROOT
from hr_assistant.evaluation.dataset import parse_questions_markdown

SOURCE = REPO_ROOT / "evaluation" / "datasets" / "questions_draft.md"
TARGET = REPO_ROOT / "evaluation" / "datasets" / "questions.json"


def main() -> None:
    questions = parse_questions_markdown(SOURCE.read_text(encoding="utf-8"))
    TARGET.write_text(json.dumps(questions, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(questions)} questions to {TARGET}")


if __name__ == "__main__":
    main()

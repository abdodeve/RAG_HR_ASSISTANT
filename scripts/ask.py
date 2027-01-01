"""Phase 6 demo: ask the assistant a question from the command line.

Run from the repo root:
    uv run python scripts/ask.py "How many days of annual leave do I get?"
    uv run python scripts/ask.py --hr "What is the salary band for a Senior employee?"
    uv run python scripts/ask.py            (no question: interactive, empty line to quit)

`--hr` lets the assistant use sensitive documents (salaries, named scores), like an HR API key.
`--debug` also prints the retrieved chunks with their similarity scores.
"""

import sys

from hr_assistant.core.settings import load_settings
from hr_assistant.embeddings.client import make_client
from hr_assistant.generation.answer import Answer, ask, source_label
from hr_assistant.vectorstore.store import VectorStore


def show(answer: Answer, debug: bool) -> None:
    print(f"\n{answer.text}\n")
    for chunk in answer.sources:
        print(f"  source: {source_label(chunk)}")
    if debug:
        for i, chunk in enumerate(answer.retrieved, 1):
            print(f"  [{i}] score {chunk['score']:.2f}  {source_label(chunk)}")
        print(f"  tokens: {answer.usage}")


def main() -> None:
    flags = {a for a in sys.argv[1:] if a.startswith("--")}
    questions = [a for a in sys.argv[1:] if not a.startswith("--")]
    settings = load_settings()
    client, store = make_client(settings), VectorStore(settings)

    def run(question: str) -> None:
        show(
            ask(question, store, client, settings, include_sensitive="--hr" in flags),
            "--debug" in flags,
        )

    if questions:
        run(" ".join(questions))
        return
    while question := input("\nQuestion (empty to quit): ").strip():
        run(question)


if __name__ == "__main__":
    main()

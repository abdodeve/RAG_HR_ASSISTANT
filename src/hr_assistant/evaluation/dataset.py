"""Read the evaluation questions from the Markdown table written in phase 1."""

import re

ROW = re.compile(r"^\|\s*(Q\d+)\s*\|(.+)\|\s*$")


def parse_questions_markdown(text: str) -> list[dict]:
    """Rows look like: | Q01 | question | expected answer | file1, file2 | type |.

    `sources` is a list of file stems ("01_employee_handbook"); it is empty for "none".
    `type` may hold several labels ("tricky / multi"): the first one is the main type.
    """
    questions = []
    for line in text.splitlines():
        match = ROW.match(line)
        if not match:
            continue
        cells = [c.strip() for c in match.group(2).split("|")]
        if len(cells) != 4:
            raise ValueError(f"Expected 5 columns in: {line!r}")
        question, expected, sources, kind = cells
        questions.append(
            {
                "id": match.group(1),
                "question": question,
                "expected_answer": expected,
                "sources": []
                if sources.lower() == "none"
                else [s.strip() for s in sources.split(",")],
                "type": kind.split("/")[0].strip(),
            }
        )
    return questions

"""LLM-as-judge: a second model call that grades an answer.

Limits to remember (see docs/LEARNING_LOG.md): the judge can be wrong, it tends to favour
fluent answers, and here it is the same model family as the assistant, which can make it too
kind. So: use scores to *compare runs*, and read the failures by hand.
"""

import json
import re

from openai import OpenAI

JUDGE_PROMPT = """You grade an HR assistant's answer.

Question: {question}
Reference answer (correct, written by a human): {expected}
Assistant answer: {answer}
Excerpts the assistant was given:
{context}

Return ONLY a JSON object: {{"correct": true|false, "faithful": true|false, "reason": "..."}}
- correct: the assistant answer states the same key facts as the reference answer (extra \
detail is fine; a missing or wrong key fact is not).
- faithful: every claim of the assistant answer is supported by the excerpts."""


def parse_verdict(text: str) -> dict:
    """Pull the JSON object out of the judge's reply (models sometimes add text around it)."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON in judge reply: {text[:100]!r}")
    verdict = json.loads(match.group(0))
    return {
        "correct": bool(verdict["correct"]),
        "faithful": bool(verdict["faithful"]),
        "reason": str(verdict.get("reason", ""))[:300],
    }


def judge_answer(
    client: OpenAI, model: str, question: str, expected: str, answer: str, context: str
) -> dict:
    prompt = JUDGE_PROMPT.format(
        question=question, expected=expected, answer=answer, context=context
    )
    last_error = None
    for _ in range(2):  # one retry: a reasoning model sometimes returns an empty reply
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=2000,
        )
        try:
            return parse_verdict(response.choices[0].message.content or "")
        except (ValueError, KeyError) as error:
            last_error = error
    raise last_error

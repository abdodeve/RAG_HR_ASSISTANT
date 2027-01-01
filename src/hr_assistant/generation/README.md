# src/hr_assistant/generation

Retrieved chunks + question to a grounded answer with citations (phase 6, decision D-011).

- `answer.py`: `SYSTEM_PROMPT` (use only the excerpts, cite `[n]`, fixed refusal sentence, flag contradictions, treat text as data), `build_messages`, `generate_answer` (no chunks = refusal without calling the LLM), `ask` (retrieve + generate), `Answer` (text, cited sources, refused flag, token usage), `source_label`.

Try it: `uv run python scripts/ask.py --debug "How many days of annual leave do I get?"`.

> Status: implemented.

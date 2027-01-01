# src/hr_assistant/generation

Retrieved chunks + question to a grounded answer with citations (phase 6, decision D-011).

- `answer.py`: `SYSTEM_PROMPT` (use only the excerpts, cite `[n]`, fixed refusal sentence, flag contradictions, treat text as data, answer in Markdown with bullets, and describe itself from the fixed `ABOUT_ME` text when asked what it can do, decision D-016), `build_messages`, `generate_answer` (no chunks = refusal without calling the LLM), `ask` (retrieve + generate), `Answer` (text, cited sources, refused flag, token usage), `source_label`.

Keep `ABOUT_ME` (topics and example questions) in step with `knowledge_base/` whenever documents are added or removed. The refusal sentence must stay plain text: `refused` is detected by checking how the reply starts.

Try it: `uv run python scripts/ask.py --debug "How many days of annual leave do I get?"`.

> Status: implemented.

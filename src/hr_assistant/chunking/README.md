# src/hr_assistant/chunking

Splitting cleaned records into chunks with metadata and stable IDs (phase 3, decision D-007). Input: the records of `data/interim/`. Output: chunks for `data/processed/`. This stage imports nothing from later stages.

| File | What it does |
|---|---|
| `sections.py` | Finds the structure of a PDF: `is_heading`, `split_sections` (title + sections with their heading path), `group_blocks` (tables vs. text). Knows nothing about sizes. |
| `chunker.py` | `chunk_records(records, config)` builds the chunks: one per section (cut only if bigger than `max_chars`), one per Excel row; adds metadata and `make_chunk_id`. `load_config` reads `config/chunking.toml`. |
| `stats.py` | `chunk_stats(chunks)`: count and size distribution, to look at after each change. |

Rules in one place: split at headings; keep every table whole (or cut between rows and repeat the header); cut an oversize paragraph with LangChain's `RecursiveCharacterTextSplitter` and overlap; start each chunk text with `Document title > Section`.

Try it: `uv run python scripts/build_chunks.py --show`, then read the chunks and ask yourself whether each one could answer a question on its own.

> Status: phase 3 done.

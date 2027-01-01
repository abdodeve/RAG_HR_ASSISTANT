# scripts

Small command-line helpers (e.g. 'run the ingestion', 'run an evaluation'). Run from the repo root with `uv run python scripts/<name>.py`.

| Script | Purpose |
|---|---|
| `hello_openrouter.py` | Phase 0 smoke test: one chat call and one embeddings call to OpenRouter. |
| `build_interim.py` | Phase 2: parse and clean every file in `knowledge_base/` and write one JSON file per source file to `data/interim/`. Safe to re-run. |
| `build_chunks.py` | Phase 3: chunk the files of `data/interim/` and write `data/processed/` (one JSON per source file + `manifest.json`). `--show` prints every chunk. Safe to re-run. |
| `compare_chunk_sizes.py` | Phase 3 experiment: heading-aware vs. plain splitter at several sizes; counts chunks and cut tables. |

## Phases 4 to 7

| Script | Phase | What it does |
|---|---|---|
| `embed_chunks.py` | 4 | Embed all chunks (cached) and print model, dimension, tokens, calls |
| `similarity_demo.py` | 4 | Compare sentences and show the 3 closest chunks for sample questions |
| `load_vectorstore.py` | 5 | Create the table and load/refresh it from `data/processed/` |
| `ask.py` | 6 | Ask a question from the terminal (`--hr`, `--debug`) |
| `build_eval_set.py` | 7 | `questions_draft.md` to `questions.json` |
| `run_eval.py` | 7 | Score the assistant; exit code 1 under the thresholds |

Run order from a fresh clone: `build_interim.py`, `build_chunks.py`, `load_vectorstore.py`, then any of the rest.

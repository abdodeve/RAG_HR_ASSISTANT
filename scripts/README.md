# scripts

Small command-line helpers (e.g. 'run the ingestion', 'run an evaluation'). Run from the repo root with `uv run python scripts/<name>.py`.

| Script | Purpose |
|---|---|
| `hello_openrouter.py` | Phase 0 smoke test: one chat call and one embeddings call to OpenRouter. |
| `build_interim.py` | Phase 2: parse and clean every file in `knowledge_base/` and write one JSON file per source file to `data/interim/`. Safe to re-run. |
| `build_chunks.py` | Phase 3: chunk the files of `data/interim/` and write `data/processed/` (one JSON per source file + `manifest.json`). `--show` prints every chunk. Safe to re-run. |
| `compare_chunk_sizes.py` | Phase 3 experiment: heading-aware vs. plain splitter at several sizes; counts chunks and cut tables. |

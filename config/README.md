# config

Non-secret configuration files (e.g. chunking parameters, model names). Secrets go in .env, never here.

| File | Content |
|---|---|
| `chunking.toml` | Phase 3: `max_chars` and `overlap_chars` for the chunker (see D-007 for why these values). |

> Status: phase 3 done. Model names will be added in phases 4 and 6.

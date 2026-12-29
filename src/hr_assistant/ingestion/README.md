# src/hr_assistant/ingestion

Finding files in `knowledge_base/` and describing them (a document inventory).

| File | What it does |
|---|---|
| `inventory.py` | `find_source_files` lists the PDF/Excel files in a stable order; `file_metadata` gives file name, category (the folder) and type; `is_sensitive` flags salary files and the Top Performers sheet. |

This is the first pipeline stage, so it imports nothing from later stages. The sensitive-file lists live at the top of `inventory.py`; edit them there.

> Status: phase 2 done. Change detection (re-ingest only what changed) is not built yet.

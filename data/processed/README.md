# data/processed

Final chunks, ready for embedding. Generated files, **not committed to git** (only this README is). Recreate them (after `build_interim.py`) with:

```
uv run python scripts/build_chunks.py
```

Output: one JSON file per source file (`01_employee_handbook.json`, ...) plus `manifest.json`. Each file is a list of chunks:

```json
{"id": "01_employee_handbook-16f6d24bbcc3",
 "text": "Employee Handbook > 3. Leave Policy\nLeave Type | Entitlement | Notice Required\n...",
 "metadata": {"file_name": "...", "category": "...", "doc_type": "pdf", "title": "...",
              "section": "3. Leave Policy", "page_start": 1, "page_end": 1, "part": 1, "parts": 1,
              "sensitive": false, "ordinal": 4}}
```

- Excel chunks have `sheet`, `row_start` and `row_end` instead of the page fields.
- `manifest.json` records the parameters used and the statistics (count, sizes, chunks per file).
- The ID comes from the content, so running the script again gives identical files.

> Status: phase 3 done.

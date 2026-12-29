# data/interim

Intermediate outputs of the pipeline. Generated files, **not committed to git** (only this README is). Recreate them with:

```
uv run python scripts/build_interim.py
```

Output: one JSON file per source file (7 files), named after the source (`01_employee_handbook.json`). Each file is a list of records:

```json
{"text": "...cleaned text...", "metadata": {"file_name": "...", "category": "...", "doc_type": "pdf|excel", "title": "...", "sensitive": false, "page": 1}}
```

- PDF: one record per page; metadata has `page`.
- Excel: one record per data row (a sentence); metadata has `sheet` and `row` (the Excel row number).
- Running the script again overwrites the files with identical content (no timestamps).

> Status: phase 2 done.

# data/samples

Tiny hand-picked examples (one page, a few rows) used in tests and docs. Small enough to commit. The first two have the same format as the files in `data/interim/`, the third the same as `data/processed/`.

| File | Content |
|---|---|
| `sample_pdf_page.json` | Page 1 of the employee handbook after parsing and cleaning (shows a table written as `A \| B \| C` and the repaired glued cell). |
| `sample_excel_rows.json` | Three rows of the Score Distribution sheet (shows computed percentages and the `+2` sign kept). |
| `sample_chunks.json` | Four chunks from `data/processed/` (a table section, the ESOP section that spans two pages, two Excel rows). Shows the chunk format of phase 3. |

`tests/unit/test_samples.py` checks that these files keep the expected shape. If you change the pipeline output format, regenerate them.

> Status: phase 3 done.

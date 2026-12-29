# src/hr_assistant/parsing

Turning PDFs and Excel sheets into raw text. Parsing only **extracts**; fixing the text is the job of `cleaning`.

| File | What it does |
|---|---|
| `pdf.py` | `parse_pdf(path)` returns one item per page. Uses pdfplumber (D-005). Prose and tables are read separately and put back in page order, so each table appears once, as `A \| B \| C` lines. |
| `excel.py` | `parse_excel(path)` returns one item per data row, as a sentence. Reads the header from row 2, drops `TOTAL` rows, rebuilds percentages in Python (formula cells have no saved value) and never invents missing values. |

Two pitfalls worth remembering (details in `docs/DATA_OVERVIEW.md`): the Excel reader uses `dtype=object` so pandas does not turn the text `+2` into the number 2, and the glued table cell in the handbook is repaired later by a cleaning rule.

> Status: phase 2 done.

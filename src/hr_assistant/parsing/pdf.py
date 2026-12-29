"""Read PDFs with pdfplumber (decision D-005).

Parsing only extracts text and tables. Fixing the text is the job of the cleaning stage.
"""

from pathlib import Path

import pdfplumber


def table_to_text(rows: list[list]) -> str:
    """One table -> one block: a line per row, cells separated by ' | ' (header row first)."""
    lines = []
    for row in rows:
        # A cell can be None (empty) or contain a line break; make it a single line
        cells = [(cell or "").replace("\n", " ").strip() for cell in row]
        lines.append(" | ".join(cells))
    return "\n".join(lines)


def extract_page_text(page) -> str:
    """Prose and tables of one page, in reading order, with each table written only once.

    page.extract_text() would already contain the table rows as plain lines. So we cut the page
    around its tables: prose above a table, the table itself, prose below the last table.
    """
    blocks = []
    y = 0  # everything above y has been handled already
    for table in sorted(page.find_tables(), key=lambda t: t.bbox[1]):
        _, top, _, bottom = table.bbox
        if top - y > 1:  # prose above this table (a crop must have some height)
            blocks.append(page.crop((0, y, page.width, top)).extract_text() or "")
        blocks.append(table_to_text(table.extract()))
        y = bottom
    if page.height - y > 1:  # prose below the last table
        blocks.append(page.crop((0, y, page.width, page.height)).extract_text() or "")
    return "\n".join(block for block in blocks if block.strip())


def parse_pdf(path: Path) -> list[dict]:
    """One dict per page: {'page': 1-based page number, 'text': raw text with tables}."""
    with pdfplumber.open(path) as pdf:
        return [
            {"page": number, "text": extract_page_text(page)}
            for number, page in enumerate(pdf.pages, start=1)
        ]

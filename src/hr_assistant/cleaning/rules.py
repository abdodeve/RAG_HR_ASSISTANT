"""Cleaning rules: small functions that take text and return cleaner text.

Each rule fixes one problem we actually saw in the source files (see docs/DATA_OVERVIEW.md).
`clean_text` applies them all in a fixed order.
"""

import re


def fix_bullets(text: str) -> str:
    """pdfplumber extracts the PDF bullet glyph as the literal text '(cid:127)'."""
    return text.replace("(cid:127)", "-")


def fix_stray_semicolon(text: str) -> str:
    """'L&D;' -> 'L&D'. Only matches capital-letter pairs, so real entities like '&amp;' are safe."""
    return re.sub(r"\b([A-Z])&([A-Z]);", r"\1&\2", text)


def fix_glued_parental_leave(text: str) -> str:
    """Repair the one known glued table row in the employee handbook.

    The PDF draws two table columns overlapping, so the cells come out as
    '6 weeks seconda | ry8 weeks minimum'. The real values are '6 weeks secondary'
    and '8 weeks minimum'. Exact match only: nothing else is touched.
    """
    return text.replace(
        "6 weeks seconda | ry8 weeks minimum", "6 weeks secondary | 8 weeks minimum"
    )


def normalize_whitespace(text: str) -> str:
    """Strip trailing spaces, collapse repeated spaces, and limit blank lines to one."""
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    text = "\n".join(lines)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def clean_text(text: str) -> str:
    """Apply every rule in a fixed order."""
    text = fix_bullets(text)
    text = fix_stray_semicolon(text)
    text = fix_glued_parental_leave(text)
    text = normalize_whitespace(text)
    return text

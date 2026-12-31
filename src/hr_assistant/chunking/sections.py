"""Find the structure of a PDF: headings, sections and tables.

The cleaned PDF text is plain lines. The only structure we can rely on (see
docs/DATA_OVERVIEW.md) is:

- a heading is a short line with no final punctuation, such as `3. Leave Policy` or
  `Remote Work Policy`;
- a table is a run of two or more lines that contain ` | ` (`A | B | C`);
- a bullet starts with `- `.

Nothing here knows about chunk sizes. It only answers "where do sections and tables start
and end?". The chunker (chunker.py) decides how to cut them to size.
"""

import re
from dataclasses import dataclass, field
from typing import NamedTuple

MAX_HEADING_CHARS = 60
# A heading never ends like a sentence. (A line ending in ")" is fine: "Delivery (35%)".)
NOT_HEADING_ENDINGS = (".", ":", ";", ",", "?", "!")
NUMBERED_HEADING = re.compile(r"^\d+\.\s+\S")

DOCUMENT_HEADER = "Document header"  # name of the section before the first heading


class Line(NamedTuple):
    """One line of text and the PDF page it came from (needed for citations later)."""

    page: int
    text: str


@dataclass
class Section:
    """A heading (with its parent heading, if any) and the lines under it."""

    path: list[str]  # ["2. Working Hours", "Remote Work Policy"] or ["3. Leave Policy"]
    lines: list[Line] = field(default_factory=list)


@dataclass
class Block:
    """A run of lines that must be treated as one unit: a whole table, or ordinary text."""

    kind: str  # "table" or "text"
    lines: list[Line]

    @property
    def text(self) -> str:
        return "\n".join(line.text for line in self.lines)

    @property
    def page_start(self) -> int:
        return self.lines[0].page

    @property
    def page_end(self) -> int:
        return self.lines[-1].page


def is_table_line(text: str) -> bool:
    return " | " in text


def is_heading(text: str) -> bool:
    """True for a short line that looks like a title and not like a sentence, bullet or table."""
    if not text or len(text) > MAX_HEADING_CHARS:
        return False
    if text.startswith("- ") or is_table_line(text):
        return False
    return not text.endswith(NOT_HEADING_ENDINGS)


def is_numbered(heading: str) -> bool:
    return bool(NUMBERED_HEADING.match(heading))


def pages_to_lines(records: list[dict]) -> list[Line]:
    """Join the page records of one PDF into a single stream of lines, in page order.

    Joining first is what lets a heading at the bottom of page 1 meet its content on page 2
    (the ESOP section of the compensation policy).
    """
    lines = []
    for record in sorted(records, key=lambda r: r["metadata"]["page"]):
        page = record["metadata"]["page"]
        lines.extend(Line(page, text) for text in record["text"].splitlines() if text.strip())
    return lines


def split_sections(lines: list[Line]) -> tuple[str, list[Section]]:
    """Cut a document into (title, sections).

    The first line is the document title. Lines before the first heading (the subtitle with
    the version or date) form a "Document header" section.

    Two heading levels are supported, because our PDFs mix two heading styles: numbered
    (`1. Welcome`) and plain (`Remote Work Policy`). The style of the first heading is the
    document's main style. A heading in the other style is a child of the last main heading
    (`5. Benefits > Financial`; `The Four Dimensions > 1. Delivery & Results`), and the
    section path keeps both. Documents that use one style only have no children.
    """
    if not lines:
        return "", []

    title = lines[0].text
    sections = [Section(path=[DOCUMENT_HEADER])]
    main_style_is_numbered = None  # decided by the first heading we meet
    current_parent = None  # the last heading written in the main style

    for line in lines[1:]:
        if not is_heading(line.text):
            sections[-1].lines.append(line)
            continue

        if main_style_is_numbered is None:
            main_style_is_numbered = is_numbered(line.text)

        if current_parent and is_numbered(line.text) != main_style_is_numbered:
            path = [current_parent, line.text]
        else:
            path = [line.text]
            current_parent = line.text
        sections.append(Section(path=path))

    return title, sections


def group_blocks(lines: list[Line]) -> list[Block]:
    """Split lines into table blocks (2+ consecutive ` | ` lines) and text blocks.

    A single line with a pipe (for example a contact line) is ordinary text, not a table.
    """
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        if is_table_line(lines[i].text):
            j = i
            while j < len(lines) and is_table_line(lines[j].text):
                j += 1
            if j - i >= 2:
                blocks.append(Block("table", lines[i:j]))
                i = j
                continue
        # Ordinary text: runs until the next table (or the end).
        j = i + 1
        while j < len(lines) and not _starts_table(lines, j):
            j += 1
        blocks.append(Block("text", lines[i:j]))
        i = j
    return blocks


def _starts_table(lines: list[Line], index: int) -> bool:
    """True if a table (2+ pipe lines in a row) begins at this index."""
    return (
        is_table_line(lines[index].text)
        and index + 1 < len(lines)
        and is_table_line(lines[index + 1].text)
    )

"""Turn the cleaned records of one source file into chunks.

A chunk is the unit that will later be embedded, stored and retrieved. Input and output are
plain dicts, like in the earlier phases:

    in : {"text": ..., "metadata": {...}}   (one per PDF page or Excel row, from data/interim/)
    out: {"id": ..., "text": ..., "metadata": {...}}   (one per chunk, to data/processed/)

PDF rules (decision D-007):
1. Pages are joined, then split at every heading, so a section never straddles a page break
   in a way that separates a heading from its content.
2. A section that fits in `max_chars` is one chunk.
3. A bigger section is packed block by block. A table is never cut in the middle.
   A table too big for one chunk is cut between rows, and its header row is repeated.
   Only an oversize paragraph block is cut by LangChain's RecursiveCharacterTextSplitter,
   with `overlap_chars` of shared text.
4. Every chunk text starts with `Document title > Section` so it still makes sense when it is
   shown alone (and so the embedding "knows" which document and section it is about).

Excel rule (decision D-004): one chunk per row; the row sentence already names its sheet.
"""

import hashlib
import tomllib
from dataclasses import dataclass
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from hr_assistant.chunking.sections import (
    Block,
    group_blocks,
    pages_to_lines,
    split_sections,
)

# Metadata copied from the interim records to every chunk of the file.
SHARED_METADATA = ("file_name", "category", "doc_type", "title")
ID_HASH_LENGTH = 12


@dataclass(frozen=True)
class ChunkingConfig:
    max_chars: int  # upper limit for the size of a chunk (header line included)
    overlap_chars: int  # text shared by neighbours when an oversize paragraph is cut

    def __post_init__(self):
        if self.overlap_chars < 0 or self.overlap_chars >= self.max_chars:
            raise ValueError("overlap_chars must be >= 0 and smaller than max_chars")


def load_config(path: Path) -> ChunkingConfig:
    """Read the chunking parameters from a TOML file (see config/chunking.toml)."""
    with open(path, "rb") as f:
        values = tomllib.load(f)
    return ChunkingConfig(max_chars=values["max_chars"], overlap_chars=values["overlap_chars"])


def make_chunk_id(file_name: str, section: str, text: str) -> str:
    """A stable ID: file stem + a hash of the content.

    Same content -> same ID, so running the pipeline again (or loading it twice into the
    database) never creates duplicates. If the text changes, the ID changes, which is what we
    want: the old vector no longer describes the new text.
    """
    digest = hashlib.sha256(f"{file_name}\n{section}\n{text}".encode()).hexdigest()
    return f"{Path(file_name).stem}-{digest[:ID_HASH_LENGTH]}"


# ---------------------------------------------------------------- cutting one section to size


def _split_table(block: Block, budget: int) -> list[tuple[str, int, int]]:
    """Cut a too-big table between rows. Each part repeats the header row."""
    header, rows = block.lines[0], block.lines[1:]
    parts, current = [], []
    for row in rows:
        candidate = [header.text] + [r.text for r in current] + [row.text]
        if current and len("\n".join(candidate)) > budget:
            parts.append(current)
            current = []
        current.append(row)
    parts.append(current)
    return [
        ("\n".join([header.text] + [r.text for r in part]), part[0].page, part[-1].page)
        for part in parts
    ]


def _split_text(block: Block, budget: int, overlap: int) -> list[tuple[str, int, int]]:
    """Cut an oversize text block with LangChain. Pages are those of the whole block."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=budget, chunk_overlap=overlap, separators=["\n\n", "\n", " ", ""]
    )
    return [(part, block.page_start, block.page_end) for part in splitter.split_text(block.text)]


def pack_blocks(blocks: list[Block], budget: int, overlap: int) -> list[tuple[str, int, int]]:
    """Group blocks into pieces of at most `budget` characters.

    Returns (text, first_page, last_page) tuples. Small blocks are packed together; an oversize
    block is cut on its own (so its pieces are not mixed with other blocks).
    """
    pieces: list[tuple[str, int, int]] = []
    current: list[Block] = []

    def flush():
        if current:
            text = "\n".join(b.text for b in current)
            pieces.append((text, current[0].page_start, current[-1].page_end))
            current.clear()

    for block in blocks:
        if len(block.text) > budget:
            flush()
            if block.kind == "table":
                pieces.extend(_split_table(block, budget))
            else:
                pieces.extend(_split_text(block, budget, overlap))
            continue
        if current and len("\n".join(b.text for b in [*current, block])) > budget:
            flush()
        current.append(block)
    flush()
    return pieces


# ---------------------------------------------------------------- the two source types


def chunk_pdf(records: list[dict], config: ChunkingConfig) -> list[dict]:
    """Chunk all page records of one PDF (see the module docstring for the rules)."""
    first = records[0]["metadata"]
    shared = {key: first[key] for key in SHARED_METADATA}
    sensitive = any(r["metadata"]["sensitive"] for r in records)

    doc_title, sections = split_sections(pages_to_lines(records))
    chunks = []
    for section in sections:
        if not section.lines:  # a heading with nothing under it, such as "5. Benefits"
            continue
        section_name = " > ".join(section.path)
        header = f"{doc_title} > {section_name}"
        budget = config.max_chars - len(header) - 1  # 1 = the newline after the header
        if budget <= config.overlap_chars:
            raise ValueError(f"max_chars is too small for the heading {header!r}")

        pieces = pack_blocks(group_blocks(section.lines), budget, config.overlap_chars)
        for index, (body, page_start, page_end) in enumerate(pieces):
            text = f"{header}\n{body}"
            metadata = {
                **shared,
                "section": section_name,
                "page_start": page_start,
                "page_end": page_end,
                "part": index + 1,
                "parts": len(pieces),
                "sensitive": sensitive,
            }
            chunks.append(
                {
                    "id": make_chunk_id(first["file_name"], section_name, text),
                    "text": text,
                    "metadata": metadata,
                }
            )
    return chunks


def chunk_excel(records: list[dict]) -> list[dict]:
    """One chunk per row. The text is the row sentence from phase 2, unchanged."""
    chunks = []
    for record in records:
        meta = record["metadata"]
        metadata = {key: meta[key] for key in SHARED_METADATA}
        metadata.update(
            section=meta["sheet"],
            sheet=meta["sheet"],
            row_start=meta["row"],
            row_end=meta["row"],
            sensitive=meta["sensitive"],
        )
        chunk_id = make_chunk_id(meta["file_name"], meta["sheet"], record["text"])
        chunks.append({"id": chunk_id, "text": record["text"], "metadata": metadata})
    return chunks


def chunk_records(records: list[dict], config: ChunkingConfig) -> list[dict]:
    """Chunk the records of one source file and number the chunks in reading order."""
    if not records:
        return []
    doc_type = records[0]["metadata"]["doc_type"]
    if doc_type == "pdf":
        chunks = chunk_pdf(records, config)
    elif doc_type == "excel":
        chunks = chunk_excel(records)
    else:
        raise ValueError(f"Unknown doc_type: {doc_type!r}")

    for ordinal, chunk in enumerate(chunks):
        chunk["metadata"]["ordinal"] = ordinal  # position in the file (neighbours, later)
    return chunks

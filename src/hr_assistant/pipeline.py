"""Wires the stages together: find files -> parse -> clean -> attach metadata -> save.

This module sits above the stages (like the API will), so it may import all of them.
Phase 2 ends with one JSON file per source file in data/interim/.
Phase 3 continues: read those files, chunk them, and save the chunks to data/processed/.
Later phases will add embedding and storage after this step.
"""

import json
from pathlib import Path

from hr_assistant.chunking.chunker import ChunkingConfig, chunk_records, load_config
from hr_assistant.chunking.stats import chunk_stats
from hr_assistant.cleaning.rules import clean_text
from hr_assistant.ingestion.inventory import file_metadata, find_source_files, is_sensitive
from hr_assistant.parsing.excel import parse_excel
from hr_assistant.parsing.pdf import parse_pdf

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KB_DIR = REPO_ROOT / "knowledge_base"
DEFAULT_OUT_DIR = REPO_ROOT / "data" / "interim"
DEFAULT_PROCESSED_DIR = REPO_ROOT / "data" / "processed"
DEFAULT_CHUNKING_CONFIG = REPO_ROOT / "config" / "chunking.toml"


def first_line(text: str) -> str:
    """The first non-empty line. For a PDF's first page this is the document title."""
    return next((line for line in text.splitlines() if line.strip()), "")


def build_records(path: Path, kb_dir: Path) -> list[dict]:
    """Parse and clean one source file. Returns [{'text': ..., 'metadata': {...}}, ...].

    PDF: one record per page (chunking in phase 3 decides where to split).
    Excel: one record per data row.
    """
    base = file_metadata(path, kb_dir)
    records = []

    if base["doc_type"] == "pdf":
        pages = [{"page": p["page"], "text": clean_text(p["text"])} for p in parse_pdf(path)]
        title = first_line(pages[0]["text"]) if pages else ""
        for page in pages:
            metadata = {
                **base,
                "title": title,
                "page": page["page"],
                "sensitive": is_sensitive(base["file_name"]),
            }
            records.append({"text": page["text"], "metadata": metadata})
    else:
        for item in parse_excel(path):
            metadata = {
                **base,
                "title": item["title"],
                "sheet": item["sheet"],
                "row": item["row"],
                "sensitive": is_sensitive(base["file_name"], item["sheet"]),
            }
            records.append({"text": clean_text(item["text"]), "metadata": metadata})

    return records


def write_records(records: list[dict], out_path: Path) -> None:
    """Save records as JSON. Same input -> byte-identical file (no timestamps), so re-runs are safe."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(records, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    out_path.write_text(text, encoding="utf-8", newline="\n")


def build_interim(kb_dir: Path = DEFAULT_KB_DIR, out_dir: Path = DEFAULT_OUT_DIR) -> dict:
    """Process every source file; write data/interim/<file stem>.json. Returns {file: records}."""
    paths = find_source_files(kb_dir)

    # Output files are named after the file stem, so two files with the same stem would
    # silently overwrite each other. Stop with a clear message instead.
    stems = [p.stem for p in paths]
    duplicates = sorted({stem for stem in stems if stems.count(stem) > 1})
    if duplicates:
        raise ValueError(f"Source files share a name and would overwrite each other: {duplicates}")

    results = {}
    for path in paths:
        records = build_records(path, kb_dir)
        write_records(records, Path(out_dir) / f"{path.stem}.json")
        results[path.name] = records
    return results


def build_chunks(
    interim_dir: Path = DEFAULT_OUT_DIR,
    out_dir: Path = DEFAULT_PROCESSED_DIR,
    config: ChunkingConfig | None = None,
) -> dict:
    """Chunk every file of data/interim/ and write data/processed/<file stem>.json.

    Also writes `manifest.json`: the parameters used and the statistics, so a result can
    always be traced back to the settings that produced it. Returns {file stem: chunks}.
    """
    config = config or load_config(DEFAULT_CHUNKING_CONFIG)
    interim_files = sorted(Path(interim_dir).glob("*.json"))
    if not interim_files:
        raise FileNotFoundError(f"No interim files in {interim_dir}. Run build_interim first.")

    results = {}
    for path in interim_files:
        records = json.loads(path.read_text(encoding="utf-8"))
        results[path.stem] = chunk_records(records, config)

    # The ID is the database key later, so two chunks must never share one.
    ids = [chunk["id"] for chunks in results.values() for chunk in chunks]
    duplicates = sorted({i for i in ids if ids.count(i) > 1})
    if duplicates:
        raise ValueError(f"Duplicate chunk IDs (identical text in the same section?): {duplicates}")

    for stem, chunks in results.items():
        write_records(chunks, Path(out_dir) / f"{stem}.json")

    all_chunks = [chunk for chunks in results.values() for chunk in chunks]
    manifest = {
        "parameters": {"max_chars": config.max_chars, "overlap_chars": config.overlap_chars},
        "stats": chunk_stats(all_chunks),
    }
    manifest_path = Path(out_dir) / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return results


def read_processed_chunks(processed_dir: Path = DEFAULT_PROCESSED_DIR) -> list[dict]:
    """All chunks of data/processed/ in a stable order (by file name, then reading order)."""
    files = sorted(p for p in Path(processed_dir).glob("*.json") if p.name != "manifest.json")
    if not files:
        raise FileNotFoundError(f"No chunk files in {processed_dir}. Run build_chunks first.")
    return [chunk for f in files for chunk in json.loads(f.read_text(encoding="utf-8"))]

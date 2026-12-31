"""Phase 3 experiment: how do chunk size and strategy change the result? (PDFs only)

Run:  uv run python scripts/compare_chunk_sizes.py     (needs data/interim/ from build_interim.py)

Two strategies, same text, same sizes:
  - heading-aware: our chunker (split at headings, tables kept whole when they fit)
  - naive: LangChain RecursiveCharacterTextSplitter over the whole file text, ignoring structure

Sizes are in characters; about 4 characters = 1 token, so 1200 ~ 300 tokens, 2000 ~ 500,
3200 ~ 800 (the sizes suggested in the roadmap). Smaller sizes are added to show what happens
when a limit is really reached. The overlap is 10% of the size for both strategies.

"tables cut" = tables of the source that no single chunk contains in full. A cut table is
bad for retrieval: the row with the answer may land in a chunk without its header row.
"""

import json
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter

from hr_assistant.chunking.chunker import ChunkingConfig, chunk_records
from hr_assistant.chunking.sections import group_blocks, pages_to_lines
from hr_assistant.pipeline import DEFAULT_OUT_DIR

SIZES = [300, 600, 1200, 2000, 3200]


def load_pdf_files(interim_dir: Path) -> dict[str, list[dict]]:
    files = {}
    for path in sorted(interim_dir.glob("*.json")):
        records = json.loads(path.read_text(encoding="utf-8"))
        if records and records[0]["metadata"]["doc_type"] == "pdf":
            files[path.stem] = records
    return files


def tables_of(records: list[dict]) -> list[str]:
    lines = pages_to_lines(records)
    return [b.text for b in group_blocks(lines) if b.kind == "table"]


def naive_chunks(records: list[dict], size: int) -> list[str]:
    text = "\n".join(line.text for line in pages_to_lines(records))
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=size, chunk_overlap=size // 10, separators=["\n\n", "\n", " ", ""]
    )
    return splitter.split_text(text)


def count_cut_tables(tables: list[str], chunk_texts: list[str]) -> int:
    return sum(not any(table in text for text in chunk_texts) for table in tables)


def main() -> None:
    files = load_pdf_files(DEFAULT_OUT_DIR)
    total_tables = sum(len(tables_of(r)) for r in files.values())
    print(f"{len(files)} PDFs, {total_tables} tables in total\n")
    print(
        f"{'size':>6} {'~tokens':>8} | {'strategy':14} {'chunks':>6} {'median':>7} {'max':>5} "
        f"{'tables cut':>11}"
    )

    for size in SIZES:
        config = ChunkingConfig(max_chars=size, overlap_chars=size // 10)
        for strategy in ("heading-aware", "naive"):
            texts = []
            for stem, records in files.items():
                if strategy == "naive":
                    texts.append((stem, naive_chunks(records, size)))
                else:
                    chunks = chunk_records(records, config)
                    texts.append((stem, [c["text"] for c in chunks]))
            all_texts = [t for _, chunk_list in texts for t in chunk_list]
            cut = sum(
                count_cut_tables(tables_of(files[stem]), chunk_list) for stem, chunk_list in texts
            )
            sizes = sorted(len(t) for t in all_texts)
            print(
                f"{size:>6} {size // 4:>8} | {strategy:14} {len(all_texts):>6} "
                f"{sizes[len(sizes) // 2]:>7} {sizes[-1]:>5} {cut:>8}/{total_tables}"
            )
        print()


if __name__ == "__main__":
    main()

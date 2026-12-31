"""Phase 3: chunk the files in data/interim/ and save the result to data/processed/.

Run from the repo root (after build_interim.py):  uv run python scripts/build_chunks.py
Safe to run again: chunk IDs come from the content, so the output is identical.
Add --show to print every chunk, so you can read them (the best way to judge chunking).
"""

import json
import sys

from hr_assistant.pipeline import DEFAULT_PROCESSED_DIR, build_chunks


def main() -> None:
    results = build_chunks()
    if "--show" in sys.argv:
        for chunks in results.values():
            for chunk in chunks:
                print(f"--- {chunk['id']}  {len(chunk['text'])} chars  {chunk['metadata']}")
                print(chunk["text"])
    manifest = json.loads((DEFAULT_PROCESSED_DIR / "manifest.json").read_text(encoding="utf-8"))
    print("\nChunks per file:")
    for name, count in manifest["stats"]["per_file"].items():
        print(f"  {name:42} {count:3}")
    stats = {k: v for k, v in manifest["stats"].items() if k != "per_file"}
    print(f"\nParameters: {manifest['parameters']}")
    print(f"Statistics: {stats}")
    print(f"Wrote {len(results)} files + manifest.json to {DEFAULT_PROCESSED_DIR}")


if __name__ == "__main__":
    main()

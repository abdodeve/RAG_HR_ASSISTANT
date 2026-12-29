"""Phase 2: parse and clean every file in knowledge_base/ and save the result to data/interim/.

Run from the repo root:  uv run python scripts/build_interim.py
Safe to run again: the output files are simply overwritten with identical content.
"""

from hr_assistant.pipeline import DEFAULT_OUT_DIR, build_interim


def main() -> None:
    results = build_interim()
    for file_name, records in results.items():
        sensitive = sum(r["metadata"]["sensitive"] for r in records)
        print(f"{file_name:42} {len(records):3} records ({sensitive} sensitive)")
    print(f"\nWrote {len(results)} files to {DEFAULT_OUT_DIR}")


if __name__ == "__main__":
    main()

"""Find the source files and describe them (category, type, sensitivity).

This is the first stage of the pipeline, so it imports nothing from later stages.
"""

from pathlib import Path

# File extension -> document type
DOC_TYPES = {".pdf": "pdf", ".xlsx": "excel"}

# Fictional data, but treated as sensitive by habit (see docs/SECURITY.md and D-004).
# Access control in phase 9 will use this flag.
SENSITIVE_FILES = {
    "04_compensation_and_benefits.pdf",  # salary bands, bonus targets
    "06_headcount_salary_report_2024.xlsx",  # salaries and budgets
}
SENSITIVE_SHEETS = {
    ("07_performance_dashboard_2024.xlsx", "Top Performers"),  # named employees with scores
}


def find_source_files(kb_dir: Path) -> list[Path]:
    """All PDF and Excel files under the knowledge base, in a stable (sorted) order."""
    files = [p for p in Path(kb_dir).rglob("*") if p.suffix.lower() in DOC_TYPES]
    return sorted(files)


def file_metadata(path: Path, kb_dir: Path) -> dict:
    """Metadata every record of this file shares. The category is the folder name."""
    path, kb_dir = Path(path), Path(kb_dir)
    return {
        "file_name": path.name,
        "category": path.relative_to(kb_dir).parts[0],
        "doc_type": DOC_TYPES[path.suffix.lower()],
    }


def is_sensitive(file_name: str, sheet: str | None = None) -> bool:
    """True if the whole file, or this sheet of the file, holds sensitive-looking data."""
    return file_name in SENSITIVE_FILES or (file_name, sheet) in SENSITIVE_SHEETS

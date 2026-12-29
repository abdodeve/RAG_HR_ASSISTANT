"""The committed samples in data/samples/ must keep the shape later phases expect."""

import json
from pathlib import Path

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def load(name: str) -> list[dict]:
    return json.loads((SAMPLES / name).read_text(encoding="utf-8"))


def test_pdf_sample_is_clean_and_has_page_metadata():
    record = load("sample_pdf_page.json")[0]

    assert record["metadata"]["doc_type"] == "pdf"
    assert record["metadata"]["page"] == 1
    assert "(cid:" not in record["text"]
    assert "6 weeks secondary | 8 weeks minimum" in record["text"]  # glued cell repaired


def test_excel_sample_has_sheet_and_row_metadata():
    records = load("sample_excel_rows.json")

    assert len(records) == 3
    for record in records:
        assert record["metadata"]["doc_type"] == "excel"
        assert record["metadata"]["sheet"] == "Score Distribution"
        assert record["metadata"]["row"] >= 3
        assert "nan" not in record["text"].lower().split()

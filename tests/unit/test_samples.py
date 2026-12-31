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


def test_chunk_sample_has_the_phase_3_shape():
    chunks = load("sample_chunks.json")

    assert len(chunks) == 4
    for chunk in chunks:
        assert chunk["id"].startswith(chunk["metadata"]["file_name"].rsplit(".", 1)[0] + "-")
        assert chunk["metadata"]["section"]
    pdf_chunks = [c for c in chunks if c["metadata"]["doc_type"] == "pdf"]
    assert pdf_chunks[0]["text"].startswith("Employee Handbook > 3. Leave Policy\n")
    assert "Leave Type | Entitlement | Notice Required" in pdf_chunks[0]["text"]
    esop = pdf_chunks[1]
    assert (esop["metadata"]["page_start"], esop["metadata"]["page_end"]) == (2, 2)
    assert esop["text"].startswith("Compensation & Benefits Policy > Stock Options (ESOP)\n")
    excel = [c for c in chunks if c["metadata"]["doc_type"] == "excel"]
    assert all(c["metadata"]["row_start"] == c["metadata"]["row_end"] for c in excel)

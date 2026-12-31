"""Pipeline tests on a tiny, generated knowledge base (a folder per category)."""

import json
import shutil

import pytest

from hr_assistant.pipeline import build_interim, build_records, first_line, write_records


@pytest.fixture
def tiny_kb(tmp_path, sample_pdf, sample_workbook):
    kb = tmp_path / "kb"
    (kb / "policies").mkdir(parents=True)
    (kb / "reports").mkdir()
    shutil.copy(sample_pdf, kb / "policies" / "policy.pdf")
    shutil.copy(sample_workbook, kb / "reports" / "report.xlsx")
    return kb


def test_first_line_skips_blank_lines():
    assert first_line("\n  \nTitle\nbody") == "Title"
    assert first_line("") == ""


def test_pdf_records_have_one_record_per_page_with_metadata(tiny_kb):
    records = build_records(tiny_kb / "policies" / "policy.pdf", tiny_kb)

    assert [r["metadata"]["page"] for r in records] == [1, 2]
    assert records[0]["metadata"] == {
        "category": "policies",
        "doc_type": "pdf",
        "file_name": "policy.pdf",
        "page": 1,
        "sensitive": False,
        "title": "Sample Policy",
    }


def test_pdf_records_are_cleaned(tiny_kb):
    records = build_records(tiny_kb / "policies" / "policy.pdf", tiny_kb)

    assert "(cid:127)" not in records[0]["text"]
    assert "- First bullet" in records[0]["text"]


def test_excel_records_have_sheet_row_and_title_metadata(tiny_kb):
    records = build_records(tiny_kb / "reports" / "report.xlsx", tiny_kb)

    assert len(records) == 4
    assert records[0]["metadata"] == {
        "category": "reports",
        "doc_type": "excel",
        "file_name": "report.xlsx",
        "row": 3,
        "sensitive": False,
        "sheet": "Headcount by Department",
        "title": "Test Report 2024",
    }


def test_build_interim_writes_one_json_file_per_source_file(tiny_kb, tmp_path):
    out = tmp_path / "out"

    results = build_interim(tiny_kb, out)

    assert sorted(results) == ["policy.pdf", "report.xlsx"]
    assert sorted(p.name for p in out.glob("*.json")) == ["policy.json", "report.json"]


def test_build_interim_is_idempotent(tiny_kb, tmp_path):
    out = tmp_path / "out"
    build_interim(tiny_kb, out)
    first = {p.name: p.read_bytes() for p in out.glob("*.json")}

    build_interim(tiny_kb, out)
    second = {p.name: p.read_bytes() for p in out.glob("*.json")}

    assert first == second


def test_build_interim_refuses_files_that_would_overwrite_each_other(tiny_kb, tmp_path):
    shutil.copy(tiny_kb / "policies" / "policy.pdf", tiny_kb / "reports" / "policy.pdf")

    with pytest.raises(ValueError, match="policy"):
        build_interim(tiny_kb, tmp_path / "out")


def test_write_records_keeps_special_characters_readable(tmp_path):
    out = tmp_path / "sub" / "file.json"

    write_records([{"text": "\u20ac500 \u2013 ok", "metadata": {}}], out)

    raw = out.read_text(encoding="utf-8")
    assert "\u20ac500 \u2013 ok" in raw  # not escaped as \u20ac
    assert json.loads(raw)[0]["text"] == "\u20ac500 \u2013 ok"


# ------------------------------------------------------------------ phase 3: build_chunks


def test_build_chunks_writes_chunks_and_manifest_and_is_idempotent(tiny_kb, tmp_path):
    from hr_assistant.chunking.chunker import ChunkingConfig
    from hr_assistant.pipeline import build_chunks

    interim, processed = tmp_path / "interim", tmp_path / "processed"
    build_interim(tiny_kb, interim)
    config = ChunkingConfig(max_chars=500, overlap_chars=50)

    results = build_chunks(interim, processed, config)
    first = {p.name: p.read_bytes() for p in processed.glob("*.json")}
    build_chunks(interim, processed, config)
    second = {p.name: p.read_bytes() for p in processed.glob("*.json")}

    assert sorted(results) == ["policy", "report"]
    assert sorted(first) == ["manifest.json", "policy.json", "report.json"]
    assert first == second
    manifest = json.loads(first["manifest.json"])
    assert manifest["parameters"] == {"max_chars": 500, "overlap_chars": 50}
    assert manifest["stats"]["count"] == sum(len(c) for c in results.values())


def test_build_chunks_needs_interim_files(tmp_path):
    from hr_assistant.pipeline import build_chunks

    with pytest.raises(FileNotFoundError):
        build_chunks(tmp_path / "empty", tmp_path / "out")

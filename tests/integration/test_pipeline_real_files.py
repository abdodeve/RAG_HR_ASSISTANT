"""Phase 2 acceptance test: the pipeline on the real knowledge base.

Needs the 7 source files in knowledge_base/ (read-only), but no network or database.
"""

import json

import pytest

from hr_assistant.pipeline import DEFAULT_KB_DIR, build_interim

pytestmark = pytest.mark.skipif(not DEFAULT_KB_DIR.exists(), reason="knowledge_base/ not found")

REQUIRED_KEYS = {"file_name", "category", "doc_type", "title", "sensitive"}


@pytest.fixture(scope="module")
def out_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("interim")
    build_interim(DEFAULT_KB_DIR, out)
    return out


@pytest.fixture(scope="module")
def records(out_dir):
    """file name (without .json) -> list of records, read back from the saved files."""
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8")) for path in out_dir.glob("*.json")
    }


def test_every_source_file_produces_output(records):
    assert len(records) == 7
    assert all(len(items) > 0 for items in records.values())


def test_record_counts(records):
    pdfs = [name for name in records if not name.startswith(("06_", "07_"))]
    assert all(len(records[name]) == 2 for name in pdfs)  # 2 pages each
    assert len(records["06_headcount_salary_report_2024"]) == 15  # 6 + 5 + 4 data rows
    assert len(records["07_performance_dashboard_2024"]) == 20  # 6 + 4 + 10 data rows


def test_no_leftover_junk_anywhere(records):
    for name, items in records.items():
        for item in items:
            text = item["text"]
            assert "(cid:" not in text, name
            assert "secondary8" not in text, name
            assert "L&D;" not in text, name
            assert "nan" not in text.lower().split(), name
            assert "TOTAL" not in text, name


def test_glued_leave_row_is_repaired(records):
    handbook = records["01_employee_handbook"][0]["text"]

    assert "Parental Leave | 16 weeks primary / 6 weeks secondary | 8 weeks minimum" in handbook


def test_tables_are_written_once_not_twice(records):
    handbook = records["01_employee_handbook"][0]["text"]

    assert handbook.count("Annual Leave") == 1


def test_euro_and_dash_characters_survive(records):
    compensation = records["04_compensation_and_benefits"][1]["text"]

    assert "\u20ac50/month" in compensation


def test_excel_text_keeps_signs_and_rebuilt_values(records):
    texts = [item["text"] for item in records["07_performance_dashboard_2024"]]

    assert any("vs FY2023 +2" in t for t in texts)
    # Engineering: (3 Outstanding + 8 Exceeds) / 17 reviewed
    assert any("Engineering: Employees Reviewed 17" in t and "64.7%" in t for t in texts)


def test_every_record_has_the_required_metadata(records):
    for name, items in records.items():
        for item in items:
            metadata = item["metadata"]
            assert REQUIRED_KEYS <= set(metadata), name
            assert all(metadata[key] != "" for key in REQUIRED_KEYS - {"sensitive"}), name
            if metadata["doc_type"] == "pdf":
                assert metadata["page"] >= 1
            else:
                assert metadata["sheet"] and metadata["row"] >= 3


def test_sensitive_flags(records):
    assert all(i["metadata"]["sensitive"] for i in records["04_compensation_and_benefits"])
    assert all(i["metadata"]["sensitive"] for i in records["06_headcount_salary_report_2024"])
    dashboard = records["07_performance_dashboard_2024"]
    flagged = [i for i in dashboard if i["metadata"]["sensitive"]]
    assert len(flagged) == 10
    assert {i["metadata"]["sheet"] for i in flagged} == {"Top Performers"}
    for name in (
        "01_employee_handbook",
        "02_performance_review_guide",
        "03_onboarding_guide",
        "05_recruitment_and_hiring_policy",
    ):
        assert not any(i["metadata"]["sensitive"] for i in records[name])


def test_esop_heading_and_content_are_on_different_pages(records):
    # Known quirk from phase 1: kept as-is, the page number is in the metadata.
    # Phase 3 (chunking by heading) must join them.
    pages = records["04_compensation_and_benefits"]

    assert pages[0]["text"].endswith("Stock Options (ESOP)")
    assert pages[1]["text"].startswith("Employees at Senior level")


def test_running_twice_gives_identical_files(out_dir, tmp_path):
    before = {p.name: p.read_bytes() for p in out_dir.glob("*.json")}

    build_interim(DEFAULT_KB_DIR, out_dir)
    after = {p.name: p.read_bytes() for p in out_dir.glob("*.json")}

    assert before == after

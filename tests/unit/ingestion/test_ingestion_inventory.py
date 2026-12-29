"""Inventory tests: file discovery, category from the folder, and the sensitive flag."""

from hr_assistant.ingestion.inventory import file_metadata, find_source_files, is_sensitive


def test_find_source_files_returns_only_pdf_and_xlsx_sorted(tmp_path):
    (tmp_path / "b_folder").mkdir()
    (tmp_path / "a_folder").mkdir()
    (tmp_path / "b_folder" / "two.pdf").write_bytes(b"")
    (tmp_path / "a_folder" / "one.xlsx").write_bytes(b"")
    (tmp_path / "a_folder" / "notes.txt").write_bytes(b"")

    names = [p.name for p in find_source_files(tmp_path)]

    assert names == ["one.xlsx", "two.pdf"]


def test_file_metadata_uses_folder_as_category(tmp_path):
    path = tmp_path / "compensation_benefits" / "04_comp.pdf"

    assert file_metadata(path, tmp_path) == {
        "file_name": "04_comp.pdf",
        "category": "compensation_benefits",
        "doc_type": "pdf",
    }


def test_file_metadata_detects_excel(tmp_path):
    path = tmp_path / "performance_management" / "07_dashboard.xlsx"

    assert file_metadata(path, tmp_path)["doc_type"] == "excel"


def test_salary_files_are_sensitive():
    assert is_sensitive("04_compensation_and_benefits.pdf")
    assert is_sensitive("06_headcount_salary_report_2024.xlsx", "Salary by Level")


def test_only_the_top_performers_sheet_of_the_dashboard_is_sensitive():
    dashboard = "07_performance_dashboard_2024.xlsx"

    assert is_sensitive(dashboard, "Top Performers")
    assert not is_sensitive(dashboard, "Department Summary")


def test_handbook_is_not_sensitive():
    assert not is_sensitive("01_employee_handbook.pdf")

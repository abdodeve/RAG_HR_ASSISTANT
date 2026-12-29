"""Shared test fixtures: tiny Excel and PDF files built on the fly (no real data, no network)."""

import openpyxl
import pymupdf
import pytest


@pytest.fixture
def sample_workbook(tmp_path):
    """A small workbook shaped like the real ones: merged title in row 1, header in row 2,
    formula cells (which have no stored value, like the real files) and a TOTAL row."""
    workbook = openpyxl.Workbook()

    sheet = workbook.active
    sheet.title = "Headcount by Department"
    sheet.append(["Test Report 2024"])
    sheet.merge_cells("A1:G1")
    sheet.append(
        [
            "Department",
            "Total Employees",
            "Active",
            "Terminated",
            "Attrition %",
            "Avg Salary (EUR)",
            "Dept Budget (EUR)",
        ]
    )
    sheet.append(["Engineering", 18, 17, 1, "=D3/B3", None, 850000])
    sheet.append(["HR", 7, 6, 1, "=D4/B4", None, 210000])
    sheet.append(
        ["TOTAL", "=SUM(B3:B4)", "=SUM(C3:C4)", "=SUM(D3:D4)", "=D5/B5", "=AVERAGE(F3:F4)", 0]
    )

    sheet = workbook.create_sheet("Score Distribution")
    sheet.append(["Scores FY2024"])
    sheet.merge_cells("A1:E1")
    sheet.append(["Rating Label", "Score Range", "Count", "% of Total", "vs FY2023"])
    sheet.append(["Outstanding", "4.5 \u2013 5.0", 9, "=C3/SUM($C$3:$C$4)", "+2"])
    sheet.append(["Needs Improvement", "1.0 \u2013 2.0", 2, "=C4/SUM($C$3:$C$4)", "-4"])
    sheet.append(["TOTAL", None, "=SUM(C3:C4)", "=SUM(D3:D4)", None])

    path = tmp_path / "sample.xlsx"
    workbook.save(path)
    return path


@pytest.fixture
def sample_pdf(tmp_path):
    """A 2-page PDF with a literal '(cid:127)' bullet, like the real PDFs pdfplumber reads."""
    document = pymupdf.open()
    first = document.new_page()
    first.insert_text((72, 72), "Sample Policy")
    first.insert_text((72, 100), "(cid:127) First bullet")
    second = document.new_page()
    second.insert_text((72, 72), "Second page text")
    path = tmp_path / "sample.pdf"
    document.save(str(path))
    document.close()
    return path

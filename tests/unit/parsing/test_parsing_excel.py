"""Excel parsing tests, using a small workbook built to look like the real ones."""

import pytest

from hr_assistant.parsing.excel import format_value, parse_excel, row_to_sentence


def test_format_value_adds_thousands_separator():
    assert format_value(850000, "Dept Budget (EUR)") == "850,000"


def test_format_value_turns_whole_floats_into_integers():
    assert format_value(98000.0, "Max Salary") == "98,000"


def test_format_value_keeps_decimals():
    assert format_value(4.9, "Score") == "4.9"


def test_format_value_shows_percent_columns_as_percentages():
    assert format_value(0.0588, "Attrition %") == "5.9%"
    assert format_value(0.5, "% of Total") == "50.0%"


def test_row_to_sentence_skips_empty_cells_and_never_invents_values():
    row = {"Level": "Lead", "Headcount": 4, "Avg Salary": float("nan"), "Max Salary": 98000.0}

    sentence = row_to_sentence("Salary by Level", "Salary Analysis", "Level", row)

    assert sentence == "Salary by Level (Salary Analysis): Lead: Headcount 4, Max Salary 98,000."


def test_parse_excel_skips_total_rows(sample_workbook):
    rows = parse_excel(sample_workbook)

    assert len(rows) == 4  # 2 departments + 2 ratings, no TOTAL rows
    assert not any("TOTAL" in r["text"] for r in rows)


def test_parse_excel_rebuilds_formula_columns_in_python(sample_workbook):
    rows = parse_excel(sample_workbook)

    assert rows[0]["text"] == (
        "Headcount by Department (Test Report 2024): Engineering: Total Employees 18, "
        "Active 17, Terminated 1, Attrition % 5.6%, Dept Budget (EUR) 850,000."
    )
    assert "Attrition % 14.3%" in rows[1]["text"]  # HR: 1 of 7


def test_parse_excel_leaves_missing_average_salary_out(sample_workbook):
    rows = parse_excel(sample_workbook)

    assert not any("Avg Salary" in r["text"] for r in rows)
    assert not any("nan" in r["text"].lower().split() for r in rows)


def test_parse_excel_keeps_the_sign_of_text_values(sample_workbook):
    # Regression: pandas used to turn the text '+2' into the number 2
    texts = [r["text"] for r in parse_excel(sample_workbook)]

    assert any("vs FY2023 +2" in t for t in texts)
    assert any("vs FY2023 -4" in t for t in texts)


def test_parse_excel_reports_sheet_title_and_excel_row_number(sample_workbook):
    rows = parse_excel(sample_workbook)

    assert (rows[0]["sheet"], rows[0]["title"], rows[0]["row"]) == (
        "Headcount by Department",
        "Test Report 2024",
        3,
    )
    assert rows[1]["row"] == 4
    assert rows[2]["sheet"] == "Score Distribution"


@pytest.mark.parametrize("index,expected", [(2, "81.8%"), (3, "18.2%")])
def test_parse_excel_computes_share_of_total_from_data_rows(sample_workbook, index, expected):
    assert f"% of Total {expected}" in parse_excel(sample_workbook)[index]["text"]

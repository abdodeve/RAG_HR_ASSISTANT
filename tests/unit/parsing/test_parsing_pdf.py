"""PDF parsing tests. Table detection on real files is checked in tests/integration."""

from hr_assistant.parsing.pdf import parse_pdf, table_to_text


def test_table_to_text_writes_one_line_per_row():
    rows = [["Leave Type", "Entitlement"], ["Annual Leave", "25 days/year"]]

    assert table_to_text(rows) == "Leave Type | Entitlement\nAnnual Leave | 25 days/year"


def test_table_to_text_handles_empty_cells_and_line_breaks():
    rows = [["A", None], ["multi\nline", " padded "]]

    assert table_to_text(rows) == "A | \nmulti line | padded"


def test_parse_pdf_returns_one_item_per_page_with_numbers(sample_pdf):
    pages = parse_pdf(sample_pdf)

    assert [p["page"] for p in pages] == [1, 2]
    assert "Sample Policy" in pages[0]["text"]
    assert "Second page text" in pages[1]["text"]


def test_parse_pdf_does_not_clean(sample_pdf):
    # Cleaning is a later stage: parsing must hand over the raw bullet text untouched
    assert "(cid:127)" in parse_pdf(sample_pdf)[0]["text"]

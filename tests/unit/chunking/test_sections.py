from hr_assistant.chunking.sections import (
    DOCUMENT_HEADER,
    Line,
    group_blocks,
    is_heading,
    pages_to_lines,
    split_sections,
)


def lines(*texts, page=1):
    return [Line(page, t) for t in texts]


def test_headings_are_short_lines_without_sentence_ending():
    assert is_heading("3. Leave Policy")
    assert is_heading("Remote Work Policy")
    assert is_heading("1. Delivery & Results (35%)")  # ending in ")" is fine


def test_sentences_bullets_tables_and_long_lines_are_not_headings():
    assert not is_heading("Calibration rules:")
    assert not is_heading("Welcome aboard! Your first 90 days.")
    assert not is_heading("- Home office allowance")
    assert not is_heading("Leave Type | Entitlement")
    assert not is_heading("A" * 61)
    assert not is_heading("")


def test_pages_are_joined_in_page_order():
    records = [
        {"text": "second page line", "metadata": {"page": 2}},
        {"text": "first page line\nlast of page 1", "metadata": {"page": 1}},
    ]

    result = pages_to_lines(records)

    assert [(line.page, line.text) for line in result] == [
        (1, "first page line"),
        (1, "last of page 1"),
        (2, "second page line"),
    ]


def test_heading_at_end_of_page_meets_its_content_on_next_page():
    records = [
        {"text": "Title\nSub | x\nStock Options (ESOP)", "metadata": {"page": 1}},
        {"text": "Seniors receive options.\nVesting is 4 years.", "metadata": {"page": 2}},
    ]

    title, sections = split_sections(pages_to_lines(records))

    assert title == "Title"
    esop = sections[1]
    assert esop.path == ["Stock Options (ESOP)"]
    assert [line.page for line in esop.lines] == [2, 2]


def test_lines_before_first_heading_form_the_document_header():
    title, sections = split_sections(lines("Policy", "Version 2 | Internal", "Overview", "Text."))

    assert title == "Policy"
    assert sections[0].path == [DOCUMENT_HEADER]
    assert [line.text for line in sections[0].lines] == ["Version 2 | Internal"]
    assert sections[1].path == ["Overview"]


def test_plain_heading_under_numbered_heading_is_a_child():
    _title, sections = split_sections(
        lines("Doc", "1. Benefits", "Health", "Gym allowance.", "2. Leave", "Annual leave.")
    )

    assert [s.path for s in sections[1:]] == [
        ["1. Benefits"],
        ["1. Benefits", "Health"],
        ["2. Leave"],
    ]


def test_numbered_heading_under_plain_heading_is_a_child():
    _title, sections = split_sections(
        lines("Doc", "Overview", "Text.", "The Dimensions", "1. Delivery", "Goals.", "Calibration")
    )

    assert [s.path for s in sections[1:]] == [
        ["Overview"],
        ["The Dimensions"],
        ["The Dimensions", "1. Delivery"],
        ["Calibration"],
    ]


def test_group_blocks_separates_tables_from_text():
    blocks = group_blocks(
        lines("Intro text.", "A | B", "1 | 2", "3 | 4", "After the table.", "More text.")
    )

    assert [b.kind for b in blocks] == ["text", "table", "text"]
    assert blocks[1].text == "A | B\n1 | 2\n3 | 4"
    assert blocks[2].text == "After the table.\nMore text."


def test_a_single_pipe_line_is_text_not_a_table():
    blocks = group_blocks(lines("Questions? Contact HR | Portal: intranet"))

    assert [b.kind for b in blocks] == ["text"]


def test_table_at_start_and_end_of_section():
    blocks = group_blocks(lines("A | B", "1 | 2"))

    assert [b.kind for b in blocks] == ["table"]
    assert (blocks[0].page_start, blocks[0].page_end) == (1, 1)

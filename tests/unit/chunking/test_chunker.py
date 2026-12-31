import pytest

from hr_assistant.chunking.chunker import (
    ChunkingConfig,
    chunk_excel,
    chunk_pdf,
    chunk_records,
    load_config,
    make_chunk_id,
)

CONFIG = ChunkingConfig(max_chars=500, overlap_chars=50)


def pdf_records(page1, page2=None, sensitive=False):
    base = {
        "file_name": "policy.pdf",
        "category": "policies",
        "doc_type": "pdf",
        "title": "Policy",
        "sensitive": sensitive,
    }
    records = [{"text": page1, "metadata": {**base, "page": 1}}]
    if page2 is not None:
        records.append({"text": page2, "metadata": {**base, "page": 2}})
    return records


def test_config_rejects_overlap_not_smaller_than_size():
    with pytest.raises(ValueError):
        ChunkingConfig(max_chars=100, overlap_chars=100)


def test_load_config_reads_toml(tmp_path):
    path = tmp_path / "c.toml"
    path.write_text("max_chars = 800\noverlap_chars = 80\n", encoding="utf-8")

    assert load_config(path) == ChunkingConfig(max_chars=800, overlap_chars=80)


def test_real_config_file_is_valid():
    from hr_assistant.pipeline import DEFAULT_CHUNKING_CONFIG

    config = load_config(DEFAULT_CHUNKING_CONFIG)

    assert config.max_chars > config.overlap_chars >= 0


def test_chunk_id_is_stable_and_depends_on_content():
    a = make_chunk_id("policy.pdf", "Leave", "text")

    assert a == make_chunk_id("policy.pdf", "Leave", "text")
    assert a != make_chunk_id("policy.pdf", "Leave", "text changed")
    assert a.startswith("policy-")


def test_each_section_is_one_chunk_starting_with_title_and_section():
    records = pdf_records("Policy\nSub | x\n1. Leave\nTwenty five days.\n2. Pay\nPaid monthly.")

    chunks = chunk_pdf(records, CONFIG)

    assert [c["metadata"]["section"] for c in chunks] == ["Document header", "1. Leave", "2. Pay"]
    assert chunks[1]["text"] == "Policy > 1. Leave\nTwenty five days."


def test_heading_without_body_makes_no_chunk_but_names_its_children():
    records = pdf_records("Policy\n1. Benefits\nHealth\nGym.")

    chunks = chunk_pdf(records, CONFIG)

    assert [c["metadata"]["section"] for c in chunks][-1] == "1. Benefits > Health"
    assert all(c["metadata"]["section"] != "1. Benefits" for c in chunks)


def test_section_spanning_two_pages_has_page_range_and_one_chunk():
    records = pdf_records("Policy\n1. Conduct\nFirst part.", "Second part.\n2. Pay\nMoney.")

    chunks = chunk_pdf(records, CONFIG)

    conduct = chunks[0]
    assert conduct["text"].endswith("First part.\nSecond part.")
    assert (conduct["metadata"]["page_start"], conduct["metadata"]["page_end"]) == (1, 2)


def test_table_is_kept_whole_with_its_section():
    table = "Level | Band\nJunior | 28,000\nMid | 38,000"
    records = pdf_records(f"Policy\nSalary Bands\nIntro text.\n{table}")

    chunks = chunk_pdf(records, CONFIG)

    assert table in chunks[0]["text"]


def test_oversize_table_is_cut_between_rows_and_repeats_header():
    rows = [f"Row{i} | value number {i}" for i in range(30)]
    records = pdf_records("Policy\nBig Table\n" + "\n".join(["Name | Value", *rows]))
    config = ChunkingConfig(max_chars=300, overlap_chars=30)

    chunks = chunk_pdf(records, config)

    assert len(chunks) > 2
    for chunk in chunks:
        assert len(chunk["text"]) <= 300
        assert chunk["text"].split("\n")[1] == "Name | Value"
    body = "\n".join(c["text"] for c in chunks)
    for row in rows:
        assert row in body  # no row lost
    assert chunks[0]["metadata"]["parts"] == len(chunks)


def test_oversize_text_is_cut_with_overlap_and_within_limit():
    paragraph = " ".join(f"word{i}" for i in range(200))
    records = pdf_records(f"Policy\nLong Section\n{paragraph}")
    config = ChunkingConfig(max_chars=300, overlap_chars=60)

    chunks = chunk_pdf(records, config)

    assert len(chunks) > 1
    assert all(len(c["text"]) <= 300 for c in chunks)
    first_body, second_body = (c["text"].split("\n", 1)[1] for c in chunks[:2])
    assert first_body.split()[-1] in second_body  # shared text between neighbours


def test_sensitive_is_true_if_any_page_is_sensitive():
    records = pdf_records("Policy\nPay\nText.", "More.")
    records[1]["metadata"]["sensitive"] = True

    assert all(c["metadata"]["sensitive"] for c in chunk_pdf(records, CONFIG))


def test_excel_row_becomes_one_chunk_with_sheet_and_row_metadata():
    records = [
        {
            "text": "Salary (Report): Junior: Headcount 14.",
            "metadata": {
                "file_name": "r.xlsx",
                "category": "reports",
                "doc_type": "excel",
                "title": "Report",
                "sheet": "Salary",
                "row": 3,
                "sensitive": True,
            },
        }
    ]

    chunks = chunk_excel(records)

    assert chunks[0]["text"] == records[0]["text"]
    assert chunks[0]["metadata"] == {
        "file_name": "r.xlsx",
        "category": "reports",
        "doc_type": "excel",
        "title": "Report",
        "section": "Salary",
        "sheet": "Salary",
        "row_start": 3,
        "row_end": 3,
        "sensitive": True,
    }


def test_chunk_records_numbers_chunks_and_is_deterministic():
    records = pdf_records("Policy\n1. A\nText a.\n2. B\nText b.")

    first = chunk_records(records, CONFIG)
    second = chunk_records(records, CONFIG)

    assert first == second
    assert [c["metadata"]["ordinal"] for c in first] == [0, 1]
    assert len({c["id"] for c in first}) == len(first)


def test_chunk_records_handles_empty_and_unknown_input():
    assert chunk_records([], CONFIG) == []
    with pytest.raises(ValueError):
        chunk_records([{"text": "x", "metadata": {"doc_type": "word"}}], CONFIG)

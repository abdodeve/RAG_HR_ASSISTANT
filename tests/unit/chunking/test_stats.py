from hr_assistant.chunking.stats import chunk_stats


def chunk(text, file_name="a.pdf", sensitive=False):
    return {"text": text, "metadata": {"file_name": file_name, "sensitive": sensitive}}


def test_chunk_stats_counts_sizes_and_files():
    chunks = [chunk("a" * 100), chunk("b" * 300, sensitive=True), chunk("c" * 200, "b.pdf")]

    stats = chunk_stats(chunks)

    assert stats["count"] == 3
    assert stats["sensitive"] == 1
    assert (stats["chars_min"], stats["chars_median"], stats["chars_max"]) == (100, 200, 300)
    assert stats["tokens_max_estimate"] == 75
    assert stats["per_file"] == {"a.pdf": 2, "b.pdf": 1}


def test_chunk_stats_of_nothing():
    assert chunk_stats([]) == {"count": 0}

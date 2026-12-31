"""Summary numbers about a list of chunks, to look at after every change of parameters."""

import statistics

CHARS_PER_TOKEN = 4  # rough rule of thumb for English; real token counts come with phase 4


def chunk_stats(chunks: list[dict]) -> dict:
    """Count, size distribution (characters and estimated tokens), and counts per file."""
    if not chunks:
        return {"count": 0}
    sizes = sorted(len(c["text"]) for c in chunks)
    per_file: dict[str, int] = {}
    for chunk in chunks:
        name = chunk["metadata"]["file_name"]
        per_file[name] = per_file.get(name, 0) + 1
    return {
        "count": len(chunks),
        "sensitive": sum(c["metadata"]["sensitive"] for c in chunks),
        "chars_min": sizes[0],
        "chars_median": int(statistics.median(sizes)),
        "chars_mean": int(statistics.mean(sizes)),
        "chars_max": sizes[-1],
        "tokens_max_estimate": sizes[-1] // CHARS_PER_TOKEN,
        "per_file": per_file,
    }

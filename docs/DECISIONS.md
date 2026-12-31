# Decision Log

Record each significant choice: what, why, alternatives. Newest at the bottom. Format:

```
## D-00X: Title (date) · Status: proposed | accepted | superseded
Context: ...
Decision: ...
Alternatives considered: ...
Consequences: ...
```

## D-001: Planned stack (2026-12-24) · Status: accepted
Context: Beginner learning RAG end to end, wants a production-ready outcome.
Decision: Python, LangChain, FastAPI, PostgreSQL + pgvector, OpenRouter for LLM/embeddings.
Alternatives considered: dedicated vector DBs (Qdrant, Chroma), other frameworks (LlamaIndex). Not chosen: user's explicit preference; Postgres is also production-familiar.
Consequences: Must verify OpenRouter embedding model availability in Phase 4.

## D-002: Documentation-first start (2026-12-24) · Status: accepted
Decision: Only architecture and docs are created initially; no application code until requested. See AGENTS.md.

## D-003: Dependency tool = uv, venv inside repo (2026-12-28) · Status: accepted
Context: Phase 0 needs a reproducible way to install pinned dependencies. Repo lives in OneDrive on Windows.
Decision: Use `uv` with `pyproject.toml` + `uv.lock`. The virtual environment is `.venv/` in the repo root (gitignored).
Alternatives considered: pip + requirements.txt (no lockfile by default), poetry (heavier). Venv outside OneDrive (avoids sync issues) was also considered.
Consequences: Exact versions are pinned in `uv.lock` (committed). OneDrive may sync `.venv/`; if it causes slowness or errors, exclude the folder from sync or move the venv outside OneDrive via `UV_PROJECT_ENVIRONMENT`.

## D-004: Start simple, treat all sources as text chunks (2026-12-28) · Status: accepted (to be re-evaluated in Phase 7)
Context: Phase 1 inspection found 5 clean 2-page text PDFs with key facts in tables, and 2 Excel files with formulas that have no saved values, an empty department average salary column and a mismatch between two sheets.
Decision: PDFs are chunked by heading with tables kept whole. Excel rows are converted to short sentences (sheet title + column names + values), one chunk per row or small group. Derived values (totals, percentages) are computed in Python, never read from stored formula cells; missing data is never invented. Chunks from salary and employee-score data are tagged sensitive in metadata.
Alternatives considered: pre-computed summaries per sheet; answering Excel questions with structured queries (SQL/pandas); a table-aware PDF loader for all tables.
Consequences: Aggregate Excel questions (for example average, highest) will likely be weak at first. Measure with questions Q21-Q24 (see `evaluation/datasets/questions_draft.md`) in Phase 7, then reconsider structured queries. Library choices (PDF loader, Excel reader) are made in Phase 2.

## D-005: PDF loader = pdfplumber (2026-12-29) · Status: accepted (re-checked on all 5 PDFs: both loaders return identical tables)
Context: Phase 2 step 1 compared pdfplumber and PyMuPDF on page 1 of `01_employee_handbook.pdf`. Both read the `€` correctly, both detect the leave table, and both return the same table cells. Neither can fix the glued cell (`secondary8 weeks`), because the PDF draws those two columns overlapping. They differ in two ways: pdfplumber extracts bullets as `(cid:127)` (needs one cleaning rule), while PyMuPDF returns a real bullet; pdfplumber keeps each table row on one line, while PyMuPDF puts each cell on its own line.
Decision: Use `pdfplumber` for all PDFs, for both text (`extract_text`) and tables (`extract_tables`). Clean `(cid:127)` in the cleaning step.
Alternatives considered: PyMuPDF (cleaner bullets, but table rows are split across lines, which loses the "row = one fact" shape that retrieval needs); using both (more code and two behaviours to learn, for no measured gain).
Consequences: One library to learn. The bullet fix is a small, easily tested cleaning rule. The glued cell still needs its own rule or a manual correction. PyMuPDF stays installed as a fallback if pdfplumber fails on a file.

## D-006: Phase 2 output format, Excel reader and sensitive flag (2026-12-29) · Status: accepted
Context: Phase 2 had to turn 7 files into clean text with metadata, following D-004 and D-005.
Decision:
- **Excel reader:** `pandas.read_excel(header=1, dtype=object)` for the rows and `openpyxl` for the title in cell A1. `dtype=object` is required: otherwise pandas turns the text `+2` into the number 2 and the sign is lost. `TOTAL` rows are dropped; attrition, `% of Total` and `% Ready for Promotion` are rebuilt in Python; the empty department average salary is left out.
- **Text format:** PDF tables are written as `A | B | C` lines, header row first, and each table appears once (prose and tables are read separately and put back in page order). Each Excel row is one sentence: `Sheet (Title): Key: Column value, Column value.`
- **Records:** one JSON file per source file in `data/interim/`. PDF: one record per page (`page` in the metadata). Excel: one record per data row (`sheet` and `row` in the metadata). Metadata on every record: `file_name`, `category` (folder), `doc_type`, `title` (document title or sheet title), `sensitive`. Section titles are not added yet: heading-aware chunking in Phase 3 will find them.
- **Sensitive flag:** files 04 and 06 (salaries) and the Top Performers sheet of file 07 (named employees with scores). The other sheets of file 07 are department totals, so they are not flagged. The lists are constants in `ingestion/inventory.py`.
- **Code layout:** stages stay independent (parsing does not import cleaning). `pipeline.py` sits above them and wires them together, like the API will; `scripts/build_interim.py` is the command to run. Output files are named after the file stem, and the pipeline stops with an error if two sources share a stem.
Alternatives considered: one record per section instead of per page (that is chunking, Phase 3); tables as Markdown (longer, no gain for retrieval yet); reading Excel only with `openpyxl` (more code for the same result); keeping the sentence-building in the cleaning stage.
Consequences: Phase 3 receives page-level records and must join the ESOP heading (end of page 1 in file 04) with its content (page 2). Aggregate Excel questions are still expected to be weak (D-004). If the sentence format retrieves badly in Phase 7, it is one function (`row_to_sentence`) to change.

## D-007: Chunking rules and parameters (2026-12-30) · Status: accepted (to be re-evaluated in Phase 7)
Context: Phase 3 turns the 45 interim records (10 PDF pages and 35 Excel rows) into 78 chunks (43 from the PDFs, 35 from the Excel files). Every PDF section is short: the largest is 554 characters (about 140 tokens), so a size limit alone would never cut anything.
Decision:
- **PDF structure:** join all pages of a file, then start a new chunk at every heading. A heading is a short line (60 characters or fewer) with no final `. : ; , ? !`, no `- ` bullet start and no ` | `. This finds every heading of the 5 PDFs (checked by reading all 43 PDF chunks). If the first heading is numbered (`1. Welcome`), a plain heading below it is its child (`5. Benefits > Financial`); in the same way a numbered heading under a plain one is a child (`The Four Dimensions > 1. Delivery & Results`). A heading with no text of its own (`5. Benefits`) makes no chunk but stays in the path of its children.
- **Chunk text:** starts with the line `Document title > Section path`, then the body. The same string goes into the embedding, so the vector knows the document and section. The lines before the first heading (version, date) become a `Document header` chunk.
- **Tables** (2 or more consecutive ` | ` lines) are never cut inside a chunk. A table bigger than the limit is cut between rows and the header row is repeated in each part. Only an oversize paragraph is cut by LangChain `RecursiveCharacterTextSplitter`, with overlap. Sections are never overlapped: a heading is a clean boundary.
- **Parameters** (`config/chunking.toml`): `max_chars = 1500` (about 375 tokens, header line included) and `overlap_chars = 150`. They are a safety limit for future, longer documents. Measured by `scripts/compare_chunk_sizes.py`: for any limit from 600 characters up, heading-aware output is identical (43 PDF chunks, no table cut); at 300 characters most tables are bigger than the limit and are cut between rows.
- **Excel:** one chunk per row, text unchanged (D-004); metadata `sheet`, `row_start`, `row_end` (equal for now, so rows can be grouped later without changing the format).
- **Metadata on every chunk:** `file_name`, `category`, `doc_type`, `title`, `section`, `sensitive` (true if any source page or row was), `ordinal` (position in the file); PDF: `page_start`, `page_end`, `part`, `parts`; Excel: `sheet`, `row_start`, `row_end`.
- **Chunk ID:** `<file stem>-<first 12 hex digits of SHA-256 of file name + section + text>`. Same content gives the same ID, so reloading never duplicates; changed text gives a new ID. The pipeline stops if two chunks share an ID.
- **Output:** `data/processed/<file stem>.json` (list of `{id, text, metadata}`) and `manifest.json` (parameters and statistics). Run `uv run python scripts/build_chunks.py` (`--show` prints every chunk).
Alternatives considered: LangChain splitter over the whole text (simplest, but compared on the real files it cut 1 to 3 of 10 tables at sizes from 600 to 2000 characters, and 0 only at 3200); fixed sizes by tokens (needs a tokenizer dependency; characters are enough while no chunk comes near the limit); merging neighbouring small sections up to a minimum size (bigger chunks, but blurs which section answers and weakens citations); content-free position IDs such as `file:3` (change whenever a section is added before them).
Consequences: Chunks are small (median about 200 characters, about 50 tokens), which favours precise retrieval but gives the LLM little surrounding text; if Phase 7 shows answers missing context, try merging small sibling sections or retrieving neighbours through `ordinal`. Page numbers of a cut oversize paragraph are those of the whole paragraph. `The 30 / 60 / 90 Day Goals` heading in file 03 has no children in the path because its sub-headings use the same style as the main ones. Heading detection is tuned to these 5 PDFs; a new PDF style may need a rule change (the tests show how).

## Pending decisions
- Excel handling strategy: initial choice made in D-004; re-evaluate in Phase 7
- Embedding and chat models (Phases 4, 6)
- LangChain pgvector vs. plain SQL (Phase 5)
- Auth method and deployment target (Phases 9-10)

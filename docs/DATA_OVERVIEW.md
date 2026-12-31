# Data Overview

Source: an open-source project of **fictional** company HR documents, copied into `knowledge_base/`. This folder is the read-only source of truth.

> Status: Phase 1 complete. All 7 files inspected, a draft question list exists, and the handling decisions are recorded below.

## Files

| # | File | Category | Type | Size | Likely content | Notes |
|---|---|---|---|---|---|---|
| 01 | `onboarding_people_ops/01_employee_handbook.pdf` | Onboarding & People Ops | PDF | 5.1 KB | General policies | 2 pages · real text · 1 table (leave types) · no header/footer · quirk: two table cells glued together |
| 02 | `performance_management/02_performance_review_guide.pdf` | Performance | PDF | 5.0 KB | Review process | 2 pages · real text · 2 tables (timeline, scoring) · no header/footer · quirk: score ranges overlap at boundaries |
| 03 | `onboarding_people_ops/03_onboarding_guide.pdf` | Onboarding & People Ops | PDF | 5.2 KB | New-hire onboarding | 2 pages · real text · 5 small tables (day-1 plan, systems, contacts) · no header/footer |
| 04 | `compensation_benefits/04_compensation_and_benefits.pdf` | Compensation | PDF | 5.0 KB | Pay and benefits policy | 2 pages · real text · 3 tables (salary bands, pay review, benefits) · no header/footer · quirk: ESOP heading and content on different pages · sensitive-looking salary data |
| 05 | `recruitment_talent/05_recruitment_and_hiring_policy.pdf` | Recruitment | PDF | 5.2 KB | Hiring policy | 2 pages · real text · 1 table (interview stages) · no header/footer |
| 06 | `compensation_benefits/06_headcount_salary_report_2024.xlsx` | Compensation | Excel | 7.4 KB | Headcount/salary figures (2024) | 3 sheets (Headcount by Department 6 rows, Salary by Level 5, Location Breakdown 4) · header on row 2 · merged title · formulas without saved values · department avg salary empty · sensitive-looking salary data |
| 07 | `performance_management/07_performance_dashboard_2024.xlsx` | Performance | Excel | 8.0 KB | Performance metrics (2024) | 3 sheets (Department Summary 6 rows, Score Distribution 4, Top Performers 10) · header on row 2 · merged title · formulas without saved values · contains employee names · Top Performers (10) vs Outstanding count (9) mismatch |

Inventory (Phase 1, step 1): 7 files in 4 folders (5 PDFs, 2 Excel files), about 41 KB in total.

"Likely content" was inferred from file names; steps 2-3 confirmed it matches the real content (see the findings sections below).

## PDF findings (Phase 1, step 2)

Checked with `pdfplumber`: all 5 PDFs behave the same way.

**Common to all 5 PDFs**
- 2 pages each, A4, single column, **real text** (no scanning or OCR needed), **no images or charts**.
- Created with ReportLab (generated, not scanned), so the text extracts cleanly.
- Structure: a title, numbered or plain headings, bullet lists and small tables. **No repeated header, footer or page number** to remove.
- Characters like `€`, `–` and `—` are correct in the files (a Windows console may show them as `�`).
- Language: English. Contact addresses end in `@hrkb.internal`.

**Per file: what it covers and what to remember**
| File | Main content | Facts a user may ask about |
|---|---|---|
| 01 Employee handbook | Working hours, remote work, leave, conduct, benefits | 25 days annual leave, remote up to 3 days/week after 90-day probation, home office €500 + €30/month |
| 02 Performance review guide | Review timeline, scoring 1.0–5.0, 4 dimensions, calibration, promotion | Weights 35/25/20/20 %, max 15 % "Outstanding" per department, promotion needs score ≥ 4.0 and 12 months in role |
| 03 Onboarding guide | Pre-start, day-1 plan, 30/60/90-day goals, tools, contacts | Welcome pack 5 business days before start, probation 90 days, check-ins at day 30/60/90 |
| 04 Compensation and benefits | Salary bands, pay review, bonus, ESOP, benefits | 5 levels (Junior €28–38k to Manager €85–120k), bonus 5–20 % by level, ESOP vesting 4 years with 1-year cliff |
| 05 Recruitment and hiring policy | Opening a role, interview stages, prohibited questions, offers, referral, background checks | Referral bonus €1,000 after 3 months, offers must stay in the salary band |

**Risks and quirks found (matter for Phase 2 and 3)**
- **Tables carry key facts** (leave entitlements, salary bands, interview stages). Plain text extraction flattens them into lines; they must not be split in the middle when chunking.
- **Bullet glyph:** bullets are extracted as the text `(cid:127)` and must be cleaned to `-` or removed.
- **Merged table cells:** in 01, the leave table runs two cells together: `16 weeks primary / 6 weeks secondary8 weeks minimum`. It needs manual checking or a table-aware loader.
- **Stray characters:** `L&D;` (should be `L&D`) in 01.
- **Tables can break across pages:** the ESOP heading in 04 is on page 1 while its content is on page 2, so a page-by-page split would separate them.
- **Facts repeated across files** (home office allowance, gym €50, referral bonus €1,000, bonus range): consistent so far, but retrieval may return the same fact from two files, which is fine as long as answers cite sources.
- **Overlapping score ranges** in 02 and 04 (e.g. 2.0–3.5 and 3.5–4.5 both include 3.5): a document ambiguity, so a question about exactly 3.5 has no clear answer.
- **Sensitive-looking content:** salary bands and bonus targets in 04 (fictional, but treat as sensitive by habit).

## Excel findings (Phase 1, step 3)

Checked with `openpyxl` (formulas and values read separately). No sheet is hidden, no row or column is hidden, and there are no empty rows.

**Common to both Excel files**
- Each sheet starts with a **merged title cell in row 1**, and the **real header row is row 2**. Data starts on row 3.
- Each sheet ends with a `TOTAL` row made of formulas.
- Many columns are **formulas whose results were never saved** in the file (the file was generated by a script, not opened and saved in Excel). Read with Python, these cells come back empty (`NaN`). Totals, percentages and attrition are all affected.

**06_headcount_salary_report_2024.xlsx** (3 sheets)
| Sheet | Data rows | Columns | Notes |
|---|---|---|---|
| Headcount by Department | 6 departments + TOTAL | Department, Total Employees, Active, Terminated, Attrition %, Avg Salary (EUR), Dept Budget (EUR) | `Attrition %` is a formula (`=D/B`); **`Avg Salary (EUR)` is empty in every department row**, so the `TOTAL` average (`=AVERAGE(F3:F8)`) would be an error |
| Salary by Level | 5 levels | Level, Headcount, Min, Avg, Max Salary, Band (Policy) | All plain values. `Band (Policy)` is text such as `28,000 – 38,000`, and matches the bands in the compensation PDF |
| Location Breakdown | 4 locations + TOTAL | Location, Headcount, % of Total, Avg Salary | `% of Total` is a formula; the `TOTAL` Avg Salary cell is empty |

**07_performance_dashboard_2024.xlsx** (3 sheets)
| Sheet | Data rows | Columns | Notes |
|---|---|---|---|
| Department Summary | 6 departments + TOTAL/AVG | Department, Employees Reviewed, Avg Score, 4 rating counts, % Ready for Promotion | `% Ready for Promotion` is a formula (`=(Outstanding+Exceeds)/Reviewed`) |
| Score Distribution | 4 rating labels + TOTAL | Rating Label, Score Range, Count, % of Total, vs FY2023 | `% of Total` is a formula; `vs FY2023` is text such as `+2` |
| Top Performers | 10 rows | Rank, Employee, Department, Level, Score, Promotion Eligible | Plain values, includes **real-looking employee names** and `Promotion Eligible` text such as `No (< 12 months)` |

**Data types:** counts and salaries are numbers; score ranges, salary bands and `vs FY2023` are **text**; there are no date columns.

**Consistency checks (numbers match, which is a good sign)**
- 06: departments total 52 employees (48 active + 4 terminated); the levels sheet also totals 52; the locations sheet totals 48 (active only).
- 07: 48 reviewed employees in both Department Summary and Score Distribution; rating counts agree (9 / 20 / 17 / 2).
- One mismatch: **Top Performers lists 10 people with score ≥ 4.5, but only 9 are "Outstanding" (4.5–5.0)** in Score Distribution.

**Risks and quirks found (matter for Phase 2)**
- **Empty formula results:** a naive `pandas.read_excel` loses every total, percentage and attrition value. Fix options: compute them in Python, or open and re-save the file in Excel (not allowed: `knowledge_base/` is read-only), or write the formulas' logic ourselves.
- **Missing data:** department average salary is empty, so "average salary in Sales?" cannot be answered from that sheet. Only level and location averages exist.
- **Aggregate questions** ("which department has the highest attrition?") need calculation, which embedding search does not do well. This supports starting with row-to-text and testing it.
- **Sensitive-looking content:** salaries and named employees with scores (fictional, but treat as sensitive; see `docs/SECURITY.md`).
- **Merged title cell and header on row 2** mean the loader needs `header=1` (or equivalent).

## Two kinds of sources

- **PDFs** are prose: good fit for chunk-and-embed retrieval.
- **Excel files** are tables of numbers: embeddings handle aggregate questions poorly ("average salary in Sales?"). Options: text-ify rows, pre-compute summaries, or query the table with SQL. This is decided during phases 1-2 and revisited in phase 6.

## How each source will be handled (Phase 1, step 6)

Decisions made from the findings above. They are a **starting point**: we test them in Phase 7 and change them if the results are bad. Logged as D-004 in [DECISIONS.md](DECISIONS.md).

| Source | Handling | Why |
|---|---|---|
| **PDFs (01-05)** | Extract the text, clean it, split into chunks by **heading/section** (not by page), keep each **table whole** inside one chunk. Retrieve by meaning. | Text is real and clean; facts sit in short sections and tables; page splitting would separate a heading from its content (ESOP example). |
| **Excel (06, 07)** | Convert each data row to a **short sentence** that includes the sheet title and column names, for example "Salary by Level 2024: Lead, headcount 4, min 76,000, avg 87,500, max 98,000, policy band 75,000 - 100,000". One chunk per row (or small group). Retrieve by meaning, like the PDFs. | Simplest approach that lets Excel answer lookup questions; aggregate questions will be weak, and that is expected and measured. |

**Rules that follow from the findings**
- **Formulas without saved values:** do not trust the stored cells. Skip total/percentage cells, or compute them in Python (for example attrition = terminated / total). Never invent a value that is missing, such as department average salary.
- **Header on row 2, merged title in row 1:** read the title as context for the sentences, not as data.
- **Bullets `(cid:127)`, stray `;` and glued cells:** fix in cleaning (Phase 2) and check by eye.
- **Source contradictions** (overlapping score ranges, 10 vs 9 top performers): do not "fix" them; the assistant should cite sources and may point out the mismatch.
- **Sensitive content:** salaries and named employees (Top Performers) are tagged in the metadata as sensitive from the start, so access control can use the tag in Phase 9.
- **Metadata to keep on every chunk:** file name, category (folder), page or sheet, row, section title.

**To reconsider after evaluation (Phase 7):** if Excel questions (Q21-Q24 in the question draft) score badly, try pre-computed summary chunks or answering from the table with structured (SQL/pandas) queries.

## What Phase 2 found and did (parsing and cleaning)

Run `uv run python scripts/build_interim.py` to produce `data/interim/` (7 JSON files holding 10 PDF page records and 35 Excel row records). Decisions: D-005 and D-006.

- **Loaders compared:** pdfplumber and PyMuPDF return identical tables in all 5 PDFs. pdfplumber keeps each table row on one line, so it was chosen.
- **Glued cell (file 01):** the PDF draws two table columns overlapping (`seconda` and `ry8 weeks minimum`), so no loader can separate them. A narrow, tested cleaning rule repairs that one row: `16 weeks primary / 6 weeks secondary | 8 weeks minimum`.
- **Cleaning needed:** only `(cid:127)` bullets (all 5 PDFs) and `L&D;` (file 01). No double spaces, hyphenated line breaks or repeated headers/footers exist, so no rules were written for them.
- **Pandas pitfall (Excel):** the text `+2` in the `vs FY2023` column was silently read as the number 2. Reading with `dtype=object` keeps the sign. A test guards it.
- **ESOP heading (file 04):** still the last line of page 1, with its content on page 2. Records are per page with the page number in the metadata; chunking (Phase 3) must join them.
- **New source contradiction (file 02), not fixed:** the scoring table says `Outstanding ... Top 10%`, but the calibration rules say `Max 15% ... 'Outstanding' per department`. The assistant should cite the sources, not choose.
- **Sensitive flag:** set on files 04 and 06, and on the 10 Top Performers rows of file 07 (see D-006).

## What Phase 3 found and did (chunking)

Run `uv run python scripts/build_chunks.py` (add `--show` to read every chunk) to produce `data/processed/`. Decision and parameters: D-007 (`config/chunking.toml`).

- **Result:** 78 chunks: 43 from the 5 PDFs, 35 from the 2 Excel files (31 flagged sensitive). Size: smallest 83, median about 200, largest 554 characters (about 140 tokens).
- **Why so small:** every PDF is 2 pages and each section is short, so splitting at headings produces chunks of 3 to 8 lines. A size limit would only matter for much longer documents.
- **Headings:** all headings of the 5 PDFs were found, including the ESOP heading at the bottom of page 1 (its chunk is marked page 2, where its content is). Sub-headings keep their parent in the section path (`5. Benefits > Financial`, `The Four Dimensions > 1. Delivery & Results (35%)`).
- **Tables:** all 10 PDF tables sit whole inside one chunk each.
- **Size experiment (`scripts/compare_chunk_sizes.py`, PDFs only):** a plain `RecursiveCharacterTextSplitter` over the file text cut 3 of 10 tables at 600 characters (about 150 tokens), and 1 of 10 at 1200 and 2000 (about 300 and 500 tokens); it only stopped cutting at 3200 (about 800 tokens), with 5 chunks that mix several topics. Heading-aware chunking cut none from 600 characters up, and gave the same 43 chunks at every size.
- **Not solved here:** the `30 / 60 / 90 Day Goals` heading of file 03 has no body, and its three sub-headings use the same style, so it does not appear in their path; the title and `First 30 Days` still identify them. The Excel aggregate questions (Q21-Q24) are unchanged: the chunks are still single rows.

## Checklist to complete in Phase 1

- [x] Page count, text vs. scanned (needs OCR?), layout, tables, headers/footers per PDF (no OCR needed; see PDF findings)
- [x] Sheets, header rows, merged cells, formulas, data types per spreadsheet (see Excel findings)
- [x] Sensitive-looking content (salaries, named employees with scores) identified. Protection (access control, PII-safe logging) is planned in [SECURITY.md](SECURITY.md) and phase 9
- [x] Language(s) and special characters (English only; `€`, `–`, `—` are correct; bullets extract as `(cid:127)`)
- [x] Draft question list with expected source files (`evaluation/datasets/questions_draft.md`)

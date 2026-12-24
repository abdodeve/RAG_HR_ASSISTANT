# Data Overview

Source: an open-source project of **fictional** company HR documents, copied into `knowledge_base/`. This folder is the read-only source of truth.

> Only file names and folders are known so far. Content, structure and quality notes are filled in during **Phase 1 (Data inspection)**.

## Files

| # | File | Category | Type | Likely content | Notes (fill in Phase 1) |
|---|---|---|---|---|---|
| 01 | `onboarding_people_ops/01_employee_handbook.pdf` | Onboarding & People Ops | PDF | General policies | pages: ? · text/scanned: ? · tables: ? |
| 02 | `performance_management/02_performance_review_guide.pdf` | Performance | PDF | Review process | ? |
| 03 | `onboarding_people_ops/03_onboarding_guide.pdf` | Onboarding & People Ops | PDF | New-hire onboarding | ? |
| 04 | `compensation_benefits/04_compensation_and_benefits.pdf` | Compensation | PDF | Pay and benefits policy | ? |
| 05 | `recruitment_talent/05_recruitment_and_hiring_policy.pdf` | Recruitment | PDF | Hiring policy | ? |
| 06 | `compensation_benefits/06_headcount_salary_report_2024.xlsx` | Compensation | Excel | Headcount/salary figures (2024) | sheets: ? · header row: ? · rows: ? |
| 07 | `performance_management/07_performance_dashboard_2024.xlsx` | Performance | Excel | Performance metrics (2024) | ? |

"Likely content" is inferred from file names only and must be verified.

## Two kinds of sources

- **PDFs** are prose: good fit for chunk-and-embed retrieval.
- **Excel files** are tables of numbers: embeddings handle aggregate questions poorly ("average salary in Sales?"). Options: text-ify rows, pre-compute summaries, or query the table with SQL. This is decided during phases 1-2 and revisited in phase 6.

## Checklist to complete in Phase 1

- [ ] Page count, text vs. scanned (needs OCR?), layout, tables, headers/footers per PDF
- [ ] Sheets, header rows, merged cells, formulas, data types per spreadsheet
- [ ] Sensitive-looking content (salaries) and how it should be protected
- [ ] Language(s) and special characters
- [ ] Draft question list with expected source files

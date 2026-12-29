# src/hr_assistant/cleaning

Cleaning parsed text with small, tested rules.

| Rule (in `rules.py`) | Fixes |
|---|---|
| `fix_bullets` | `(cid:127)` bullets extracted by pdfplumber become `-` |
| `fix_stray_semicolon` | `L&D;` becomes `L&D` |
| `fix_glued_parental_leave` | the one glued table row in the employee handbook (exact match only) |
| `normalize_whitespace` | repeated spaces, trailing spaces, extra blank lines |
| `clean_text` | applies all the rules in a fixed order |

Rule of thumb: add a rule only after you have **seen** the problem in the real text, and add a test with it. Not needed so far: hyphenation repair and header/footer removal (none of the 5 PDFs has them), and Unicode changes (`€`, `–`, `—` are correct and kept).

> Status: phase 2 done.

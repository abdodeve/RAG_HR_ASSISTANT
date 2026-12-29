"""Each cleaning rule gets its own tests: the problem it fixes, and what it must NOT touch."""

from hr_assistant.cleaning.rules import (
    clean_text,
    fix_bullets,
    fix_glued_parental_leave,
    fix_stray_semicolon,
    normalize_whitespace,
)


def test_fix_bullets_replaces_pdf_bullet_glyph():
    assert fix_bullets("(cid:127) Gym: 50") == "- Gym: 50"


def test_fix_bullets_leaves_normal_text_alone():
    assert fix_bullets("Plain text - with a dash") == "Plain text - with a dash"


def test_fix_stray_semicolon_repairs_l_and_d():
    assert fix_stray_semicolon("\u20ac1,500/year L&D; budget") == "\u20ac1,500/year L&D budget"


def test_fix_stray_semicolon_keeps_real_entities():
    assert fix_stray_semicolon("R&amp; stays") == "R&amp; stays"


def test_fix_glued_parental_leave_repairs_the_known_row():
    glued = "Parental Leave | 16 weeks primary / 6 weeks seconda | ry8 weeks minimum"
    fixed = "Parental Leave | 16 weeks primary / 6 weeks secondary | 8 weeks minimum"
    assert fix_glued_parental_leave(glued) == fixed


def test_fix_glued_parental_leave_leaves_other_rows_alone():
    row = "Annual Leave | 25 days/year | 2 weeks minimum"
    assert fix_glued_parental_leave(row) == row


def test_normalize_whitespace_collapses_spaces_and_blank_lines():
    assert normalize_whitespace("a   b  \n\n\n\nc ") == "a b\n\nc"


def test_clean_text_applies_all_rules_and_keeps_special_characters():
    raw = "(cid:127)  \u20ac1,500 L&D;  budget \u2013 yearly"
    assert clean_text(raw) == "- \u20ac1,500 L&D budget \u2013 yearly"


def test_clean_text_is_idempotent():
    once = clean_text("(cid:127) L&D; a   b")
    assert clean_text(once) == once

"""Tests for stfx_lang.lexer."""

import unicodedata
import pytest

from stfx_lang import StfxLexError, normalize_source, tokenize


def test_normalize_line_endings():
    assert normalize_source("a\r\nb\rc\n") == "a\nb\nc\n"


def test_comments_and_blank_lines_discarded():
    src = "-- leading comment\n\nstfx 0.1 -- inline comment\n  -- indented comment\n"
    toks = tokenize(src)
    kinds = [(t.kind, t.value) for t in toks]
    assert kinds == [
        ("IDENT", "stfx"),
        ("DOT_PAIR", "0.1"),
        ("NL", "\n"),
        ("EOF", ""),
    ]


def test_indentation_and_hex_colours():
    src = "  palette 0 -> #11182b, 1 -> #f2eee9\n"
    toks = tokenize(src)
    assert [(t.kind, t.value) for t in toks] == [
        ("IND", "  "),
        ("IDENT", "palette"),
        ("INT", "0"),
        ("ARROW", "->"),
        ("HEX_COLOUR", "#11182b"),
        ("COMMA", ","),
        ("INT", "1"),
        ("ARROW", "->"),
        ("HEX_COLOUR", "#f2eee9"),
        ("NL", "\n"),
        ("EOF", ""),
    ]


def test_unicode_diacritic_identifier_nfc_normalized():
    nfd = unicodedata.normalize("NFD", "Ọ̀ṣẹ́")
    nfc = unicodedata.normalize("NFC", "Ọ̀ṣẹ́")
    toks = tokenize(f"  {nfd} 0101\n")
    assert toks[1].kind == "IDENT"
    assert toks[1].value == nfc
    assert toks[2].kind == "BITS"
    assert toks[2].value == "0101"


def test_versioned_ref_and_pm1():
    toks = tokenize("use lexicon ifa_odu@1\n  [-1, +1, +1, -1]\n")
    assert ("VERSIONED_REF", "ifa_odu@1") in [(t.kind, t.value) for t in toks]
    pm1s = [t.value for t in toks if t.kind == "PM1"]
    assert pm1s == ["-1", "+1", "+1", "-1"]


def test_string_escapes_and_unterminated():
    toks = tokenize('title "A \\"quoted\\" \\\\ path"\n')
    assert toks[1].kind == "STRING"
    assert toks[1].value == 'A "quoted" \\ path'

    with pytest.raises(StfxLexError) as exc:
        tokenize('title "unterminated\n')
    assert exc.value.line == 1
    assert exc.value.col == 7


@pytest.mark.parametrize("bad_char", ["⊛", "¬", "∀", "∈", "³", "⊗", "⊠"])
def test_removed_unicode_aliases_rejected_with_location(bad_char):
    src = f"stfx 0.1\nfield F = {bad_char} V1\n"
    with pytest.raises(StfxLexError) as exc:
        tokenize(src)
    assert exc.value.line == 2
    assert exc.value.col == 11
    assert "v0.1" in exc.value.message


def test_invalid_hex_colour_and_leading_zero_int():
    with pytest.raises(StfxLexError) as exc1:
        tokenize("  palette 0 -> #123\n")
    assert exc1.value.line == 1

    with pytest.raises(StfxLexError) as exc2:
        tokenize("depth 02\n")
    assert exc2.value.line == 1

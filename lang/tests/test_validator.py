"""Tests for stfx_lang.validator and stfx_lang.lexicons."""

import unicodedata
import pytest

from stfx_lang import (
    IFA_ODU_V1,
    StfxValidationError,
    check_script,
    parse_script,
    seed_complement_closed,
    validate_script,
)
from test_parser import MINIMAL_CANONICAL, V1_ADIRE_D3


def test_v1_adire_d3_and_minimal_validate_cleanly():
    validate_script(parse_script(V1_ADIRE_D3, filename="v1_adire_d3.stfx"))
    validate_script(parse_script(MINIMAL_CANONICAL, filename="minimal.stfx"))


def test_all_16_diacritic_odu_spellings_match_ascii():
    pairs = [
        ("Ogbè", "Ogbe"),
        ("Ọ̀yẹ̀kú", "Oyeku"),
        ("Ìwòrì", "Iwori"),
        ("Òdí", "Odi"),
        ("Ìrosùn", "Irosun"),
        ("Ọ̀wọ́nrín", "Owonrin"),
        ("Ọ̀bàrà", "Obara"),
        ("Ọ̀kànràn", "Okanran"),
        ("Ògúndá", "Ogunda"),
        ("Ọ̀sá", "Osa"),
        ("Ìká", "Ika"),
        ("Òtúrúpọ̀n", "Oturupon"),
        ("Òtúrá", "Otura"),
        ("Ìrẹtẹ̀", "Irete"),
        ("Ọ̀ṣẹ́", "Ose"),
        ("Òfún", "Ofun"),
    ]
    for diacritic, ascii_name in pairs:
        assert IFA_ODU_V1.resolve_name(diacritic) == ascii_name
        assert IFA_ODU_V1.resolve_name(unicodedata.normalize("NFD", diacritic)) == ascii_name
        assert IFA_ODU_V1.resolve_signature(diacritic) == IFA_ODU_V1.resolve_signature(ascii_name)


def test_general_r_by_c_seeds_and_base_bounds():
    # 4x3 complement-closed seed: row base 4 (0..3), col base 3 (0..2)
    src = """\
stfx 0.1
seed T : grid<bit>[4,3] =
  A 000
  B 111
  C 010
  D 101

field F = expand T by xnor_kron@1 depth 1
field G = mirror F
law ibeji T
law ibeji F
law ibeji G
close R1 : row F[A, 3]
close K1 : cell F[3.2, 0.0]
"""
    validate_script(parse_script(src))

    # Col digit 3 is out of bounds for C=3
    bad_col = src + "close K2 : cell F[3.3, 0.0]\n"
    errs = check_script(parse_script(bad_col))
    assert any("column digit 3 out of bounds" in e.message for e in errs)

    # Row index 4 is out of bounds for R=4
    bad_row = src + "close R2 : row F[4, 0]\n"
    errs2 = check_script(parse_script(bad_row))
    assert any("row index 4 out of bounds" in e.message for e in errs2)


def test_ibeji_fails_on_v2_and_v3_seeds():
    v2 = """\
stfx 0.1
use lexicon ifa_odu@1
seed V2 : grid<bit>[4,4] = family transitional of ifa_odu
field F = expand V2 by xnor_kron@1 depth 2
law ibeji F
"""
    with pytest.raises(StfxValidationError) as exc:
        validate_script(parse_script(v2))
    assert "not complement-closed" in exc.value.message

    v3 = """\
stfx 0.1
use lexicon ifa_odu@1
seed V3 : grid<bit>[4,4] = family rhythmic of ifa_odu
field F = expand V3 by xnor_kron@1 depth 2
law ibeji F
"""
    with pytest.raises(StfxValidationError) as exc2:
        validate_script(parse_script(v3))
    assert "not complement-closed" in exc2.value.message


def test_lexicon_signature_mismatch_and_duplicate_resolved_labels():
    bad_sig = """\
stfx 0.1
use lexicon ifa_odu@1
seed S : grid<bit>[2,4] =
  Ogbe 1111
  Oyeku 0000
field F = expand S by xnor_kron@1 depth 0
"""
    errs = check_script(parse_script(bad_sig))
    assert any("does not match lexicon signature" in e.message for e in errs)

    dup_diacritic = """\
stfx 0.1
use lexicon ifa_odu@1
seed S : grid<bit>[2,4] =
  Ose 0101
  Ọ̀ṣẹ́ 0101
field F = expand S by xnor_kron@1 depth 0
"""
    errs2 = check_script(parse_script(dup_diacritic))
    assert any("Duplicate row label" in e.message for e in errs2)


def test_mirror_on_seed_rejected():
    src = """\
stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = mirror S
"""
    errs = check_script(parse_script(src))
    assert any("is a seed, not a field" in e.message for e in errs)


def test_exclude_rule_blocks_matching_closure():
    src = """\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] =
  Ogbè  0000
  Ọ̀yẹ̀kú 1111
  Ìwòrì 1001
  Òdí   0110
field F = expand V1 by xnor_kron@1 depth 2
exclude X1 "flat rows" : rows of F where constant
close C1 : row F[Ogbe, Oyeku, Ogbe]
"""
    errs = check_script(parse_script(src))
    assert any("hits row excluded by rule 'X1'" in e.message for e in errs)


def test_level_bounds_and_render_palette_coverage():
    src = """\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
field F = expand V1 by xnor_kron@1 depth 1
exclude X1 "bad level" : rows of F where level 3 is Ogbe
close C1 : row F[Iwori, Odi]
render C1 as tapestry :
  palette 0 -> #11182b
"""
    errs = check_script(parse_script(src))
    assert any("level 3 is out of bounds" in e.message for e in errs)
    assert any("must cover both 0 and 1" in e.message for e in errs)


def test_seed_complement_closed_helper():
    assert seed_complement_closed([(0, 0), (1, 1)]) is True
    assert seed_complement_closed([(0, 0, 1), (1, 1, 0)]) is True
    assert seed_complement_closed([(0, 0, 1), (0, 1, 0)]) is False

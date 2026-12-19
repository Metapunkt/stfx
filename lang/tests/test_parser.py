"""Tests for stfx_lang.parser."""

import pytest

from stfx_lang import (
    AndTest,
    CellTarget,
    ConstantTest,
    EveryDigitTest,
    ExpandExpr,
    LevelTest,
    MirrorExpr,
    NotTest,
    OrTest,
    RowTarget,
    StfxParseError,
    TileTarget,
    parse_script,
)

V1_ADIRE_D3 = """\
stfx 0.1
title  "Àdìrẹ, after Validation 1"
credit "STFX draws on Moyo Okediji's Artrithmetic."
source "White paper, Appendix E-B §B.4"

use lexicon ifa_odu@1                 -- Longe (1998) 4-bit codings; one binding among many

seed V1 : grid<bit>[4,4] =
  Ogbe    0000
  Oyeku   1111
  Iwori   1001
  Odi     0110

field F = expand V1 by xnor_kron@1 depth 3    -- 256 x 256; k = 4 seed factors

law ibeji F                           -- checked from the seed alone, before anything runs

exclude X1 "flat rows carry no rhythm" :
  rows of F where constant            -- lowers to: every row digit in {Ogbe, Oyeku}

close C1 : row F[Iwori, Odi, Ogbe, Oyeku]     -- outermost level first; row 177

keep summary, twins of C1

render C1 as tapestry :               -- optional; may be left with the artist
  palette 0 -> #11182b, 1 -> #f2eee9  -- E-B Àdìrẹ palette
"""

MINIMAL_CANONICAL = """\
stfx 0.1
title  "Minimal canonical example"
credit "STFX draws on Moyo Okediji's Artrithmetic."

use lexicon ifa_odu@1

seed V1 : grid<bit>[4,4] =
  Ogbè    0000
  Ọ̀yẹ̀kú   1111
  Ìwòrì   1001
  Òdí     0110

field F = expand V1 by xnor_kron@1 depth 2    -- 64 x 64; k = 3
field G = mirror F                            -- the Ìbejì mirror of F

law ibeji F

exclude X1 "flat rows, or Odi leading" :
  rows of F where constant or (level 1 is Odi and not every digit in {Ogbe, Oyeku})

close C1 : row F[Iwori, Odi, Ogbe]

keep summary, twins of C1
"""


def test_parse_v1_adire_d3():
    script = parse_script(V1_ADIRE_D3, filename="v1_adire_d3.stfx")
    assert script.header.version == "0.1"
    assert script.metadata.title == "Àdìrẹ, after Validation 1"
    assert script.metadata.credits == ("STFX draws on Moyo Okediji's Artrithmetic.",)
    assert script.metadata.sources == ("White paper, Appendix E-B §B.4",)
    assert script.uses[0].ref == "ifa_odu@1"
    assert script.direction is None
    assert script.effective_direction == "outward"
    assert len(script.seeds) == 1
    assert script.seeds[0].rows_dim == 4
    assert script.seeds[0].cols_dim == 4
    assert len(script.seeds[0].rows) == 4
    assert isinstance(script.fields[0].expr, ExpandExpr)
    assert script.fields[0].expr.depth == 3
    assert script.laws[0].law == "ibeji"
    assert isinstance(script.rules[0].test, ConstantTest)
    assert isinstance(script.closes[0].target, RowTarget)
    assert script.closes[0].target.address == ("Iwori", "Odi", "Ogbe", "Oyeku")
    assert len(script.keeps) == 1
    assert len(script.renders) == 1
    assert [(p.bit, p.colour) for p in script.renders[0].palette] == [
        (0, "#11182b"),
        (1, "#f2eee9"),
    ]


def test_parse_minimal_canonical_example():
    script = parse_script(MINIMAL_CANONICAL)
    assert len(script.fields) == 2
    assert isinstance(script.fields[1].expr, MirrorExpr)
    assert script.fields[1].expr.field == "F"
    test = script.rules[0].test
    assert isinstance(test, OrTest)
    assert isinstance(test.left, ConstantTest)
    assert isinstance(test.right, AndTest)
    assert isinstance(test.right.left, LevelTest)
    assert isinstance(test.right.right, NotTest)
    assert isinstance(test.right.right.operand, EveryDigitTest)


def test_row_test_precedence_without_parens():
    # not constant and level 1 is Odi or level 2 is Ogbe
    # parses as: ((not constant) and (level 1 is Odi)) or (level 2 is Ogbe)
    src = """\
stfx 0.1
seed S : grid<bit>[2,2] =
  Ogbe 00
  Odi  11
field F = expand S by xnor_kron@1 depth 1
exclude X1 "prec" : rows of F where not constant and level 1 is Odi or level 2 is Ogbe
"""
    script = parse_script(src)
    t = script.rules[0].test
    assert isinstance(t, OrTest)
    assert isinstance(t.left, AndTest)
    assert isinstance(t.left.left, NotTest)
    assert isinstance(t.left.left.operand, ConstantTest)
    assert isinstance(t.left.right, LevelTest)
    assert t.left.right.level == 1
    assert isinstance(t.right, LevelTest)
    assert t.right.level == 2


def test_optional_credit_and_explicit_direction_and_cell_tile_targets():
    src = """\
stfx 0.1
author "Ayodele Arigbabu"
use lexicon ifa_odu@1
direction outward
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
seed P : grid<bit>[2,3] =
  [-1, +1, -1]
  [+1, -1, +1]
field F = expand V1 by xnor_kron@1 depth 2
field G = expand P by xnor_kron@1 depth 1
close C1 : cell G[0.2, 1.0]
close C2 : tile F[Iwori, *]
"""
    script = parse_script(src)
    assert script.metadata.credits == ()
    assert script.metadata.authors == ("Ayodele Arigbabu",)
    assert script.direction is not None
    assert script.direction.direction == "outward"
    assert script.seeds[0].family_body.family == "primary"
    assert script.seeds[1].rows[0].bits == (0, 1, 0)
    assert script.seeds[1].rows[0].notation == "pm1"
    assert isinstance(script.closes[0].target, CellTarget)
    assert [(p.row, p.col) for p in script.closes[0].target.pairs] == [(0, 2), (1, 0)]
    assert isinstance(script.closes[1].target, TileTarget)
    assert script.closes[1].target.address == ("Iwori",)
    assert script.closes[1].target.wildcard is True


def test_reject_script_wide_polarity():
    src = """\
stfx 0.1
polarity mirror
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src)
    assert exc.value.line == 2
    assert "mirror" in exc.value.message


def test_reject_direction_inward_and_duplicate_direction():
    src_inward = """\
stfx 0.1
direction inward
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src_inward)
    assert exc.value.line == 2
    assert "inward" in exc.value.message

    src_dup = """\
stfx 0.1
direction outward
direction outward
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    with pytest.raises(StfxParseError) as exc2:
        parse_script(src_dup)
    assert exc2.value.line == 3


@pytest.mark.parametrize(
    "bad_line",
    [
        "mask M = F",
        "select A from F",
        "filter F by x",
        "admit A : rows of F where constant",
        "rewrite F by rules",
        "budget 10",
        "realise C1",
    ],
)
def test_reject_mapper_and_reserved_statements(bad_line):
    src = f"""\
stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
{bad_line}
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src)
    assert "v0.1" in exc.value.message


@pytest.mark.parametrize("bad_pred", ["twinned", "in tile [0]"])
def test_reject_dropped_predicates(bad_pred):
    src = f"""\
stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
exclude X1 "dropped" : rows of F where {bad_pred}
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src)
    assert "v0.1" in exc.value.message


def test_reject_nested_mirror_parens():
    src = """\
stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
field G = mirror (mirror F)
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src)
    assert exc.value.line == 6


def test_reject_use_module_mapper():
    src = """\
stfx 0.1
use module mapper@1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src)
    assert exc.value.line == 2
    assert "Mapper" in exc.value.message

"""Comprehensive tests for stfx_lang.interpreter and .stfxl log emission."""

from pathlib import Path
import time

import numpy as np
import pytest
import stfx_core
import stfx_core.kernel as core_kernel

from stfx_lang import (
    ConstantTest,
    FieldSpec,
    Span,
    StfxRuntimeError,
    build_close_entry,
    build_genesis_entry,
    eval_row_test,
    format_log,
    render_ascii,
    run_file,
    run_script,
    verify_log,
)
from test_parser import V1_ADIRE_D3


GRAMMAR_DIACRITIC_MIRROR = """\
stfx 0.1
title "Diacritic mirror example"
use lexicon ifa_odu@1

seed V1 : grid<bit>[4,4] =
  Ogbè    0000
  Ọ̀yẹ̀kú   1111
  Ìwòrì   1001
  Òdí     0110

field F = expand V1 by xnor_kron@1 depth 2
field G = mirror F

law ibeji F

exclude X1 "flat rows, or Odi leading" :
  rows of F where constant or (level 1 is Odi and not every digit in {Ogbe, Oyeku})

close C1 : row F[Iwori, Odi, Ogbe]
close C2 : row G[Ìwòrì, Òdí, Ogbè]

keep summary, twins of C1
"""


def test_v1_adire_d3_end_to_end():
    result = run_script(
        V1_ADIRE_D3,
        filename="v1_adire_d3.stfx",
        by={"kind": "person", "name": "Ayodele Arigbabu"},
        at="2026-12-19T12:00:00+01:00",
    )

    # Field shape and closure match expand_seed_matrix at depth 3
    seed_mat = stfx_core.IFA_ODU.seed("primary").as_list()
    expected_field = stfx_core.expand_seed_matrix(seed_mat, 3)

    c1 = result.closures["C1"]
    assert c1.target == "row"
    assert c1.address == (2, 3, 0, 1)
    assert c1.row_index == 177
    assert c1.col_index is None
    assert np.array_equal(c1.bits, expected_field[177])
    assert np.array_equal(c1.pm1, stfx_core.bits_to_pm1(expected_field[177]))
    assert c1.provenance["engine"] == "stfx_core"
    assert c1.provenance["row_index"] == 177

    # Twins of C1: every twin address produces exact bitwise complement
    t1 = result.twins["C1"]
    assert t1.closure_name == "C1"
    assert t1.field_name == "F"
    assert t1.address == (2, 3, 0, 1)
    assert len(t1.twin_addresses) == 4
    assert np.array_equal(t1.bits, 1 - c1.bits)
    assert np.array_equal(t1.pm1, -c1.pm1)
    for t_addr in t1.twin_addresses:
        row_bits = stfx_core.row_at_address(seed_mat, t_addr)
        assert np.array_equal(row_bits, 1 - c1.bits)

    # Summary is accurate
    assert result.summary is not None
    assert result.summary.script_title == "Àdìrẹ, after Validation 1"
    assert result.summary.rule_count == 1
    assert result.summary.closure_count == 1
    assert result.summary.fields[0]["shape"] == [256, 256]
    assert result.summary.fields[0]["mirrored"] is False
    assert result.summary.fields[0]["seed_complement_closed"] is True
    assert result.summary.laws_verified == [{"law": "ibeji", "target": "F", "verified": True}]

    # Render palette & ASCII helper
    assert len(result.renders) == 1
    r0 = result.renders[0]
    assert r0.target == "C1"
    assert r0.medium == "tapestry"
    assert r0.palette == {0: "#11182b", 1: "#f2eee9"}
    assert len(r0.hex_grid) == 256
    assert r0.hex_grid[0] == r0.palette[int(c1.bits[0])]
    ascii_row = render_ascii(c1.bits)
    assert len(ascii_row) == 256
    assert set(ascii_row).issubset({".", "#"})

    # Emitted .stfxl log passes verify_log with 0 errors
    log_text = result.format_log()
    errors = verify_log(log_text, script_text=V1_ADIRE_D3, script=result.script)
    assert errors == []
    assert len(result.log_entries) == 2
    assert result.log_entries[0]["op"] == "genesis"
    assert result.log_entries[1]["op"] == "close"
    assert result.log_entries[1]["choice"]["address"] == ["Iwori", "Odi", "Ogbe", "Oyeku"]


def test_v1_adire_d3_from_disk_if_present():
    ex_path = Path("/workspace/stfx-notes/examples/v1_adire_d3.stfx")
    if not ex_path.exists():
        pytest.skip("Local notes example not present")
    result = run_file(ex_path)
    assert result.closures["C1"].row_index == 177
    assert verify_log(
        result.format_log(),
        script_text=ex_path.read_text(encoding="utf-8"),
        script=result.script,
    ) == []


def test_diacritic_mirror_and_compound_rules():
    result = run_script(GRAMMAR_DIACRITIC_MIRROR, filename="diacritic.stfx")
    c1 = result.closures["C1"]
    c2 = result.closures["C2"]
    assert c1.address == (2, 3, 0)
    assert c2.address == (2, 3, 0)
    assert np.array_equal(c2.bits, 1 - c1.bits)
    assert np.array_equal(c2.pm1, -c1.pm1)
    assert result.fields["F"].mirrored is False
    assert result.fields["G"].mirrored is True
    assert result.summary is not None
    assert len(result.summary.fields) == 2
    assert verify_log(result.format_log(), script_text=GRAMMAR_DIACRITIC_MIRROR, script=result.script) == []


@pytest.mark.parametrize("family", ["primary", "transitional", "rhythmic", "alternating"])
@pytest.mark.parametrize("depth", [0, 1, 2])
def test_eval_row_test_constant_exhaustive_odu_families(family, depth):
    seed_arr = stfx_core.IFA_ODU.seed(family).as_array()
    field_mat = stfx_core.expand_seed_matrix(seed_arr.tolist(), depth)
    fspec = FieldSpec(
        name="F",
        seed_name=family,
        seed_matrix=seed_arr,
        row_labels=tuple(stfx_core.IFA_ODU.families[family]),
        rows=4,
        cols=4,
        depth=depth,
        k=depth + 1,
        mirrored=False,
        operator_ref="xnor_kron@1",
    )
    const_test = ConstantTest(span=Span(1, 1))
    for idx in range(field_mat.shape[0]):
        addr = stfx_core.index_to_address(idx, depth, base=4)
        expected_const = bool(np.all(field_mat[idx] == field_mat[idx, 0]))
        assert eval_row_test(const_test, fspec, addr) is expected_const


@pytest.mark.parametrize(
    "seed_rows",
    [
        [[0, 0, 0], [1, 1, 1], [0, 1, 0], [1, 0, 1]],  # 4x3 complement-closed
        [[0, 0], [1, 0], [0, 1]],                        # 3x2 non-square
        [[1, 1, 1, 1, 1], [0, 1, 0, 1, 0]],              # 2x5 non-square
    ],
)
@pytest.mark.parametrize("depth", [0, 1, 2])
def test_eval_row_test_constant_exhaustive_nonsquare(seed_rows, depth):
    seed_arr = np.array(seed_rows, dtype=int)
    R, C = seed_arr.shape
    field_mat = stfx_core.expand_seed_matrix(seed_rows, depth)
    fspec = FieldSpec(
        name="F",
        seed_name="S",
        seed_matrix=seed_arr,
        row_labels=(None,) * R,
        rows=R,
        cols=C,
        depth=depth,
        k=depth + 1,
        mirrored=False,
        operator_ref="xnor_kron@1",
    )
    const_test = ConstantTest(span=Span(1, 1))
    for idx in range(field_mat.shape[0]):
        addr = stfx_core.index_to_address(idx, depth, base=R)
        expected_const = bool(np.all(field_mat[idx] == field_mat[idx, 0]))
        assert eval_row_test(const_test, fspec, addr) is expected_const


@pytest.mark.parametrize(
    "rule_expr,close_addr,rule_name",
    [
        ("constant", "Ogbe, Oyeku, Ogbe", "X_CONST"),
        ("level 2 is Iwori", "Odi, Iwori, Ogbe", "X_LVL"),
        ("every digit in {Ogbe, Iwori}", "Iwori, Ogbe, Iwori", "X_EVERY"),
        ("not constant and (level 1 is Odi or level 3 is Oyeku)", "Odi, Iwori, Ogbe", "X_COMP"),
    ],
)
def test_runtime_refusal_on_excluded_closure(rule_expr, close_addr, rule_name):
    src = f"""\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
field F = expand V1 by xnor_kron@1 depth 2
exclude {rule_name} "blocked by policy" : rows of F where {rule_expr}
close C1 : row F[{close_addr}]
"""
    with pytest.raises(StfxRuntimeError) as exc:
        run_script(src)
    assert rule_name in exc.value.message


def test_runtime_refusal_missing_twin_on_unpaired_field():
    src = """\
stfx 0.1
use lexicon ifa_odu@1
seed V3 : grid<bit>[4,4] = family rhythmic of ifa_odu
field F = expand V3 by xnor_kron@1 depth 2
close C1 : row F[Ogunda, Osa, Ika]
keep twins of C1
"""
    with pytest.raises(StfxRuntimeError) as exc:
        run_script(src)
    assert "No Ìbejì twin exists" in exc.value.message


def test_deep_field_tractability_never_materialises(monkeypatch):
    def _forbid(*args, **kwargs):
        raise AssertionError("Interpreter must never materialise a 2D field!")

    monkeypatch.setattr(stfx_core, "expand_seed_matrix", _forbid)
    monkeypatch.setattr(stfx_core, "boolean_tensor_product", _forbid)
    monkeypatch.setattr(core_kernel, "expand_seed_matrix", _forbid)
    monkeypatch.setattr(core_kernel, "boolean_tensor_product", _forbid)

    # depth 5 on 4x4 seed -> side 4^6 = 4096, 16,777,216 cells
    src = """\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
field F = expand V1 by xnor_kron@1 depth 5
field G = mirror F
law ibeji F
law ibeji G
exclude X1 "no flat rows" : rows of F where constant
close C_ROW  : row  F[Iwori, Odi, Ogbe, Oyeku, Iwori, Odi]
close C_CELL : cell G[2.1, 3.0, 0.3, 1.2, 2.0, 3.3]
keep summary, twins of C_ROW
"""
    t0 = time.perf_counter()
    res = run_script(src)
    elapsed = time.perf_counter() - t0

    assert res.fields["F"].shape == (4096, 4096)
    assert res.closures["C_ROW"].bits.shape == (4096,)
    assert res.closures["C_CELL"].bits in (0, 1)
    assert res.closures["C_CELL"].pm1 in (-1, 1)
    assert len(res.twins["C_ROW"].twin_addresses) == 6
    assert elapsed < 2.0


def test_mirror_exactness_for_row_cell_tile_and_double_mirror():
    src = """\
stfx 0.1
use lexicon ifa_odu@1
seed V1 : grid<bit>[4,4] = family primary of ifa_odu
field F = expand V1 by xnor_kron@1 depth 1
field G = mirror F
field H = mirror G

close RF : row  F[Iwori, Odi]
close RG : row  G[Iwori, Odi]
close RH : row  H[Iwori, Odi]

close CF : cell F[2.1, 3.2]
close CG : cell G[2.1, 3.2]
close CH : cell H[2.1, 3.2]

close TF : tile F[Iwori, *]
close TG : tile G[Iwori, *]
close TH : tile H[Iwori, *]
"""
    res = run_script(src)
    seed_mat = stfx_core.IFA_ODU.seed("primary").as_list()
    full_f = stfx_core.expand_seed_matrix(seed_mat, 1)  # 16 x 16

    # Row
    assert np.array_equal(res.closures["RF"].bits, full_f[2 * 4 + 3])
    assert np.array_equal(res.closures["RG"].bits, 1 - res.closures["RF"].bits)
    assert np.array_equal(res.closures["RG"].pm1, -res.closures["RF"].pm1)
    assert np.array_equal(res.closures["RH"].bits, res.closures["RF"].bits)

    # Cell
    assert res.closures["CF"].bits == int(full_f[2 * 4 + 3, 1 * 4 + 2])
    assert res.closures["CG"].bits == 1 - res.closures["CF"].bits
    assert res.closures["CG"].pm1 == -res.closures["CF"].pm1
    assert res.closures["CH"].bits == res.closures["CF"].bits

    # Tile (prefix Iwori=2 at depth 1 -> rows 8..11, all 16 cols)
    assert res.closures["TF"].bits.shape == (4, 16)
    assert np.array_equal(res.closures["TF"].bits, full_f[8:12, :])
    assert np.array_equal(res.closures["TG"].bits, 1 - res.closures["TF"].bits)
    assert np.array_equal(res.closures["TG"].pm1, -res.closures["TF"].pm1)
    assert np.array_equal(res.closures["TH"].bits, res.closures["TF"].bits)

    # Emitted log with row, cell, and tile closures verifies cleanly
    assert verify_log(res.format_log(), script_text=src, script=res.script) == []


def test_nonsquare_r_by_c_seed_execution():
    src = """\
stfx 0.1
seed T : grid<bit>[4,3] =
  A 000
  B 111
  C 010
  D 101

field F = expand T by xnor_kron@1 depth 2
field G = mirror F
law ibeji T
law ibeji F
law ibeji G

close R1 : row  F[C, D, A]
close K1 : cell F[2.1, 3.2, 0.0]
close K2 : cell G[2.1, 3.2, 0.0]
close T1 : tile F[C, D, *]

keep summary, twins of R1
"""
    res = run_script(src)
    assert res.fields["F"].shape == (64, 27)
    assert res.summary is not None
    assert res.summary.fields[0]["shape"] == [64, 27]

    seed_mat = [[0, 0, 0], [1, 1, 1], [0, 1, 0], [1, 0, 1]]
    full_f = stfx_core.expand_seed_matrix(seed_mat, 2)  # 64 x 27

    r1 = res.closures["R1"]
    row_idx = 2 * 16 + 3 * 4 + 0  # 44
    assert r1.row_index == row_idx
    assert r1.bits.shape == (27,)
    assert np.array_equal(r1.bits, full_f[row_idx])

    k1 = res.closures["K1"]
    k2 = res.closures["K2"]
    col_idx = 1 * 9 + 2 * 3 + 0  # 15
    assert k1.row_index == row_idx
    assert k1.col_index == col_idx
    assert k1.bits == int(full_f[row_idx, col_idx])
    assert k2.bits == 1 - k1.bits

    # Tile prefix (C=2, D=3) -> rows 44..47, 27 cols
    t1 = res.closures["T1"]
    assert t1.bits.shape == (4, 27)
    assert np.array_equal(t1.bits, full_f[44:48, :])

    # Twin of R1
    tw = res.twins["R1"]
    assert np.array_equal(tw.bits, 1 - r1.bits)
    assert len(tw.twin_addresses) == 3

    assert verify_log(res.format_log(), script_text=src, script=res.script) == []


def test_log_emitter_helpers_directly():
    by = {"kind": "person", "name": "Tester"}
    g = build_genesis_entry(V1_ADIRE_D3, file="v1_adire_d3.stfx", by=by, at="2026-12-19T10:00:00+00:00")
    c = build_close_entry(
        g,
        choice={"name": "C1", "field": "F", "target": "row", "address": ["Iwori", "Odi", "Ogbe", "Oyeku"]},
        by=by,
        at="2026-12-19T10:05:00+00:00",
        why="manual check",
    )
    text = format_log([g, c])
    assert text.endswith("\n")
    assert verify_log(text, script_text=V1_ADIRE_D3) == []

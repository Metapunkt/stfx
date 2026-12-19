"""Cross-package integration tests across stfx_core, stfx_lang, and stfx_mapper.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import stfx_core

stfx_lang = pytest.importorskip("stfx_lang")
stfx_mapper = pytest.importorskip("stfx_mapper")


DIACRITIC_MIRROR_SCRIPT = """\
stfx 0.1
title "Cross-package diacritic and mirror check"
use lexicon ifa_odu@1

seed V1 : grid<bit>[4,4] =
  Ogbè    0000
  Ọ̀yẹ̀kú   1111
  Ìwòrì   1001
  Òdí     0110

field F = expand V1 by xnor_kron@1 depth 2
field G = mirror F

law ibeji F
law ibeji G

exclude X1 "flat rows or Odi leading" :
  rows of F where constant or (level 1 is Òdí and not every digit in {Ogbè, Ọ̀yẹ̀kú})

close C1 : row F[Ìwòrì, Òdí, Ogbè]
close C2 : row G[Ìwòrì, Òdí, Ogbè]
close C3 : cell F[2.3, 3.0, 0.2]

keep summary, twins of C1
"""


def test_ifa_odu_signatures_identical_across_core_and_lang():
    """All 16 Odù signatures must match bit-for-bit between stfx_core and stfx_lang."""
    core_sigs = stfx_core.IFA_ODU.signatures
    lang_sigs = stfx_lang.IFA_ODU_V1.signatures
    assert set(core_sigs.keys()) == set(lang_sigs.keys())
    assert len(core_sigs) == 16
    for name, bits in core_sigs.items():
        assert tuple(bits) == tuple(lang_sigs[name]), f"Mismatch for Odù {name}"


def test_all_16_diacritic_aliases_match_across_core_lang_and_mapper():
    """All 16 Yoruba diacritic Odù aliases resolve identically in lang and mapper."""
    core_sigs = stfx_core.IFA_ODU.signatures
    lang_lex = stfx_lang.IFA_ODU_V1
    aliases = list(lang_lex.aliases.items())
    assert len(aliases) == 16

    for i in range(0, len(aliases), 4):
        chunk = aliases[i : i + 4]
        names = [alias for alias, _ in chunk]
        for alias, canonical in chunk:
            assert lang_lex.resolve_name(alias) == canonical
        expected_bits = np.array([core_sigs[canonical] for _, canonical in chunk], dtype=np.int8)
        expected_pm1 = stfx_core.bits_to_pm1(expected_bits)
        got_pm1 = stfx_mapper.seed_from_odu(names)
        assert np.array_equal(got_pm1, expected_pm1)


def test_field_row_cell_mirror_and_block_agreement():
    """run_script, stfx_core, and stfx_mapper agree on rows, cells, mirror F, and blocks."""
    res = stfx_lang.run_script(DIACRITIC_MIRROR_SCRIPT)
    seed_pm1 = stfx_mapper.seed_from_odu(["Ogbè", "Ọ̀yẹ̀kú", "Ìwòrì", "Òdí"])
    seed_bits = stfx_core.pm1_to_bits(seed_pm1)
    row_addr = (2, 3, 0)
    col_addr = (3, 0, 2)

    c1 = res.closures["C1"]
    c2 = res.closures["C2"]
    c3 = res.closures["C3"]

    core_row_bits = stfx_core.row_at_address(seed_bits, row_addr, pm1=False)
    core_row_pm1 = stfx_core.row_at_address(seed_bits, row_addr, pm1=True)

    assert np.array_equal(c1.bits, core_row_bits)
    assert np.array_equal(c1.pm1, core_row_pm1)
    assert np.array_equal(c2.bits, 1 - core_row_bits)
    assert np.array_equal(c2.pm1, -core_row_pm1)

    for col_idx in (0, 7, 19, 42, 63):
        ca = stfx_core.index_to_address(col_idx, depth=2, base=4)
        assert stfx_mapper.field_cell(seed_pm1, row_addr, ca) == int(core_row_pm1[col_idx])

    assert np.array_equal(
        stfx_mapper.field_block(seed_pm1, depth=2),
        stfx_core.expand_seed_matrix(seed_bits, depth=2, pm1=True),
    )

    core_cell = stfx_core.cell_at_address(seed_bits, row_addr, col_addr, pm1=False)
    mapper_cell = stfx_mapper.field_cell(seed_pm1, row_addr, col_addr)
    assert int(c3.bits) == core_cell
    assert int(c3.pm1) == mapper_cell


def test_twin_addresses_and_complements_agree_between_lang_and_mapper():
    """stfx_mapper.twin_cells and stfx_lang keep twins agree on every per-level twin address."""
    res = stfx_lang.run_script(DIACRITIC_MIRROR_SCRIPT)
    seed_pm1 = stfx_mapper.seed_from_odu(["Ogbè", "Ọ̀yẹ̀kú", "Ìwòrì", "Òdí"])
    seed_bits = stfx_core.pm1_to_bits(seed_pm1)
    row_addr = (2, 3, 0)
    col_addr = (3, 0, 2)

    t_lang = res.twins["C1"]
    t_map = stfx_mapper.twin_cells(seed_pm1, row_addr, col_addr)
    map_row_addrs = [r for r, _ in t_map.row_twins]

    assert list(t_lang.twin_addresses) == map_row_addrs
    assert t_map.complement_closed is True

    c1_bits = res.closures["C1"].bits
    for twin_row in map_row_addrs:
        twin_bits = stfx_core.row_at_address(seed_bits, twin_row, pm1=False)
        assert np.array_equal(twin_bits, 1 - c1_bits)


def test_rectangular_seed_agreement_with_core_expand():
    """Non-square R x C seeds in stfx_lang match stfx_core.expand_seed_matrix."""
    script_rect = """\
stfx 0.1
title "Non-square 2x3 seed"

seed S : grid<bit>[2,3] =
  A  101
  B  010

field F = expand S by xnor_kron@1 depth 2
field M = mirror F
law ibeji F

close C1 : row F[A, B, A]
close C2 : row M[A, B, A]
"""
    res_rect = stfx_lang.run_script(script_rect)
    rect_seed = np.array([[1, 0, 1], [0, 1, 0]], dtype=np.int8)
    expanded = stfx_core.expand_seed_matrix(rect_seed, depth=2, pm1=False)
    row_idx = 0 * 4 + 1 * 2 + 0  # (0, 1, 0) in base 2
    assert np.array_equal(res_rect.closures["C1"].bits, expanded[row_idx])
    assert np.array_equal(res_rect.closures["C2"].bits, 1 - expanded[row_idx])


def test_cli_end_to_end_crlf_invariance_and_depth5(tmp_path: Path):
    """CLI check/run/verify-log works for diacritics, CRLF vs LF invariance, and depth-5 O(k)."""
    cli = [sys.executable, "-m", "stfx_lang"]

    lf_script = tmp_path / "lf.stfx"
    crlf_script = tmp_path / "crlf.stfx"
    lf_script.write_bytes(DIACRITIC_MIRROR_SCRIPT.encode("utf-8"))
    crlf_script.write_bytes(DIACRITIC_MIRROR_SCRIPT.replace("\n", "\r\n").encode("utf-8"))

    lf_log = tmp_path / "lf.stfxl"
    crlf_log = tmp_path / "crlf.stfxl"

    subprocess.run(cli + ["check", str(lf_script)], check=True, capture_output=True, text=True)
    subprocess.run(cli + ["run", str(lf_script), "--log", str(lf_log)], check=True, capture_output=True, text=True)
    subprocess.run(cli + ["run", str(crlf_script), "--log", str(crlf_log)], check=True, capture_output=True, text=True)

    # Cross-verify: CRLF script verifies against LF log and vice versa
    subprocess.run(
        cli + ["verify-log", str(lf_log), "--script", str(crlf_script)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        cli + ["verify-log", str(crlf_log), "--script", str(lf_script)],
        check=True,
        capture_output=True,
        text=True,
    )

    lf_gen = json.loads(lf_log.read_text(encoding="utf-8").splitlines()[0])
    crlf_gen = json.loads(crlf_log.read_text(encoding="utf-8").splitlines()[0])
    assert lf_gen["decl"]["source"] == crlf_gen["decl"]["source"]

    # Depth-5 (4096x4096) O(k) run + verify-log
    d5_script = tmp_path / "depth5.stfx"
    d5_script.write_text(
        """\
stfx 0.1
title "Depth 5 O(k) integration check"
use lexicon ifa_odu@1

seed V1 : grid<bit>[4,4] =
  Ogbe    0000
  Oyeku   1111
  Iwori   1001
  Odi     0110

field F = expand V1 by xnor_kron@1 depth 5
law ibeji F
close C : row F[Iwori, Odi, Ogbe, Oyeku, Iwori, Odi]
keep summary, twins of C
""",
        encoding="utf-8",
    )
    d5_log = tmp_path / "depth5.stfxl"
    subprocess.run(cli + ["run", str(d5_script), "--log", str(d5_log)], check=True, capture_output=True, text=True)
    subprocess.run(
        cli + ["verify-log", str(d5_log), "--script", str(d5_script)],
        check=True,
        capture_output=True,
        text=True,
    )


def test_v02_use_module_mapper_matches_direct_stfx_mapper_calls(tmp_path: Path):
    """STFX v0.2 'use module mapper@1' results match direct stfx_mapper API calls bit-for-bit."""
    import hashlib

    rng = np.random.default_rng(7)
    z = rng.normal(0.0, 1.0, size=(3, 16, 16)).astype(np.float64)
    z_path = tmp_path / "z.npy"
    np.save(z_path, z)
    z_sha = "sha256:" + hashlib.sha256(z_path.read_bytes()).hexdigest()

    uv = rng.uniform(0.0, 1.0, size=(25, 2)).astype(np.float64)
    uv_path = tmp_path / "uv.npy"
    np.save(uv_path, uv)
    uv_sha = "sha256:" + hashlib.sha256(uv_path.read_bytes()).hexdigest()

    script_src = f"""\
stfx 0.2
title "Cross-package v0.2 mapper parity"
use lexicon ifa_odu@1
use module mapper@1

seed V1 : grid<bit>[4,4] =
  Ogbè    0000
  Ọ̀yẹ̀kú   1111
  Ìwòrì   1001
  Òdí     0110

field F = expand V1 by xnor_kron@1 depth 1
field G = mirror F

latent Z = "z.npy" {z_sha}
latent UV = "uv.npy" {uv_sha}

mask MF = mask_from_field F
mask MG = mask_from_field G

apply MF to Z mode flip
apply MG to Z mode gate strength 0.0
read UV at depth 1
"""
    script_path = tmp_path / "v02_parity.stfx"
    script_path.write_text(script_src, encoding="utf-8")

    res = stfx_lang.run_file(script_path)

    seed_pm1 = stfx_mapper.seed_from_odu(["Ogbè", "Ọ̀yẹ̀kú", "Ìwòrì", "Òdí"])
    direct_mf = stfx_mapper.mask_from_field(seed_pm1, depth=1).mask
    direct_mg = -direct_mf
    direct_flip = stfx_mapper.apply_mask(z, direct_mf, mode="flip").latent
    direct_gate = stfx_mapper.apply_mask(z, direct_mg, mode="gate", fill=0.0).latent
    r_addrs, c_addrs = stfx_mapper.address_points(uv, depth=1, base=4)
    direct_occ = stfx_mapper.occupancy(r_addrs, c_addrs, base=4)

    assert np.array_equal(res.masks["MF"].mask, direct_mf)
    assert np.array_equal(res.masks["MG"].mask, direct_mg)
    assert np.allclose(res.applies[0].latent, direct_flip)
    assert np.allclose(res.applies[1].latent, direct_gate)
    assert np.array_equal(res.reads[0].occupancy, direct_occ)
    assert stfx_lang.verify_log(res.format_log(), script_text=script_src, script=res.script) == []

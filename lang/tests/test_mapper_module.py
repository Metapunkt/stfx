"""Tests for STFX v0.2 'use module mapper@1' integration.

Static parser, validator, lexer, log, and zero-dependency tests run without
stfx_mapper installed. End-to-end execution tests skip cleanly only when
stfx_mapper is absent from an isolated stfx-lang-only environment.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from stfx_lang import (
    ApplyDecl,
    LatentDecl,
    MaskDecl,
    ReadDecl,
    StfxParseError,
    StfxRuntimeError,
    StfxValidationError,
    build_genesis_entry,
    build_realise_entry,
    check_script,
    format_log,
    parse_script,
    run_file,
    run_script,
    tokenize,
    validate_script,
    verify_log,
)

VALID_HASH_A = "sha256:" + "a" * 64
VALID_HASH_B = "sha256:" + "b" * 64

V02_BASE_SEED_FIELD = """stfx 0.2
title "Mapper v0.2 test"
use lexicon ifa_odu@1
use module mapper@1

seed V1 : grid<bit>[4,4] =
  Ogbe   0000
  Oyeku  1111
  Iwori  1001
  Odi    0110

field F = expand V1 by xnor_kron@1 depth 1
field G = mirror F
law ibeji F
"""


def _sha256_file(path: Path) -> str:
    return "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()


# ----------------------------------------------------------------------
# Zero-dependency lexer, parser, validator, and log tests
# ----------------------------------------------------------------------


def test_lexer_sha256_and_float_tokens():
    toks = tokenize(f'latent Z0 = "z.npy" {VALID_HASH_A}\nstrength 0.05\n')
    kinds = [(t.kind, t.value) for t in toks]
    assert ("SHA256", VALID_HASH_A) in kinds
    assert ("FLOAT", "0.05") in kinds


def test_parse_and_validate_v02_mapper_script_without_mapper_installed():
    src = (
        V02_BASE_SEED_FIELD
        + f"""
latent Z0 = "latents/z0.npy" {VALID_HASH_A}
latent Z1 = "file:///tmp/z1.npy" {VALID_HASH_B}
mask M1 = mask_from_field F
mask M2 = mask_from_field G size 32 resample block_repeat
apply M1 to Z0 mode flip strength 0.75 out "out/flip.npy"
apply M1 to Z0 with Z1 mode blend strength 0.05
apply M2 to Z0 mode gate strength 0.0
read Z0 at depth 2
read Z1 at depth 1 base 4
"""
    )
    script = parse_script(src)
    assert script.header.version == "0.2"
    assert any(u.kind == "module" and u.ref == "mapper@1" for u in script.uses)
    assert len(script.mapper_stmts) == 9
    assert isinstance(script.mapper_stmts[0], LatentDecl)
    assert isinstance(script.mapper_stmts[2], MaskDecl)
    assert isinstance(script.mapper_stmts[4], ApplyDecl)
    assert isinstance(script.mapper_stmts[7], ReadDecl)
    validate_script(script)


def test_v01_still_rejects_mapper_statements_and_use_module():
    src_mod = """stfx 0.1
use module mapper@1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    with pytest.raises(StfxParseError) as exc:
        parse_script(src_mod)
    assert "v0.1" in exc.value.message

    src_latent = f"""stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
latent Z0 = "z.npy" {VALID_HASH_A}
"""
    with pytest.raises(StfxParseError) as exc2:
        parse_script(src_latent)
    assert "v0.1" in exc2.value.message


def test_v02_rejects_removed_select_and_filter():
    for bad in ("select A from F", "filter F by x"):
        src = V02_BASE_SEED_FIELD + f"{bad}\n"
        with pytest.raises(StfxParseError):
            parse_script(src)


def test_validator_requires_use_module_mapper():
    src = f"""stfx 0.2
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
latent Z0 = "z.npy" {VALID_HASH_A}
"""
    script = parse_script(src)
    errors = check_script(script)
    assert any("use module mapper@1" in e.message for e in errors)


def test_validator_rejects_unknown_module_and_duplicate_module():
    src = """stfx 0.2
use module unknown@1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    errors = check_script(parse_script(src))
    assert any("Unknown module" in e.message for e in errors)

    src_dup = """stfx 0.2
use module mapper@1
use module mapper@1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
"""
    errors2 = check_script(parse_script(src_dup))
    assert any("Duplicate module" in e.message for e in errors2)


def test_validator_rejects_bad_sha256_and_missing_sha256():
    src_bad_len = V02_BASE_SEED_FIELD + 'latent Z0 = "z.npy" sha256:abcd1234\n'
    errors = check_script(parse_script(src_bad_len))
    assert any("64 hex digits" in e.message for e in errors)

    src_bad_hex = V02_BASE_SEED_FIELD + f'latent Z0 = "z.npy" sha256:{"g" * 64}\n'
    errors2 = check_script(parse_script(src_bad_hex))
    assert any("64 hex digits" in e.message for e in errors2)

    src_missing = V02_BASE_SEED_FIELD + 'latent Z0 = "z.npy"\n'
    with pytest.raises(StfxParseError):
        parse_script(src_missing)


def test_validator_checks_modes_identifiers_and_strength_bounds():
    src = (
        V02_BASE_SEED_FIELD
        + f"""
latent Z0 = "z.npy" {VALID_HASH_A}
mask M1 = mask_from_field UNKNOWN
mask M2 = mask_from_field F resample bogus
apply M1 to MISSING mode invalid_mode
apply M1 to Z0 with Z0 mode flip
apply M1 to Z0 mode blend strength 1.5
read NOPE at depth 1 base 1
"""
    )
    errors = check_script(parse_script(src))
    msgs = [e.message for e in errors]
    assert any("undeclared field 'UNKNOWN'" in m for m in msgs)
    assert any("unsupported resample mode" in m for m in msgs)
    assert any("undeclared latent 'MISSING'" in m for m in msgs)
    assert any("Unsupported apply mode" in m for m in msgs)
    assert any("only valid with mode 'blend'" in m for m in msgs)
    assert any("must lie in [0.0, 1.0]" in m for m in msgs)
    assert any("undeclared latent 'NOPE'" in m for m in msgs)
    assert any("base must be >= 2" in m for m in msgs)


def test_validator_rejects_non_square_field_in_mask_from_field():
    src = """stfx 0.2
use module mapper@1
seed S : grid<bit>[2,3] =
  101
  010
field F = expand S by xnor_kron@1 depth 1
mask M1 = mask_from_field F
"""
    errors = check_script(parse_script(src))
    assert any("square seed field" in e.message for e in errors)


def test_log_realise_and_modules_verification_and_v01_backcompat():
    # v0.1 genesis has no 'modules' field
    g_v01 = build_genesis_entry("stfx 0.1\n", file="a.stfx", by={"kind": "person", "name": "Tester"})
    assert "modules" not in g_v01["decl"]
    assert verify_log(format_log([g_v01]), script_text="stfx 0.1\n") == []

    # v0.2 genesis with modules + realise entry
    g_v02 = build_genesis_entry(
        V02_BASE_SEED_FIELD,
        file="m.stfx",
        by={"kind": "person", "name": "Tester"},
        modules=[{"name": "mapper", "version": 1, "package_version": "0.1.0"}],
    )
    assert g_v02["decl"]["modules"][0]["name"] == "mapper"
    r1 = build_realise_entry(
        g_v02,
        module="mapper@1",
        operation="apply",
        params={"mask": "M1", "latent": "Z0", "mode": "flip"},
        input_sha256=VALID_HASH_A,
        output_sha256=VALID_HASH_B,
        map_trace_sha256=VALID_HASH_A,
        by={"kind": "person", "name": "Tester"},
    )
    log_text = format_log([g_v02, r1])
    assert verify_log(log_text, script_text=V02_BASE_SEED_FIELD) == []

    # Corrupt realise entry's input_sha256 -> verify_log flags error
    bad_r1 = dict(r1)
    bad_r1["input_sha256"] = "not-a-hash"
    errs = verify_log(format_log([g_v02, bad_r1]), script_text=V02_BASE_SEED_FIELD)
    assert any("input_sha256" in e.message for e in errs)


def test_missing_stfx_mapper_raises_clear_runtime_error(monkeypatch):
    monkeypatch.setitem(sys.modules, "stfx_mapper", None)
    src = V02_BASE_SEED_FIELD + "mask M1 = mask_from_field F\n"
    with pytest.raises(StfxRuntimeError) as exc:
        run_script(src)
    assert "stfx-mapper" in exc.value.message


def test_v01_run_does_not_import_stfx_mapper(monkeypatch):
    monkeypatch.setitem(sys.modules, "stfx_mapper", None)
    v01_src = """stfx 0.1
seed S : grid<bit>[2,2] =
  01
  10
field F = expand S by xnor_kron@1 depth 1
close C1 : row F[0, 1]
"""
    res = run_script(v01_src)
    assert "C1" in res.closures
    assert "modules" not in res.log_entries[0]["decl"]


# ----------------------------------------------------------------------
# End-to-end execution tests (require stfx_mapper)
# ----------------------------------------------------------------------


def test_e2e_mapper_execution_and_log_verification(tmp_path: Path):
    stfx_mapper = pytest.importorskip("stfx_mapper")

    rng = np.random.default_rng(42)
    z0 = rng.normal(0.0, 1.0, size=(2, 16, 16)).astype(np.float64)
    z1 = rng.normal(0.5, 1.0, size=(2, 16, 16)).astype(np.float64)
    uv = rng.uniform(0.0, 1.0, size=(40, 2)).astype(np.float64)
    emb = rng.normal(0.0, 1.0, size=(32, 6)).astype(np.float64)

    z0_path = tmp_path / "z0.npy"
    z1_path = tmp_path / "z1.npy"
    uv_path = tmp_path / "uv.npy"
    emb_path = tmp_path / "emb.npy"
    np.save(z0_path, z0)
    np.save(z1_path, z1)
    np.save(uv_path, uv)
    np.save(emb_path, emb)

    script_src = (
        V02_BASE_SEED_FIELD
        + f"""
latent Z0 = "z0.npy" {_sha256_file(z0_path)}
latent Z1 = "{z1_path.as_uri()}" {_sha256_file(z1_path)}
latent UV = "uv.npy" {_sha256_file(uv_path)}
latent EMB = "emb.npy" {_sha256_file(emb_path)}

mask M_ORIG = mask_from_field F
mask M_MIRR = mask_from_field G
mask M_UP = mask_from_field F size 32 resample block_repeat

apply M_ORIG to Z0 mode flip out "out/z0_flip.npy"
apply M_ORIG to Z0 with Z1 mode blend strength 0.25
apply M_ORIG to Z0 mode blend strength 0.5
apply M_MIRR to Z0 mode gate strength 0.0

read UV at depth 1
read EMB at depth 1
"""
    )
    script_path = tmp_path / "pipeline.stfx"
    script_path.write_text(script_src, encoding="utf-8")

    res = run_file(script_path, by={"kind": "person", "name": "Ayodele"})

    # Masks
    assert res.masks["M_ORIG"].native_size == 16
    assert res.masks["M_UP"].target_size == 32
    assert res.masks["M_UP"].resampled is True
    assert np.array_equal(res.masks["M_MIRR"].mask, -res.masks["M_ORIG"].mask)

    # Applies
    assert len(res.applies) == 4
    out_file = tmp_path / "out" / "z0_flip.npy"
    assert out_file.is_file()
    loaded_out = np.load(out_file)
    assert np.allclose(loaded_out, res.applies[0].latent)
    assert res.applies[0].out_file_sha256 == _sha256_file(out_file)
    assert np.allclose(res.applies[0].latent, z0 * res.masks["M_ORIG"].mask)

    # Reads
    assert len(res.reads) == 2
    assert res.reads[0].projected is False
    assert res.reads[0].n_samples == 40
    assert int(res.reads[0].occupancy.sum()) == 40
    assert res.reads[1].projected is True
    assert res.reads[1].is_odd is True
    assert int(res.reads[1].occupancy.sum()) == 32

    # Audit log verification: 1 genesis + 3 masks + 4 applies + 2 reads = 10 entries
    assert len(res.log_entries) == 10
    gen = res.log_entries[0]
    assert gen["decl"]["modules"] == [
        {"name": "mapper", "version": 1, "package_version": stfx_mapper.__version__}
    ]
    realise_entries = [e for e in res.log_entries if e["op"] == "realise"]
    assert len(realise_entries) == 9
    for entry in realise_entries:
        assert entry["module"] == "mapper@1"
        assert entry["input_sha256"].startswith("sha256:")
        assert entry["output_sha256"].startswith("sha256:")
        assert entry["map_trace_sha256"].startswith("sha256:")
        # Ensure no raw tensor arrays were logged anywhere
        serialized = json.dumps(entry)
        assert "[[" not in serialized

    log_text = res.format_log()
    assert verify_log(log_text, script_text=script_src, script=res.script) == []


def test_e2e_sha256_mismatch_fails_hard(tmp_path: Path):
    pytest.importorskip("stfx_mapper")

    z_path = tmp_path / "z.npy"
    np.save(z_path, np.ones((16, 16), dtype=np.float64))
    wrong_hash = "sha256:" + "0" * 64

    script_src = (
        V02_BASE_SEED_FIELD
        + f"""
latent Z0 = "z.npy" {wrong_hash}
mask M1 = mask_from_field F
apply M1 to Z0 mode flip
"""
    )
    script_path = tmp_path / "bad_hash.stfx"
    script_path.write_text(script_src, encoding="utf-8")

    with pytest.raises(StfxRuntimeError) as exc:
        run_file(script_path)
    assert "SHA-256 mismatch" in exc.value.message


def test_e2e_cli_check_run_verify_log_v02(tmp_path: Path):
    pytest.importorskip("stfx_mapper")

    z_path = tmp_path / "z.npy"
    np.save(z_path, np.arange(256, dtype=np.float64).reshape(16, 16))
    script_src = (
        V02_BASE_SEED_FIELD
        + f"""
latent Z0 = "z.npy" {_sha256_file(z_path)}
mask M1 = mask_from_field F
apply M1 to Z0 mode flip
"""
    )
    script_path = tmp_path / "cli_v02.stfx"
    log_path = tmp_path / "cli_v02.stfxl"
    script_path.write_text(script_src, encoding="utf-8")

    cli = [sys.executable, "-m", "stfx_lang"]
    subprocess.run(cli + ["check", str(script_path)], check=True, capture_output=True, text=True)
    run_proc = subprocess.run(
        cli + ["run", str(script_path), "--log", str(log_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "Masks:" in run_proc.stdout
    assert "Applies:" in run_proc.stdout
    subprocess.run(
        cli + ["verify-log", str(log_path), "--script", str(script_path)],
        check=True,
        capture_output=True,
        text=True,
    )

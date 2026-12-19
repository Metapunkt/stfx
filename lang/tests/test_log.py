"""Tests for stfx_lang.log (.stfxl parser and verifier)."""

import json

from stfx_lang import (
    compute_entry_id,
    fingerprint_source,
    parse_log,
    parse_script,
    verify_log,
)
from test_parser import V1_ADIRE_D3

V1_ADIRE_D3_LOG = (
    '{"at":"2026-11-27T15:00:00+01:00","by":{"kind":"person","name":"Ayodele Arigbabu"},'
    '"decl":{"file":"v1_adire_d3.stfx","source":"sha256:12ab4b7fb9b307e61ee7b9dbb4ffe98c5d1f711ea26d5145ed7600f1e9fd664f"},'
    '"id":"sha256:c2ad0d8348c2b12e14759012f57660530d29ae0a5b2f683fa9a728770afe2c54",'
    '"lineage":"main","op":"genesis","seq":0,"stfx_log":"0.1"}\n'
    '{"at":"2026-11-27T15:20:00+01:00","by":{"kind":"person","name":"Ayodele Arigbabu"},'
    '"choice":{"address":["Odi","Iwori","Ogbe","Oyeku"],"field":"F","name":"C2","target":"row"},'
    '"id":"sha256:e837faa4c3c2b0565bc52c6f95e1851c9a873ed1903373fcb22ca1f7cc1887e2",'
    '"op":"close","prev":"sha256:c2ad0d8348c2b12e14759012f57660530d29ae0a5b2f683fa9a728770afe2c54",'
    '"seq":1,"stfx_log":"0.1","why":"a second voice beside C1"}\n'
)


def _seal(entry: dict) -> dict:
    sealed = dict(entry)
    sealed["id"] = compute_entry_id(sealed)
    return sealed


def test_v1_adire_d3_log_verifies_bit_for_bit():
    assert (
        fingerprint_source(V1_ADIRE_D3)
        == "sha256:12ab4b7fb9b307e61ee7b9dbb4ffe98c5d1f711ea26d5145ed7600f1e9fd664f"
    )
    script = parse_script(V1_ADIRE_D3, filename="v1_adire_d3.stfx")
    errors = verify_log(V1_ADIRE_D3_LOG, script_text=V1_ADIRE_D3, script=script)
    assert errors == []


def test_fingerprint_invariant_across_line_endings():
    lf = V1_ADIRE_D3
    crlf = lf.replace("\n", "\r\n")
    cr = lf.replace("\n", "\r")
    assert fingerprint_source(lf) == fingerprint_source(crlf) == fingerprint_source(cr)


def test_tamper_detection_id_prev_seq_and_source():
    entries = parse_log(V1_ADIRE_D3_LOG)

    # 1. Tamper with 'why' without updating id
    tampered = [dict(entries[0]), dict(entries[1], why="tampered")]
    errs = verify_log("\n".join(json.dumps(e) for e in tampered) + "\n")
    assert any("Entry id mismatch" in e.message for e in errs)

    # 2. Break prev link
    bad_prev_entry = _seal(dict(entries[1], prev="sha256:" + "0" * 64))
    errs2 = verify_log("\n".join(json.dumps(e) for e in [entries[0], bad_prev_entry]) + "\n")
    assert any("Broken hash chain" in e.message for e in errs2)

    # 3. Seq gap (0 -> 2)
    bad_seq_entry = _seal(dict(entries[1], seq=2))
    errs3 = verify_log("\n".join(json.dumps(e) for e in [entries[0], bad_seq_entry]) + "\n")
    assert any("Expected seq=1, got seq=2" in e.message for e in errs3)

    # 4. Script modified -> decl.source mismatch
    errs4 = verify_log(V1_ADIRE_D3_LOG, script_text=V1_ADIRE_D3 + "\n-- edited\n")
    assert any("Script fingerprint mismatch" in e.message for e in errs4)


def test_branch_supersede_annotate_checkpoint_and_undeclared_field():
    fp = fingerprint_source(V1_ADIRE_D3)
    h0 = "sha256:" + "a" * 64
    e0 = _seal(
        {
            "at": "2026-12-19T12:00:00+01:00",
            "by": {"kind": "person", "name": "Ayodele Arigbabu"},
            "decl": {"file": "v1_adire_d3.stfx", "source": fp},
            "from": h0,
            "op": "branch",
            "seq": 0,
            "stfx_log": "0.1",
        }
    )
    e1 = _seal(
        {
            "at": "2026-12-19T12:01:00+01:00",
            "by": {
                "kind": "model",
                "model": "example",
                "version": "1.0",
                "invoked_by": "Ayodele",
                "input_hash": h0,
                "output": "C2",
            },
            "note": "Exploring branch",
            "op": "annotate",
            "prev": e0["id"],
            "seq": 1,
            "stfx_log": "0.1",
        }
    )
    e2 = _seal(
        {
            "at": "2026-12-19T12:02:00+01:00",
            "by": {
                "kind": "external",
                "event_id": "evt-1",
                "source": "sensor",
                "payload_hash": h0,
            },
            "op": "supersede",
            "prev": e1["id"],
            "seq": 2,
            "stfx_log": "0.1",
            "target": e1["id"],
            "with": {
                "address": ["Odi", "Iwori", "Ogbe", "Oyeku"],
                "field": "F",
                "name": "C2",
                "target": "row",
            },
        }
    )
    e3 = _seal(
        {
            "at": "2026-12-19T12:03:00+01:00",
            "by": {"kind": "person", "name": "Ayodele Arigbabu"},
            "covers_through": e2["id"],
            "engine": "stfx-core@0.1.0",
            "op": "checkpoint",
            "prev": e2["id"],
            "seq": 3,
            "state": h0,
            "stfx_log": "0.1",
        }
    )
    log_text = "\n".join(json.dumps(e, sort_keys=True) for e in [e0, e1, e2, e3]) + "\n"
    script = parse_script(V1_ADIRE_D3)
    assert verify_log(log_text, script_text=V1_ADIRE_D3, script=script) == []

    # Undeclared field in supersede caught when script is provided
    bad_e2 = _seal(
        dict(
            e2,
            **{
                "with": {
                    "address": ["Odi", "Iwori", "Ogbe", "Oyeku"],
                    "field": "UNKNOWN_FIELD",
                    "name": "C2",
                    "target": "row",
                }
            },
        )
    )
    bad_log = "\n".join(json.dumps(e, sort_keys=True) for e in [e0, e1, bad_e2]) + "\n"
    errs = verify_log(bad_log, script_text=V1_ADIRE_D3, script=script)
    assert any("undeclared field 'UNKNOWN_FIELD'" in e.message for e in errs)

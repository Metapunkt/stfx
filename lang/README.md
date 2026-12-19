# stfx-lang

Reference parser, AST, static semantic checker, O(k) interpreter, `.stfxl` log emitter/verifier, and CLI for **STFX** (Seed To Field Expansion) v0.1.

STFX draws on Moyo Okediji's *Artrithmetic*.

This package implements Layer 2 of the STFX three-layer architecture (notation and operator spec; reference parser/interpreter; kernel as reference engine). The interpreter imports `stfx_core` directly and evaluates closures, exclusions, summaries, and Ìbejì twins in O(k) without materialising full 2D fields.

## Public API

```python
from stfx_lang import (
    parse_script,
    parse_file,
    check_script,
    validate_script,
    run_script,
    run_file,
    eval_row_test,
    render_ascii,
    normalize_source,
    fingerprint_source,
    parse_log,
    verify_log,
    build_genesis_entry,
    build_close_entry,
    format_log,
)

result = run_script(source_text, filename="v1_adire_d3.stfx")
log_text = result.format_log()
assert verify_log(log_text, script_text=source_text, script=result.script) == []
```

## CLI

```bash
stfx check script.stfx
stfx run script.stfx [--log out.stfxl] [--by-name "Name"] [--json]
stfx verify-log out.stfxl [--script script.stfx]
python -m stfx_lang --help
```

## Grammar

The formal v0.1 grammar and static semantic constraints are documented in `docs/spec/STFX_GRAMMAR.md`.

## Running tests

```bash
pip install --no-build-isolation --no-deps -e . -e lang
pytest -v tests
pytest -v lang/tests
```

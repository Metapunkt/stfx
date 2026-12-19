# stfx-lang

Reference parser, AST, static semantic checker, and `.stfxl` log verifier for **STFX** (Seed To Field Expansion) v0.1.

STFX draws on Moyo Okediji's *Artrithmetic*.

This package implements the front end of Layer 2 of the STFX three-layer architecture (notation and operator spec; reference parser/compiler; kernel as reference engine). It uses only the Python 3.9+ standard library and has zero runtime dependencies. It does not execute or materialise fields.

## Public API

```python
from stfx_lang import (
    parse_script,
    parse_file,
    check_script,
    validate_script,
    normalize_source,
    fingerprint_source,
    parse_log,
    verify_log,
)

script = parse_script(source_text)
validate_script(script)  # raises StfxValidationError on static errors

errors = verify_log(log_text, script_text=source_text, script=script)
assert errors == []
```

## Grammar

The formal v0.1 grammar and static semantic constraints are documented in `docs/spec/STFX_GRAMMAR.md`.

## Running tests

```bash
pip install --no-build-isolation --no-deps -e lang
pytest -v lang/tests
```

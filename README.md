# STFX: Seed To Field Expansion

This repository is the canonical source of STFX. STFX was called **Artrhythmetic** until it was renamed in November 2026.

## Lineage & Acknowledgements

STFX is Ayodele Arigbabu's formalism, developed within his doctoral artistic research at NTNU (Trondheim Academy of Fine Art). Its canon, XNOR-Kronecker expansion with Ìbejì pairing, is his own. It was inspired by, and developed in dialogue with, Moyo Okediji's *Artrithmetic*, whose semiotic notation prompted the work. STFX is not a port or implementation of Okediji's system.

## Canon

The specification is the accompanying white paper to the Forward Remembrance thesis, **Appendix E**, with **E-A, E-B and E-C**: XNOR-Kronecker expansion with Ìbejì pairing.

- **Where code and spec disagree, the spec wins.**
- Test harnesses and archived material are never canon.

## Three layers

1. **Notation and operator spec.** `docs/spec/STFX_GRAMMAR.md` defines the v0.1 `.stfx` script grammar and `.stfxl` log format; `docs/spec/whitepaper_section3_canon_revision.md` holds the canon-aligned §3.1–3.3 rewrite.
2. **Reference compiler/interpreter.** `lang/` (`stfx-lang`) parses, statically checks, and executes `.stfx` scripts via `stfx_core`'s `O(k)` addressing, emits and verifies `.stfxl` hash-chained logs, and provides the `stfx` CLI.
3. **Kernel.** `kernel/` (`stfx-core`) is the reference engine, the expansion that every module imports and never reimplements.

## Scripts and logs

- **Scripts.** A `.stfx` script is a standalone artwork. It declares a seed, its rules, and its fixed closure choices. Scripts use the single `.stfx` extension, with no double extensions.
- **Logs.** Each run writes an append-only log alongside the script with extension `.stfxl` (`<stem>.stfxl`), formatted as JSON Lines. Its genesis entry fingerprints the LF-normalised UTF-8 script source (SHA-256), and every subsequent entry hash-chains to the previous entry.
- **Settings.** Polarity (per-field `mirror F`) and direction (`direction outward`, optional default) are independent settings.

## Layout

```
kernel/           stfx-core: canonical kernel (0/1 + ±1 view, O(k) base-4 addressing)
lang/             stfx-lang: .stfx parser, static checker, O(k) interpreter, .stfxl verifier, stfx CLI
modules/
  mapper/         stfx-mapper: STFX Mapper read-path frame and write-path filter (imports stfx_core)
tests/            Appendix E kernel conformance tests and cross-package integration tests
docs/             design docs, grammar spec (docs/spec/STFX_GRAMMAR.md), cross-check results
archive/          source material, for reference only (not canon)
```

The kernel sits at the top level, and each module has its own folder next to it. The living design doc is `docs/STFX_LANGUAGE_SHAPE.md`.

Non-canonical toy implementations and studies, such as the noughts-and-crosses test harness, live in the companion repo [Metapunkt/stfx-studies](https://github.com/Metapunkt/stfx-studies).

## Quick start

Install all packages into a Python 3.9+ virtual environment:

```bash
python3 -m pip install -e . -e lang -e modules/mapper
python3 -m pip install pytest
```

Run the full test suite and kernel self-test:

```bash
pytest -v tests
pytest -v lang/tests
pytest -v modules/mapper/tests
python3 kernel/kernel.py
```

Use the `stfx` CLI:

```bash
stfx check path/to/script.stfx
stfx run path/to/script.stfx --log path/to/script.stfxl
stfx verify-log path/to/script.stfxl --script path/to/script.stfx
```

## Status (v0.1.0)

- **Kernel (`stfx-core` 0.1.0).** Packaged with `±1` view, `O(k)` base-4 addressing, and Appendix E conformance tests.
- **Language & CLI (`stfx-lang` 0.1.0).** Complete v0.1 parser, static validator, `O(k)` reference interpreter, `.stfxl` log emitter/verifier, and `stfx` CLI.
- **Mapper (`stfx-mapper` 0.1.0).** Read-path frame and write-path filter implemented on top of `stfx-core`.
- **Spec.** `docs/spec/STFX_GRAMMAR.md` (v0.1) and `docs/spec/whitepaper_section3_canon_revision.md`.
- **Licence.** MIT (see `LICENSE`).

## Contributing

- Anyone can open a pull request.
- Nothing merges without @arigbs's approval.

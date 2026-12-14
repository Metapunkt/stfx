# STFX: Seed To Field Expansion

This repository is the canonical source of STFX. STFX was called **Artrhythmetic** until it was renamed in November 2026.

**Credit.** STFX draws on **Moyo Okediji's *Artrithmetic***. Credit Okediji's Artrithmetic wherever STFX appears.

## Canon

The specification is the doctoral white paper, **Appendix E**, with **E-A, E-B and E-C**: XNOR-Kronecker expansion with Ìbejì pairing.

- **Where code and spec disagree, the spec wins.**
- Test harnesses and archived material are never canon.

## Three layers

1. **Notation and operator spec.** This defines what a script means.
2. **Reference compiler/interpreter.** This turns a script into kernel calls.
3. **Kernel.** This is the reference engine, the expansion that every module uses.

## Scripts and logs

- **Scripts.** A `.stfx` script is a standalone artwork. It declares a seed, its rules and its fixed closure choices. Scripts use the single `.stfx` extension, with no double extensions.
- **Logs.** Each run writes an append-only log alongside the script. The log is in JSON Lines (`.jsonl`) and its first entry fingerprints the script. A dedicated `.stfxl` format will be added only if a special need arises.
- **Settings.** Polarity (the original field or its mirror) and direction (outward expansion) are independent settings.

## Layout

```
kernel/           the kernel (reference engine)
modules/
  mapper/         STFX Mapper (imports the kernel, never reimplements it)
harness/          noughts-and-crosses test harness (not canon)
docs/             design docs and spec notes
archive/          source material, for reference only (not canon)
```

The kernel sits at the top level, and each module has its own folder next to it. The living design doc is `docs/STFX_LANGUAGE_SHAPE.md`.

## Status

This repository is at an early stage.

- **Kernel.** The baseline was copied unchanged from Synesyn's `stfx_core/kernel.py`.
- **Spec.** The canon-aligned rewrite of white paper §3.1–3.3 is in `docs/spec/` as documentation. The kernel code has not been changed to match it.
- **Mapper.** The STFX Mapper module has not been started.
- **Pending.** `harness/`, `modules/mapper/` and the other docs come in with the seed pull request (#1).
- **Licence.** Not yet chosen.

## Contributing

- Anyone can open a pull request.
- Nothing merges without Ayodele Arigbabu's go-ahead.

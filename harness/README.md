# harness/ (test harnesses, never canon)

STFX draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

Everything under this folder is a test harness. Test harnesses are never canon. The canon is the doctoral white paper plus Appendices E, E-A, E-B and E-C.

| Folder | What it is |
| --- | --- |
| `noughts-and-crosses/` | A standalone, standard-library-only Python package (`stfx`) that makes the seed, declared rules, field, closure and audited-trace cycle precise in one finite toy domain (noughts and crosses). It does **not** implement XNOR-Kronecker, so it is not the reference engine. It is kept here unmodified from the box copy at `/workspace/stfx/` (same files, byte for byte). |

Do not promote the noughts-and-crosses rules (R1 to R3, X0 to X3), the 5,478 positions or the 255,168 games into the canon.

The package is named `stfx` and lives in its own subfolder so that it does not collide with the kernel package that will live at the repository root. Run its tests from inside its folder: `cd harness/noughts-and-crosses && python -m pytest -q tests` (or `python tests/test_stfx.py`).

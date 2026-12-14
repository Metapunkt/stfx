# kernel/

STFX (Seed To Field Expansion, formerly Artrhythmetic) draws on Moyo Okediji's *Artrithmetic*. Credit it wherever STFX appears.

This folder holds the **kernel**, the reference engine for the canon. The canon is XNOR-Kronecker with Ìbejì pairing, as set out in the doctoral white paper, Appendix E, with E-A, E-B and E-C.

- `kernel.py` is the baseline. It was copied unchanged from Synesyn's `services/synesyn_hub/app/stfx_core/kernel.py` (branch `fix/stfx-ibeji-verification`, commit `65b8062`). The canon-aligned rewrite of §3.1–3.3 is in `docs/spec/` as documentation only. The code has not been changed to match it.
- `harness/noughts-and-crosses/` is a test harness. It is **not** the kernel and not canon.

Nothing is added here without @arigbs's approval (see `docs/REVIEW_POLICY.md`).

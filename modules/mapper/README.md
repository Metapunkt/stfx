# STFX Mapper

STFX (Seed To Field Expansion, formerly Artrhythmetic) draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

**Status: scaffold only. The implementation has not started.** This folder holds no code.

The STFX Mapper is a module beside Tessera and memory. It addresses points in a latent space (or other embedding space) by their STFX address and reads the resulting field of plus and minus labels. It is not STFX itself.

Rules for this module:
- It **consumes the kernel**: it imports the STFX kernel and never reimplements the seed-to-field expansion.
- It is generic and framework-independent.
- It counts as canon only after it passes the conformance checks against Appendix E (see `../../docs/REVIEW_POLICY.md`).
- Parts that go beyond the white paper are labelled as extensions.

Related documents:
- `../../docs/USES.md` (possible uses, not tested)
- `../../docs/BEST_DESCRIPTIONS.md`
- `../../docs/CROSS_CHECK_RESULTS.md` (what the scratch cross-checks found)

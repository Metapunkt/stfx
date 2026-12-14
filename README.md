# STFX: Seed To Field Expansion

> **Credit.** STFX draws on **Moyo Okediji's *Artrithmetic***. Okediji's *Artrithmetic* must be credited wherever STFX appears: in READMEs, documents, module descriptions, talks and release notes. STFX was formerly called Artrhythmetic.

This repository is the **canonical source of STFX**.

**Status: seed pending review.** Almost everything here was added in one seed pull request for Ayodele Arigbabu's review. The reference engine (the kernel) is **not in this repository yet**; see below.

## Architecture: three layers

1. **Notation and operator spec.** The written definition of the notation and of the operator: XNOR-Kronecker with Ìbejì pairing. This is the canon, and it lives in the doctoral white paper.
2. **Reference compiler/interpreter.** A reference implementation that reads the notation and produces fields. *Not started in this repository.*
3. **Kernel as the reference engine.** The engine that expands a seed into a field, which everything else imports. `kernel/` is reserved for it and holds only a placeholder. An XNOR-Kronecker kernel exists as product code inside Synesyn; it has not been copied here.

Modules, such as the STFX Mapper in `modules/mapper/`, import the kernel and never reimplement it. STFX is the kernel; a module is one thing built on it.

## Spec reference (canon)

The canon is the **doctoral white paper plus Appendix E and its parts E-A, E-B and E-C**: XNOR-Kronecker with Ìbejì pairing. The notation is semiotic, visual computation, not arithmetic (Okediji's framing). If code and canon disagree, the canon wins.

**Test harnesses are not canon.** That includes the noughts-and-crosses package in `harness/`, the cross-check runs in `docs/CROSS_CHECK_RESULTS.md` and the verification script in the archive.

## Layout

| Path | What it is |
| --- | --- |
| `kernel/` | Placeholder for the kernel. No code yet. |
| `modules/mapper/` | STFX Mapper: scaffold and README only. |
| `harness/noughts-and-crosses/` | A test harness of the seed, rules, field, closure and trace cycle. Not canon, not XNOR-Kronecker. |
| `docs/` | Language shape, review policy, uses, best descriptions and cross-check results. |
| `archive/` | White paper source, handoff dossier and errata. Reference, not canon. |

## Contributing

Anyone can open a pull request, and nothing merges without Ayodele's go-ahead. See `CONTRIBUTING.md` and `docs/REVIEW_POLICY.md`.

## License

**To be decided by Ayodele.** There is deliberately no LICENSE file yet, so no license is granted for now.

# Cross-check results (scratch, 14 Dec 2026)

STFX draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

**Status: extension evidence, not canon.** These are scratch runs of the latent map module's addressing arithmetic, made outside this repository. The test scripts, cached latents, model weights and arrays are **not** in this repository. Only the two results write-ups are kept, as unmodified copies in `docs/results/`:
- `results/results_v3.md` (SD1.5 VAE latents, the v3 scenario)
- `results/results_v3_gpt2.md` (GPT-2 token embeddings, plus an optional second image encoder, sdxl-vae)

This summary is built from those two files only.

## What was run

All three sources ran the same exact checks against an exact-rational oracle: X1 to X5 (addressing, count nesting, mirrored addresses, Kronecker array against product along the address, bit-for-bit repeatability) and P1 to P6 (permutation, antipode rule, seed complement, symmetry operations, V1 against V2/V3 via E5, the Ìbejì law, depth refinement), plus a Gaussian control. All use the same **six seeds**: A, B, V2, V3, G3 and G3C.

| Source | Data | Points | Run |
| --- | --- | --- | --- |
| SD1.5 VAE latents | 20 images, 4-D posterior mean | 81,920 | v3 (`results_v3.md`) |
| GPT-2 small token embeddings (`wte`) | 50,257 tokens × 768-D | 50,257 | v3 stress (`results_v3_gpt2.md`) |
| stabilityai/sdxl-vae encoder | the same 20 images, 4-D | 81,920 | v3 stress, optional second encoder (`results_v3_gpt2.md`) |

A fourth run, stabilityai/sd-vae-ft-mse, was **discarded**: it fine-tunes only the decoder, so its encoder latents are bitwise identical to SD1.5 and it is not a different source.

## Results

| Source | Checks that passed with 0 mismatches | Not passed / not applicable | PCA loss (flattening to 2-D, declared, not a result) |
| --- | --- | --- | --- |
| SD1.5 (v3) | 14: X1 to X5, X6b, P1, P1b, P2 to P6 and the Gaussian control | **X6: one sub-identity fails as written** (see below); the report's overall verdict is "FAIL as written" | about 21.8% (fitA) and 24.2% (fitB), training halves |
| GPT-2 wte | 13: X1 to X5, P1, P1b, P2 to P6 and the Gaussian control | X6, X6b and the render are **not applicable** (a 768-D embedding table has no 64×64 spatial layout) | **72.0%** (both fits): two components keep only about 28% |
| sdxl-vae | 13: the same 13 | X6, X6b and the render were **not repeated** | about 25.3% (fitA) and 26.4% (fitB) on the training halves; 27.2% and 26.0% held out |

On GPT-2 and sdxl-vae the report states: "Every X1–X5 and P1–P6 criterion holds exactly" and "None on GPT-2 or on the second encoder (sdxl-vae)" under Failures.

## The claim "GPT-2 token embeddings and SDXL encoder, zero mismatches across six cases": what the files say

- **Zero mismatches: true for every exact check that was run on all three sources.** Every X1 to X5 and P1 to P6 criterion and the Gaussian control hold with 0 mismatches on SD1.5, GPT-2 and sdxl-vae.
- **"Six cases": not what the files say.** The files do not describe six cases. The number six is the **six seeds** (A, B, V2, V3, G3, G3C) that every check is run over. The checks themselves are X1 to X5, P1 to P6 (with P1b) and the Gaussian control, 13 results per source (14 on SD1.5 with X6b).
- **Not every source ran everything.** X6, X6b and the F/−F render ran only on SD1.5. They are N/A on GPT-2 and were not repeated on sdxl-vae.
- **SD1.5 has one failure as written** (X6, below). It is a wording error in the scenario text, not a failure of the implementation.
- The sources are SD1.5 latents, GPT-2 token embeddings and the sdxl-vae encoder. The "SDXL encoder" run is the optional second encoder inside the GPT-2 stress test.

## X6: a known wording error

The X6 sub-check "blend(F; 1, 0) = z_A" is a wording error in the scenario text. The blend is defined as α·z_A + β·z_B where F = +1 and β·z_A + α·z_B where F = −1. At (α, β) = (1, 0) it therefore gives **z_A where F = +1 and z_B where F = −1**, not z_A everywhere. As written, 163,840 of 327,680 values differ, exactly the positions where F = −1. The criterion was not changed in the run. The corrected statement holds bitwise: 0 mismatches against z_A where F = +1, and 0 against z_B where F = −1. The other four X6 identities pass bitwise, and X6b (a tolerance check, not exact) passes 16/16 within 3 SE. The scenario text must be corrected before it is used again.

## Limits

- Exactness is a property of the addressing arithmetic, so it holds for any finite data. The data-dependent figures (occupancy, boundary hits, R, PCA loss) say nothing about whether a map means anything.
- A map from a 2-D projection of a high-dimensional space discards most of it: 72% on GPT-2.
- These are cross-checks of an extension. The conformance checks against Appendix E are still required before a module counts as canon (see `REVIEW_POLICY.md`).

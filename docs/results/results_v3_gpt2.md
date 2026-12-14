# STFX latent map v3 stress test: GPT-2 token embeddings

Run 14 Dec 2026, Europe/Oslo (UTC+1). Spec: v3 scenario (SHA-256 3957f6cbd406dd12…), same checks and exact-equality criteria; X6, X6b and the render are N/A. STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*. All numbers are read from run_1/results.json in each source folder; run_2 is the independent repeat for X5.

**Source.** GPT-2 small wte (openai-community/gpt2, model.safetensors, MIT): 50,257 tokens × 768. Split by alternating token ID (fitA trained on even IDs, fitB on odd IDs). PCA uncentred, top two components, so z and −z stay opposites. Gaussian control: 50,257 × 768 N(0, I) points (PCA on the first half). Same six seeds (A, B, V2, V3, G3, G3C) and depths d0–d2 (4×4, 16×16, 64×64) as v3. Only the data loading differs from run_v3.py (run_v3_stress.py is otherwise identical; the v3 module is unchanged).

**Result on GPT-2: PASS.** Every X1–X5 and P1–P6 criterion holds exactly. X6, X6b and the render are **N/A**: they act on the 64×64 spatial latent grid (the write path masks latent positions i, j). A 768-D embedding table has no spatial layout, so there is nothing for a 64×64 mask to address.

## Comparison table

| Case | SD1.5 Stochastic Dreams (81,920 points, 4-D) | GPT-2 wte (50,257 points, 768-D) | Differences |
|---|---|---|---|
| X1: Address vs exact-rational oracle, d0–d2 | PASS: 0 index and 0 digit mismatches over 737,280 point-depth addresses | PASS: 0 index and 0 digit mismatches over 452,313 point-depth addresses | Same verdict. Only the point count differs (81,920 vs 50,257). |
| X2: Count nesting, ID-set unions, prefix | PASS: parent count mismatches 0, ID-set mismatches 0, prefix mismatches 0; occupied parents (fitA) 13/16 and 113/256 | PASS: parent count mismatches 0, ID-set mismatches 0, prefix mismatches 0; occupied parents (fitA) 4/16 and 23/256 | Same verdict. Occupied parents differ (data-dependent). |
| X3: z/−z mirrored addresses, flip of F = −1 points | PASS: u(−z) bitwise mismatches 0; mirror mismatches 0, boundary hits 0, unexplained 0; flip mismatches 0 of 416,392 flipped points | PASS: u(−z) bitwise mismatches 0; mirror mismatches 0, boundary hits 0, unexplained 0; flip mismatches 0 of 207,589 flipped points | Same verdict. Flip counts differ with the data. |
| X4: Kronecker array vs product along address; XNOR form | PASS: 0 mismatches (6 × 4,368 cells), 0 (6 × 2,000 cells at k = 4), 0 XNOR-form | PASS: 0 mismatches (6 × 4,368 cells), 0 (6 × 2,000 cells at k = 4), 0 XNOR-form | Identical: seed- and depth-only checks, no data. |
| X5: Bit-for-bit repeatability (2 processes) | PASS: 264/264 hashed outputs identical; SVD recompute bitwise equal: True | PASS: 259/259 hashed outputs identical; SVD recompute bitwise equal: True | Same verdict. |
| P1: Row / column permutation | PASS: field mismatches 0, point mismatches 0 | PASS: field mismatches 0, point mismatches 0 | Same verdict, 0 mismatches. |
| P1b: Antipode rule A vs B | PASS: A share 1.0/1.0/1.0; B 0.5/0.5/0.5 (k = 1/2/3) | PASS: A share 1.0/1.0/1.0; B 0.5/0.5/0.5 (k = 1/2/3) | Identical: seed-only. |
| P2: Complement of the seed | PASS: field mismatches 0, selection mismatches 0 | PASS: field mismatches 0, selection mismatches 0 | Same verdict, 0 mismatches. |
| P3: Transpose, rotations, flips | PASS: field mismatches 0, index-oracle mismatches 0, re-address mismatches 0 (excluded boundary points 0) | PASS: field mismatches 0, index-oracle mismatches 0, re-address mismatches 0 (excluded boundary points 0) | Same verdict, 0 mismatches. |
| P4: V1 vs V2/V3 (E5) | PASS: E5 field mismatches k = 1–4 [0, 0, 0, 0], point mismatches 0; d = 3 distinct rows V1/V2/V3 32/146/146 | PASS: E5 field mismatches k = 1–4 [0, 0, 0, 0], point mismatches 0; d = 3 distinct rows V1/V2/V3 32/146/146 | Same verdict. |
| P5: Complement-closed vs not (Ìbejì law) | PASS: d = 3 (rows/paired/density): V1 32/32/0.5, V2 146/130/0.501953125, G3 256/0/0.53125, G3C 32/32; columns V1 16, G3C 31; twin flips A/B/G3C 2000/2000/2000 of 2000, G3 0 | PASS: d = 3 (rows/paired/density): V1 32/32/0.5, V2 146/130/0.501953125, G3 256/0/0.53125, G3C 32/32; columns V1 16, G3C 31; twin flips A/B/G3C 2000/2000/2000 of 2000, G3 0 | Identical: seed-only canon values. |
| P6: Depth refinement | PASS: field mismatches 0, selection-union mismatching parents 0 of 638 parents | PASS: field mismatches 0, selection-union mismatching parents 0 of 300 parents | Same verdict; parents checked differ with occupancy. |
| G: Gaussian control (same checks) | PASS: all mismatches 0; populated cells [8, 64, 725] | PASS: all mismatches 0; populated cells [12, 84, 824] | Same verdict. Gaussian in 768-D vs 4-D: populated cells differ. |
| X6, X6b, render | X6: four of five identities pass bitwise; blend(F; 1, 0) = z_A fails as written (scenario-text error). X6b pass | N/A | Write path needs the 64×64 spatial latent. |

## Declared PCA loss (the flattening step)

Share of ‖z‖² kept by the top two uncentred components; loss = 1 − kept. **On GPT-2 the flattening discards most of the table: two components keep 28.0% (fitA) and 28.0% (fitB) of the training half's second moment, so the loss is 72.0% and 72.0%.** This is a declared property of the flattening, not a result. Everything checked here is exact given the flattened (u₁, u₂) coordinates.

| Fit | Kept (train) | Loss (train) | Kept (held-out half) | Loss (held-out) | Kept (all tokens) | Loss (all) |
|---|---|---|---|---|---|---|
| fitA | 0.279628 | 0.720372 | 0.279496 | 0.720504 | 0.279562 | 0.720438 |
| fitB | 0.279622 | 0.720378 | 0.279501 | 0.720499 | 0.279561 | 0.720439 |
| gauss | 0.003583 | 0.996417 | 0.002586 | 0.997414 | 0.003084 | 0.996916 |

For reference, the SD1.5 images (4-D) lose 0.218282 (fitA) and 0.241645 (fitB) on the training halves. The gauss row is a 768-D N(0, I) control, whose loss is also large because its variance is spread evenly.

## Occupied cells, boundary hits and R

| Source / fit | R | max abs(u) | Occupied d0 (of 16) | d1 (of 256) | d2 (of 4,096) | Boundary hits d0 / d1 / d2 |
|---|---|---|---|---|---|---|
| SD1.5 fitA | 32 | 31.7929 | 13 | 113 | 1114 | 0 / 0 / 0 |
| SD1.5 fitB | 32 | 30.2677 | 13 | 108 | 1118 | 0 / 0 / 0 |
| SD1.5 gauss | 8 | 4.3745 | 8 | 64 | 725 | 0 / 0 / 0 |
| GPT-2 fitA | 4 | 3.4305 | 4 | 23 | 196 | 0 / 0 / 0 |
| GPT-2 fitB | 4 | 3.4300 | 4 | 23 | 196 | 0 / 0 / 0 |
| GPT-2 gauss | 8 | 5.4117 | 12 | 84 | 824 | 0 / 0 / 0 |

## Optional second image source: stabilityai/sdxl-vae encoder

Same 20 images and preparation, encoded with stabilityai/sdxl-vae (MIT; posterior mean; its latents differ from SD1.5: mean abs difference 7.95, mean square 68.7 against 26.2). The same X1–X5 and P1–P6 ran (4-D, 81,920 points); X6 and the render were not repeated. A first attempt with stabilityai/sd-vae-ft-mse was discarded: it fine-tunes only the decoder, so its encoder latents are bitwise identical to SD1.5 (checked, max abs difference 0.0) and it is not a different source. Its run is kept in vaemse/ for the record.

| Case | Result | Key numbers |
|---|---|---|
| X1 | PASS | 0 index and 0 digit mismatches over 737,280 point-depth addresses |
| X2 | PASS | parent count mismatches 0, ID-set mismatches 0, prefix mismatches 0; occupied parents (fitA) 5/16 and 42/256 |
| X3 | PASS | u(−z) bitwise mismatches 0; mirror mismatches 0, boundary hits 0, unexplained 0; flip mismatches 0 of 414,828 flipped points |
| X4 | PASS | 0 mismatches (6 × 4,368 cells), 0 (6 × 2,000 cells at k = 4), 0 XNOR-form |
| X5 | PASS | 259/259 hashed outputs identical; SVD recompute bitwise equal: True |
| P1 | PASS | field mismatches 0, point mismatches 0 |
| P1b | PASS | A share 1.0/1.0/1.0; B 0.5/0.5/0.5 (k = 1/2/3) |
| P2 | PASS | field mismatches 0, selection mismatches 0 |
| P3 | PASS | field mismatches 0, index-oracle mismatches 0, re-address mismatches 0 (excluded boundary points 0) |
| P4 | PASS | E5 field mismatches k = 1–4 [0, 0, 0, 0], point mismatches 0; d = 3 distinct rows V1/V2/V3 32/146/146 |
| P5 | PASS | d = 3 (rows/paired/density): V1 32/32/0.5, V2 146/130/0.501953125, G3 256/0/0.53125, G3C 32/32; columns V1 16, G3C 31; twin flips A/B/G3C 2000/2000/2000 of 2000, G3 0 |
| P6 | PASS | field mismatches 0, selection-union mismatching parents 0 of 332 parents |
| G | PASS | all mismatches 0; populated cells [8, 64, 725] |

| Fit | Loss (train) | Loss (held-out) | R | Occupied d0 / d1 / d2 | Boundary hits d0 / d1 / d2 |
|---|---|---|---|---|---|
| fitA | 0.252525 | 0.271976 | 64 | 5 / 42 / 477 | 0 / 0 / 0 |
| fitB | 0.264254 | 0.260496 | 64 | 5 / 42 / 483 | 0 / 0 / 0 |
| gauss | 0.495843 | 0.499271 | 8 | 8 / 64 / 725 | 0 / 0 / 0 |

## Failures

- None on GPT-2 or on the second encoder (sdxl-vae).

## What generalizing means here

Exactness is a property of the addressing arithmetic, so it holds for any finite data; the Gaussian control already pointed that way and this run confirms it on a non-image source. What differs between sources are the data-dependent figures: occupancy, boundary-hit counts, R and the PCA loss. They say nothing about whether the map means anything.

## Deviations and notes

- Only the data loading was adapted (alternating token IDs instead of alternating images; wte instead of VAE latents; the Gaussian control matches the data's shape). Seeds, depths, oracle and criteria are as in run_v3.py. The X2 total-points assertion changed from a fixed 81,920 to the source's point count. The v3 module and outputs are untouched.
- R is a power of two chosen per fit from the largest abs(u) over all points, as in v3.
- The second encoder (sdxl-vae) reuses the v1 crop and resize; its latents are cached in sdxlvae/latents_sdxlvae.npy. The vaemse/ folder holds the discarded sd-vae-ft-mse run (identical encoder to SD1.5).
- No data-derived seed, random-seed contest, X6, X6b or render in this stress test.
- Runtime: GPT-2 run 1 13.4 s, run 2 13.0 s; sdxl-vae run 1 50.4 s (includes model load/download and encoding), run 2 40.9 s. GPT-2 model.safetensors fetched in 8.6 s. No new installs.

## Files

/workspace/latent-map-test/v3_gpt2/: run_v3_stress.py, make_results_v3_gpt2.py, results_v3_gpt2.md, run_1/, run_2/, components_*.npy, sdxlvae/ (the same for the second encoder) and vaemse/ (discarded duplicate-encoder run).

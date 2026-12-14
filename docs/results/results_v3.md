# STFX latent map v3: results (exact, programmable addressing)

Run 14 Dec 2026, Europe/Oslo (UTC+1). Spec: /workspace/stfx-notes/LATENT_MAP_TEST_SCENARIO_v3.md (SHA-256 3957f6cbd406dd12…), run exactly as written. STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*. Every figure is read from run_1/results.json; run_2 is the independent repeat for X5.

Seeds: A (Ogbè, Ìwòrì, Òdí, Ọ̀yẹ̀kú), B (V1 published order), V2, V3, G3 (the Group III-only seed) and G3C. No data-derived seed (v3 has none). Data: the cached latents_D1.npy (01–10, 13–22; SD1.5 VAE posterior mean), alternating split, PCA fitted without recentring on the training half, both directions (fitA = trained on 01, 03, …; fitB on 02, 04, …). All 81,920 points are addressed under each fit. Gaussian control = 81,920 N(0, I₄) points, PCA fitted on the first 40,960. R is a power of two: fitA R=32 (max |u| 31.793), fitB R=32 (max |u| 30.268), gauss R=8 (max |u| 4.375).

**Overall: FAIL as written.** Every X and P criterion holds exactly except one sub-identity of X6 (blend(F; 1, 0) = z_A over all positions). The cause is a wrong prediction in the scenario text, not the implementation; see Failures.

## Summary table

| ID | What is tested | Result | Key numbers |
|---|---|---|---|
| X1 | Address vs exact-rational oracle, d0–d2 | PASS | fitA: d0 0/81,920, d1 0/81,920, d2 0/81,920 index mismatches, 0 digit mismatches; fitB: d0 0/81,920, d1 0/81,920, d2 0/81,920 index mismatches, 0 digit mismatches; gauss: d0 0/81,920, d1 0/81,920, d2 0/81,920 index mismatches, 0 digit mismatches |
| X2 | Count nesting, ID-set unions, prefix | PASS | fitA: d0→d1 0/16 parents mismatched (occupied 13), d1→d2 0/256 (occupied 113); ID-set mismatches 0+0; prefix mismatches 0; points per depth 81,920; fitB: d0→d1 0/16 parents mismatched (occupied 13), d1→d2 0/256 (occupied 108); ID-set mismatches 0+0; prefix mismatches 0; points per depth 81,920; gauss: d0→d1 0/16 parents mismatched (occupied 8), d1→d2 0/256 (occupied 64); ID-set mismatches 0+0; prefix mismatches 0; points per depth 81,920 |
| X3 | u(−z) = −u(z) bitwise; mirrored addresses; flip of F = −1 points | PASS | fitA: bitwise u mismatches 0; mirror mismatches [0, 0, 0], boundary hits [0, 0, 0], unexplained [0, 0, 0]; flip mismatches [0, 0, 0] of [29642, 60524, 41815] flipped points; fitB: bitwise u mismatches 0; mirror mismatches [0, 0, 0], boundary hits [0, 0, 0], unexplained [0, 0, 0]; flip mismatches [0, 0, 0] of [35491, 60490, 41224] flipped points; gauss: bitwise u mismatches 0; mirror mismatches [0, 0, 0], boundary hits [0, 0, 0], unexplained [0, 0, 0]; flip mismatches [0, 0, 0] of [40930, 65278, 40998] flipped points |
| X4 | Kronecker array vs product along address; XNOR bit form | PASS | 6 seeds × 4,368 cells (k = 1–3) mismatches 0; 6 × 2,000 random cells at k = 4 mismatches 0; XNOR-form mismatches k = 1–4: 0 |
| X5 | Bit-for-bit repeatability, two processes | PASS | 264/264 hashed outputs identical (addresses, field arrays, sign vectors, selection indices, mask, masked latents, PCA components, PNG, checks JSON); differing: 0; SVD recompute bitwise equal to stored components: {'fitA': True, 'fitB': True, 'gauss': True}; decoder run twice in one process bitwise equal: True |
| X6 | Write-path identities (A, d2, 20 noise latents) | FAIL | z′(−F) = −z′(F): 0 bitwise mismatches; F⊙(F⊙z) = z: 0; abs(z′) multiset: 0; blend(−F; α, β) = blend(F; β, α): 0; **blend(F; 1, 0) = z_A: 163,840 of 327,680 values differ (FAIL as written)** |
| X6b | Blend variance, tolerance check (not exact) | PASS | 16/16 statistics within 3 SE (largest ratio 0.62); pooled variance 0.99828, mean 0.00003; KS p = 0.546 |
| P1 | Row / column permutation | PASS | Field mismatches (k = 1–4): A_to_B_rows_0301_2 0; V2_swap_rows_1_2 0; V2_swap_cols_0_3 0; A→B seed equals B: True; point mismatches over 3 contexts × 3 depths: 0 |
| P1b | Antipode rule A vs B | PASS | Cell share obeying F(antipode) = (−1)ᵏ F: A k1 1.0, k2 1.0, k3 1.0; B k1 0.5, k2 0.5, k3 0.5 (B recorded, not predicted) |
| P2 | Complement of the seed | PASS | F(−S) = (−1)ᵏ F(S): mismatches 0 cells over 3 seeds × k = 1–4; selection-set mismatches 0 points (sets swap at k = 1, 3; identical at k = 2) |
| P3 | Transpose, rot90/180/270, flips | PASS | Field mismatches 0 cells (3 seeds × 6 ops × k = 1–4); point mismatches: index oracle 0, coordinate re-address 0 (boundary-excluded points in re-address: 0 across all comparisons) |
| P4 | V1 vs V2/V3, E5 | PASS | S₃ = −S₂[P][:,Q] (P = 2,3,0,1; Q = 2,0,3,1): True; field mismatches k = 1–4: [0, 0, 0, 0]; point mismatches 0; d = 3 distinct rows V1/V2/V3 = 32/146/146; V2∩V3 row-set size 0; V1∩V2 0 |
| P5 | Complement-closed vs not (Ìbejì law), d = 3 | PASS | B: 32 rows, 32 paired, density 0.5; V2: 146 rows, 130 paired, density 0.501953125; V3: 146 rows, 130 paired, density 0.501953125; G3: 256 rows, 0 paired, density 0.53125; G3C: 32 rows, 32 paired, density 0.5; distinct columns V1 16, G3C 31; whole-row negation by twin flip: A 2000/2000, B 2000/2000, G3C 2000/2000; G3: 0/6000 single-digit flips |
| P6 | Depth refinement | PASS | Field: F_{k+1} = F_k⊗S = S⊗F_k and child +1 counts, mismatches 0 over 6 seeds × k = 1–3; selection-union mismatching parents 0 over 638 parent cells |
| G | Gaussian control: X1–X3 and all point-level P cases on N(0, I₄) | PASS | All mismatch counts 0; populated cells per depth [8, 64, 725] (D1 under fitA: [13, 113, 1114]) |
| H7 | F / −F render | no metric | /workspace/latent-map-test/v3/render_pair_F_minusF_v3.png (left F, right −F), noise latent 0 decoded with the SD1.5 VAE decoder |

## Declared PCA loss (the flattening step; not a result)

Share of ‖z‖² kept by the top two uncentred components; loss = 1 − kept.

| Fit | Fitted on | Kept (train) | Loss (train) | Kept (held-out half) | Loss (held-out) | Kept (all 20) |
|---|---|---|---|---|---|---|
| fitA | images 01, 03, … (40,960 points) | 0.781718 | 0.218282 | 0.757473 | 0.242527 | 0.769826 |
| fitB | images 02, 04, … (40,960 points) | 0.758355 | 0.241645 | 0.780776 | 0.219224 | 0.769778 |
| gauss | first 40,960 Gaussian points | 0.504157 | 0.495843 | 0.500729 | 0.499271 | 0.502443 |

## Failures and their cause

- **X6, blend(F; 1, 0) = z_A: FAIL as written** (163,840 of 327,680 values differ, exactly the positions where F = −1). **Cause: the prediction, not the implementation.** The spec defines the blend as α·z_A + β·z_B where F = +1 and β·z_A + α·z_B where F = −1. At (α, β) = (1, 0) the second form is z_B, so the blend equals z_A only where F = +1 and z_B where F = −1. The criterion was not changed. For the record, the corrected statement holds bitwise: mismatches where F = +1 against z_A: 0; where F = −1 against z_B: 0. The scenario text should be corrected before it is used again.
- No other check failed. Nothing was repaired or re-tuned after running.

## Deviations and notes

- No data-derived seed was run. v3 has none; the spoken brief mentioned one and it was left out.
- The Gaussian control fits its own uncentred PCA on its first 40,960 points and addresses all 81,920. It runs X1–X3 and the point-level P1–P4 and P6 cases, as in the real-data contexts.
- R is the power of two strictly above the largest |u| over all 81,920 points of each fit (no clamping, no leakage concern, as no prediction is made). It is 32 for both real fits; the largest |u| is 31.79 (fitA) and 30.27 (fitB), so the square is used less fully than in v1.
- X5 compares everything downstream of the cached latents and of the stored PCA components. Run 1 stored the components; run 2 loaded them and also recomputed the SVD, which matched bitwise in all three fits. The encoder was not re-run: the cached v1 latents were used, as specified. The decoder was run twice in each process.
- X1 oracle: Python Fraction arithmetic on the stored float64 coordinates (digits by repeated ×4 and floor), for all 81,920 points × 2 coordinates × 3 digits per context.
- P1 uses seed A for the A→B case and V2 for the row and column swaps (the swaps are asymmetric there). P2 and P3 use A, V2 and G3. P3 point checks include the scenario's coordinate re-addressing (swap, −z, and the 90° maps), with boundary points excluded and counted.
- P5 twin-flip: whole-row negation tested on 2,000 random rows at k = 3 (random digit level). For G3 all three alternative digits were tried at each tested row and level (6,000 flips).
- P1b: the B fractions (0.5) are recorded values; only 'below 1.0' was the prediction.
- Noise for X6 and the render: the cached v1 noise_D2.npy (20 N(0, I) latents from fixed generators), as in v1. The decoder receives z / 0.18215, as in v1.
- Blend: α = 0.6, β = 0.8, z_B = the next noise latent (mod 20), as in v1/v2.

## Runtime and installs

- run_v3.py: run 1 21.5 s, run 2 18.9 s on 8 CPU cores (stages in run_1/results.json). No new installs; the v1 venv and cached VAE were reused.

## Files

/workspace/latent-map-test/v3/: run_v3.py, make_results_v3.py, results_v3.md, render_pair_F_minusF_v3.png, run_1/ and run_2/ (results.json, hashes.json, PNG), components_*.npy.

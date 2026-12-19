# Inward lineage (read-only)

Status: implemented in `stfx_core`as `lineage_at_address`/ `lineage_at`. `direction inward`in `.stfx`stays **reserved**.

## What it is

At depth `d`a field cell has an address of `k = d + 1`digit pairs `(r_0, c_0), ..., (r_d, c_d)`, outermost first (the same convention as `cell_at_address`). Each pair names one seed entry `s_t = S[r_t, c_t]`. In the ±1 view the cell is exactly

    F[i, j] = s_0 · s_1 · … · s_d

Lineage returns that chain, one entry per level, in O(k) time without materialising the field. It is the first candidate for "inward" depth: reading what a cell already carries from the levels that built it. It is read-only and adds no operation to the algebra.

## Why polarity and direction are orthogonal

Mirroring negates the seed, `S → -S`(bit complement). Every lineage entry flips sign, but the address, and so every `(r_t, c_t)`on the chain, is unchanged:

    (-S)^{⊗(d+1)} = (-1)^{d+1} · S^{⊗(d+1)}

The mirrored field is the exact complement when `d + 1`is odd and identical when it is even. Polarity acts only on values; lineage (direction through the levels) acts only on positions. Neither can express the other. `tests/test_lineage.py`checks both facts and agreement with `stfx_mapper.read_path.lineage`.

## Parked

- **`direction inward`in `.stfx`:** reserved. No syntax or interpreter change here.
- **Seed recovery:** finding the seed and depth that best generate a given pattern (nearest Kronecker factorisation). Established mathematics exists; none of it is applied in STFX yet.
- **Closure Mapping:** a possible parallel, noted for later. Nothing here depends on it.

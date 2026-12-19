# STFX Mapper (`stfx-mapper`)

STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*. This credit stays wherever STFX appears.

The STFX Mapper is a standalone, framework-independent module beside Tessera and memory. It provides:

- **Read path (frame):** pluggable 2D projections (PCA, user-chosen axes), unit-square fitting, base-4 hierarchical addressing, exact occupancy roll-ups, Ìbejì row-twin and spatial-antipode lookups, signed readings with odd/even breakdown, inward lineage traces, residuals against field predictions, and canonical SHA-256 JSON traces.
- **Write path (filter):** `±1` spatial masks from STFX fields (exact native sizes plus declared `block_repeat` / `pool_sign` resampling), `flip` / `blend` (`α² + β² = 1`) / `gate` latent operations (spatial-grid default across all channels, with optional per-channel `(C, H, W)` masks), Ìbejì `twin_pair` (`m` vs `-m`), and `region_mask` to bridge read-path addresses to write-path grids.

## Rules & Dependencies

- **Consumes the kernel:** imports `stfx_core` (`cell_at_address`, `expand_seed_matrix`, `seed_complement_closed`, `bits_to_pm1`, `pm1_to_bits`, `address_to_index`, `IFA_ODU`) and never reimplements seed-to-field expansion.
- **Framework-independent:** depends only on `numpy`, `stfx-core`, and the Python standard library.
- **Polarity is not direction:** mirror/negation/complement (polarity) is independent of outward expansion versus inward lineage reading.

## Canon vs. Extension

| Layer | Status | What lives here |
| --- | --- | --- |
| Seed-to-field expansion, `O(k)` addressing, Ìbejì complement-closure, Odù lexicon | **[canon]** | Delegated directly to `stfx_core` (`field_cell`, `field_block`, `seed_from_odu`, `seed_check`). |
| Occupancy roll-up, row-twin digit flips, seed symmetries (E5), `rot180(S) = ±S` antipode rule | **[derived]** | `occupancy`, `twin_cells` (row twins & antipode rule), `seed_transform`. |
| Projections, unit-square fitting, anchor/map-derived seeds, signed readings, lineage, residuals, traces, write-path masks & filters | **[extension]** | `PCAProjection`, `AxesProjection`, `fit_to_square`, `address_points`, `seed_from_anchors`, `seed_from_map`, `signed_reading`, `lineage`, `residual`, `map_trace`, `mask_from_field`, `apply_mask`, `twin_pair`, `region_mask`. |

## Quick Usage

```python
import numpy as np
from stfx_mapper import (
    PCAProjection,
    address_points,
    apply_mask,
    fit_to_square,
    mask_from_field,
    occupancy,
    seed_check,
    seed_from_odu,
    twin_pair,
)

# 1. Seed in antipodal V1 order (Ogbe, Iwori, Odi, Oyeku)
seed = seed_from_odu(["Ogbe", "Iwori", "Odi", "Oyeku"])
report = seed_check(seed)
assert report.complement_closed and report.rot180_equals_neg

# 2. Read path: project latent samples -> unit square -> base-4 addresses
rng = np.random.default_rng(0)
samples = rng.standard_normal((1024, 8))
proj = PCAProjection(center=False).project(samples)
sq = fit_to_square(proj.xy, symmetric=True)
row_addrs, col_addrs = address_points(sq.uv, depth=2)
counts_l2 = occupancy(row_addrs, col_addrs, level=2)

# 3. Write path: 64x64 depth-2 field mask applied to a (4, 64, 64) noise latent
mask_res = mask_from_field(seed, depth=2)
noise = rng.standard_normal((4, 64, 64))
pos, neg = twin_pair(noise, mask_res.mask, mode="flip")
```

## Running Tests

From the repository root (in a virtualenv with `stfx-core`, `stfx-mapper`, and `pytest` installed):

```bash
pip install --no-build-isolation --no-deps -e . -e modules/mapper
pytest -q tests
pytest -v modules/mapper/tests
```

## Related Documents

- `../../docs/USES.md` (possible uses, not tested)
- `../../docs/BEST_DESCRIPTIONS.md`
- `../../docs/CROSS_CHECK_RESULTS.md` (scratch cross-checks X1–X6b, P1–P6)
- `../../docs/REVIEW_POLICY.md`

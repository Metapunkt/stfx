# kernel/

STFX (Seed To Field Expansion, formerly Artrhythmetic) draws on Moyo Okediji's *Artrithmetic*. Credit it wherever STFX appears.

This folder holds the **kernel**, the reference engine for the canon. The canon is XNOR-Kronecker with Ìbejì pairing, as set out in the doctoral white paper, Appendix E, with E-A, E-B and E-C.

- `kernel.py` is the baseline. It was originally copied unchanged from Synesyn's `services/synesyn_hub/app/stfx_core/kernel.py` (branch `fix/stfx-ibeji-verification`, commit `65b8062`). The canon-aligned rewrite of §3.1–3.3 is in `docs/spec/` as documentation only.
- The noughts-and-crosses test harness now lives in [Metapunkt/stfx-studies](https://github.com/Metapunkt/stfx-studies). It is **not** the kernel and not canon.

Nothing is added here without @arigbs's approval (see `docs/REVIEW_POLICY.md`).

## Package: `stfx-core`

The root `pyproject.toml` exposes this folder as the Python package `stfx_core` (MIT licence).

```bash
python3 -m pip install -e ".[test]"
python3 -c "import stfx_core; print(stfx_core.__version__)"
python3 kernel/kernel.py   # known-answer self-test
pytest -v                  # Appendix E conformance tests (tests/)
```

```python
from stfx_core import expand_seed_matrix, cell_at, row_at
from stfx_core.kernel import CDCPState
```

### ±1 view and O(k) base-4 addressing (added)

0/1 stays the default everywhere. The ±1 view maps 0 → −1, 1 → +1; in it the operator is the ordinary Kronecker product, so a cell at depth d is the product of k = d + 1 seed entries, one per base-s digit (most significant digit = outermost factor).

- `bits_to_pm1(arr)`, `pm1_to_bits(arr)`
- `index_to_address(index, depth, base=4)`, `address_to_index(address, base=4)`
- `cell_at_address(seed, row_addr, col_addr, *, pm1=False)`, `cell_at(seed, row, col, depth, *, pm1=False)`
- `row_at_address(seed, row_addr, *, pm1=False)`, `row_at(seed, row, depth, *, pm1=False)`
- `expand_seed_matrix(seed, depth, *, pm1=False)`
- `CDCPState.field_pm1()`, `CDCPState.cell_at(row, col, *, pm1=False)`, `CDCPState.row_at(row, *, pm1=False)`

None of these materialise the 2D field.

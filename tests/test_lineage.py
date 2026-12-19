"""Read-only inward lineage and polarity orthogonality."""

from __future__ import annotations

import numpy as np
import pytest

import stfx_core
from stfx_core import cell_at, expand_seed_matrix, lineage_at, lineage_at_address

RNG = np.random.default_rng(20261219)
SEEDS = [RNG.integers(0, 2, size=(s, s)).tolist() for s in (2, 3, 4, 4, 5)]
SEEDS.append([[1, 0, 0, 1], [0, 1, 1, 0], [1, 1, 0, 0], [0, 0, 1, 1]])


def _prod(entries):
    v = 1
    for e in entries:
        v *= e.entry
    return v


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("depth", [0, 1, 2, 3])
def test_entries_match_seed_and_product_is_cell(seed, depth):
    S = np.array(seed)
    s = S.shape[0]
    n = s ** (depth + 1)
    for _ in range(40):
        i, j = int(RNG.integers(n)), int(RNG.integers(n))
        bits = lineage_at(seed, i, j, depth)
        pm = lineage_at(seed, i, j, depth, pm1=True)
        assert len(bits) == depth + 1
        ra = stfx_core.index_to_address(i, depth, s)
        ca = stfx_core.index_to_address(j, depth, s)
        for t, (b, p) in enumerate(zip(bits, pm)):
            assert (b.level, b.row_digit, b.col_digit) == (t, ra[t], ca[t])
            assert b.entry == S[ra[t], ca[t]]
            assert p.entry == 2 * b.entry - 1
        assert _prod(pm) == cell_at(seed, i, j, depth, pm1=True)
        assert pm == lineage_at_address(seed, ra, ca, pm1=True)


@pytest.mark.parametrize("depth", [0, 1, 2])
def test_product_matches_materialised_field(depth):
    seed = SEEDS[-1]
    F = expand_seed_matrix(seed, depth, pm1=True)
    for i in range(0, F.shape[0], 3):
        for j in range(0, F.shape[1], 5):
            assert _prod(lineage_at(seed, i, j, depth, pm1=True)) == F[i, j]


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("depth", [0, 1, 2, 3])
def test_polarity_orthogonal_to_lineage(seed, depth):
    s = len(seed)
    neg = (1 - np.array(seed)).tolist()
    n = s ** (depth + 1)
    for _ in range(40):
        i, j = int(RNG.integers(n)), int(RNG.integers(n))
        a = lineage_at(seed, i, j, depth, pm1=True)
        m = lineage_at(seed, i, j, depth, pm1=True, mirror=True)
        assert m == lineage_at(neg, i, j, depth, pm1=True)
        assert [e[:3] for e in a] == [e[:3] for e in m]  # same path
        assert all(x.entry == -y.entry for x, y in zip(a, m))  # every sign flipped
        cell = cell_at(seed, i, j, depth, pm1=True)
        assert _prod(m) == (-1) ** (depth + 1) * cell
        assert _prod(m) == cell_at(neg, i, j, depth, pm1=True)
        assert _prod(m) == (-cell if (depth + 1) % 2 else cell)


def test_rejects_bad_addresses():
    with pytest.raises(ValueError):
        lineage_at_address(SEEDS[-1], (0, 1), (0,))
    with pytest.raises(ValueError):
        lineage_at_address(SEEDS[-1], (4,), (0,))


def test_consistent_with_mapper_lineage():
    pytest.importorskip("stfx_mapper")
    from stfx_mapper.read_path import lineage
    for seed in SEEDS:
        s = len(seed)
        for depth in (0, 2):
            for _ in range(20):
                ra = tuple(int(x) for x in RNG.integers(0, s, depth + 1))
                ca = tuple(int(x) for x in RNG.integers(0, s, depth + 1))
                ours = lineage_at_address(seed, ra, ca, pm1=True)
                theirs = lineage(np.array(seed), ra, ca)
                assert [tuple(e) for e in ours] == \
                    [(t.level, t.row_digit, t.col_digit, t.seed_entry) for t in theirs]

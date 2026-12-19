"""Tests for STFX Mapper seeds, canon conformance, and P1-P6 symmetry invariants.

Draws on Moyo Okediji's *Artrithmetic*.
"""

from __future__ import annotations

import numpy as np
import pytest
from stfx_core import IFA_ODU, expand_seed_matrix, index_to_address, address_to_index

from stfx_mapper import (
    field_block,
    seed_check,
    seed_from_anchors,
    seed_from_map,
    seed_from_odu,
    seed_transform,
)


V1_ANTIPODAL = ["Ogbe", "Iwori", "Odi", "Oyeku"]
V1_PUBLISHED = ["Ogbe", "Oyeku", "Iwori", "Odi"]


def _permute_field_axis(field: np.ndarray, perm: list[int], depth: int, axis: int) -> np.ndarray:
    """Apply a seed-level digit permutation along row (axis=0) or col (axis=1)."""
    base = len(perm)
    n = field.shape[axis]
    mapped = []
    for idx in range(n):
        digits = index_to_address(idx, depth, base=base)
        mapped_digits = tuple(perm[d] for d in digits)
        mapped.append(address_to_index(mapped_digits, base=base))
    return field[mapped, :] if axis == 0 else field[:, mapped]


def test_v1_antipodal_order_rot180_and_antipode_law():
    """P2: V1 antipodal order satisfies rot180(S) = -S and F(N-1-i, N-1-j) = (-1)^k F(i, j) for k=2,3,4."""
    s = seed_from_odu(V1_ANTIPODAL, pm1=True)
    report = seed_check(s)
    assert report.complement_closed is True
    assert report.rot180_equals_neg is True
    assert report.rot180_equals_self is False
    assert report.row_twin_map == {0: 3, 1: 2, 2: 1, 3: 0}
    assert report.density == pytest.approx(0.5)

    for depth in (1, 2, 3):  # k = 2, 3, 4
        k = depth + 1
        f = field_block(s, depth, pm1=True)
        expected = ((-1) ** k) * f
        assert np.array_equal(np.rot90(f, 2), expected)


def test_v1_diacritic_spellings_match_ascii():
    s_ascii = seed_from_odu(V1_ANTIPODAL, pm1=True)
    s_diac = seed_from_odu(["Ogbè", "Ìwòrì", "Òdí", "Ọ̀yẹ̀kú"], pm1=True)
    assert np.array_equal(s_ascii, s_diac)


def test_v1_published_order_not_rot180_neg():
    """P2: V1 published order is complement-closed but does NOT satisfy rot180(S) = -S."""
    s = seed_from_odu(V1_PUBLISHED, pm1=True)
    report = seed_check(s)
    assert report.complement_closed is True
    assert report.rot180_equals_neg is False
    assert report.row_twin_map == {0: 1, 1: 0, 2: 3, 3: 2}


def test_e5_permutation_equivalence():
    """P1 / E5: Permuting seed rows or columns permutes field rows/cols digit-wise."""
    s_pub = seed_from_odu(V1_PUBLISHED, pm1=True)
    s_anti = seed_from_odu(V1_ANTIPODAL, pm1=True)

    # Published [Ogbe(0), Oyeku(1), Iwori(2), Odi(3)] -> Antipodal [0, 2, 3, 1]
    perm_r = [0, 2, 3, 1]
    assert np.array_equal(seed_transform(s_pub, "permute_rows", perm=perm_r), s_anti)

    for depth in (1, 2):
        f_pub = field_block(s_pub, depth, pm1=True)
        f_anti = field_block(s_anti, depth, pm1=True)
        assert np.array_equal(_permute_field_axis(f_pub, perm_r, depth, axis=0), f_anti)

    # Asymmetric seed for column permutation check (transitional family)
    s_trans = seed_from_odu(["Irosun", "Owonrin", "Obara", "Okanran"], pm1=True)
    perm_c = [2, 0, 3, 1]
    s_c = seed_transform(s_trans, "permute_cols", perm=perm_c)
    f_orig = field_block(s_trans, depth=1, pm1=True)
    f_col = field_block(s_c, depth=1, pm1=True)
    assert np.array_equal(_permute_field_axis(f_orig, perm_c, depth=1, axis=1), f_col)


@pytest.mark.parametrize(
    "op,field_fn",
    [
        ("transpose", lambda f: f.T),
        ("rot90", lambda f: np.rot90(f, 1)),
        ("rot180", lambda f: np.rot90(f, 2)),
        ("rot270", lambda f: np.rot90(f, 3)),
        ("flip_h", lambda f: np.fliplr(f)),
        ("flip_v", lambda f: np.flipud(f)),
    ],
)
def test_seed_symmetries_commute_with_expansion(op, field_fn):
    """P3/P4: Seed transpose, rotations, and reflections commute with Kronecker expansion."""
    # Use asymmetric transitional seed so all 8 dihedral transforms are non-trivial.
    s = seed_from_odu(["Irosun", "Owonrin", "Obara", "Okanran"], pm1=True)
    s_t = seed_transform(s, op)
    for depth in (1, 2):
        f = field_block(s, depth, pm1=True)
        f_t = field_block(s_t, depth, pm1=True)
        assert np.array_equal(f_t, field_fn(f))


def test_seed_negate_follows_parity_law():
    """P3: (-S)^{otimes k} = (-1)^k S^{otimes k}."""
    s = seed_from_odu(V1_ANTIPODAL, pm1=True)
    s_neg = seed_transform(s, "negate")
    assert np.array_equal(s_neg, -s)
    for depth in (0, 1, 2):
        k = depth + 1
        f = field_block(s, depth, pm1=True)
        f_neg = field_block(s_neg, depth, pm1=True)
        assert np.array_equal(f_neg, ((-1) ** k) * f)


def test_non_complement_closed_seed_report():
    """P5/P6: Rhythmic family is not complement-closed; seed_check reports it accurately."""
    s_bits = np.array(IFA_ODU.seed("rhythmic").as_list(), dtype=int)
    report = seed_check(s_bits)
    assert report.complement_closed is False
    assert report.row_twin_map is None


def test_seed_from_anchors_antipodal_and_tie_breaking():
    a = np.array([1.0, 2.0, -0.5, 0.3])
    b = np.array([-0.4, 1.5, 1.2, -0.7])
    anchors = np.stack([a, b, -b, -a], axis=0)
    probes = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ]
    )
    seed, report = seed_from_anchors(anchors, probes)
    assert seed.shape == (4, 4)
    assert set(np.unique(seed).tolist()) <= {-1, 1}
    assert report.complement_closed is True

    # Tie-breaking at exact zero inner product -> +1
    zero_seed, _ = seed_from_anchors(np.zeros((4, 3)), np.ones((4, 3)))
    assert np.all(zero_seed == 1)


def test_seed_from_map_threshold_and_tie():
    m = np.array(
        [
            [0.5, 0.0, -0.2, 1.3],
            [-1.0, 0.2, 0.0, -0.1],
            [0.1, -0.4, 0.7, 0.0],
            [0.0, 0.9, -0.8, 0.3],
        ]
    )
    s_pos = seed_from_map(m, tie=1)
    s_neg = seed_from_map(m, tie=-1)
    assert s_pos[0, 1] == 1 and s_neg[0, 1] == -1
    assert s_pos[0, 0] == 1 and s_pos[0, 2] == -1
    with pytest.raises(ValueError):
        seed_from_map(m, tie=0)


def test_bit_and_pm1_inputs_consistent():
    s_bits = seed_from_odu(V1_ANTIPODAL, pm1=False)
    s_pm1 = seed_from_odu(V1_ANTIPODAL, pm1=True)
    assert np.array_equal(field_block(s_bits, depth=1, pm1=True), field_block(s_pm1, depth=1, pm1=True))
    assert np.array_equal(
        field_block(s_bits, depth=1, pm1=False),
        expand_seed_matrix(s_bits.tolist(), depth=1, pm1=False),
    )

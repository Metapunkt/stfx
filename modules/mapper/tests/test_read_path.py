"""Tests for STFX Mapper read path (X1-X5, projections, twins, lineage, residuals).

Draws on Moyo Okediji's *Artrithmetic*.
"""

from __future__ import annotations

from fractions import Fraction
import json

import numpy as np
import pytest

from stfx_mapper import (
    AxesProjection,
    PCAProjection,
    Projection,
    address_points,
    field_block,
    field_cell,
    fit_to_square,
    lineage,
    map_trace,
    occupancy,
    residual,
    seed_from_odu,
    signed_reading,
    twin_cells,
)


V1_ANTIPODAL = seed_from_odu(["Ogbe", "Iwori", "Odi", "Oyeku"], pm1=True)
V1_PUBLISHED = seed_from_odu(["Ogbe", "Oyeku", "Iwori", "Odi"], pm1=True)


def _fraction_digits(val: float, k: int, base: int = 4) -> list[int]:
    """Exact-rational oracle for base-4 digit extraction on [0, 1]."""
    if val == 1.0:
        return [base - 1] * k
    f = Fraction(val)
    digits = []
    for _ in range(k):
        f *= base
        d = int(f)
        digits.append(d)
        f -= d
    return digits


def test_x1_address_points_matches_fraction_oracle():
    """X1: address_points matches exact Fraction arithmetic with 0 mismatches."""
    rng = np.random.default_rng(42)
    uv = rng.uniform(0.0, 1.0, size=(500, 2))
    # Include exact corners 0.0 and 1.0
    uv[0] = [0.0, 0.0]
    uv[1] = [1.0, 1.0]
    uv[2] = [0.0, 1.0]

    depth = 2  # k = 3
    r_addrs, c_addrs = address_points(uv, depth=depth, base=4)
    assert r_addrs.shape == (500, 3)
    assert c_addrs.shape == (500, 3)

    for i in range(500):
        assert r_addrs[i].tolist() == _fraction_digits(float(uv[i, 0]), k=3)
        assert c_addrs[i].tolist() == _fraction_digits(float(uv[i, 1]), k=3)


def test_x2_occupancy_exact_rollup():
    """X2: Summing 4x4 children at level l equals parent count at level l - 1."""
    rng = np.random.default_rng(7)
    uv = rng.uniform(0.0, 1.0, size=(4096, 2))
    r_addrs, c_addrs = address_points(uv, depth=2, base=4)

    occ1 = occupancy(r_addrs, c_addrs, level=1)
    occ2 = occupancy(r_addrs, c_addrs, level=2)
    occ3 = occupancy(r_addrs, c_addrs, level=3)

    assert occ1.shape == (4, 4)
    assert occ2.shape == (16, 16)
    assert occ3.shape == (64, 64)
    assert occ1.sum() == occ2.sum() == occ3.sum() == 4096

    # Roll up level 3 -> level 2 -> level 1
    rolled_3_to_2 = occ3.reshape(16, 4, 16, 4).sum(axis=(1, 3))
    rolled_2_to_1 = occ2.reshape(4, 4, 4, 4).sum(axis=(1, 3))
    assert np.array_equal(rolled_3_to_2, occ2)
    assert np.array_equal(rolled_2_to_1, occ1)


def test_x3_antipode_addressing_and_odd_projections():
    """X3: (u, v) <-> (1-u, 1-v) maps to digit complements 3-d; odd projections preserve antipodes."""
    rng = np.random.default_rng(123)
    samples = rng.standard_normal((300, 6))

    pca = PCAProjection(center=False)
    assert isinstance(pca, Projection)
    assert pca.is_odd is True
    res_pos = pca.project(samples)
    res_neg = pca.project(-samples)
    assert np.allclose(res_neg.xy, -res_pos.xy, atol=1e-12)
    assert 0.0 < res_pos.variance_kept <= 1.0

    # Symmetric square fit sends -xy to 1 - uv
    bound = float(np.max(np.abs(res_pos.xy))) * 1.1
    sq_pos = fit_to_square(res_pos.xy, bound=bound, symmetric=True)
    sq_neg = fit_to_square(res_neg.xy, bound=bound, symmetric=True)
    assert sq_pos.clip_count == 0
    assert np.allclose(sq_neg.uv, 1.0 - sq_pos.uv, atol=1e-12)

    r_pos, c_pos = address_points(sq_pos.uv, depth=2)
    r_neg, c_neg = address_points(sq_neg.uv, depth=2)
    # Exclude exact dyadic grid boundaries (probability 0 for Gaussian samples)
    on_boundary = (
        ((sq_pos.uv[:, 0] * 64) % 1.0 == 0.0)
        | ((sq_pos.uv[:, 1] * 64) % 1.0 == 0.0)
    )
    assert np.array_equal(r_neg[~on_boundary], 3 - r_pos[~on_boundary])
    assert np.array_equal(c_neg[~on_boundary], 3 - c_pos[~on_boundary])

    # Centered PCA declares is_odd=False
    pca_c = PCAProjection(center=True)
    assert pca_c.is_odd is False

    # AxesProjection is odd and keeps exact energy ratio
    axes = AxesProjection(axis_x=1, axis_y=3)
    assert isinstance(axes, Projection)
    ax_res = axes.project(samples)
    assert ax_res.is_odd is True
    assert np.array_equal(ax_res.xy[:, 0], samples[:, 1])
    assert np.array_equal(ax_res.xy[:, 1], samples[:, 3])

    # Clip count reporting
    sq_clip = fit_to_square(res_pos.xy, bound=0.5, symmetric=True)
    expected_clips = int(np.sum((np.abs(res_pos.xy[:, 0]) > 0.5) | (np.abs(res_pos.xy[:, 1]) > 0.5)))
    assert sq_clip.clip_count == expected_clips


def test_twin_cells_row_flip_and_antipode_coincidence():
    """P5 & antipode rule: row-twin flips negate the cell; antipode is sign-twin iff rot180(S)=-S (odd k)."""
    rng = np.random.default_rng(99)
    # Test 200 random addresses at k=3 (depth 2)
    for _ in range(200):
        r = tuple(int(x) for x in rng.integers(0, 4, size=3))
        c = tuple(int(x) for x in rng.integers(0, 4, size=3))

        # Antipodal V1: rot180(S) = -S, odd k=3 -> antipode is exact sign-twin
        tc_anti = twin_cells(V1_ANTIPODAL, r, c)
        val = field_cell(V1_ANTIPODAL, r, c, pm1=True)
        assert tc_anti.complement_closed is True
        assert tc_anti.rot180_equals_neg is True
        assert tc_anti.antipode_is_sign_twin is True
        assert tc_anti.antipode_sign_factor == -1
        for twin_r, twin_c in tc_anti.row_twins:
            assert field_cell(V1_ANTIPODAL, twin_r, twin_c, pm1=True) == -val
        anti_r, anti_c = tc_anti.antipode
        assert field_cell(V1_ANTIPODAL, anti_r, anti_c, pm1=True) == -val

        # Published V1: complement-closed, so row-twins still negate, but rot180(S) != -S
        tc_pub = twin_cells(V1_PUBLISHED, r, c)
        val_pub = field_cell(V1_PUBLISHED, r, c, pm1=True)
        assert tc_pub.complement_closed is True
        assert tc_pub.rot180_equals_neg is False
        assert tc_pub.antipode_is_sign_twin is False
        for twin_r, twin_c in tc_pub.row_twins:
            assert field_cell(V1_PUBLISHED, twin_r, twin_c, pm1=True) == -val_pub

    # Even k=2 (depth 1) with rot180(S) = -S -> antipode has same sign (+1)
    tc_even = twin_cells(V1_ANTIPODAL, (0, 2), (1, 3))
    assert tc_even.rot180_equals_neg is True
    assert tc_even.antipode_sign_factor == 1
    assert tc_even.antipode_is_sign_twin is False
    assert field_cell(V1_ANTIPODAL, (0, 2), (1, 3)) == field_cell(
        V1_ANTIPODAL, *tc_even.antipode
    )


def test_x4_lineage_matches_field_cell_and_expand():
    """X4: Product along lineage matches field_cell and expand_seed_matrix."""
    depth = 2
    full = field_block(V1_ANTIPODAL, depth=depth, pm1=True)
    rng = np.random.default_rng(11)
    for _ in range(100):
        r_addr = tuple(int(x) for x in rng.integers(0, 4, size=depth + 1))
        c_addr = tuple(int(x) for x in rng.integers(0, 4, size=depth + 1))
        steps = lineage(V1_ANTIPODAL, r_addr, c_addr)
        assert len(steps) == depth + 1
        prod = 1
        for m, st in enumerate(steps):
            assert st.level == m
            assert st.row_digit == r_addr[m]
            assert st.col_digit == c_addr[m]
            assert st.seed_entry == int(V1_ANTIPODAL[r_addr[m], c_addr[m]])
            prod *= st.seed_entry
            assert st.cumulative_sign == prod

        r_idx = r_addr[0] * 16 + r_addr[1] * 4 + r_addr[2]
        c_idx = c_addr[0] * 16 + c_addr[1] * 4 + c_addr[2]
        assert steps[-1].cumulative_sign == field_cell(V1_ANTIPODAL, r_addr, c_addr, pm1=True)
        assert steps[-1].cumulative_sign == int(full[r_idx, c_idx])


def test_signed_reading_odd_and_even_breakdown():
    """Odd linear functional has zero even_part; even quadratic functional has zero odd_part."""
    rng = np.random.default_rng(55)
    half = rng.standard_normal((500, 4))
    samples = np.concatenate([half, -half], axis=0)
    proj = AxesProjection(0, 1).project(samples)
    sq = fit_to_square(proj.xy, bound=float(np.max(np.abs(proj.xy))) * 1.05, symmetric=True)
    r_addrs, c_addrs = address_points(sq.uv, depth=0)  # level 1 (4x4)

    w = np.array([1.0, -0.5, 0.25, 0.75])
    odd_res = signed_reading(samples, r_addrs, c_addrs, lambda z: z @ w, level=1)
    valid = ~np.isnan(odd_res.means) & ~np.isnan(np.rot90(odd_res.means, 2))
    assert np.any(valid)
    assert np.allclose(odd_res.even_part[valid], 0.0, atol=1e-12)
    assert np.allclose(odd_res.odd_part[valid], odd_res.means[valid], atol=1e-12)

    even_res = signed_reading(samples, r_addrs, c_addrs, lambda z: np.sum(z * z, axis=1), level=1)
    assert np.allclose(even_res.odd_part[valid], 0.0, atol=1e-12)
    assert np.allclose(even_res.even_part[valid], even_res.means[valid], atol=1e-12)


def test_residual_exact_negated_and_nan():
    f = field_block(V1_ANTIPODAL, depth=1, pm1=True).astype(float)
    r_exact = residual(f, V1_ANTIPODAL, depth=1)
    assert r_exact.sign_agreement == pytest.approx(1.0)
    assert r_exact.l1 == pytest.approx(0.0)
    assert r_exact.l2 == pytest.approx(0.0)

    r_neg = residual(-f, V1_ANTIPODAL, depth=1)
    assert r_neg.sign_agreement == pytest.approx(0.0)
    assert r_neg.l1 == pytest.approx(2.0)
    assert r_neg.l2 == pytest.approx(2.0)

    f_nan = f.copy()
    f_nan[0, 0] = np.nan
    r_nan = residual(f_nan, V1_ANTIPODAL, depth=1)
    assert r_nan.sign_agreement == pytest.approx(1.0)
    assert r_nan.l1 == pytest.approx(0.0)


def test_x5_map_trace_determinism():
    """X5: map_trace produces identical canonical JSON and SHA-256 regardless of dict key order."""
    cfg_a = {"seed": V1_ANTIPODAL, "depth": 2, "projection": {"name": "pca", "center": False}}
    cfg_b = {"projection": {"center": False, "name": "pca"}, "depth": 2, "seed": V1_ANTIPODAL.tolist()}
    t_a = map_trace(cfg_a)
    t_b = map_trace(cfg_b)
    assert t_a == t_b
    parsed = json.loads(t_a)
    assert len(parsed["sha256"]) == 64


def test_gaussian_uniform_occupancy_control():
    """Control: uniform unit-square points fill 4x4 cells evenly; antipodal Gaussian pairs are symmetric."""
    rng = np.random.default_rng(2026)
    uv = rng.uniform(0.0, 1.0, size=(16000, 2))
    r_addrs, c_addrs = address_points(uv, depth=1)
    occ = occupancy(r_addrs, c_addrs, level=1)
    # Expected 1000 per cell, std ~30.6 -> within 5 sigma of 1000
    assert np.all(np.abs(occ - 1000) < 160)

    # Antipodal Gaussian pairs produce centrally symmetric occupancy
    g = rng.standard_normal((2000, 4))
    g_sym = np.concatenate([g, -g], axis=0)
    proj = PCAProjection(center=False).project(g_sym)
    sq = fit_to_square(proj.xy, bound=float(np.max(np.abs(proj.xy))) * 1.05, symmetric=True)
    r_g, c_g = address_points(sq.uv, depth=1)
    occ_g = occupancy(r_g, c_g, level=1)
    assert np.array_equal(occ_g, np.rot90(occ_g, 2))

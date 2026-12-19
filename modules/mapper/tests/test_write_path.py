"""Tests for STFX Mapper write path (X6, X6b, resampling, region_mask, channels).

Draws on Moyo Okediji's *Artrithmetic*.
"""

from __future__ import annotations

import numpy as np
import pytest

from stfx_mapper import (
    apply_mask,
    mask_from_field,
    region_mask,
    seed_from_odu,
    twin_pair,
)


V1_ANTIPODAL = seed_from_odu(["Ogbe", "Iwori", "Odi", "Oyeku"], pm1=True)


def test_x6_and_x6b_flip_preserves_gaussian_and_bitwise_negation():
    """X6 & X6b: flip preserves N(0,1) mean/variance and flip(z, -F) == -flip(z, F) bitwise."""
    rng = np.random.default_rng(101)
    z = rng.standard_normal((4, 64, 64))
    f = mask_from_field(V1_ANTIPODAL, depth=2).mask
    assert f.shape == (64, 64)

    res_pos, res_neg = twin_pair(z, f, mode="flip")
    # Exact bitwise identity
    assert np.array_equal(res_neg.latent, -res_pos.latent)

    # X6b: mean ~0 and variance ~1 within 3 SE (N = 16384 -> SE_mean ~0.0078, SE_var ~0.011)
    assert abs(res_pos.mean_after) < 0.05
    assert abs(res_pos.var_after - 1.0) < 0.05
    assert abs(res_neg.var_after - 1.0) < 0.05


def test_x6_and_x6b_blend_identities_and_variance():
    """X6 & X6b: blend(α=0.6, β=0.8) preserves variance and blend(-F; α, β) == blend(F; β, α) bitwise."""
    rng = np.random.default_rng(202)
    z_a = rng.standard_normal((4, 64, 64))
    z_b = rng.standard_normal((4, 64, 64))
    f = mask_from_field(V1_ANTIPODAL, depth=2).mask

    # Corrected X6 identity at (1, 0): z_A where F == +1, z_B where F == -1 bitwise
    res_10 = apply_mask(z_a, f, mode="blend", latent_b=z_b, alpha=1.0, beta=0.0)
    assert np.array_equal(res_10.latent[:, f == 1], z_a[:, f == 1])
    assert np.array_equal(res_10.latent[:, f == -1], z_b[:, f == -1])

    # Bitwise swap identity: blend(-F; α, β) == blend(F; β, α)
    alpha, beta = 0.6, 0.8
    res_neg_f = apply_mask(z_a, -f, mode="blend", latent_b=z_b, alpha=alpha, beta=beta)
    res_swapped = apply_mask(z_a, f, mode="blend", latent_b=z_b, alpha=beta, beta=alpha)
    assert np.array_equal(res_neg_f.latent, res_swapped.latent)

    # X6b: variance preserved (~1.0 within 3 SE)
    res_ab, res_ab_neg = twin_pair(z_a, f, mode="blend", latent_b=z_b, alpha=alpha, beta=beta)
    assert abs(res_ab.var_after - 1.0) < 0.05
    assert abs(res_ab_neg.var_after - 1.0) < 0.05

    # Rejects α^2 + β^2 != 1
    with pytest.raises(ValueError, match="alpha"):
        apply_mask(z_a, f, mode="blend", latent_b=z_b, alpha=0.5, beta=0.5)


def test_gate_mode_and_twin_pair():
    rng = np.random.default_rng(303)
    z = rng.standard_normal((2, 16, 16))
    f = mask_from_field(V1_ANTIPODAL, depth=1).mask
    pos, neg = twin_pair(z, f, mode="gate", fill=-3.5)

    assert np.array_equal(pos.latent[:, f == 1], z[:, f == 1])
    assert np.all(pos.latent[:, f == -1] == -3.5)
    assert np.array_equal(neg.latent[:, f == -1], z[:, f == -1])
    assert np.all(neg.latent[:, f == 1] == -3.5)


def test_spatial_broadcasting_and_per_channel_masks():
    rng = np.random.default_rng(404)
    f = mask_from_field(V1_ANTIPODAL, depth=1).mask  # (16, 16)

    # 2D (H, W)
    z2 = rng.standard_normal((16, 16))
    assert apply_mask(z2, f, mode="flip").latent.shape == (16, 16)

    # 3D (C, H, W) with 2D spatial mask
    z3 = rng.standard_normal((4, 16, 16))
    r3 = apply_mask(z3, f, mode="flip")
    assert r3.latent.shape == (4, 16, 16)
    for c in range(4):
        assert np.array_equal(r3.latent[c], z3[c] * f)

    # 4D (B, C, H, W) with 2D spatial mask
    z4 = rng.standard_normal((2, 4, 16, 16))
    r4 = apply_mask(z4, f, mode="flip")
    assert r4.latent.shape == (2, 4, 16, 16)
    assert np.array_equal(r4.latent[1, 3], z4[1, 3] * f)

    # Optional per-channel 3D mask (C, H, W) on (C, H, W) and (B, C, H, W)
    f_ch = np.stack([f, -f, f.T, -f.T], axis=0)
    r3_ch = apply_mask(z3, f_ch, mode="flip")
    assert np.array_equal(r3_ch.latent[1], -z3[1] * f)
    assert np.array_equal(r3_ch.latent[2], z3[2] * f.T)

    r4_ch = apply_mask(z4, f_ch, mode="flip")
    assert np.array_equal(r4_ch.latent[0, 3], -z4[0, 3] * f.T)


def test_mask_from_field_exact_block_repeat_and_pool_sign():
    # Exact native sizes 16, 64, 256
    for depth, side in ((1, 16), (2, 64), (3, 256)):
        m = mask_from_field(V1_ANTIPODAL, depth=depth, target_size=side, resample="exact")
        assert m.mask.shape == (side, side)
        assert m.resampled is False
        assert set(np.unique(m.mask).tolist()) <= {-1, 1}

    with pytest.raises(ValueError, match="exact"):
        mask_from_field(V1_ANTIPODAL, depth=2, target_size=128, resample="exact")

    # block_repeat: 64 -> 128
    m_up = mask_from_field(V1_ANTIPODAL, depth=2, target_size=128, resample="block_repeat")
    assert m_up.mask.shape == (128, 128)
    assert m_up.resampled is True
    assert "2x block repeat" in m_up.loss_note
    base64 = mask_from_field(V1_ANTIPODAL, depth=2).mask
    assert np.array_equal(m_up.mask[0::2, 0::2], base64)
    assert np.array_equal(m_up.mask[1::2, 1::2], base64)

    # pool_sign: 64 -> 32
    m_dn = mask_from_field(V1_ANTIPODAL, depth=2, target_size=32, resample="pool_sign")
    assert m_dn.mask.shape == (32, 32)
    assert m_dn.resampled is True
    assert "sign-pooling" in m_dn.loss_note
    assert set(np.unique(m_dn.mask).tolist()) <= {-1, 1}


def test_region_mask_cells_and_coarse_blocks():
    # depth=2 -> 64x64 grid
    # Single cell at (0, 0, 0), (0, 0, 0) plus level-1 block (3,), (2,) (size 16x16 at rows 48..63, cols 32..47)
    rm = region_mask([((0, 0, 0), (0, 0, 0)), ((3,), (2,))], depth=2)
    assert rm.shape == (64, 64)
    assert rm[0, 0] == 1
    assert rm[0, 1] == 0
    assert np.all(rm[48:64, 32:48] == 1)
    assert rm.sum() == 1 + 16 * 16

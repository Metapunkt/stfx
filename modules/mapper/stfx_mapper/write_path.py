"""STFX Mapper write path (filter): field masks, flip/blend/gate, twin pairs, regions.

Draws on Moyo Okediji's *Artrithmetic*.

Status: **[extension]** — the write path applies an STFX +-1 field (computed
via stfx_core.expand_seed_matrix) as a spatial or per-channel filter over
latent tensors, reporting before/after mean and variance.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

import numpy as np
from stfx_core import address_to_index

from .read_path import field_block


@dataclass(frozen=True)
class MaskResult:
    """A +-1 spatial mask derived from an STFX field, with resampling metadata. **[extension]**"""

    mask: np.ndarray
    native_size: int
    target_size: int
    resample: str
    loss_note: str
    resampled: bool


def mask_from_field(
    seed: Any,
    depth: int,
    *,
    target_size: Optional[int] = None,
    resample: str = "exact",
) -> MaskResult:
    """Build a +-1 spatial mask from stfx_core.expand_seed_matrix. **[extension]**

    Supported resample modes:
    - "exact": requires target_size == native_size (when target_size is given).
    - "block_repeat": integer upsample (e.g. 64 -> 128 by 2x block repeat).
    - "pool_sign": integer downsample by majority sign (tie -> +1),
      declaring the fraction of mixed blocks in loss_note.
    """
    field = field_block(seed, depth, pm1=True)
    native = int(field.shape[0])
    target = native if target_size is None else int(target_size)
    if target < 1:
        raise ValueError("target_size must be >= 1")

    if resample == "exact":
        if target != native:
            raise ValueError(
                f"resample='exact' requires target_size == native_size ({native}), got {target}"
            )
        return MaskResult(
            mask=field,
            native_size=native,
            target_size=target,
            resample="exact",
            loss_note="none (exact native size)",
            resampled=False,
        )

    if resample == "block_repeat":
        if target < native or target % native != 0:
            raise ValueError(
                f"resample='block_repeat' requires target_size ({target}) to be an "
                f"integer multiple of native_size ({native})"
            )
        factor = target // native
        mask = np.repeat(np.repeat(field, factor, axis=0), factor, axis=1).astype(int)
        note = (
            "none (factor=1)"
            if factor == 1
            else f"exact {factor}x block repeat ({native}->{target}); no sub-cell detail added"
        )
        return MaskResult(
            mask=mask,
            native_size=native,
            target_size=target,
            resample="block_repeat",
            loss_note=note,
            resampled=(factor > 1),
        )

    if resample == "pool_sign":
        if target > native or native % target != 0:
            raise ValueError(
                f"resample='pool_sign' requires native_size ({native}) to be an "
                f"integer multiple of target_size ({target})"
            )
        factor = native // target
        blocks = field.reshape(target, factor, target, factor)
        sums = blocks.sum(axis=(1, 3))
        mask = np.where(sums >= 0, 1, -1).astype(int)
        unanimous = np.abs(sums) == (factor * factor)
        mixed_frac = float(1.0 - np.mean(unanimous))
        note = (
            "none (factor=1)"
            if factor == 1
            else f"{factor}x{factor} sign-pooling ({native}->{target}); "
            f"{mixed_frac:.4f} of blocks had mixed signs (tie->+1)"
        )
        return MaskResult(
            mask=mask,
            native_size=native,
            target_size=target,
            resample="pool_sign",
            loss_note=note,
            resampled=(factor > 1),
        )

    raise ValueError(
        f"Unsupported resample mode {resample!r}; expected 'exact', 'block_repeat', or 'pool_sign'"
    )


@dataclass(frozen=True)
class ApplyMaskResult:
    """Result of applying an STFX mask to a latent tensor, with variance report. **[extension]**"""

    latent: np.ndarray
    mean_before: float
    mean_after: float
    var_before: float
    var_after: float
    mode: str


def apply_mask(
    latent: np.ndarray,
    mask: np.ndarray,
    *,
    mode: str = "flip",
    latent_b: Optional[np.ndarray] = None,
    alpha: float = 1.0,
    beta: float = 0.0,
    fill: float = 0.0,
) -> ApplyMaskResult:
    """Apply a +-1 mask to a latent tensor of shape (..., H, W). **[extension]**

    - Spatial-grid default: a 2D mask (H, W) broadcasts across all channels
      and batch dimensions.
    - Optional per-channel mask: a 3D mask (C, H, W) applies per channel
      when latent.ndim >= 3 and mask.shape == latent.shape[-3:].

    Modes:
    - "flip": z' = mask * z
    - "blend": requires latent_b and abs(alpha**2 + beta**2 - 1.0) < 1e-6;
      sets alpha * z + beta * z_b where mask == +1 and
      beta * z + alpha * z_b where mask == -1.
    - "gate": keeps z where mask == +1 and sets fill where mask == -1.
    """
    z = np.asarray(latent, dtype=np.float64)
    m = np.asarray(mask)
    if z.ndim < 2:
        raise ValueError("latent must have at least 2 dimensions (..., H, W)")
    if not np.isin(m, (-1, 1)).all():
        raise ValueError("mask values must be in {-1, +1}")

    if m.ndim == 2:
        if m.shape != z.shape[-2:]:
            raise ValueError(
                f"2D mask shape {m.shape} does not match latent spatial shape {z.shape[-2:]}"
            )
    elif m.ndim == 3:
        if z.ndim < 3 or m.shape != z.shape[-3:]:
            raise ValueError(
                f"3D mask shape {m.shape} does not match latent (C, H, W) shape {z.shape[-3:]}"
            )
    else:
        raise ValueError("mask must be 2D (H, W) or 3D (C, H, W)")

    m_int = m.astype(int)

    if mode == "flip":
        out = z * m_int
    elif mode == "blend":
        if latent_b is None:
            raise ValueError("mode='blend' requires latent_b")
        zb = np.asarray(latent_b, dtype=np.float64)
        if zb.shape != z.shape:
            raise ValueError(
                f"latent_b shape {zb.shape} does not match latent shape {z.shape}"
            )
        if abs((alpha * alpha + beta * beta) - 1.0) >= 1e-6:
            raise ValueError(
                f"mode='blend' requires alpha**2 + beta**2 == 1.0 (within 1e-6); "
                f"got {alpha**2 + beta**2:.8f}"
            )
        pos = m_int == 1
        out = np.where(pos, alpha * z + beta * zb, beta * z + alpha * zb)
    elif mode == "gate":
        out = np.where(m_int == 1, z, float(fill))
    else:
        raise ValueError(
            f"Unsupported mode {mode!r}; expected 'flip', 'blend', or 'gate'"
        )

    return ApplyMaskResult(
        latent=out,
        mean_before=float(np.mean(z)),
        mean_after=float(np.mean(out)),
        var_before=float(np.var(z)),
        var_after=float(np.var(out)),
        mode=mode,
    )


def twin_pair(
    latent: np.ndarray,
    mask: np.ndarray,
    *,
    mode: str = "flip",
    latent_b: Optional[np.ndarray] = None,
    alpha: float = 1.0,
    beta: float = 0.0,
    fill: float = 0.0,
) -> Tuple[ApplyMaskResult, ApplyMaskResult]:
    """Apply mask and its Ibeji negation -mask to the same latent. **[extension]**"""
    m = np.asarray(mask)
    pos_res = apply_mask(
        latent,
        m,
        mode=mode,
        latent_b=latent_b,
        alpha=alpha,
        beta=beta,
        fill=fill,
    )
    neg_res = apply_mask(
        latent,
        -m,
        mode=mode,
        latent_b=latent_b,
        alpha=alpha,
        beta=beta,
        fill=fill,
    )
    return pos_res, neg_res


def region_mask(
    addresses: Sequence[Tuple[Sequence[int], Sequence[int]]],
    depth: int,
    *,
    base: int = 4,
) -> np.ndarray:
    """Build a 0/1 spatial region mask marking the union of addressed cells/blocks.

    **[extension]** Bridges the read path to the write path. Each entry in
    addresses is (row_addr, col_addr) of equal length 1 <= m <= depth + 1;
    coarser prefixes mark their full base**(k - m) sub-block at depth.
    """
    depth = int(depth)
    base = int(base)
    if depth < 0:
        raise ValueError("depth must be >= 0")
    if base < 2:
        raise ValueError("base must be >= 2")
    k = depth + 1
    side = base ** k
    out = np.zeros((side, side), dtype=int)

    for row_addr, col_addr in addresses:
        if len(row_addr) == 0 or len(row_addr) != len(col_addr):
            raise ValueError("each address pair must be non-empty and equal length")
        m = len(row_addr)
        if m > k:
            raise ValueError(
                f"address length {m} exceeds depth + 1 ({k})"
            )
        r_idx = address_to_index(row_addr, base=base)
        c_idx = address_to_index(col_addr, base=base)
        block = base ** (k - m)
        r0 = r_idx * block
        c0 = c_idx * block
        out[r0 : r0 + block, c0 : c0 + block] = 1
    return out

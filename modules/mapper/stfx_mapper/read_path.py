"""STFX Mapper read path (frame): addressing, occupancy, twins, lineage, residuals.

Draws on Moyo Okediji's *Artrithmetic*.

All seed-to-field math delegates directly to stfx_core (cell_at_address,
expand_seed_matrix, bits_to_pm1, seed_complement_closed).

Canon vs. extension:
- **[canon]** field_cell, field_block (via stfx_core).
- **[derived]** occupancy roll-up, twin_cells per-level row-twin lookup
  and spatial antipode comparison.
- **[extension]** address_points on a projection plane, signed_reading,
  lineage, residual, and map_trace.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np
from stfx_core import cell_at_address, expand_seed_matrix

from .seeds import _normalize_seed, seed_check


def address_points(
    uv: np.ndarray,
    depth: int,
    *,
    base: int = 4,
) -> Tuple[np.ndarray, np.ndarray]:
    """Convert unit-square (u, v) coordinates to hierarchical base-b addresses.

    **[canon address structure; extension on projection plane]**

    Returns (row_addrs, col_addrs), each of shape (N, k) with k = depth + 1
    and outermost (most significant) digit first. Boundary rule: 1.0 maps to
    the last cell base**k - 1 (all digits base - 1).
    """
    pts = np.asarray(uv, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2:
        raise ValueError("uv must be a 2D array of shape (N, 2)")
    depth = int(depth)
    base = int(base)
    if depth < 0:
        raise ValueError("depth must be >= 0")
    if base < 2:
        raise ValueError("base must be >= 2")
    if pts.shape[0] == 0:
        empty = np.zeros((0, depth + 1), dtype=int)
        return empty, empty.copy()
    if np.any(pts < 0.0) or np.any(pts > 1.0) or np.isnan(pts).any():
        raise ValueError("uv coordinates must lie in [0, 1]")

    k = depth + 1
    side = base ** k
    r_idx = np.clip(np.floor(pts[:, 0] * side).astype(np.int64), 0, side - 1)
    c_idx = np.clip(np.floor(pts[:, 1] * side).astype(np.int64), 0, side - 1)

    row_addrs = np.zeros((pts.shape[0], k), dtype=int)
    col_addrs = np.zeros((pts.shape[0], k), dtype=int)
    rem_r = r_idx.copy()
    rem_c = c_idx.copy()
    for t in range(k - 1, -1, -1):
        row_addrs[:, t] = rem_r % base
        rem_r //= base
        col_addrs[:, t] = rem_c % base
        rem_c //= base
    return row_addrs, col_addrs


def field_cell(
    seed: Any,
    row_addr: Sequence[int],
    col_addr: Sequence[int],
    *,
    pm1: bool = True,
) -> int:
    """O(k) field lookup at hierarchical address, delegating to stfx_core.cell_at_address. **[canon]**"""
    bit_seed, _, _ = _normalize_seed(seed)
    return int(cell_at_address(bit_seed, row_addr, col_addr, pm1=pm1))


def field_block(
    seed: Any,
    depth: int,
    *,
    pm1: bool = True,
) -> np.ndarray:
    """Expand seed to depth, delegating to stfx_core.expand_seed_matrix. **[canon]**"""
    bit_seed, _, _ = _normalize_seed(seed)
    return expand_seed_matrix(bit_seed.tolist(), int(depth), pm1=pm1)


def _prefix_indices(
    row_addrs: np.ndarray,
    col_addrs: np.ndarray,
    level: Optional[int],
    base: int,
) -> Tuple[np.ndarray, np.ndarray, int, int]:
    r = np.asarray(row_addrs, dtype=int)
    c = np.asarray(col_addrs, dtype=int)
    if r.ndim != 2 or c.ndim != 2 or r.shape != c.shape:
        raise ValueError("row_addrs and col_addrs must have the same 2D shape (N, k)")
    if r.shape[1] < 1:
        raise ValueError("addresses must have at least 1 digit")
    k = r.shape[1]
    lvl = k if level is None else int(level)
    if not (1 <= lvl <= k):
        raise ValueError(f"level must satisfy 1 <= level <= {k}")
    if base < 2:
        raise ValueError("base must be >= 2")
    if r.size > 0 and (
        np.any(r[:, :lvl] < 0)
        or np.any(r[:, :lvl] >= base)
        or np.any(c[:, :lvl] < 0)
        or np.any(c[:, :lvl] >= base)
    ):
        raise ValueError(f"address digits must lie in 0..{base - 1}")

    powers = (base ** np.arange(lvl - 1, -1, -1, dtype=np.int64))
    r_idx = (r[:, :lvl] @ powers).astype(np.int64)
    c_idx = (c[:, :lvl] @ powers).astype(np.int64)
    return r_idx, c_idx, lvl, base ** lvl


def occupancy(
    row_addrs: np.ndarray,
    col_addrs: np.ndarray,
    *,
    level: Optional[int] = None,
    base: int = 4,
) -> np.ndarray:
    """Count samples per cell at level (1..k, default k). **[derived]**

    Satisfies exact hierarchical roll-up: summing each base x base block of
    children at level equals the parent count at level - 1.
    """
    r_idx, c_idx, _, side = _prefix_indices(row_addrs, col_addrs, level, base)
    counts = np.zeros((side, side), dtype=int)
    if r_idx.size > 0:
        np.add.at(counts, (r_idx, c_idx), 1)
    return counts


@dataclass(frozen=True)
class TwinCellsResult:
    """Per-level Ibeji row-twins and spatial antipode for one cell address. **[derived / extension]**"""

    row_addr: Tuple[int, ...]
    col_addr: Tuple[int, ...]
    complement_closed: bool
    row_twins: List[Tuple[Tuple[int, ...], Tuple[int, ...]]]
    antipode: Tuple[Tuple[int, ...], Tuple[int, ...]]
    rot180_equals_neg: bool
    antipode_sign_factor: Optional[int]
    antipode_is_sign_twin: bool


def twin_cells(
    seed: Any,
    row_addr: Sequence[int],
    col_addr: Sequence[int],
) -> TwinCellsResult:
    """Return per-level row-twin addresses and the spatial antipode side by side.

    **[derived from canon for row twins; extension for spatial antipode]**
    """
    bit_seed, _, _ = _normalize_seed(seed)
    base = int(bit_seed.shape[0])
    r = tuple(int(d) for d in row_addr)
    c = tuple(int(d) for d in col_addr)
    if len(r) == 0 or len(r) != len(c):
        raise ValueError("row_addr and col_addr must be non-empty and equal length")
    if any(not 0 <= d < base for d in r) or any(not 0 <= d < base for d in c):
        raise ValueError(f"address digits must lie in 0..{base - 1}")

    report = seed_check(bit_seed)
    k = len(r)
    row_twins: List[Tuple[Tuple[int, ...], Tuple[int, ...]]] = []
    if report.complement_closed and report.row_twin_map is not None:
        tau = report.row_twin_map
        for m in range(k):
            flipped = list(r)
            flipped[m] = tau[r[m]]
            row_twins.append((tuple(flipped), c))

    anti_r = tuple(base - 1 - d for d in r)
    anti_c = tuple(base - 1 - d for d in c)

    if report.rot180_equals_neg:
        factor: Optional[int] = -1 if (k % 2 == 1) else 1
    elif report.rot180_equals_self:
        factor = 1
    else:
        factor = None

    return TwinCellsResult(
        row_addr=r,
        col_addr=c,
        complement_closed=report.complement_closed,
        row_twins=row_twins,
        antipode=(anti_r, anti_c),
        rot180_equals_neg=report.rot180_equals_neg,
        antipode_sign_factor=factor,
        antipode_is_sign_twin=(factor == -1),
    )


@dataclass(frozen=True)
class SignedReadingResult:
    """Per-cell statistics of a scalar functional with odd/even antipodal split. **[extension]**"""

    counts: np.ndarray
    sums: np.ndarray
    means: np.ndarray
    odd_part: np.ndarray
    even_part: np.ndarray
    level: int


def signed_reading(
    samples: np.ndarray,
    row_addrs: np.ndarray,
    col_addrs: np.ndarray,
    functional: Callable[[np.ndarray], np.ndarray],
    *,
    level: Optional[int] = None,
    base: int = 4,
) -> SignedReadingResult:
    """Compute per-cell sum/mean of functional(samples) and its odd/even split. **[extension]**

    odd_part = 0.5 * (means - rot180(means)) and
    even_part = 0.5 * (means + rot180(means)) decompose the cell-mean map
    under 180-degree point reflection through the square's centre.
    """
    pts = np.asarray(samples)
    r_idx, c_idx, lvl, side = _prefix_indices(row_addrs, col_addrs, level, base)
    if pts.shape[0] != r_idx.shape[0]:
        raise ValueError(
            f"samples length {pts.shape[0]} does not match addresses length {r_idx.shape[0]}"
        )
    values = np.asarray(functional(pts), dtype=np.float64)
    if values.shape != (pts.shape[0],):
        raise ValueError(
            f"functional(samples) must return shape ({pts.shape[0]},), got {values.shape}"
        )

    counts = np.zeros((side, side), dtype=int)
    sums = np.zeros((side, side), dtype=np.float64)
    if r_idx.size > 0:
        np.add.at(counts, (r_idx, c_idx), 1)
        np.add.at(sums, (r_idx, c_idx), values)

    means = np.full((side, side), np.nan, dtype=np.float64)
    occ = counts > 0
    means[occ] = sums[occ] / counts[occ]
    rot = np.rot90(means, 2)
    odd_part = 0.5 * (means - rot)
    even_part = 0.5 * (means + rot)
    return SignedReadingResult(
        counts=counts,
        sums=sums,
        means=means,
        odd_part=odd_part,
        even_part=even_part,
        level=lvl,
    )


@dataclass(frozen=True)
class LineageStep:
    """One level of an inward lineage trace along a cell's hierarchical address. **[extension]**"""

    level: int
    row_digit: int
    col_digit: int
    seed_entry: int
    cumulative_sign: int


def lineage(
    seed: Any,
    row_addr: Sequence[int],
    col_addr: Sequence[int],
) -> List[LineageStep]:
    """Trace digit pair, +-1 seed entry, and cumulative sign for m = 0..k-1. **[extension]**"""
    bit_seed, pm1_seed, _ = _normalize_seed(seed)
    final_val = int(cell_at_address(bit_seed, row_addr, col_addr, pm1=True))
    steps: List[LineageStep] = []
    running = 1
    for m, (rd, cd) in enumerate(zip(row_addr, col_addr)):
        r_m, c_m = int(rd), int(cd)
        entry = int(pm1_seed[r_m, c_m])
        running *= entry
        steps.append(
            LineageStep(
                level=m,
                row_digit=r_m,
                col_digit=c_m,
                seed_entry=entry,
                cumulative_sign=running,
            )
        )
    assert running == final_val
    return steps


@dataclass(frozen=True)
class ResidualResult:
    """Comparison of a measured signed map against the STFX field prediction. **[extension]**"""

    predicted: np.ndarray
    diff: np.ndarray
    sign_agreement: float
    l1: float
    l2: float


def residual(
    measured_map: np.ndarray,
    seed: Any,
    depth: int,
) -> ResidualResult:
    """Compare measured_map against field_block(seed, depth, pm1=True). **[extension]**

    Computes element-wise difference measured - predicted, sign agreement
    rate over non-NaN entries, mean L1 error, and L2 (RMSE) error.
    """
    measured = np.asarray(measured_map, dtype=np.float64)
    predicted = field_block(seed, depth, pm1=True)
    if measured.shape != predicted.shape:
        raise ValueError(
            f"measured_map shape {measured.shape} does not match field shape {predicted.shape}"
        )
    diff = measured - predicted.astype(np.float64)
    valid = ~np.isnan(measured)
    if not np.any(valid):
        return ResidualResult(
            predicted=predicted,
            diff=diff,
            sign_agreement=0.0,
            l1=float("nan"),
            l2=float("nan"),
        )
    m_valid = measured[valid]
    p_valid = predicted[valid]
    d_valid = diff[valid]
    sign_agreement = float(np.mean(np.sign(m_valid) == p_valid))
    l1 = float(np.mean(np.abs(d_valid)))
    l2 = float(np.sqrt(np.mean(d_valid * d_valid)))
    return ResidualResult(
        predicted=predicted,
        diff=diff,
        sign_agreement=sign_agreement,
        l1=l1,
        l2=l2,
    )


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, dict):
        return {str(k): _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def map_trace(config: Dict[str, Any]) -> str:
    """Emit a canonical sorted-key JSON trace with a SHA-256 fingerprint. **[extension]**"""
    normalized = _json_safe(config)
    canonical_cfg = json.dumps(
        normalized,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )
    digest = hashlib.sha256(canonical_cfg.encode("utf-8")).hexdigest()
    return json.dumps(
        {"config": normalized, "sha256": digest},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

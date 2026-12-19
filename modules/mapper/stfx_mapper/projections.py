"""Pluggable 2D projections and unit-square fitting for STFX Mapper.

Draws on Moyo Okediji's *Artrithmetic*.

Status: **[extension]** — STFX itself is binary and square; projections are the
cartography that maps continuous latent/embedding vectors onto the unit square
while explicitly reporting geometric loss and oddness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Protocol, Tuple, runtime_checkable

import numpy as np


@dataclass(frozen=True)
class ProjectionResult:
    """Output of a 2D projection together with its declared loss metadata. **[extension]**"""

    xy: np.ndarray
    variance_kept: float
    is_odd: bool
    name: str
    params: Dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Projection(Protocol):
    """Protocol for pluggable 2D projections P: R^D -> R^2. **[extension]**"""

    name: str
    is_odd: bool

    def project(self, samples: np.ndarray) -> ProjectionResult:
        """Project (N, D) samples to 2D and report declared losses."""
        ...


class PCAProjection:
    """SVD-based 2D PCA projection in pure NumPy. **[extension]**

    center=False by default so the projection is strictly linear and odd
    (P(-z) == -P(z)), keeping Gaussian antipodes centrally symmetric.
    """

    name: str = "pca"

    def __init__(self, center: bool = False) -> None:
        self.center = bool(center)
        self.is_odd = not self.center
        self.components_: Optional[np.ndarray] = None
        self.mean_: Optional[np.ndarray] = None

    def fit(self, samples: np.ndarray) -> "PCAProjection":
        """Fit the top-2 right singular vectors on samples of shape (N, D)."""
        x = np.asarray(samples, dtype=np.float64)
        if x.ndim != 2 or x.shape[0] < 1 or x.shape[1] < 2:
            raise ValueError("samples must be a 2D array with shape (N >= 1, D >= 2)")
        if self.center:
            mean = np.mean(x, axis=0)
            x_work = x - mean
        else:
            mean = np.zeros(x.shape[1], dtype=np.float64)
            x_work = x

        _, _, vt = np.linalg.svd(x_work, full_matrices=False)
        comps = vt[:2].copy()
        for i in range(comps.shape[0]):
            idx = int(np.argmax(np.abs(comps[i])))
            if comps[i, idx] < 0.0:
                comps[i] = -comps[i]
        self.components_ = comps
        self.mean_ = mean
        return self

    def project(self, samples: np.ndarray) -> ProjectionResult:
        """Project (N, D) samples onto the 2D PCA plane (fitting if needed)."""
        x = np.asarray(samples, dtype=np.float64)
        if x.ndim != 2 or x.shape[0] < 1 or x.shape[1] < 2:
            raise ValueError("samples must be a 2D array with shape (N >= 1, D >= 2)")
        if self.components_ is None or self.mean_ is None:
            self.fit(x)
        assert self.components_ is not None and self.mean_ is not None
        if x.shape[1] != self.components_.shape[1]:
            raise ValueError(
                f"Expected feature dim {self.components_.shape[1]}, got {x.shape[1]}"
            )
        x_work = x - self.mean_ if self.center else x
        xy = x_work @ self.components_.T
        total_energy = float(np.sum(x_work * x_work))
        kept_energy = float(np.sum(xy * xy))
        variance_kept = kept_energy / total_energy if total_energy > 0.0 else 0.0
        variance_kept = float(min(1.0, max(0.0, variance_kept)))
        return ProjectionResult(
            xy=xy,
            variance_kept=variance_kept,
            is_odd=self.is_odd,
            name=self.name,
            params={
                "center": self.center,
                "n_features": int(x.shape[1]),
            },
        )


class AxesProjection:
    """User-chosen coordinate-axis projection (linear and odd). **[extension]**"""

    name: str = "axes"
    is_odd: bool = True

    def __init__(self, axis_x: int = 0, axis_y: int = 1) -> None:
        self.axis_x = int(axis_x)
        self.axis_y = int(axis_y)

    def project(self, samples: np.ndarray) -> ProjectionResult:
        """Extract columns (axis_x, axis_y) and report retained energy fraction."""
        x = np.asarray(samples, dtype=np.float64)
        if x.ndim != 2 or x.shape[0] < 1:
            raise ValueError("samples must be a non-empty 2D array of shape (N, D)")
        d = x.shape[1]
        if not (0 <= self.axis_x < d and 0 <= self.axis_y < d):
            raise ValueError(
                f"axes ({self.axis_x}, {self.axis_y}) out of range for feature dim {d}"
            )
        xy = np.stack([x[:, self.axis_x], x[:, self.axis_y]], axis=1).astype(np.float64)
        total_energy = float(np.sum(x * x))
        kept_energy = float(np.sum(xy * xy))
        variance_kept = kept_energy / total_energy if total_energy > 0.0 else 0.0
        variance_kept = float(min(1.0, max(0.0, variance_kept)))
        return ProjectionResult(
            xy=xy,
            variance_kept=variance_kept,
            is_odd=True,
            name=self.name,
            params={"axis_x": self.axis_x, "axis_y": self.axis_y},
        )


@dataclass(frozen=True)
class SquareFitResult:
    """Unit-square coordinates [0, 1]^2 together with bound and clip count. **[extension]**"""

    uv: np.ndarray
    bound: float
    clip_count: int
    symmetric: bool
    x_range: Tuple[float, float]
    y_range: Tuple[float, float]


def fit_to_square(
    xy: np.ndarray,
    *,
    bound: Optional[float] = None,
    symmetric: bool = True,
) -> SquareFitResult:
    """Map 2D coordinates into the unit square [0, 1]^2. **[extension]**

    When symmetric=True (default), maps [-R, +R] linearly to [0, 1] so (0, 0)
    lands at (0.5, 0.5) and antipodal points (x, y) and (-x, -y) map to
    (u, v) and (1 - u, 1 - v). Points outside [-R, +R] are clipped to the
    boundary and counted in clip_count.
    """
    pts = np.asarray(xy, dtype=np.float64)
    if pts.ndim != 2 or pts.shape[1] != 2 or pts.shape[0] < 1:
        raise ValueError("xy must be a non-empty 2D array of shape (N, 2)")

    if symmetric:
        if bound is None:
            r = float(np.max(np.abs(pts)))
            if r == 0.0:
                r = 1.0
        else:
            r = float(bound)
            if r <= 0.0:
                raise ValueError("bound must be > 0")
        clipped_mask = (np.abs(pts[:, 0]) > r) | (np.abs(pts[:, 1]) > r)
        clip_count = int(np.sum(clipped_mask))
        uv = (pts + r) / (2.0 * r)
        uv = np.clip(uv, 0.0, 1.0)
        return SquareFitResult(
            uv=uv,
            bound=r,
            clip_count=clip_count,
            symmetric=True,
            x_range=(-r, r),
            y_range=(-r, r),
        )

    if bound is not None:
        b = float(bound)
        if b <= 0.0:
            raise ValueError("bound must be > 0")
        x_lo, x_hi = 0.0, b
        y_lo, y_hi = 0.0, b
        clipped_mask = (
            (pts[:, 0] < x_lo) | (pts[:, 0] > x_hi)
            | (pts[:, 1] < y_lo) | (pts[:, 1] > y_hi)
        )
        clip_count = int(np.sum(clipped_mask))
        uv = np.clip(pts / b, 0.0, 1.0)
        return SquareFitResult(
            uv=uv,
            bound=b,
            clip_count=clip_count,
            symmetric=False,
            x_range=(x_lo, x_hi),
            y_range=(y_lo, y_hi),
        )

    x_lo, x_hi = float(np.min(pts[:, 0])), float(np.max(pts[:, 0]))
    y_lo, y_hi = float(np.min(pts[:, 1])), float(np.max(pts[:, 1]))
    x_span = x_hi - x_lo
    y_span = y_hi - y_lo
    u = (pts[:, 0] - x_lo) / x_span if x_span > 0.0 else np.full(pts.shape[0], 0.5)
    v = (pts[:, 1] - y_lo) / y_span if y_span > 0.0 else np.full(pts.shape[0], 0.5)
    uv = np.clip(np.stack([u, v], axis=1), 0.0, 1.0)
    return SquareFitResult(
        uv=uv,
        bound=float(max(x_span, y_span)),
        clip_count=0,
        symmetric=False,
        x_range=(x_lo, x_hi),
        y_range=(y_lo, y_hi),
    )

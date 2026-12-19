"""Seed construction, checking, and symmetry transforms for STFX Mapper.

Draws on Moyo Okediji's *Artrithmetic*.

Canon vs. extension:
- **[canon]** Odu signature seeds (via stfx_core.IFA_ODU), complement-closure
  checking (via stfx_core.seed_complement_closed), and 0/1 <-> +-1
  conversion (via stfx_core.bits_to_pm1 / stfx_core.pm1_to_bits).
- **[derived]** Seed symmetry transforms (rotation, reflection, transpose,
  row/column permutations, negation) and the rot180(S) = +-S antipode check.
- **[extension]** seed_from_anchors and seed_from_map (deriving a seed
  from latent vectors or a measured level-1 signed map).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Any, Dict, Optional, Sequence, Tuple

import numpy as np
from stfx_core import (
    IFA_ODU,
    Lexicon,
    bits_to_pm1,
    pm1_to_bits,
    seed_complement_closed,
)


def _strip_diacritics(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def _normalize_seed(seed: Any) -> Tuple[np.ndarray, np.ndarray, bool]:
    """Validate a square binary seed in {0, 1} or {-1, +1}.

    Returns (bit_seed, pm1_seed, is_bit_input), converting via
    stfx_core.bits_to_pm1 and stfx_core.pm1_to_bits.
    """
    arr = np.asarray(seed, dtype=int)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] < 1:
        raise ValueError("seed must be a non-empty square 2D matrix")
    vals = set(np.unique(arr).tolist())
    if vals <= {0, 1}:
        bit_seed = arr.copy()
        pm1_seed = bits_to_pm1(bit_seed)
        return bit_seed, pm1_seed, (0 in vals)
    if vals <= {-1, 1}:
        pm1_seed = arr.copy()
        bit_seed = pm1_to_bits(pm1_seed)
        return bit_seed, pm1_seed, False
    raise ValueError("seed values must be all in {0, 1} or all in {-1, +1}")


@dataclass(frozen=True)
class SeedCheckReport:
    """Summary of canon and derived properties of a square STFX seed."""

    complement_closed: bool
    row_twin_map: Optional[Dict[int, int]]
    rot180_equals_self: bool
    rot180_equals_neg: bool
    density: float
    expected_pairing: str
    shape: Tuple[int, int]


def seed_from_odu(
    names: Sequence[str],
    *,
    lexicon: Lexicon = IFA_ODU,
    pm1: bool = True,
) -> np.ndarray:
    """Build a seed matrix from a sequence of Odù names. **[canon]**

    Accepts both ASCII names (e.g. "Oyeku") and Yoruba diacritic spellings
    (e.g. "Ọ̀yẹ̀kú"), matched case-insensitively against lexicon.signatures.
    """
    if not names:
        raise ValueError("names must be non-empty")
    lookup: Dict[str, str] = {}
    for canonical in lexicon.signatures:
        lookup[canonical.lower()] = canonical
        lookup[_strip_diacritics(canonical).lower()] = canonical

    rows = []
    for name in names:
        key = lookup.get(name.lower()) or lookup.get(_strip_diacritics(name).lower())
        if key is None:
            raise KeyError(f"Unknown symbol {name!r} in lexicon {lexicon.name!r}")
        rows.append(list(lexicon.signatures[key]))

    bit_seed = np.asarray(rows, dtype=int)
    if bit_seed.ndim != 2 or bit_seed.shape[0] != bit_seed.shape[1]:
        raise ValueError(
            f"seed_from_odu requires a square seed; got shape {bit_seed.shape}"
        )
    return bits_to_pm1(bit_seed) if pm1 else bit_seed


def seed_check(seed: Any) -> SeedCheckReport:
    """Check complement-closure, row-twin map, and 180-degree symmetry.

    - complement_closed delegates to stfx_core.seed_complement_closed **[canon]**.
    - row_twin_map maps each row index r to an index tau(r) with
      S[tau(r)] == -S[r] when complement-closed **[derived]**.
    - rot180_equals_neg / rot180_equals_self determine whether the
      spatial antipode coincides with the sign-twin **[derived]**.
    """
    bit_seed, pm1_seed, _ = _normalize_seed(seed)
    closed = bool(seed_complement_closed(bit_seed.tolist()))
    n_rows = pm1_seed.shape[0]

    row_twin_map: Optional[Dict[int, int]] = None
    if closed:
        twin_map: Dict[int, int] = {}
        for r in range(n_rows):
            if r in twin_map:
                continue
            target = -pm1_seed[r]
            matches = [j for j in range(n_rows) if np.array_equal(pm1_seed[j], target)]
            unassigned = [j for j in matches if j not in twin_map]
            mate = unassigned[0] if unassigned else matches[0]
            twin_map[r] = mate
            if mate not in twin_map:
                twin_map[mate] = r
        row_twin_map = dict(sorted(twin_map.items()))

    rot180 = np.rot90(pm1_seed, 2)
    rot180_self = bool(np.array_equal(rot180, pm1_seed))
    rot180_neg = bool(np.array_equal(rot180, -pm1_seed))
    density = float(np.mean(bit_seed))

    if closed and rot180_neg:
        pairing = (
            "full Ibeji pairing at all depths; "
            "rot180(S) == -S so spatial antipode satisfies F(N-1-i, N-1-j) = (-1)^k F(i, j)"
        )
    elif closed and rot180_self:
        pairing = (
            "full Ibeji pairing at all depths; "
            "rot180(S) == +S so spatial antipode carries the same sign"
        )
    elif closed:
        pairing = (
            "full Ibeji pairing at all depths; "
            "spatial antipode does not coincide with sign-twin"
        )
    else:
        pairing = "not complement-closed; fields are not fully Ibeji-paired"

    return SeedCheckReport(
        complement_closed=closed,
        row_twin_map=row_twin_map,
        rot180_equals_self=rot180_self,
        rot180_equals_neg=rot180_neg,
        density=density,
        expected_pairing=pairing,
        shape=(int(pm1_seed.shape[0]), int(pm1_seed.shape[1])),
    )


def seed_from_anchors(
    anchors: np.ndarray,
    probes: np.ndarray,
) -> Tuple[np.ndarray, SeedCheckReport]:
    """Derive a +-1 seed from anchor and probe vectors. **[extension]**

    Computes S[r, c] = +1 if <anchors[r], probes[c]> >= 0 else -1
    (tie-breaking to +1), and returns (S, seed_check(S)).
    """
    a = np.asarray(anchors, dtype=float)
    p = np.asarray(probes, dtype=float)
    if a.ndim != 2 or p.ndim != 2:
        raise ValueError("anchors and probes must be 2D arrays of shape (s, D)")
    if a.shape[1] != p.shape[1]:
        raise ValueError(
            f"anchor dim {a.shape[1]} does not match probe dim {p.shape[1]}"
        )
    if a.shape[0] != p.shape[0] or a.shape[0] < 1:
        raise ValueError(
            f"anchors and probes must form a non-empty square seed; got {a.shape[0]}x{p.shape[0]}"
        )
    dots = a @ p.T
    seed_pm1 = np.where(dots >= 0.0, 1, -1).astype(int)
    return seed_pm1, seed_check(seed_pm1)


def seed_from_map(
    level1_signed_map: np.ndarray,
    *,
    tie: int = 1,
) -> np.ndarray:
    """Threshold a measured level-1 signed map at 0 to form a +-1 seed. **[extension]**

    Values > 0 map to +1, values < 0 map to -1, and exact zeros map to tie
    (must be +1 or -1).
    """
    if tie not in (-1, 1):
        raise ValueError("tie must be -1 or +1")
    arr = np.asarray(level1_signed_map, dtype=float)
    if arr.ndim != 2 or arr.shape[0] != arr.shape[1] or arr.shape[0] < 1:
        raise ValueError("level1_signed_map must be a non-empty square 2D array")
    if np.isnan(arr).any():
        raise ValueError("level1_signed_map must not contain NaN values")
    out = np.where(arr > 0.0, 1, np.where(arr < 0.0, -1, int(tie))).astype(int)
    return out


def seed_transform(
    seed: Any,
    op: str,
    *,
    perm: Optional[Sequence[int]] = None,
) -> np.ndarray:
    """Apply a seed-level symmetry transform. **[derived from canon E5]**

    Supported op values:
    "rot90", "rot180", "rot270", "transpose", "flip_h", "flip_v",
    "permute_rows", "permute_cols", "negate".

    Preserves 0/1 encoding when the input contains 0; otherwise returns
    +-1 encoding.
    """
    bit_seed, pm1_seed, is_bit = _normalize_seed(seed)
    arr = bit_seed if is_bit else pm1_seed
    n = arr.shape[0]

    if op == "rot90":
        return np.rot90(arr, 1).copy()
    if op == "rot180":
        return np.rot90(arr, 2).copy()
    if op == "rot270":
        return np.rot90(arr, 3).copy()
    if op == "transpose":
        return arr.T.copy()
    if op == "flip_h":
        return np.fliplr(arr).copy()
    if op == "flip_v":
        return np.flipud(arr).copy()
    if op == "negate":
        return (1 - arr).copy() if is_bit else (-arr).copy()
    if op in ("permute_rows", "permute_cols"):
        if perm is None:
            raise ValueError(f"op={op!r} requires a perm sequence")
        p = [int(i) for i in perm]
        if len(p) != n or sorted(p) != list(range(n)):
            raise ValueError(f"perm must be a permutation of 0..{n - 1}")
        return arr[p, :].copy() if op == "permute_rows" else arr[:, p].copy()

    raise ValueError(
        f"Unsupported op {op!r}; expected one of rot90, rot180, rot270, "
        "transpose, flip_h, flip_v, permute_rows, permute_cols, negate"
    )

"""
stfx_core.kernel
================

Canonical, single-source-of-truth implementation of the STFX (Seed-to-Field
Expansion) closure algebra for the Synesyn Hub. This is the shared kernel that
StfxMemory, the SynAxes closure service, and the visual conditioning nodes all
build on, so that a given seed yields provably consistent structure across
memory and image generation.

Two strictly separated layers:

1. KERNEL (culture-neutral). Seeds are arbitrary binary matrices; the operators
   are pure mathematics with no hardcoded cultural content. The operator
   semantics are:
       * EXPANSION  (Boolean Tensor Product)  -> proxistance / scale
       * COMPLEMENT (twinning / Ìbejì)         -> decentering
       * COLLAPSE   (row indexing)             -> measurement / manifestation

2. LEXICON (pluggable binding). A ``Lexicon`` maps domain/cultural symbols onto
   bit signatures. ``IFA_ODU`` is provided as one binding; others can be added
   without touching the kernel.

The low-level functions ``boolean_tensor_product``, ``expand_seed_matrix``,
``complementarity_report`` and ``matrix_to_payload`` are kept behaviour-identical
to the original engine (the accumulator is the OUTER operand of the Boolean
Tensor Product), so that existing persisted documents, expansions and
provenance remain reproducible. One deliberate exception: the
``complementarity_verified`` flag of ``complementarity_report`` used to be true
whenever at least one complementary pair existed. It is now true only when
EVERY unique row has its complement in the field (full Ìbejì pairing), and the
report also carries the paired-row counts and ratio. The matrix itself, the
``unique_rows`` and the ``complementary_pairs`` values are unchanged.

Ìbejì criterion. Under the Boolean Tensor Product a field (at any depth) is
fully paired if and only if the seed's own row set is closed under complement
(``seed_complement_closed``). Proof sketch: write bits as +-1 (0 -> -1,
1 -> +1); the operator becomes the ordinary Kronecker product, so each field
row is a Kronecker product ``x1 (x) ... (x) xk`` of seed rows, and its
complement is that product negated. If the seed is closed, negating one factor
gives the twin. If some seed row ``u`` has no complement in the seed, the row
``u (x) ... (x) u`` has none in the field, because a Kronecker product of +-1
vectors determines its factors up to signs whose product is 1, so a twin would
need some factor equal to ``-u``.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field as dc_field
from typing import Any, Dict, List, Optional, Sequence, Tuple, NamedTuple

import numpy as np


# ===========================================================================
# LAYER 1 -- KERNEL (culture-neutral)
# ===========================================================================

# --- Low-level operators (behaviour-identical to legacy engine) -------------

def boolean_tensor_product(matrix: np.ndarray, seed: np.ndarray) -> np.ndarray:
    """Boolean tensor product (canonical STFX operator).

    For each cell of ``matrix`` (the OUTER operand): place ``seed`` where the
    cell is 1 and the complement ``(1 - seed)`` where the cell is 0. This is the
    twinning-preserving variant of the Kronecker product (NOT the multiplicative
    ``np.kron``). Orientation is preserved from the original engine: the
    accumulator/parent is the outer operand.
    """
    h, w = matrix.shape
    sh, sw = seed.shape
    new_matrix = np.zeros((h * sh, w * sw), dtype=int)
    for i in range(h):
        for j in range(w):
            block = seed if matrix[i, j] == 1 else (1 - seed)
            new_matrix[i * sh:(i + 1) * sh, j * sw:(j + 1) * sw] = block
    return new_matrix


def expand_seed_matrix(seed_matrix: List[List[int]], depth: int, *, pm1: bool = False) -> np.ndarray:
    """Recursively apply the Boolean Tensor Product ``depth`` times.

    ``depth`` is the SCALE / TimeLens parameter. Side length grows as
    ``seed_side ** (depth + 1)``. With ``pm1=True`` the field is returned in
    the +-1 view (0 -> -1, 1 -> +1); the default 0/1 output is unchanged.
    """
    if pm1:
        return bits_to_pm1(expand_seed_matrix(seed_matrix, depth))
    if int(depth) < 0:
        raise ValueError("depth must be >= 0")
    seed = np.array(seed_matrix, dtype=int)
    matrix = seed.copy()
    for _ in range(int(depth)):
        matrix = boolean_tensor_product(matrix, seed)
    return matrix


# --- +-1 view and O(k) base-s hierarchical addressing -----------------------
#
# In the +-1 encoding (0 -> -1, 1 -> +1) the Boolean Tensor Product is the
# ordinary Kronecker product, so M_d = S (x) S (x) ... (x) S (k = depth + 1
# factors). Because the accumulator is the OUTER operand, the most significant
# base-s digit of a row/column index selects the entry of the OUTERMOST factor.
# Hence cell (i, j) = prod_t S[r_t, c_t] over the k digit pairs: O(k) work.

def _as_bit_seed(seed_matrix: Any) -> np.ndarray:
    seed = np.array(seed_matrix, dtype=int)
    if seed.ndim != 2 or seed.shape[0] != seed.shape[1] or seed.shape[0] < 1:
        raise ValueError("seed must be a non-empty square matrix")
    if not np.isin(seed, (0, 1)).all():
        raise ValueError("seed values must be 0 or 1")
    return seed


def bits_to_pm1(arr: np.ndarray) -> np.ndarray:
    """Map {0, 1} -> {-1, +1} (int dtype). Raises ValueError on other values."""
    a = np.asarray(arr)
    if not np.isin(a, (0, 1)).all():
        raise ValueError("bits_to_pm1 expects values in {0, 1}")
    return (2 * a.astype(int) - 1).astype(int)


def pm1_to_bits(arr: np.ndarray) -> np.ndarray:
    """Map {-1, +1} -> {0, 1} (int dtype). Raises ValueError on other values."""
    a = np.asarray(arr)
    if not np.isin(a, (-1, 1)).all():
        raise ValueError("pm1_to_bits expects values in {-1, 1}")
    return ((a.astype(int) + 1) // 2).astype(int)


def index_to_address(index: int, depth: int, base: int = 4) -> Tuple[int, ...]:
    """Integer index -> k = depth + 1 base-`base` digits, most significant first."""
    index, depth, base = int(index), int(depth), int(base)
    if depth < 0:
        raise ValueError("depth must be >= 0")
    if base < 2:
        raise ValueError("base must be >= 2")
    k = depth + 1
    if not 0 <= index < base ** k:
        raise ValueError(f"index must satisfy 0 <= index < {base}**{k}")
    digits = [0] * k
    for t in range(k - 1, -1, -1):
        index, digits[t] = divmod(index, base)
    return tuple(digits)


def address_to_index(address: Sequence[int], base: int = 4) -> int:
    """Inverse of ``index_to_address`` (digits most significant first)."""
    base = int(base)
    if base < 2:
        raise ValueError("base must be >= 2")
    if len(address) == 0:
        raise ValueError("address must be non-empty")
    index = 0
    for d in address:
        d = int(d)
        if not 0 <= d < base:
            raise ValueError(f"address digits must satisfy 0 <= d < {base}")
        index = index * base + d
    return index


def _check_addr(addr: Sequence[int], s: int) -> Tuple[int, ...]:
    if len(addr) == 0:
        raise ValueError("address must be non-empty")
    out = tuple(int(d) for d in addr)
    if any(not 0 <= d < s for d in out):
        raise ValueError(f"address digits must satisfy 0 <= d < {s}")
    return out


def cell_at_address(seed_matrix: Any, row_addr: Sequence[int], col_addr: Sequence[int],
                    *, pm1: bool = False) -> int:
    """O(k) lookup of one field cell from hierarchical digit addresses.

    ``row_addr`` and ``col_addr`` are equal-length (k >= 1) base-s digit
    sequences, outermost first, for an s x s seed; depth = k - 1.
    """
    sp = bits_to_pm1(_as_bit_seed(seed_matrix))
    s = sp.shape[0]
    r, c = _check_addr(row_addr, s), _check_addr(col_addr, s)
    if len(r) != len(c):
        raise ValueError("row_addr and col_addr must have equal length")
    v = 1
    for rt, ct in zip(r, c):
        v *= int(sp[rt, ct])
    return v if pm1 else (v + 1) // 2


def cell_at(seed_matrix: Any, row: int, col: int, depth: int, *, pm1: bool = False) -> int:
    """O(k) lookup of field cell (row, col) at ``depth`` without materialising it."""
    s = _as_bit_seed(seed_matrix).shape[0]
    return cell_at_address(seed_matrix, index_to_address(row, depth, s),
                           index_to_address(col, depth, s), pm1=pm1)


def row_at_address(seed_matrix: Any, row_addr: Sequence[int], *, pm1: bool = False) -> np.ndarray:
    """One field row (length s**k) as the 1D Kronecker product of the k seed rows."""
    sp = bits_to_pm1(_as_bit_seed(seed_matrix))
    r = _check_addr(row_addr, sp.shape[0])
    vec = sp[r[0]].copy()
    for rt in r[1:]:
        vec = np.kron(vec, sp[rt])
    vec = vec.astype(int)
    return vec if pm1 else pm1_to_bits(vec)


def row_at(seed_matrix: Any, row: int, depth: int, *, pm1: bool = False) -> np.ndarray:
    """One field row by integer index at ``depth`` without materialising the field."""
    s = _as_bit_seed(seed_matrix).shape[0]
    return row_at_address(seed_matrix, index_to_address(row, depth, s), pm1=pm1)



def complementarity_report(matrix: np.ndarray) -> Dict[str, Any]:
    """Per-row complement (Ìbejì) statistics over the unique rows.

    ``complementarity_verified`` is true only when every unique row has its
    bitwise complement among the rows (full Ìbejì pairing). An empty matrix is
    not verified. ``pairing_ratio`` is ``paired_rows / unique_rows``.
    """
    rows = {tuple(int(v) for v in row.tolist()) for row in matrix}
    pairs = 0
    seen: set[tuple[int, ...]] = set()
    for row in rows:
        if row in seen:
            continue
        comp = tuple(1 - v for v in row)
        if comp in rows:
            pairs += 1
            seen.add(row)
            seen.add(comp)
    unique = len(rows)
    paired = 2 * pairs  # a row never equals its own complement
    return {
        "complementarity_verified": unique > 0 and paired == unique,
        "unique_rows": unique,
        "complementary_pairs": pairs,
        "paired_rows": paired,
        "unpaired_rows": unique - paired,
        "pairing_ratio": round(paired / unique, 4) if unique else 0.0,
    }


def seed_complement_closed(seed_matrix: Any) -> bool:
    """True iff every row of the seed has its bitwise complement in the seed.

    Under the Boolean Tensor Product this is exactly the condition for every
    field generated from the seed, at any depth, to be fully Ìbejì-paired (see
    the module docstring), so it can be checked without expanding anything.
    """
    rows = {tuple(int(v) for v in row) for row in np.array(seed_matrix, dtype=int)}
    return bool(rows) and all(tuple(1 - v for v in row) in rows for row in rows)


def matrix_to_payload(matrix: np.ndarray) -> Dict[str, Any]:
    """Serialisable payload for a generated field (matrix + complementarity meta)."""
    report = complementarity_report(matrix)
    return {
        "matrix_shape": [int(matrix.shape[0]), int(matrix.shape[1])],
        "matrix": matrix.astype(int).tolist(),
        "meta": report,
    }


def complement(block: np.ndarray) -> np.ndarray:
    """COMPLEMENT operator (twinning) -> decentering."""
    return 1 - block


# --- The SEED: an abstract symbolic coordinate ------------------------------

@dataclass(frozen=True)
class Seed:
    """A seed = a small square binary matrix + optional opaque row labels.

    The bridge object between Latent Reality (a symbolic coordinate) and Latent
    Space (a binary vector). The kernel attaches no meaning to ``labels`` --
    meaning is supplied by a ``Lexicon``.
    """

    matrix: Tuple[Tuple[int, ...], ...]
    labels: Tuple[str, ...] = ()

    @classmethod
    def from_array(cls, arr: np.ndarray, labels: Sequence[str] = ()) -> "Seed":
        return cls(matrix=tuple(tuple(int(v) for v in row) for row in arr),
                   labels=tuple(labels))

    @classmethod
    def from_signatures(cls, rows: Sequence[Sequence[int]],
                        labels: Sequence[str] = ()) -> "Seed":
        return cls(matrix=tuple(tuple(int(v) for v in r) for r in rows),
                   labels=tuple(labels))

    def as_list(self) -> List[List[int]]:
        return [list(row) for row in self.matrix]

    def as_array(self) -> np.ndarray:
        return np.array(self.matrix, dtype=int)

    @property
    def size(self) -> int:
        return self.as_array().shape[0]

    @property
    def density(self) -> float:
        a = self.as_array()
        return float(a.sum()) / a.size

    def fingerprint(self) -> str:
        a = self.as_array()
        return hashlib.sha256(a.tobytes() + str(a.shape).encode()).hexdigest()[:12]

    def label(self) -> str:
        return "+".join(self.labels) if self.labels else f"seed{self.fingerprint()}"


# --- Provenance -------------------------------------------------------------

@dataclass(frozen=True)
class ClosureRecord:
    """A complete, reproducible record of one latent -> manifest collapse.

    (seed + depth + index) fully determines the manifested pattern. Maps onto
    the Hub's ``substrate/provenance`` mandate.
    """

    seed_label: str
    seed_fingerprint: str
    depth: int
    index: int
    pattern_hash: str
    pattern_density: float

    def as_provenance(self) -> Dict[str, Any]:
        """Shape suitable for embedding in a substrate artifact's provenance."""
        return {
            "engine": "stfx_core",
            "seed_label": self.seed_label,
            "seed_fingerprint": self.seed_fingerprint,
            "depth": self.depth,
            "index": self.index,
            "pattern_hash": self.pattern_hash,
            "pattern_density": self.pattern_density,
        }

    def recipe(self) -> str:
        return (f"{self.seed_label}@d{self.depth}#row{self.index} "
                f"(seed={self.seed_fingerprint}, out={self.pattern_hash}, "
                f"rho={self.pattern_density:.4f})")


# --- The CDCPState: a named, reversible bundle of closure operations --------

@dataclass
class CDCPState:
    """STFX as a reference implementation of the CDCP-state formalism.

        Projection   -> reshape + render/extraction map
        Scale        -> depth (Boolean-Tensor LOD / proxistance)
        TimeLens     -> depth read as a generation/semantic-evolution index
        Neighbourhood-> Hamming / complement (twin) relations between rows
        Uncertainty  -> pre-collapse field (superposition) vs collapsed row
        Narrative    -> traversal order over rows/seeds
        Interaction  -> seed editing + index selection
        Provenance   -> ClosureRecord (seed + depth + index)

    ``field()`` delegates to ``expand_seed_matrix`` so row ordering (and hence
    collapse indices) match the canonical matrix used by StfxMemory.
    """

    seed: Seed
    depth: int = 3
    traversal: str = "sequential"
    _cache: dict = dc_field(default_factory=dict, repr=False, compare=False)

    def field(self) -> np.ndarray:
        key = ("field", self.depth)
        if key not in self._cache:
            self._cache[key] = expand_seed_matrix(self.seed.as_list(), self.depth)
        return self._cache[key]

    def field_pm1(self) -> np.ndarray:
        """The field in the +-1 view (0 -> -1, 1 -> +1)."""
        return bits_to_pm1(self.field())

    def cell_at(self, row: int, col: int, *, pm1: bool = False) -> int:
        """O(k) cell lookup at this state's depth (no field materialisation)."""
        return cell_at(self.seed.as_list(), row, col, self.depth, pm1=pm1)

    def row_at(self, row: int, *, pm1: bool = False) -> np.ndarray:
        """O(k)-factor row lookup at this state's depth (no field materialisation)."""
        return row_at(self.seed.as_list(), row, self.depth, pm1=pm1)

    @property
    def side(self) -> int:
        return self.field().shape[0]

    def collapse(self, index: int) -> Tuple[np.ndarray, ClosureRecord]:
        f = self.field()
        index %= f.shape[0]
        row = f[index].copy()
        record = ClosureRecord(
            seed_label=self.seed.label(),
            seed_fingerprint=self.seed.fingerprint(),
            depth=self.depth,
            index=index,
            pattern_hash=hashlib.sha256(row.tobytes()).hexdigest()[:12],
            pattern_density=float(row.mean()),
        )
        return row, record

    def twin_index(self, index: int) -> Optional[int]:
        f = self.field()
        target = complement(f[index % f.shape[0]])
        matches = np.where((f == target).all(axis=1))[0]
        return int(matches[0]) if matches.size else None

    def neighbourhood(self, index: int, radius: int) -> List[int]:
        f = self.field()
        dists = (f != f[index % f.shape[0]]).sum(axis=1)
        return sorted(int(i) for i in np.where(dists <= radius)[0])

    def at_depth(self, new_depth: int) -> "CDCPState":
        return CDCPState(seed=self.seed, depth=new_depth, traversal=self.traversal)

    def stats(self) -> Dict[str, Any]:
        f = self.field()
        report = complementarity_report(f)
        return {
            "side": int(f.shape[0]),
            "total": int(f.size),
            "density": float(f.mean()),
            "unique_rows": int(report["unique_rows"]),
            "complementary_pairs": int(report["complementary_pairs"]),
            "pairing_ratio": float(report["pairing_ratio"]),
            "complementarity_verified": bool(report["complementarity_verified"]),
        }

    def verify_theorems(self) -> Dict[str, Any]:
        f = self.field()
        seed_side = self.seed.size
        t3 = f.shape[0] == seed_side ** (self.depth + 1)
        rowset = {tuple(int(v) for v in r) for r in np.unique(f, axis=0)}
        covered = sum(1 for r in rowset if tuple(1 - v for v in r) in rowset)
        t2 = covered / len(rowset) if rowset else 1.0
        return {
            "theorem2_twin_coverage": round(float(t2), 4),
            "theorem2_holds": bool(rowset) and covered == len(rowset),
            "seed_complement_closed": seed_complement_closed(self.seed.as_list()),
            "theorem3_scaling": bool(t3),
        }

    def payload(self) -> Dict[str, Any]:
        """Canonical serialisable payload (matrix + complementarity meta)."""
        return matrix_to_payload(self.field())


# ===========================================================================
# LAYER 2 -- LEXICON (pluggable binding). The ONLY place cultural content lives.
# ===========================================================================

@dataclass(frozen=True)
class Lexicon:
    """Maps domain/cultural symbols onto bit signatures and named seed families."""

    name: str
    signatures: Dict[str, Tuple[int, ...]]
    families: Dict[str, List[str]]
    notes: str = ""

    def seed(self, family: str) -> Seed:
        symbols = self.families[family]
        rows = [self.signatures[s] for s in symbols]
        return Seed.from_signatures(rows, labels=symbols)

    def seed_from_symbols(self, symbols: Sequence[str]) -> Seed:
        rows = [self.signatures[s] for s in symbols]
        return Seed.from_signatures(rows, labels=list(symbols))


# Ifá/Odù reference lexicon. Signatures and families are kept consistent with
# the production ``stfx_memory.seed_registry`` so the two never drift.
IFA_ODU = Lexicon(
    name="ifa_odu",
    signatures={
        "Ogbe": (0, 0, 0, 0), "Oyeku": (1, 1, 1, 1),
        "Iwori": (1, 0, 0, 1), "Odi": (0, 1, 1, 0),
        "Irosun": (0, 0, 1, 1), "Owonrin": (1, 1, 0, 0),
        "Obara": (0, 1, 1, 1), "Okanran": (1, 1, 1, 0),
        "Ogunda": (0, 0, 0, 1), "Osa": (1, 0, 0, 0),
        "Ika": (1, 1, 0, 1), "Oturupon": (1, 0, 1, 1),
        "Otura": (0, 1, 0, 0), "Irete": (0, 0, 1, 0),
        "Ose": (0, 1, 0, 1), "Ofun": (1, 0, 1, 0),
    },
    families={
        "primary":      ["Ogbe", "Oyeku", "Iwori", "Odi"],
        "transitional": ["Irosun", "Owonrin", "Obara", "Okanran"],
        "rhythmic":     ["Ogunda", "Osa", "Ika", "Oturupon"],
        "alternating":  ["Otura", "Irete", "Ose", "Ofun"],
    },
    notes="Longe (1998) 4-bit Odu codings; one binding among many possible.",
)


# ===========================================================================
# Self-test (known-answer against STFX seed-family invariants).
# ===========================================================================

# --- Read-only inward lineage -------------------------------------------------
# A cell's address (r_0..r_d, c_0..c_d) names one seed entry per level. Reading
# that chain is read-only "inward" access: nothing is materialised, and the
# pm1 product of the chain is the cell value. Negating the seed (mirror)
# leaves every address and every (r_t, c_t) pair unchanged and flips only the
# signs, so polarity and lineage/direction are independent axes.

class LineageEntry(NamedTuple):
    """One level of a cell's lineage: address digits and the seed entry read there."""
    level: int
    row_digit: int
    col_digit: int
    entry: int


def lineage_at_address(seed_matrix: Any, row_addr: Sequence[int], col_addr: Sequence[int],
                       *, pm1: bool = False, mirror: bool = False) -> Tuple[LineageEntry, ...]:
    """Per-level seed entries (s_0, ..., s_d) behind one field cell. Read-only, O(k).

    Same address convention as cell_at_address (outermost digit first,
    depth = k - 1). mirror=True reads the negated seed -S (bit complement).
    With pm1=True the product of the entries equals
    cell_at_address(seed, row_addr, col_addr, pm1=True), times (-1)**k when
    mirrored.
    """
    bits = _as_bit_seed(seed_matrix)
    if mirror:
        bits = 1 - bits
    s = bits.shape[0]
    r, c = _check_addr(row_addr, s), _check_addr(col_addr, s)
    if len(r) != len(c):
        raise ValueError("row_addr and col_addr must have equal length")
    vals = bits_to_pm1(bits) if pm1 else bits
    return tuple(LineageEntry(t, rt, ct, int(vals[rt, ct])) for t, (rt, ct) in enumerate(zip(r, c)))


def lineage_at(seed_matrix: Any, row: int, col: int, depth: int,
               *, pm1: bool = False, mirror: bool = False) -> Tuple[LineageEntry, ...]:
    """lineage_at_address for integer (row, col) at depth."""
    s = _as_bit_seed(seed_matrix).shape[0]
    return lineage_at_address(seed_matrix, index_to_address(row, depth, s),
                              index_to_address(col, depth, s), pm1=pm1, mirror=mirror)


if __name__ == "__main__":
    # (density, unique rows, complementary pairs, fully paired) at depth 3.
    expected = {
        "primary":      (0.5000, 32, 16, True),
        "transitional": (0.5020, 146, 65, False),
        "rhythmic":     (0.5000, 256, 0, False),
        "alternating":  (0.5020, 146, 65, False),
    }
    print("stfx_core.kernel self-test:")
    all_ok = True
    for fam, (ed, eu, ep, ev) in expected.items():
        st = CDCPState(seed=IFA_ODU.seed(fam), depth=3)
        s = st.stats()
        ok = (abs(s["density"] - ed) < 5e-4
              and s["unique_rows"] == eu
              and s["complementary_pairs"] == ep
              and s["complementarity_verified"] is ev
              and seed_complement_closed(st.seed.as_list()) is ev)
        all_ok = all_ok and ok
        print(f"  {fam:13s} density={s['density']:.4f} unique={s['unique_rows']:<4d} "
              f"pairs={s['complementary_pairs']:<4d} ratio={s['pairing_ratio']:.4f} "
              f"verified={s['complementarity_verified']!s:5s} {'OK' if ok else 'MISMATCH'}")
    print("ALL OK" if all_ok else "FAILURES PRESENT")


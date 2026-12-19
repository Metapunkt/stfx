"""Reference O(k) interpreter for STFX v0.1 / v0.2 scripts, wired to stfx_core.

This module executes validated STFX scripts without ever materialising a full
2D field: every row, cell, tile, exclusion test, twin lookup, and summary runs
in O(k) (or O(C^k) / O(tile_cells * k) for manifested outputs) on top of
stfx_core.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dataclass_field
import hashlib
import itertools
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union
import unicodedata
from urllib.parse import unquote, urlparse

import numpy as np
from stfx_core import (
    Seed as CoreSeed,
    address_to_index,
    bits_to_pm1,
    cell_at_address,
    pm1_to_bits,
    row_at_address,
    seed_complement_closed as core_seed_complement_closed,
)

from .ast import (
    AddrItem,
    AndTest,
    ApplyDecl,
    CellTarget,
    ConstantTest,
    EveryDigitTest,
    ExpandExpr,
    LatentDecl,
    LevelTest,
    MaskDecl,
    MirrorExpr,
    NotTest,
    OrTest,
    ReadDecl,
    RowTarget,
    RowTest,
    Script,
    SeedDecl,
    TileTarget,
)
from .errors import StfxRuntimeError
from .lexicons import BUILTIN_LEXICONS, Lexicon, get_lexicon
from .log import (
    build_close_entry,
    build_genesis_entry,
    build_realise_entry,
    canonical_json,
    fingerprint_source,
    format_log,
)
from .parser import parse_script
from .validator import check_script


def _resolve_symbol(name: str, lexicons: Sequence[Lexicon]) -> str:
    norm = unicodedata.normalize("NFC", name)
    for lex in lexicons:
        resolved = lex.resolve_name(norm)
        if resolved is not None:
            return resolved
    return norm


def _addr_to_index_safe(addr: Sequence[int], base: int) -> int:
    if base == 1:
        return 0
    return address_to_index(addr, base=base)


def _cell_at_address_general(
    seed_matrix: np.ndarray,
    row_addr: Sequence[int],
    col_addr: Sequence[int],
    *,
    pm1: bool = False,
) -> int:
    """O(k) cell lookup delegating to stfx_core for square seeds and using the
    identical Kronecker-factor formula for general R x C seeds."""
    if seed_matrix.shape[0] == seed_matrix.shape[1]:
        return cell_at_address(seed_matrix, row_addr, col_addr, pm1=pm1)
    sp = bits_to_pm1(seed_matrix)
    v = 1
    for rt, ct in zip(row_addr, col_addr):
        v *= int(sp[rt, ct])
    return v if pm1 else (v + 1) // 2


def _row_at_address_general(
    seed_matrix: np.ndarray,
    row_addr: Sequence[int],
    *,
    pm1: bool = False,
) -> np.ndarray:
    """O(C^k) single-row lookup delegating to stfx_core for square seeds and
    using the identical 1D Kronecker product for general R x C seeds."""
    if seed_matrix.shape[0] == seed_matrix.shape[1]:
        return row_at_address(seed_matrix, row_addr, pm1=pm1)
    sp = bits_to_pm1(seed_matrix)
    vec = sp[row_addr[0]].copy()
    for rt in row_addr[1:]:
        vec = np.kron(vec, sp[rt])
    vec = vec.astype(int)
    return vec if pm1 else pm1_to_bits(vec)


def _pattern_hash(bits: Union[np.ndarray, int]) -> str:
    arr = np.asarray(bits, dtype=int)
    if arr.ndim == 0:
        arr = arr.reshape(1)
    return hashlib.sha256(arr.tobytes()).hexdigest()[:12]


@dataclass(frozen=True)
class FieldSpec:
    """Resolved field specification (never materialises the 2D field)."""

    name: str
    seed_name: str
    seed_matrix: np.ndarray
    row_labels: Tuple[Optional[str], ...]
    rows: int
    cols: int
    depth: int
    k: int
    mirrored: bool
    operator_ref: str

    @property
    def shape(self) -> Tuple[int, int]:
        return (self.rows ** self.k, self.cols ** self.k)

    @property
    def label_to_index(self) -> Dict[str, int]:
        return {lbl: i for i, lbl in enumerate(self.row_labels) if lbl is not None}

    @property
    def is_complement_closed(self) -> bool:
        return core_seed_complement_closed(self.seed_matrix)

    @property
    def seed_fingerprint(self) -> str:
        labels = tuple(lbl for lbl in self.row_labels if lbl is not None)
        return CoreSeed.from_array(self.seed_matrix, labels=labels).fingerprint()


@dataclass(frozen=True)
class ClosureResult:
    """Manifested result of a single close statement."""

    name: str
    field_name: str
    target: str  # "row" | "cell" | "tile"
    address: Tuple[Any, ...]
    row_index: Optional[int]
    col_index: Optional[int]
    bits: Union[np.ndarray, int]
    pm1: Union[np.ndarray, int]
    pattern_hash: str
    density: float
    provenance: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "field_name": self.field_name,
            "target": self.target,
            "address": [list(x) if isinstance(x, tuple) else x for x in self.address],
            "row_index": self.row_index,
            "col_index": self.col_index,
            "bits": int(self.bits) if isinstance(self.bits, (int, np.integer)) else self.bits.tolist(),
            "pm1": int(self.pm1) if isinstance(self.pm1, (int, np.integer)) else self.pm1.tolist(),
            "pattern_hash": self.pattern_hash,
            "density": self.density,
            "provenance": dict(self.provenance),
        }


@dataclass(frozen=True)
class TwinResult:
    """Ìbejì twin(s) for a manifested row closure."""

    closure_name: str
    field_name: str
    address: Tuple[int, ...]
    twin_addresses: List[Tuple[int, ...]]
    bits: np.ndarray
    pm1: np.ndarray
    pattern_hash: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "closure_name": self.closure_name,
            "field_name": self.field_name,
            "address": list(self.address),
            "twin_addresses": [list(a) for a in self.twin_addresses],
            "bits": self.bits.tolist(),
            "pm1": self.pm1.tolist(),
            "pattern_hash": self.pattern_hash,
        }


@dataclass(frozen=True)
class SummaryResult:
    """Summary of seeds, fields, laws, rules, and closures without materialising fields."""

    script_title: Optional[str]
    seeds: List[Dict[str, Any]]
    fields: List[Dict[str, Any]]
    laws_verified: List[Dict[str, Any]]
    rule_count: int
    closure_count: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            "script_title": self.script_title,
            "seeds": [dict(s) for s in self.seeds],
            "fields": [dict(f) for f in self.fields],
            "laws_verified": [dict(l) for l in self.laws_verified],
            "rule_count": self.rule_count,
            "closure_count": self.closure_count,
        }


@dataclass(frozen=True)
class RenderResult:
    """Structured palette binding for a render declaration."""

    target: str
    medium: str
    palette: Dict[int, str]
    hex_grid: Optional[Any] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "medium": self.medium,
            "palette": {str(k): v for k, v in sorted(self.palette.items())},
            "hex_grid": self.hex_grid,
        }


def render_ascii(
    bits: Union[np.ndarray, int],
    palette: Optional[Dict[int, str]] = None,
    *,
    chars: Tuple[str, str] = (".", "#"),
) -> str:
    """Render a manifested bit cell, 1D row, or 2D tile as compact ASCII."""
    c0, c1 = chars
    if isinstance(bits, (int, np.integer)):
        return c1 if int(bits) == 1 else c0
    arr = np.asarray(bits, dtype=int)
    if arr.ndim == 1:
        return "".join(c1 if int(v) == 1 else c0 for v in arr)
    if arr.ndim == 2:
        return "\n".join("".join(c1 if int(v) == 1 else c0 for v in row) for row in arr)
    raise ValueError(f"Unsupported bit array ndim={arr.ndim}")



@dataclass(frozen=True)
class MaskOpResult:
    """Result of executing a v0.2 'mask ... = mask_from_field ...' statement."""

    name: str
    field_name: str
    native_size: int
    target_size: int
    resample: str
    resampled: bool
    loss_note: str
    mirrored: bool
    input_sha256: str
    output_sha256: str
    map_trace_sha256: str
    mask: np.ndarray

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "field_name": self.field_name,
            "native_size": self.native_size,
            "target_size": self.target_size,
            "resample": self.resample,
            "resampled": self.resampled,
            "loss_note": self.loss_note,
            "mirrored": self.mirrored,
            "input_sha256": self.input_sha256,
            "output_sha256": self.output_sha256,
            "map_trace_sha256": self.map_trace_sha256,
        }


@dataclass(frozen=True)
class ApplyOpResult:
    """Result of executing a v0.2 'apply ... to ... mode ...' statement."""

    mask_name: str
    latent_name: str
    latent_b_name: Optional[str]
    mode: str
    strength: Optional[float]
    mean_before: float
    mean_after: float
    var_before: float
    var_after: float
    input_sha256: str
    output_sha256: str
    out_path: Optional[str]
    out_file_sha256: Optional[str]
    map_trace_sha256: str
    latent: np.ndarray

    def to_dict(self) -> Dict[str, Any]:
        return {
            "mask_name": self.mask_name,
            "latent_name": self.latent_name,
            "latent_b_name": self.latent_b_name,
            "mode": self.mode,
            "strength": self.strength,
            "mean_before": self.mean_before,
            "mean_after": self.mean_after,
            "var_before": self.var_before,
            "var_after": self.var_after,
            "input_sha256": self.input_sha256,
            "output_sha256": self.output_sha256,
            "out_path": self.out_path,
            "out_file_sha256": self.out_file_sha256,
            "map_trace_sha256": self.map_trace_sha256,
        }


@dataclass(frozen=True)
class ReadOpResult:
    """Result of executing a v0.2 'read ... at depth ...' statement."""

    latent_name: str
    depth: int
    base: int
    n_samples: int
    occupied_cells: int
    total_cells: int
    max_occupancy: int
    projected: bool
    variance_kept: Optional[float]
    is_odd: Optional[bool]
    input_sha256: str
    output_sha256: str
    map_trace_sha256: str
    occupancy: np.ndarray

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latent_name": self.latent_name,
            "depth": self.depth,
            "base": self.base,
            "n_samples": self.n_samples,
            "occupied_cells": self.occupied_cells,
            "total_cells": self.total_cells,
            "max_occupancy": self.max_occupancy,
            "projected": self.projected,
            "variance_kept": self.variance_kept,
            "is_odd": self.is_odd,
            "input_sha256": self.input_sha256,
            "output_sha256": self.output_sha256,
            "map_trace_sha256": self.map_trace_sha256,
        }


@dataclass
class ExecutionResult:
    """Complete output of executing an STFX script."""

    script: Script
    source_fingerprint: str
    fields: Dict[str, FieldSpec]
    closures: Dict[str, ClosureResult]
    twins: Dict[str, TwinResult]
    summary: Optional[SummaryResult]
    renders: List[RenderResult]
    log_entries: List[Dict[str, Any]]
    masks: Dict[str, MaskOpResult] = dataclass_field(default_factory=dict)
    applies: List[ApplyOpResult] = dataclass_field(default_factory=list)
    reads: List[ReadOpResult] = dataclass_field(default_factory=list)

    def format_log(self) -> str:
        """Format emitted log entries as canonical .stfxl JSON Lines."""
        return format_log(self.log_entries)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "filename": self.script.filename,
            "title": self.script.metadata.title,
            "source_fingerprint": self.source_fingerprint,
            "direction": self.script.effective_direction,
            "fields": {
                name: {
                    "name": f.name,
                    "seed_name": f.seed_name,
                    "rows": f.rows,
                    "cols": f.cols,
                    "depth": f.depth,
                    "k": f.k,
                    "shape": list(f.shape),
                    "mirrored": f.mirrored,
                    "operator_ref": f.operator_ref,
                    "seed_complement_closed": f.is_complement_closed,
                }
                for name, f in self.fields.items()
            },
            "closures": {name: c.to_dict() for name, c in self.closures.items()},
            "twins": {name: t.to_dict() for name, t in self.twins.items()},
            "summary": self.summary.to_dict() if self.summary is not None else None,
            "renders": [r.to_dict() for r in self.renders],
            "masks": {name: m.to_dict() for name, m in self.masks.items()},
            "applies": [a.to_dict() for a in self.applies],
            "reads": [r.to_dict() for r in self.reads],
            "log_entries": list(self.log_entries),
        }


def eval_row_test(
    test: RowTest,
    field: FieldSpec,
    row_addr: Tuple[int, ...],
    *,
    lexicons: Optional[Sequence[Lexicon]] = None,
) -> bool:
    """Evaluate a RowTest predicate on a k-digit row address in O(k) time.

    Mathematically, a Kronecker product of +-1 seed rows is constant iff every
    factor seed row along row_addr is constant (invariant under mirror).
    """
    active_lexicons: Sequence[Lexicon] = (
        lexicons if lexicons is not None else tuple(BUILTIN_LEXICONS.values())
    )
    if isinstance(test, ConstantTest):
        return all(
            bool(np.all(field.seed_matrix[d] == field.seed_matrix[d, 0]))
            for d in row_addr
        )
    if isinstance(test, LevelTest):
        canon = _resolve_symbol(test.label, active_lexicons)
        target_idx = field.label_to_index.get(canon)
        if target_idx is None:
            return False
        return row_addr[test.level - 1] == target_idx
    if isinstance(test, EveryDigitTest):
        label_map = field.label_to_index
        allowed = {
            label_map[_resolve_symbol(lbl, active_lexicons)]
            for lbl in test.labels
            if _resolve_symbol(lbl, active_lexicons) in label_map
        }
        return all(d in allowed for d in row_addr)
    if isinstance(test, NotTest):
        return not eval_row_test(test.operand, field, row_addr, lexicons=active_lexicons)
    if isinstance(test, AndTest):
        return eval_row_test(test.left, field, row_addr, lexicons=active_lexicons) and eval_row_test(
            test.right, field, row_addr, lexicons=active_lexicons
        )
    if isinstance(test, OrTest):
        return eval_row_test(test.left, field, row_addr, lexicons=active_lexicons) or eval_row_test(
            test.right, field, row_addr, lexicons=active_lexicons
        )
    raise TypeError(f"Unsupported RowTest node: {type(test).__name__}")


def _resolve_seed_decl(
    seed_decl: SeedDecl,
    loaded_lexicons: Sequence[Lexicon],
    lexicon_by_name: Dict[str, Lexicon],
) -> Tuple[np.ndarray, Tuple[Optional[str], ...]]:
    if seed_decl.family_body is not None:
        lex = lexicon_by_name[seed_decl.family_body.lexicon]
        members = lex.families[seed_decl.family_body.family]
        rows = [lex.signatures[m] for m in members]
        return np.array(rows, dtype=int), tuple(members)

    assert seed_decl.rows is not None
    matrix_rows: List[Tuple[int, ...]] = []
    labels: List[Optional[str]] = []
    for row in seed_decl.rows:
        canon_label: Optional[str] = None
        if row.label is not None:
            canon_label = _resolve_symbol(row.label, loaded_lexicons)
        if row.notation == "lexicon":
            assert canon_label is not None
            sig: Optional[Tuple[int, ...]] = None
            for lex in loaded_lexicons:
                sig = lex.resolve_signature(canon_label)
                if sig is not None:
                    break
            assert sig is not None
            bits = sig
        else:
            assert row.bits is not None
            bits = row.bits
        matrix_rows.append(bits)
        labels.append(canon_label)
    return np.array(matrix_rows, dtype=int), tuple(labels)


def _resolve_addr_items(
    items: Sequence[AddrItem],
    field: FieldSpec,
    lexicons: Sequence[Lexicon],
) -> Tuple[Tuple[int, ...], List[Union[str, int]]]:
    digits: List[int] = []
    log_items: List[Union[str, int]] = []
    label_map = field.label_to_index
    for item in items:
        if isinstance(item, int):
            digits.append(item)
            lbl = field.row_labels[item]
            log_items.append(lbl if lbl is not None else item)
        else:
            canon = _resolve_symbol(item, lexicons)
            idx = label_map[canon]
            digits.append(idx)
            log_items.append(canon)
    return tuple(digits), log_items


def _map_palette_grid(bits: Union[np.ndarray, int], palette: Dict[int, str]) -> Optional[Any]:
    if isinstance(bits, (int, np.integer)):
        return palette[int(bits)]
    arr = np.asarray(bits, dtype=int)
    if arr.size > 65536:
        return None
    if arr.ndim == 1:
        return [palette[int(v)] for v in arr]
    if arr.ndim == 2:
        return [[palette[int(v)] for v in row] for row in arr]
    return None



def _resolve_latent_path(uri: str, script_filename: str, *, for_output: bool = False) -> Path:
    if uri.startswith("file://"):
        parsed = urlparse(uri)
        return Path(unquote(parsed.path))
    p = Path(uri)
    if p.is_absolute():
        return p
    if script_filename != "<string>":
        candidate = Path(script_filename).resolve().parent / p
        if for_output or candidate.exists():
            return candidate
    return p


def _sha256_bytes(data: bytes) -> str:
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def _sha256_array(arr: np.ndarray, *, dtype: Any) -> str:
    c = np.ascontiguousarray(arr, dtype=dtype)
    return _sha256_bytes(c.tobytes())


def _extract_map_trace_sha(trace_json: str) -> str:
    return f"sha256:{json.loads(trace_json)['sha256']}"


def run_script(
    text: str,
    *,
    filename: str = "<string>",
    by: Optional[Dict[str, Any]] = None,
    at: Optional[str] = None,
    emit_log: bool = True,
) -> ExecutionResult:
    """Parse, validate, and execute an STFX v0.1 script in O(k) via stfx_core."""
    script = parse_script(text, filename=filename)
    # Run structural static checks; exclusion rules are enforced at runtime below
    # so violations raise StfxRuntimeError naming the rule.
    errors = check_script(script, check_exclusions=False)
    if errors:
        raise errors[0]

    source_fp = fingerprint_source(text)

    # 1. Lexicons and optional modules (lazy import for mapper@1)
    loaded_lexicons: List[Lexicon] = []
    lexicon_by_name: Dict[str, Lexicon] = {}
    has_mapper = False
    for use in script.uses:
        if use.kind == "module":
            if use.ref == "mapper@1":
                has_mapper = True
            continue
        lex = get_lexicon(use.ref)
        assert lex is not None
        loaded_lexicons.append(lex)
        lexicon_by_name[lex.name] = lex

    stfx_mapper_mod: Any = None
    genesis_modules: Optional[List[Dict[str, Any]]] = None
    if has_mapper:
        try:
            import stfx_mapper as stfx_mapper_mod  # type: ignore[no-redef]
        except ImportError as exc:
            raise StfxRuntimeError(
                "Module 'mapper@1' requires the optional 'stfx-mapper' package, which is not installed.",
                filename=filename,
            ) from exc
        genesis_modules = [
            {
                "name": "mapper",
                "version": 1,
                "package_version": str(getattr(stfx_mapper_mod, "__version__", "unknown")),
            }
        ]

    # 2. Seeds
    seeds_data: Dict[str, Tuple[np.ndarray, Tuple[Optional[str], ...]]] = {}
    for seed_decl in script.seeds:
        seeds_data[seed_decl.name] = _resolve_seed_decl(
            seed_decl, loaded_lexicons, lexicon_by_name
        )

    # 3. Fields (metadata only — never materialised)
    fields: Dict[str, FieldSpec] = {}
    for fdecl in script.fields:
        if isinstance(fdecl.expr, ExpandExpr):
            smat, slabels = seeds_data[fdecl.expr.seed]
            fields[fdecl.name] = FieldSpec(
                name=fdecl.name,
                seed_name=fdecl.expr.seed,
                seed_matrix=smat,
                row_labels=slabels,
                rows=int(smat.shape[0]),
                cols=int(smat.shape[1]),
                depth=fdecl.expr.depth,
                k=fdecl.expr.depth + 1,
                mirrored=False,
                operator_ref=fdecl.expr.operator,
            )
        elif isinstance(fdecl.expr, MirrorExpr):
            base_f = fields[fdecl.expr.field]
            fields[fdecl.name] = FieldSpec(
                name=fdecl.name,
                seed_name=base_f.seed_name,
                seed_matrix=base_f.seed_matrix,
                row_labels=base_f.row_labels,
                rows=base_f.rows,
                cols=base_f.cols,
                depth=base_f.depth,
                k=base_f.k,
                mirrored=not base_f.mirrored,
                operator_ref=base_f.operator_ref,
            )

    # 4. Rules grouped by field
    rules_by_field: Dict[str, List[Tuple[str, str, RowTest]]] = {}
    for rule in script.rules:
        rules_by_field.setdefault(rule.field, []).append((rule.name, rule.reason, rule.test))

    # 5. Prepare log genesis if requested
    actor = dict(by) if by is not None else {"kind": "person", "name": "anonymous"}
    log_entries: List[Dict[str, Any]] = []
    if emit_log:
        log_entries.append(
            build_genesis_entry(
                text,
                file=Path(filename).name if filename != "<string>" else "<string>",
                by=actor,
                at=at,
                modules=genesis_modules,
            )
        )

    # 6. Execute closures
    closures: Dict[str, ClosureResult] = {}
    for close in script.closes:
        target = close.target
        field = fields[target.field]

        if isinstance(target, RowTarget):
            row_addr, log_addr = _resolve_addr_items(target.address, field, loaded_lexicons)
            for rname, rreason, rtest in rules_by_field.get(field.name, []):
                if eval_row_test(rtest, field, row_addr, lexicons=loaded_lexicons):
                    raise StfxRuntimeError(
                        f"Closure '{close.name}' excluded by rule '{rname}': {rreason}",
                        line=close.span.line,
                        col=close.span.col,
                        filename=filename,
                    )

            bits = _row_at_address_general(field.seed_matrix, row_addr, pm1=False)
            if field.mirrored:
                bits = 1 - bits
            bits = bits.astype(int)
            pm1 = bits_to_pm1(bits)
            row_idx = _addr_to_index_safe(row_addr, field.rows)
            phash = _pattern_hash(bits)
            density = float(bits.mean())
            prov = {
                "engine": "stfx_core",
                "field": field.name,
                "seed_name": field.seed_name,
                "seed_fingerprint": field.seed_fingerprint,
                "depth": field.depth,
                "mirrored": field.mirrored,
                "target": "row",
                "address": list(row_addr),
                "row_index": row_idx,
                "pattern_hash": phash,
                "pattern_density": density,
            }
            closures[close.name] = ClosureResult(
                name=close.name,
                field_name=field.name,
                target="row",
                address=row_addr,
                row_index=row_idx,
                col_index=None,
                bits=bits,
                pm1=pm1,
                pattern_hash=phash,
                density=density,
                provenance=prov,
            )
            if emit_log:
                log_entries.append(
                    build_close_entry(
                        log_entries[-1],
                        choice={
                            "name": close.name,
                            "field": field.name,
                            "target": "row",
                            "address": log_addr,
                        },
                        by=actor,
                        at=at,
                    )
                )

        elif isinstance(target, CellTarget):
            row_addr = tuple(p.row for p in target.pairs)
            col_addr = tuple(p.col for p in target.pairs)
            pair_addr = tuple((p.row, p.col) for p in target.pairs)
            bit = _cell_at_address_general(field.seed_matrix, row_addr, col_addr, pm1=False)
            if field.mirrored:
                bit = 1 - bit
            bit = int(bit)
            pm1_val = 2 * bit - 1
            row_idx = _addr_to_index_safe(row_addr, field.rows)
            col_idx = _addr_to_index_safe(col_addr, field.cols)
            phash = _pattern_hash(bit)
            density = float(bit)
            prov = {
                "engine": "stfx_core",
                "field": field.name,
                "seed_name": field.seed_name,
                "seed_fingerprint": field.seed_fingerprint,
                "depth": field.depth,
                "mirrored": field.mirrored,
                "target": "cell",
                "address": [list(p) for p in pair_addr],
                "row_index": row_idx,
                "col_index": col_idx,
                "pattern_hash": phash,
                "pattern_density": density,
            }
            closures[close.name] = ClosureResult(
                name=close.name,
                field_name=field.name,
                target="cell",
                address=pair_addr,
                row_index=row_idx,
                col_index=col_idx,
                bits=bit,
                pm1=pm1_val,
                pattern_hash=phash,
                density=density,
                provenance=prov,
            )
            if emit_log:
                log_entries.append(
                    build_close_entry(
                        log_entries[-1],
                        choice={
                            "name": close.name,
                            "field": field.name,
                            "target": "cell",
                            "address": [f"{p.row}.{p.col}" for p in target.pairs],
                        },
                        by=actor,
                        at=at,
                    )
                )

        elif isinstance(target, TileTarget):
            prefix_addr, log_prefix = _resolve_addr_items(target.address, field, loaded_lexicons)
            rem = field.k - len(prefix_addr)
            tile_rows = field.rows ** rem
            tile_cols = field.cols ** field.k
            tile_bits = np.empty((tile_rows, tile_cols), dtype=int)
            col_addrs = list(itertools.product(range(field.cols), repeat=field.k))
            for ri, r_suf in enumerate(itertools.product(range(field.rows), repeat=rem)):
                full_r = prefix_addr + r_suf
                for ci, c_addr in enumerate(col_addrs):
                    val = _cell_at_address_general(field.seed_matrix, full_r, c_addr, pm1=False)
                    tile_bits[ri, ci] = (1 - val) if field.mirrored else val
            pm1_tile = bits_to_pm1(tile_bits)
            phash = _pattern_hash(tile_bits)
            density = float(tile_bits.mean())
            prov = {
                "engine": "stfx_core",
                "field": field.name,
                "seed_name": field.seed_name,
                "seed_fingerprint": field.seed_fingerprint,
                "depth": field.depth,
                "mirrored": field.mirrored,
                "target": "tile",
                "address": list(prefix_addr),
                "wildcard": target.wildcard,
                "tile_shape": [tile_rows, tile_cols],
                "pattern_hash": phash,
                "pattern_density": density,
            }
            closures[close.name] = ClosureResult(
                name=close.name,
                field_name=field.name,
                target="tile",
                address=prefix_addr,
                row_index=None,
                col_index=None,
                bits=tile_bits,
                pm1=pm1_tile,
                pattern_hash=phash,
                density=density,
                provenance=prov,
            )
            if emit_log:
                log_tile_addr: List[Union[str, int]] = list(log_prefix)
                if target.wildcard:
                    log_tile_addr.append("*")
                log_entries.append(
                    build_close_entry(
                        log_entries[-1],
                        choice={
                            "name": close.name,
                            "field": field.name,
                            "target": "tile",
                            "address": log_tile_addr,
                        },
                        by=actor,
                        at=at,
                    )
                )

    # 7. Process keep directives
    summary: Optional[SummaryResult] = None
    twins: Dict[str, TwinResult] = {}

    for keep in script.keeps:
        for item in keep.items:
            if item.kind == "summary":
                seeds_info = [
                    {
                        "name": sname,
                        "rows": int(smat.shape[0]),
                        "cols": int(smat.shape[1]),
                        "complement_closed": core_seed_complement_closed(smat),
                        "labels": list(slabels),
                    }
                    for sname, (smat, slabels) in seeds_data.items()
                ]
                fields_info = [
                    {
                        "name": f.name,
                        "seed_name": f.seed_name,
                        "depth": f.depth,
                        "k": f.k,
                        "shape": list(f.shape),
                        "mirrored": f.mirrored,
                        "operator_ref": f.operator_ref,
                        "seed_complement_closed": f.is_complement_closed,
                    }
                    for f in fields.values()
                ]
                laws_info = [
                    {"law": law.law, "target": law.target, "verified": True}
                    for law in script.laws
                ]
                summary = SummaryResult(
                    script_title=script.metadata.title,
                    seeds=seeds_info,
                    fields=fields_info,
                    laws_verified=laws_info,
                    rule_count=len(script.rules),
                    closure_count=len(closures),
                )
            elif item.kind == "twins":
                assert item.target is not None
                closure = closures[item.target]
                if closure.target != "row":
                    raise StfxRuntimeError(
                        f"'keep twins of {item.target}' requires a row closure (got '{closure.target}').",
                        line=item.span.line,
                        col=item.span.col,
                        filename=filename,
                    )
                field = fields[closure.field_name]
                row_addr = closure.address
                # Map each seed row tuple to its first index for O(1) complement lookup.
                row_lookup: Dict[Tuple[int, ...], int] = {}
                for idx in range(field.rows):
                    key = tuple(int(v) for v in field.seed_matrix[idx])
                    row_lookup.setdefault(key, idx)

                twin_addrs: List[Tuple[int, ...]] = []
                seen_twins: set = set()
                for m, digit in enumerate(row_addr):
                    comp_key = tuple(1 - int(v) for v in field.seed_matrix[digit])
                    tau = row_lookup.get(comp_key)
                    if tau is not None:
                        t_addr = row_addr[:m] + (tau,) + row_addr[m + 1:]
                        if t_addr not in seen_twins:
                            seen_twins.add(t_addr)
                            twin_addrs.append(t_addr)

                if not twin_addrs:
                    raise StfxRuntimeError(
                        f"No Ìbejì twin exists in field '{field.name}' for closure '{closure.name}': "
                        f"seed '{field.seed_name}' has no complement row for any digit in {list(row_addr)}.",
                        line=item.span.line,
                        col=item.span.col,
                        filename=filename,
                    )

                assert isinstance(closure.bits, np.ndarray)
                assert isinstance(closure.pm1, np.ndarray)
                twin_bits = (1 - closure.bits).astype(int)
                twin_pm1 = (-closure.pm1).astype(int)
                twins[item.target] = TwinResult(
                    closure_name=closure.name,
                    field_name=field.name,
                    address=row_addr,
                    twin_addresses=twin_addrs,
                    bits=twin_bits,
                    pm1=twin_pm1,
                    pattern_hash=_pattern_hash(twin_bits),
                )

    # 8. Process render directives
    renders: List[RenderResult] = []
    for rdecl in script.renders:
        palette = {entry.bit: entry.colour for entry in rdecl.palette}
        hex_grid: Optional[Any] = None
        if rdecl.target in closures:
            hex_grid = _map_palette_grid(closures[rdecl.target].bits, palette)
        renders.append(
            RenderResult(
                target=rdecl.target,
                medium=rdecl.medium,
                palette=palette,
                hex_grid=hex_grid,
            )
        )

    # 9. Execute v0.2 mapper statements (when present)
    masks_res: Dict[str, MaskOpResult] = {}
    applies_res: List[ApplyOpResult] = []
    reads_res: List[ReadOpResult] = []

    if script.mapper_stmts:
        assert stfx_mapper_mod is not None
        loaded_latents: Dict[str, Tuple[np.ndarray, str, Path]] = {}

        for stmt in script.mapper_stmts:
            if isinstance(stmt, LatentDecl):
                lpath = _resolve_latent_path(stmt.uri, filename, for_output=False)
                if not lpath.is_file():
                    raise StfxRuntimeError(
                        f"Latent '{stmt.name}' file not found: {lpath}",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    )
                raw_bytes = lpath.read_bytes()
                actual_sha = _sha256_bytes(raw_bytes)
                expected_sha = stmt.sha256.lower()
                if actual_sha != expected_sha:
                    raise StfxRuntimeError(
                        f"SHA-256 mismatch for latent '{stmt.name}' ({lpath}): "
                        f"expected {expected_sha}, got {actual_sha}.",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    )
                try:
                    arr = np.load(lpath, allow_pickle=False)
                except Exception as exc:
                    raise StfxRuntimeError(
                        f"Failed to load latent '{stmt.name}' from '{lpath}': {exc}",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    ) from exc
                if not isinstance(arr, np.ndarray):
                    raise StfxRuntimeError(
                        f"Latent '{stmt.name}' must be a single .npy array, got {type(arr).__name__}.",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    )
                loaded_latents[stmt.name] = (arr, actual_sha, lpath)

            elif isinstance(stmt, MaskDecl):
                fspec = fields[stmt.field]
                try:
                    mres = stfx_mapper_mod.mask_from_field(
                        fspec.seed_matrix,
                        fspec.depth,
                        target_size=stmt.target_size,
                        resample=stmt.resample,
                    )
                except Exception as exc:
                    raise StfxRuntimeError(
                        f"mask_from_field failed for mask '{stmt.name}': {exc}",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    ) from exc
                mask_arr = (-mres.mask if fspec.mirrored else mres.mask).astype(np.int64)
                in_desc = {
                    "field": fspec.name,
                    "seed_fingerprint": fspec.seed_fingerprint,
                    "depth": fspec.depth,
                    "mirrored": fspec.mirrored,
                }
                in_sha = _sha256_bytes(canonical_json(in_desc))
                out_sha = _sha256_array(mask_arr, dtype=np.int64)
                params = {
                    "name": stmt.name,
                    "field": fspec.name,
                    "depth": fspec.depth,
                    "mirrored": fspec.mirrored,
                    "native_size": int(mres.native_size),
                    "target_size": int(mres.target_size),
                    "resample": str(mres.resample),
                    "resampled": bool(mres.resampled),
                    "loss_note": str(mres.loss_note),
                }
                trace_sha = _extract_map_trace_sha(
                    stfx_mapper_mod.map_trace(
                        {
                            "module": "mapper@1",
                            "operation": "mask_from_field",
                            "input_sha256": in_sha,
                            "output_sha256": out_sha,
                            "params": params,
                        }
                    )
                )
                masks_res[stmt.name] = MaskOpResult(
                    name=stmt.name,
                    field_name=fspec.name,
                    native_size=int(mres.native_size),
                    target_size=int(mres.target_size),
                    resample=str(mres.resample),
                    resampled=bool(mres.resampled),
                    loss_note=str(mres.loss_note),
                    mirrored=fspec.mirrored,
                    input_sha256=in_sha,
                    output_sha256=out_sha,
                    map_trace_sha256=trace_sha,
                    mask=mask_arr,
                )
                if emit_log:
                    log_entries.append(
                        build_realise_entry(
                            log_entries[-1],
                            module="mapper@1",
                            operation="mask_from_field",
                            params=params,
                            input_sha256=in_sha,
                            output_sha256=out_sha,
                            map_trace_sha256=trace_sha,
                            by=actor,
                            at=at,
                        )
                    )

            elif isinstance(stmt, ApplyDecl):
                m_op = masks_res[stmt.mask]
                z_arr, z_sha, _ = loaded_latents[stmt.latent]
                zb_arr: Optional[np.ndarray] = None
                zb_sha: Optional[str] = None
                if stmt.latent_b is not None:
                    zb_arr, zb_sha, _ = loaded_latents[stmt.latent_b]

                try:
                    if stmt.mode == "flip":
                        ares = stfx_mapper_mod.apply_mask(z_arr, m_op.mask, mode="flip")
                        out_arr = ares.latent
                        mean_before = float(ares.mean_before)
                        var_before = float(ares.var_before)
                        if stmt.strength is not None and stmt.strength < 1.0:
                            s = float(stmt.strength)
                            z_f64 = np.asarray(z_arr, dtype=np.float64)
                            out_arr = (1.0 - s) * z_f64 + s * out_arr
                            mean_after = float(np.mean(out_arr))
                            var_after = float(np.var(out_arr))
                        else:
                            mean_after = float(ares.mean_after)
                            var_after = float(ares.var_after)
                    elif stmt.mode == "blend":
                        s = 0.5 if stmt.strength is None else float(stmt.strength)
                        alpha = math.sqrt(max(0.0, 1.0 - s))
                        beta = math.sqrt(max(0.0, s))
                        blend_b = zb_arr if zb_arr is not None else (-np.asarray(z_arr, dtype=np.float64))
                        ares = stfx_mapper_mod.apply_mask(
                            z_arr,
                            m_op.mask,
                            mode="blend",
                            latent_b=blend_b,
                            alpha=alpha,
                            beta=beta,
                        )
                        out_arr = ares.latent
                        mean_before = float(ares.mean_before)
                        mean_after = float(ares.mean_after)
                        var_before = float(ares.var_before)
                        var_after = float(ares.var_after)
                    elif stmt.mode == "gate":
                        fill_val = 0.0 if stmt.strength is None else float(stmt.strength)
                        ares = stfx_mapper_mod.apply_mask(
                            z_arr,
                            m_op.mask,
                            mode="gate",
                            fill=fill_val,
                        )
                        out_arr = ares.latent
                        mean_before = float(ares.mean_before)
                        mean_after = float(ares.mean_after)
                        var_before = float(ares.var_before)
                        var_after = float(ares.var_after)
                    else:
                        raise ValueError(f"Unsupported apply mode {stmt.mode!r}")
                except Exception as exc:
                    raise StfxRuntimeError(
                        f"apply '{stmt.mask}' to '{stmt.latent}' failed: {exc}",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    ) from exc

                out_sha = _sha256_array(out_arr, dtype=np.float64)
                out_file_str: Optional[str] = None
                out_file_sha: Optional[str] = None
                if stmt.out_path is not None:
                    opath = _resolve_latent_path(stmt.out_path, filename, for_output=True)
                    opath.parent.mkdir(parents=True, exist_ok=True)
                    np.save(opath, out_arr)
                    out_file_str = str(opath)
                    out_file_sha = _sha256_bytes(opath.read_bytes())

                params = {
                    "mask": stmt.mask,
                    "mask_sha256": m_op.output_sha256,
                    "latent": stmt.latent,
                    "mode": stmt.mode,
                    "mean_before": mean_before,
                    "mean_after": mean_after,
                    "var_before": var_before,
                    "var_after": var_after,
                }
                if stmt.latent_b is not None:
                    params["latent_b"] = stmt.latent_b
                    params["latent_b_sha256"] = zb_sha
                if stmt.strength is not None:
                    params["strength"] = float(stmt.strength)
                if out_file_sha is not None:
                    params["out_file"] = stmt.out_path
                    params["out_file_sha256"] = out_file_sha

                trace_sha = _extract_map_trace_sha(
                    stfx_mapper_mod.map_trace(
                        {
                            "module": "mapper@1",
                            "operation": "apply",
                            "input_sha256": z_sha,
                            "output_sha256": out_sha,
                            "params": params,
                        }
                    )
                )
                applies_res.append(
                    ApplyOpResult(
                        mask_name=stmt.mask,
                        latent_name=stmt.latent,
                        latent_b_name=stmt.latent_b,
                        mode=stmt.mode,
                        strength=stmt.strength,
                        mean_before=mean_before,
                        mean_after=mean_after,
                        var_before=var_before,
                        var_after=var_after,
                        input_sha256=z_sha,
                        output_sha256=out_sha,
                        out_path=out_file_str,
                        out_file_sha256=out_file_sha,
                        map_trace_sha256=trace_sha,
                        latent=out_arr,
                    )
                )
                if emit_log:
                    log_entries.append(
                        build_realise_entry(
                            log_entries[-1],
                            module="mapper@1",
                            operation="apply",
                            params=params,
                            input_sha256=z_sha,
                            output_sha256=out_sha,
                            map_trace_sha256=trace_sha,
                            by=actor,
                            at=at,
                        )
                    )

            elif isinstance(stmt, ReadDecl):
                z_arr, z_sha, _ = loaded_latents[stmt.latent]
                try:
                    z_f64 = np.asarray(z_arr, dtype=np.float64)
                    projected = False
                    variance_kept: Optional[float] = None
                    is_odd: Optional[bool] = None

                    if (
                        z_f64.ndim == 2
                        and z_f64.shape[1] == 2
                        and z_f64.shape[0] > 0
                        and bool(np.all((z_f64 >= 0.0) & (z_f64 <= 1.0)))
                    ):
                        samples = z_f64
                        uv = z_f64
                    else:
                        if z_f64.ndim == 2 and z_f64.shape[1] >= 2:
                            samples = z_f64
                        elif z_f64.ndim >= 3 and z_f64.shape[-3] >= 2:
                            # (..., C, H, W) -> (N, C)
                            moved = np.moveaxis(z_f64, -3, -1)
                            samples = moved.reshape(-1, moved.shape[-1])
                        else:
                            raise ValueError(
                                f"Unsupported array shape {z_f64.shape} for 'read'; "
                                "expected (N, D >= 2) or (..., C >= 2, H, W)."
                            )
                        proj = stfx_mapper_mod.PCAProjection(center=False).project(samples)
                        sq = stfx_mapper_mod.fit_to_square(proj.xy, symmetric=True)
                        uv = sq.uv
                        projected = True
                        variance_kept = float(proj.variance_kept)
                        is_odd = bool(proj.is_odd)

                    row_addrs, col_addrs = stfx_mapper_mod.address_points(
                        uv, stmt.depth, base=stmt.base
                    )
                    occ = stfx_mapper_mod.occupancy(
                        row_addrs, col_addrs, base=stmt.base
                    )
                    sr = stfx_mapper_mod.signed_reading(
                        samples,
                        row_addrs,
                        col_addrs,
                        functional=lambda pts: pts[:, 0],
                        base=stmt.base,
                    )
                except Exception as exc:
                    raise StfxRuntimeError(
                        f"read '{stmt.latent}' at depth {stmt.depth} failed: {exc}",
                        line=stmt.span.line,
                        col=stmt.span.col,
                        filename=filename,
                    ) from exc

                occ_int = np.asarray(occ, dtype=np.int64)
                out_sha = _sha256_array(occ_int, dtype=np.int64)
                n_samples = int(samples.shape[0])
                occupied_cells = int(np.count_nonzero(occ_int))
                total_cells = int(occ_int.size)
                max_occ = int(np.max(occ_int)) if occ_int.size > 0 else 0
                valid_means = sr.means[~np.isnan(sr.means)]
                mean_of_means = float(np.mean(valid_means)) if valid_means.size > 0 else 0.0

                params = {
                    "latent": stmt.latent,
                    "depth": stmt.depth,
                    "base": stmt.base,
                    "n_samples": n_samples,
                    "occupied_cells": occupied_cells,
                    "total_cells": total_cells,
                    "max_occupancy": max_occ,
                    "projected": projected,
                    "signed_reading_mean": mean_of_means,
                }
                if variance_kept is not None:
                    params["variance_kept"] = variance_kept
                if is_odd is not None:
                    params["is_odd"] = is_odd

                trace_sha = _extract_map_trace_sha(
                    stfx_mapper_mod.map_trace(
                        {
                            "module": "mapper@1",
                            "operation": "read",
                            "input_sha256": z_sha,
                            "output_sha256": out_sha,
                            "params": params,
                        }
                    )
                )
                reads_res.append(
                    ReadOpResult(
                        latent_name=stmt.latent,
                        depth=stmt.depth,
                        base=stmt.base,
                        n_samples=n_samples,
                        occupied_cells=occupied_cells,
                        total_cells=total_cells,
                        max_occupancy=max_occ,
                        projected=projected,
                        variance_kept=variance_kept,
                        is_odd=is_odd,
                        input_sha256=z_sha,
                        output_sha256=out_sha,
                        map_trace_sha256=trace_sha,
                        occupancy=occ_int,
                    )
                )
                if emit_log:
                    log_entries.append(
                        build_realise_entry(
                            log_entries[-1],
                            module="mapper@1",
                            operation="read",
                            params=params,
                            input_sha256=z_sha,
                            output_sha256=out_sha,
                            map_trace_sha256=trace_sha,
                            by=actor,
                            at=at,
                        )
                    )

    return ExecutionResult(
        script=script,
        source_fingerprint=source_fp,
        fields=fields,
        closures=closures,
        twins=twins,
        summary=summary,
        renders=renders,
        log_entries=log_entries,
        masks=masks_res,
        applies=applies_res,
        reads=reads_res,
    )


def run_file(
    path: Union[str, Path],
    *,
    by: Optional[Dict[str, Any]] = None,
    at: Optional[str] = None,
    emit_log: bool = True,
) -> ExecutionResult:
    """Read, parse, validate, and execute an STFX script file."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    return run_script(text, filename=str(p), by=by, at=at, emit_log=emit_log)

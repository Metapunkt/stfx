"""Immutable AST node definitions for STFX v0.1 / v0.2 scripts.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple, Union


@dataclass(frozen=True)
class Span:
    """1-based source location (line and column)."""

    line: int
    col: int


@dataclass(frozen=True)
class Header:
    version: str
    span: Span


@dataclass(frozen=True)
class Metadata:
    title: Optional[str]
    authors: Tuple[str, ...]
    credits: Tuple[str, ...]
    sources: Tuple[str, ...]
    span: Span


@dataclass(frozen=True)
class UseDecl:
    kind: str  # "lexicon" or "module"
    ref: str   # e.g. "ifa_odu@1"
    span: Span


@dataclass(frozen=True)
class DirectionSetting:
    direction: str  # "outward"
    span: Span


@dataclass(frozen=True)
class SeedRow:
    label: Optional[str]
    bits: Optional[Tuple[int, ...]]
    notation: str  # "bits", "pm1", or "lexicon"
    span: Span


@dataclass(frozen=True)
class FamilySeedBody:
    family: str
    lexicon: str
    span: Span


@dataclass(frozen=True)
class SeedDecl:
    name: str
    rows_dim: int
    cols_dim: int
    rows: Optional[Tuple[SeedRow, ...]]
    family_body: Optional[FamilySeedBody]
    span: Span


@dataclass(frozen=True)
class ExpandExpr:
    seed: str
    operator: str
    depth: int
    span: Span


@dataclass(frozen=True)
class MirrorExpr:
    field: str
    span: Span


FieldExpr = Union[ExpandExpr, MirrorExpr]


@dataclass(frozen=True)
class FieldDecl:
    name: str
    expr: FieldExpr
    span: Span


@dataclass(frozen=True)
class LawDecl:
    law: str
    target: str
    span: Span


@dataclass(frozen=True)
class ConstantTest:
    span: Span


@dataclass(frozen=True)
class LevelTest:
    level: int
    label: str
    span: Span


@dataclass(frozen=True)
class EveryDigitTest:
    labels: Tuple[str, ...]
    span: Span


@dataclass(frozen=True)
class NotTest:
    operand: "RowTest"
    span: Span


@dataclass(frozen=True)
class AndTest:
    left: "RowTest"
    right: "RowTest"
    span: Span


@dataclass(frozen=True)
class OrTest:
    left: "RowTest"
    right: "RowTest"
    span: Span


RowTest = Union[ConstantTest, LevelTest, EveryDigitTest, NotTest, AndTest, OrTest]


@dataclass(frozen=True)
class RuleDecl:
    name: str
    reason: str
    field: str
    test: RowTest
    span: Span


AddrItem = Union[str, int]


@dataclass(frozen=True)
class RowTarget:
    field: str
    address: Tuple[AddrItem, ...]
    span: Span


@dataclass(frozen=True)
class CellPair:
    row: int
    col: int
    span: Span


@dataclass(frozen=True)
class CellTarget:
    field: str
    pairs: Tuple[CellPair, ...]
    span: Span


@dataclass(frozen=True)
class TileTarget:
    field: str
    address: Tuple[AddrItem, ...]
    wildcard: bool
    span: Span


CloseTarget = Union[RowTarget, CellTarget, TileTarget]


@dataclass(frozen=True)
class CloseDecl:
    name: str
    target: CloseTarget
    span: Span


@dataclass(frozen=True)
class KeepItem:
    kind: str  # "summary" or "twins"
    target: Optional[str]
    span: Span


@dataclass(frozen=True)
class KeepDecl:
    items: Tuple[KeepItem, ...]
    span: Span


@dataclass(frozen=True)
class PaletteEntry:
    bit: int
    colour: str
    span: Span


@dataclass(frozen=True)
class RenderDecl:
    target: str
    medium: str
    palette: Tuple[PaletteEntry, ...]
    span: Span


@dataclass(frozen=True)
class LatentDecl:
    name: str
    uri: str
    sha256: str
    span: Span


@dataclass(frozen=True)
class MaskDecl:
    name: str
    field: str
    target_size: Optional[int]
    resample: str
    span: Span


@dataclass(frozen=True)
class ApplyDecl:
    mask: str
    latent: str
    latent_b: Optional[str]
    mode: str
    strength: Optional[float]
    out_path: Optional[str]
    span: Span


@dataclass(frozen=True)
class ReadDecl:
    latent: str
    depth: int
    base: int
    span: Span


MapperStmt = Union[LatentDecl, MaskDecl, ApplyDecl, ReadDecl]


@dataclass(frozen=True)
class Script:
    header: Header
    metadata: Metadata
    uses: Tuple[UseDecl, ...]
    direction: Optional[DirectionSetting]
    seeds: Tuple[SeedDecl, ...]
    fields: Tuple[FieldDecl, ...]
    laws: Tuple[LawDecl, ...]
    rules: Tuple[RuleDecl, ...]
    closes: Tuple[CloseDecl, ...]
    keeps: Tuple[KeepDecl, ...]
    renders: Tuple[RenderDecl, ...]
    mapper_stmts: Tuple[MapperStmt, ...] = ()
    filename: str = "<string>"

    @property
    def effective_direction(self) -> str:
        """Direction defaults to 'outward' when omitted."""
        return self.direction.direction if self.direction is not None else "outward"

"""Recursive-descent parser for STFX v0.1 / v0.2 scripts.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple, Union

from .ast import (
    AddrItem,
    AndTest,
    ApplyDecl,
    CellPair,
    CellTarget,
    CloseDecl,
    CloseTarget,
    ConstantTest,
    DirectionSetting,
    EveryDigitTest,
    ExpandExpr,
    FamilySeedBody,
    FieldDecl,
    FieldExpr,
    Header,
    KeepDecl,
    KeepItem,
    LatentDecl,
    LawDecl,
    LevelTest,
    MapperStmt,
    MaskDecl,
    Metadata,
    MirrorExpr,
    NotTest,
    OrTest,
    PaletteEntry,
    ReadDecl,
    RenderDecl,
    RowTarget,
    RowTest,
    RuleDecl,
    Script,
    SeedDecl,
    SeedRow,
    Span,
    TileTarget,
    UseDecl,
)
from .errors import StfxParseError
from .lexer import Token, tokenize

_MAPPER_V01_REJECTED = frozenset({"mask", "select", "filter", "latent", "apply", "read"})
_MAPPER_V02_STMT_KEYWORDS = frozenset({"latent", "mask", "apply", "read"})
_REMOVED_MAPPER_KEYWORDS = frozenset({"select", "filter"})
_RESERVED_KEYWORDS = frozenset({"admit", "rewrite", "budget", "realise"})


class _Parser:
    def __init__(self, tokens: List[Token], filename: str) -> None:
        self.tokens = tokens
        self.pos = 0
        self.filename = filename
        self.version = "0.1"

    def peek(self, offset: int = 0) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self) -> Token:
        tok = self.peek()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def error(self, message: str, tok: Optional[Token] = None) -> StfxParseError:
        t = tok if tok is not None else self.peek()
        return StfxParseError(message, line=t.line, col=t.col, filename=self.filename)

    def check_kind(self, kind: str) -> bool:
        return self.peek().kind == kind

    def check_kw(self, kw: str) -> bool:
        t = self.peek()
        return t.kind == "IDENT" and t.value == kw

    def expect_kind(self, kind: str, desc: Optional[str] = None) -> Token:
        t = self.peek()
        if t.kind != kind:
            expected = desc or kind
            raise self.error(f"Expected {expected}, got {t.kind} ({t.value!r}).", t)
        return self.advance()

    def expect_kw(self, kw: str) -> Token:
        t = self.peek()
        if t.kind != "IDENT" or t.value != kw:
            raise self.error(f"Expected keyword '{kw}', got {t.value!r}.", t)
        return self.advance()

    def expect_nl(self) -> None:
        t = self.peek()
        if t.kind != "NL":
            raise self.error(
                f"Expected end of line, got {t.kind} ({t.value!r}).", t
            )
        self.advance()

    def _check_removed_or_reserved_statement(self) -> None:
        t = self.peek()
        if t.kind != "IDENT":
            return
        if t.value == "polarity":
            raise self.error(
                "Script-wide 'polarity' setting was removed in STFX v0.1; "
                "polarity is per-field only via 'field G = mirror F'.",
                t,
            )
        if self.version == "0.1" and t.value in _MAPPER_V01_REJECTED:
            raise self.error(
                f"Mapper statement '{t.value}' is not part of core STFX v0.1; "
                "use 'stfx 0.2' with 'use module mapper@1'.",
                t,
            )
        if t.value in _REMOVED_MAPPER_KEYWORDS:
            raise self.error(
                f"Mapper statement '{t.value}' is not supported; use fixed verbs "
                "'latent', 'mask', 'apply', and 'read' under 'use module mapper@1'.",
                t,
            )
        if t.value in _RESERVED_KEYWORDS:
            raise self.error(
                f"Statement '{t.value}' is reserved and not part of core STFX v0.1.",
                t,
            )

    # ------------------------------------------------------------------
    # Top-level Script
    # ------------------------------------------------------------------

    def parse_script(self) -> Script:
        header = self._parse_header()
        self.version = header.version
        metadata = self._parse_metadata()
        uses = self._parse_uses()
        direction = self._parse_direction()

        self._check_removed_or_reserved_statement()
        if not self.check_kw("seed"):
            raise self.error("Expected at least one 'seed' declaration.")
        seeds: List[SeedDecl] = []
        while self.check_kw("seed"):
            seeds.append(self._parse_seed())

        self._check_removed_or_reserved_statement()
        if not self.check_kw("field"):
            raise self.error("Expected at least one 'field' declaration.")
        fields: List[FieldDecl] = []
        while self.check_kw("field"):
            fields.append(self._parse_field())

        self._check_removed_or_reserved_statement()
        laws: List[LawDecl] = []
        while self.check_kw("law"):
            laws.append(self._parse_law())

        self._check_removed_or_reserved_statement()
        rules: List[RuleDecl] = []
        while self.check_kw("exclude"):
            rules.append(self._parse_exclude())

        self._check_removed_or_reserved_statement()
        closes: List[CloseDecl] = []
        while self.check_kw("close"):
            closes.append(self._parse_close())

        self._check_removed_or_reserved_statement()
        keeps: List[KeepDecl] = []
        while self.check_kw("keep"):
            keeps.append(self._parse_keep())

        self._check_removed_or_reserved_statement()
        renders: List[RenderDecl] = []
        while self.check_kw("render"):
            renders.append(self._parse_render())

        mapper_stmts: List[MapperStmt] = []
        if self.version != "0.1":
            while self.peek().kind == "IDENT" and self.peek().value in _MAPPER_V02_STMT_KEYWORDS:
                mapper_stmts.append(self._parse_mapper_stmt())

        self._check_removed_or_reserved_statement()
        if not self.check_kind("EOF"):
            t = self.peek()
            raise self.error(
                f"Unexpected token {t.value!r} (check section order: "
                "header, metadata, use, direction, seed, field, law, exclude, close, keep, render, mapper).",
                t,
            )

        return Script(
            header=header,
            metadata=metadata,
            uses=tuple(uses),
            direction=direction,
            seeds=tuple(seeds),
            fields=tuple(fields),
            laws=tuple(laws),
            rules=tuple(rules),
            closes=tuple(closes),
            keeps=tuple(keeps),
            renders=tuple(renders),
            mapper_stmts=tuple(mapper_stmts),
            filename=self.filename,
        )

    def _parse_header(self) -> Header:
        kw = self.expect_kw("stfx")
        ver = self.expect_kind("DOT_PAIR", "version (e.g. 0.1)")
        self.expect_nl()
        return Header(version=ver.value, span=Span(kw.line, kw.col))

    def _parse_metadata(self) -> Metadata:
        start_tok = self.peek()
        title: Optional[str] = None
        authors: List[str] = []
        credits: List[str] = []
        sources: List[str] = []

        if self.check_kw("title"):
            self.advance()
            title = self.expect_kind("STRING", "title string").value
            self.expect_nl()

        while self.check_kw("author"):
            self.advance()
            authors.append(self.expect_kind("STRING", "author string").value)
            self.expect_nl()

        while self.check_kw("credit"):
            self.advance()
            credits.append(self.expect_kind("STRING", "credit string").value)
            self.expect_nl()

        while self.check_kw("source"):
            self.advance()
            sources.append(self.expect_kind("STRING", "source string").value)
            self.expect_nl()

        return Metadata(
            title=title,
            authors=tuple(authors),
            credits=tuple(credits),
            sources=tuple(sources),
            span=Span(start_tok.line, start_tok.col),
        )

    def _parse_uses(self) -> List[UseDecl]:
        uses: List[UseDecl] = []
        while self.check_kw("use"):
            kw = self.advance()
            kind_tok = self.expect_kind("IDENT", "'lexicon' or 'module'")
            if kind_tok.value == "module":
                if self.version == "0.1":
                    raise self.error(
                        "'use module' extensions (such as Mapper) are not part of core STFX v0.1; "
                        "use 'stfx 0.2'.",
                        kind_tok,
                    )
                ref = self.expect_kind("VERSIONED_REF", "versioned module reference (e.g. mapper@1)")
                self.expect_nl()
                uses.append(UseDecl(kind="module", ref=ref.value, span=Span(kw.line, kw.col)))
                continue
            if kind_tok.value != "lexicon":
                raise self.error(
                    f"Expected 'lexicon' or 'module' after 'use', got {kind_tok.value!r}.",
                    kind_tok,
                )
            ref = self.expect_kind("VERSIONED_REF", "versioned lexicon reference (e.g. ifa_odu@1)")
            self.expect_nl()
            uses.append(UseDecl(kind="lexicon", ref=ref.value, span=Span(kw.line, kw.col)))
        return uses

    def _parse_direction(self) -> Optional[DirectionSetting]:
        self._check_removed_or_reserved_statement()
        if not self.check_kw("direction"):
            return None
        kw = self.advance()
        val_tok = self.expect_kind("IDENT", "'outward'")
        if val_tok.value == "inward":
            raise self.error(
                "'direction inward' is reserved and not supported in STFX v0.1; "
                "only 'direction outward' (the default) is valid.",
                val_tok,
            )
        if val_tok.value != "outward":
            raise self.error(
                f"Unknown direction {val_tok.value!r}; expected 'outward'.",
                val_tok,
            )
        self.expect_nl()
        if self.check_kw("direction"):
            raise self.error("At most one 'direction' setting is allowed per script.")
        return DirectionSetting(direction="outward", span=Span(kw.line, kw.col))

    # ------------------------------------------------------------------
    # Seeds
    # ------------------------------------------------------------------

    def _parse_seed(self) -> SeedDecl:
        kw = self.expect_kw("seed")
        name_tok = self.expect_kind("IDENT", "seed name")
        self.expect_kind("COLON", "':'")
        self.expect_kw("grid")
        self.expect_kind("LT", "'<'")
        elem_tok = self.expect_kind("IDENT", "'bit'")
        if elem_tok.value != "bit":
            raise self.error(
                f"Unsupported seed element type {elem_tok.value!r}; only 'bit' is defined in STFX v0.1.",
                elem_tok,
            )
        self.expect_kind("GT", "'>'")
        self.expect_kind("LBRACKET", "'['")
        r_tok = self.expect_kind("INT", "row count R")
        self.expect_kind("COMMA", "','")
        c_tok = self.expect_kind("INT", "column count C")
        self.expect_kind("RBRACKET", "']'")
        self.expect_kind("EQ", "'='")

        rows_dim = int(r_tok.value)
        cols_dim = int(c_tok.value)

        if self.check_kw("family"):
            fam_kw = self.advance()
            fam_name = self.expect_kind("IDENT", "family name").value
            self.expect_kw("of")
            lex_name = self.expect_kind("IDENT", "lexicon name").value
            self.expect_nl()
            return SeedDecl(
                name=name_tok.value,
                rows_dim=rows_dim,
                cols_dim=cols_dim,
                rows=None,
                family_body=FamilySeedBody(
                    family=fam_name,
                    lexicon=lex_name,
                    span=Span(fam_kw.line, fam_kw.col),
                ),
                span=Span(kw.line, kw.col),
            )

        self.expect_nl()
        rows: List[SeedRow] = []
        while self.check_kind("IND"):
            rows.append(self._parse_seed_row())

        if not rows:
            raise self.error(
                f"Seed '{name_tok.value}' must declare at least one indented row or a 'family ... of ...' body.",
                name_tok,
            )

        return SeedDecl(
            name=name_tok.value,
            rows_dim=rows_dim,
            cols_dim=cols_dim,
            rows=tuple(rows),
            family_body=None,
            span=Span(kw.line, kw.col),
        )

    def _parse_row_bits(self) -> Tuple[Tuple[int, ...], str]:
        t = self.peek()
        if t.kind == "BITS":
            self.advance()
            return tuple(int(c) for c in t.value), "bits"
        if t.kind == "INT":
            if all(c in ("0", "1") for c in t.value):
                self.advance()
                return tuple(int(c) for c in t.value), "bits"
            raise self.error(
                f"Invalid bit row {t.value!r}; binary seed rows may only contain '0' and '1'.",
                t,
            )
        if t.kind == "LBRACKET":
            self.advance()
            vals: List[int] = []
            first = self.expect_kind("PM1", "'+1' or '-1'")
            vals.append(0 if first.value == "-1" else 1)
            while self.check_kind("COMMA"):
                self.advance()
                nxt = self.expect_kind("PM1", "'+1' or '-1'")
                vals.append(0 if nxt.value == "-1" else 1)
            self.expect_kind("RBRACKET", "']'")
            return tuple(vals), "pm1"
        raise self.error(
            f"Expected bit row (e.g. 0110 or [-1, +1, +1, -1]), got {t.kind} ({t.value!r}).",
            t,
        )

    def _parse_seed_row(self) -> SeedRow:
        self.expect_kind("IND", "indented seed row")
        start = self.peek()
        if start.kind == "IDENT":
            label = self.advance().value
            if self.check_kind("NL"):
                self.advance()
                return SeedRow(
                    label=label,
                    bits=None,
                    notation="lexicon",
                    span=Span(start.line, start.col),
                )
            bits, notation = self._parse_row_bits()
            self.expect_nl()
            return SeedRow(
                label=label,
                bits=bits,
                notation=notation,
                span=Span(start.line, start.col),
            )
        bits, notation = self._parse_row_bits()
        self.expect_nl()
        return SeedRow(
            label=None,
            bits=bits,
            notation=notation,
            span=Span(start.line, start.col),
        )

    # ------------------------------------------------------------------
    # Fields & Laws
    # ------------------------------------------------------------------

    def _parse_field(self) -> FieldDecl:
        kw = self.expect_kw("field")
        name_tok = self.expect_kind("IDENT", "field name")
        self.expect_kind("EQ", "'='")
        expr = self._parse_field_expr()
        self.expect_nl()
        return FieldDecl(name=name_tok.value, expr=expr, span=Span(kw.line, kw.col))

    def _parse_field_expr(self) -> FieldExpr:
        t = self.peek()
        if self.check_kw("expand"):
            self.advance()
            seed_name = self.expect_kind("IDENT", "seed name").value
            self.expect_kw("by")
            op_ref = self.expect_kind("VERSIONED_REF", "versioned operator (e.g. xnor_kron@1)").value
            self.expect_kw("depth")
            depth_tok = self.expect_kind("INT", "non-negative integer depth")
            return ExpandExpr(
                seed=seed_name,
                operator=op_ref,
                depth=int(depth_tok.value),
                span=Span(t.line, t.col),
            )
        if self.check_kw("mirror"):
            self.advance()
            if self.check_kind("LPAREN"):
                raise self.error(
                    "Nested 'mirror (...)' is not expressible directly; "
                    "declare an intermediate field instead (e.g. 'field G = mirror F')."
                )
            target_field = self.expect_kind("IDENT", "field name").value
            return MirrorExpr(field=target_field, span=Span(t.line, t.col))
        raise self.error(
            f"Expected 'expand' or 'mirror' in field expression, got {t.value!r}.",
            t,
        )

    def _parse_law(self) -> LawDecl:
        kw = self.expect_kw("law")
        law_name = self.expect_kind("IDENT", "law name (e.g. ibeji)").value
        target = self.expect_kind("IDENT", "field or seed name").value
        self.expect_nl()
        return LawDecl(law=law_name, target=target, span=Span(kw.line, kw.col))

    # ------------------------------------------------------------------
    # Rules (exclude) & RowTest
    # ------------------------------------------------------------------

    def _parse_exclude(self) -> RuleDecl:
        kw = self.expect_kw("exclude")
        name = self.expect_kind("IDENT", "rule name").value
        reason = self.expect_kind("STRING", "rule reason string").value
        self.expect_kind("COLON", "':'")
        if self.check_kind("NL"):
            self.advance()
            self.expect_kind("IND", "indented predicate line")
        field_name, test = self._parse_predicate()
        self.expect_nl()
        return RuleDecl(
            name=name,
            reason=reason,
            field=field_name,
            test=test,
            span=Span(kw.line, kw.col),
        )

    def _parse_predicate(self) -> Tuple[str, RowTest]:
        self.expect_kw("rows")
        self.expect_kw("of")
        field_name = self.expect_kind("IDENT", "field name").value
        self.expect_kw("where")
        test = self._parse_or_test()
        return field_name, test

    def _parse_or_test(self) -> RowTest:
        node = self._parse_and_test()
        while self.check_kw("or"):
            op = self.advance()
            rhs = self._parse_and_test()
            node = OrTest(left=node, right=rhs, span=Span(op.line, op.col))
        return node

    def _parse_and_test(self) -> RowTest:
        node = self._parse_not_test()
        while self.check_kw("and"):
            op = self.advance()
            rhs = self._parse_not_test()
            node = AndTest(left=node, right=rhs, span=Span(op.line, op.col))
        return node

    def _parse_not_test(self) -> RowTest:
        if self.check_kw("not"):
            op = self.advance()
            operand = self._parse_not_test()
            return NotTest(operand=operand, span=Span(op.line, op.col))
        return self._parse_atom_test()

    def _parse_atom_test(self) -> RowTest:
        t = self.peek()
        if self.check_kw("constant"):
            self.advance()
            return ConstantTest(span=Span(t.line, t.col))

        if self.check_kw("level"):
            self.advance()
            lvl = self.expect_kind("INT", "1-based level integer")
            self.expect_kw("is")
            label = self.expect_kind("IDENT", "seed row label")
            return LevelTest(
                level=int(lvl.value),
                label=label.value,
                span=Span(t.line, t.col),
            )

        if self.check_kw("every"):
            self.advance()
            self.expect_kw("digit")
            self.expect_kw("in")
            self.expect_kind("LBRACE", "'{'")
            labels = [self.expect_kind("IDENT", "seed row label").value]
            while self.check_kind("COMMA"):
                self.advance()
                labels.append(self.expect_kind("IDENT", "seed row label").value)
            self.expect_kind("RBRACE", "'}'")
            return EveryDigitTest(labels=tuple(labels), span=Span(t.line, t.col))

        if self.check_kind("LPAREN"):
            self.advance()
            inner = self._parse_or_test()
            self.expect_kind("RPAREN", "')'")
            return inner

        if self.check_kw("twinned"):
            raise self.error(
                "Predicate 'twinned' was dropped from core STFX v0.1.", t
            )
        if self.check_kw("in"):
            raise self.error(
                "Predicate 'in tile [...]' was dropped from core STFX v0.1.", t
            )

        raise self.error(
            f"Expected row predicate ('constant', 'level N is X', 'every digit in {{...}}', 'not', or '('), "
            f"got {t.kind} ({t.value!r}).",
            t,
        )

    # ------------------------------------------------------------------
    # Closures, Keeps, Renders
    # ------------------------------------------------------------------

    def _parse_addr_item(self) -> AddrItem:
        t = self.peek()
        if t.kind == "IDENT":
            return self.advance().value
        if t.kind == "INT":
            return int(self.advance().value)
        raise self.error(
            f"Expected address item (seed-row label or integer index), got {t.kind} ({t.value!r}).",
            t,
        )

    def _parse_close(self) -> CloseDecl:
        kw = self.expect_kw("close")
        name = self.expect_kind("IDENT", "closure name").value
        self.expect_kind("COLON", "':'")
        target = self._parse_target()
        self.expect_nl()
        return CloseDecl(name=name, target=target, span=Span(kw.line, kw.col))

    def _parse_target(self) -> CloseTarget:
        t = self.peek()
        if self.check_kw("row"):
            self.advance()
            field_name = self.expect_kind("IDENT", "field name").value
            self.expect_kind("LBRACKET", "'['")
            items = [self._parse_addr_item()]
            while self.check_kind("COMMA"):
                self.advance()
                items.append(self._parse_addr_item())
            self.expect_kind("RBRACKET", "']'")
            return RowTarget(
                field=field_name,
                address=tuple(items),
                span=Span(t.line, t.col),
            )

        if self.check_kw("cell"):
            self.advance()
            field_name = self.expect_kind("IDENT", "field name").value
            self.expect_kind("LBRACKET", "'['")
            pairs = [self._parse_cell_pair()]
            while self.check_kind("COMMA"):
                self.advance()
                pairs.append(self._parse_cell_pair())
            self.expect_kind("RBRACKET", "']'")
            return CellTarget(
                field=field_name,
                pairs=tuple(pairs),
                span=Span(t.line, t.col),
            )

        if self.check_kw("tile"):
            self.advance()
            field_name = self.expect_kind("IDENT", "field name").value
            self.expect_kind("LBRACKET", "'['")
            items = [self._parse_addr_item()]
            wildcard = False
            while self.check_kind("COMMA"):
                self.advance()
                if self.check_kind("STAR"):
                    self.advance()
                    wildcard = True
                    break
                items.append(self._parse_addr_item())
            self.expect_kind("RBRACKET", "']'")
            return TileTarget(
                field=field_name,
                address=tuple(items),
                wildcard=wildcard,
                span=Span(t.line, t.col),
            )

        raise self.error(
            f"Expected closure target ('row', 'cell', or 'tile'), got {t.value!r}.",
            t,
        )

    def _parse_cell_pair(self) -> CellPair:
        tok = self.expect_kind("DOT_PAIR", "cell pair 'row.col'")
        left_s, right_s = tok.value.split(".", 1)
        return CellPair(row=int(left_s), col=int(right_s), span=Span(tok.line, tok.col))

    def _parse_keep(self) -> KeepDecl:
        kw = self.expect_kw("keep")
        items = [self._parse_keep_item()]
        while self.check_kind("COMMA"):
            self.advance()
            items.append(self._parse_keep_item())
        self.expect_nl()
        return KeepDecl(items=tuple(items), span=Span(kw.line, kw.col))

    def _parse_keep_item(self) -> KeepItem:
        t = self.peek()
        if self.check_kw("summary"):
            self.advance()
            return KeepItem(kind="summary", target=None, span=Span(t.line, t.col))
        if self.check_kw("twins"):
            self.advance()
            self.expect_kw("of")
            target = self.expect_kind("IDENT", "closure name").value
            return KeepItem(kind="twins", target=target, span=Span(t.line, t.col))
        raise self.error(
            f"Expected 'summary' or 'twins of <name>' in keep statement, got {t.value!r}.",
            t,
        )

    def _parse_render(self) -> RenderDecl:
        kw = self.expect_kw("render")
        target = self.expect_kind("IDENT", "closure or field name").value
        self.expect_kw("as")
        medium = self.expect_kind("IDENT", "render medium").value
        self.expect_kind("COLON", "':'")
        self.expect_nl()

        palette: List[PaletteEntry] = []
        while self.check_kind("IND"):
            self.advance()
            self.expect_kw("palette")
            palette.append(self._parse_palette_entry())
            while self.check_kind("COMMA"):
                self.advance()
                palette.append(self._parse_palette_entry())
            self.expect_nl()

        if not palette:
            raise self.error(
                f"Render block for '{target}' must contain at least one indented 'palette' line.",
                kw,
            )

        return RenderDecl(
            target=target,
            medium=medium,
            palette=tuple(palette),
            span=Span(kw.line, kw.col),
        )

    def _parse_palette_entry(self) -> PaletteEntry:
        bit_tok = self.expect_kind("INT", "'0' or '1'")
        if bit_tok.value not in ("0", "1"):
            raise self.error(
                f"Palette bit must be '0' or '1', got {bit_tok.value!r}.",
                bit_tok,
            )
        self.expect_kind("ARROW", "'->'")
        colour = self.expect_kind("HEX_COLOUR", "hex colour (#RRGGBB)").value
        return PaletteEntry(
            bit=int(bit_tok.value),
            colour=colour,
            span=Span(bit_tok.line, bit_tok.col),
        )

    # ------------------------------------------------------------------
    # Mapper statements (STFX v0.2, use module mapper@1)
    # ------------------------------------------------------------------

    def _parse_float_literal(self) -> float:
        tok = self.peek()
        if tok.kind in ("FLOAT", "DOT_PAIR", "INT", "PM1"):
            self.advance()
            return float(tok.value)
        raise self.error(
            f"Expected numeric float literal, got {tok.kind} ({tok.value!r}).",
            tok,
        )

    def _parse_mapper_stmt(self) -> MapperStmt:
        t = self.peek()
        if t.value == "latent":
            return self._parse_latent()
        if t.value == "mask":
            return self._parse_mask()
        if t.value == "apply":
            return self._parse_apply()
        if t.value == "read":
            return self._parse_read()
        raise self.error(f"Unexpected mapper statement {t.value!r}.", t)

    def _parse_latent(self) -> LatentDecl:
        kw = self.expect_kw("latent")
        name = self.expect_kind("IDENT", "latent name").value
        self.expect_kind("EQ", "'='")
        uri = self.expect_kind("STRING", "latent path or file:// URI string").value
        hash_tok = self.expect_kind("SHA256", "required 'sha256:<64-hex>' hash")
        self.expect_nl()
        return LatentDecl(
            name=name,
            uri=uri,
            sha256=hash_tok.value,
            span=Span(kw.line, kw.col),
        )

    def _parse_mask(self) -> MaskDecl:
        kw = self.expect_kw("mask")
        name = self.expect_kind("IDENT", "mask name").value
        self.expect_kind("EQ", "'='")
        self.expect_kw("mask_from_field")
        field = self.expect_kind("IDENT", "field name").value
        target_size: Optional[int] = None
        resample = "exact"
        if self.check_kw("size"):
            self.advance()
            target_size = int(self.expect_kind("INT", "target mask size").value)
        if self.check_kw("resample"):
            self.advance()
            resample = self.expect_kind("IDENT", "resample mode ('exact', 'block_repeat', 'pool_sign')").value
        self.expect_nl()
        return MaskDecl(
            name=name,
            field=field,
            target_size=target_size,
            resample=resample,
            span=Span(kw.line, kw.col),
        )

    def _parse_apply(self) -> ApplyDecl:
        kw = self.expect_kw("apply")
        mask = self.expect_kind("IDENT", "mask name").value
        self.expect_kw("to")
        latent = self.expect_kind("IDENT", "latent name").value
        latent_b: Optional[str] = None
        if self.check_kw("with"):
            self.advance()
            latent_b = self.expect_kind("IDENT", "secondary latent name").value
        self.expect_kw("mode")
        mode = self.expect_kind("IDENT", "apply mode ('flip', 'blend', 'gate')").value
        strength: Optional[float] = None
        if self.check_kw("strength"):
            self.advance()
            strength = self._parse_float_literal()
        out_path: Optional[str] = None
        if self.check_kw("out"):
            self.advance()
            out_path = self.expect_kind("STRING", "output path string").value
        self.expect_nl()
        return ApplyDecl(
            mask=mask,
            latent=latent,
            latent_b=latent_b,
            mode=mode,
            strength=strength,
            out_path=out_path,
            span=Span(kw.line, kw.col),
        )

    def _parse_read(self) -> ReadDecl:
        kw = self.expect_kw("read")
        latent = self.expect_kind("IDENT", "latent name").value
        self.expect_kw("at")
        self.expect_kw("depth")
        depth = int(self.expect_kind("INT", "read depth").value)
        base = 4
        if self.check_kw("base"):
            self.advance()
            base = int(self.expect_kind("INT", "address base").value)
        self.expect_nl()
        return ReadDecl(
            latent=latent,
            depth=depth,
            base=base,
            span=Span(kw.line, kw.col),
        )


def parse_script(text: str, *, filename: str = "<string>") -> Script:
    """Parse an STFX v0.1 script from a string into a Script AST."""
    tokens = tokenize(text, filename=filename)
    return _Parser(tokens, filename=filename).parse_script()


def parse_file(path: Union[str, Path]) -> Script:
    """Read a UTF-8 STFX v0.1 script file from disk and parse it into a Script AST."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    return parse_script(text, filename=str(p))

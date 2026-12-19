"""Static semantic checker for STFX v0.1 / v0.2 scripts.

Validates all static constraints from the v0.1 specification without
materialising any field: seed dimensions, lexicon signatures and diacritic
resolution, operator versions, depth bounds, O(R) Ìbejì complement-closure
on seeds, O(k) digit-predicate validation and closure exclusion checks,
address bounds for R×C seeds, and render palette completeness.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Set, Tuple, Union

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
    Span,
    TileTarget,
)
from .errors import StfxValidationError
from .lexicons import BUILTIN_OPERATORS, Lexicon, get_lexicon


@dataclass(frozen=True)
class ResolvedSeed:
    name: str
    rows_dim: int
    cols_dim: int
    rows: Tuple[Tuple[int, ...], ...]
    label_to_index: Dict[str, int]
    index_to_label: Dict[int, str]


@dataclass(frozen=True)
class ResolvedField:
    name: str
    seed: ResolvedSeed
    depth: int
    k: int  # depth + 1
    polarity: str  # "original" or "mirror"


def seed_complement_closed(rows: Sequence[Tuple[int, ...]]) -> bool:
    """Return True iff every row in the seed has its bitwise complement in the seed."""
    row_set = set(rows)
    return all(tuple(1 - b for b in r) in row_set for r in rows)


def _is_constant_row(bits: Tuple[int, ...]) -> bool:
    return len(bits) > 0 and all(b == bits[0] for b in bits)


def _resolve_symbol(name: str, lexicons: Sequence[Lexicon]) -> str:
    """Resolve a symbol spelling via loaded lexicons, falling back to NFC."""
    norm = unicodedata.normalize("NFC", name)
    for lex in lexicons:
        resolved = lex.resolve_name(norm)
        if resolved is not None:
            return resolved
    return norm


def _evaluate_row_test(
    test: RowTest,
    digits: Sequence[int],
    seed: ResolvedSeed,
    lexicons: Sequence[Lexicon],
) -> bool:
    """Statically evaluate a digit-predicate RowTest on a k-digit row address."""
    if isinstance(test, ConstantTest):
        return all(_is_constant_row(seed.rows[d]) for d in digits)
    if isinstance(test, LevelTest):
        canon = _resolve_symbol(test.label, lexicons)
        target_idx = seed.label_to_index.get(canon)
        if target_idx is None:
            return False
        return digits[test.level - 1] == target_idx
    if isinstance(test, EveryDigitTest):
        allowed = {
            seed.label_to_index[_resolve_symbol(lbl, lexicons)]
            for lbl in test.labels
            if _resolve_symbol(lbl, lexicons) in seed.label_to_index
        }
        return all(d in allowed for d in digits)
    if isinstance(test, NotTest):
        return not _evaluate_row_test(test.operand, digits, seed, lexicons)
    if isinstance(test, AndTest):
        return _evaluate_row_test(test.left, digits, seed, lexicons) and _evaluate_row_test(
            test.right, digits, seed, lexicons
        )
    if isinstance(test, OrTest):
        return _evaluate_row_test(test.left, digits, seed, lexicons) or _evaluate_row_test(
            test.right, digits, seed, lexicons
        )
    raise TypeError(f"Unsupported RowTest node: {type(test).__name__}")


def check_script(script: Script, *, check_exclusions: bool = True) -> List[StfxValidationError]:
    """Run all static semantic checks on a parsed Script and return all errors."""
    errors: List[StfxValidationError] = []
    fn = script.filename

    def add_err(msg: str, span: Optional[Span] = None) -> None:
        errors.append(
            StfxValidationError(
                msg,
                line=span.line if span else None,
                col=span.col if span else None,
                filename=fn,
            )
        )

    # 1. Header version
    if script.header.version not in ("0.1", "0.2"):
        add_err(
            f"Unsupported STFX version '{script.header.version}'; expected '0.1' or '0.2'.",
            script.header.span,
        )

    # 2. Lexicons and modules
    loaded_lexicons: List[Lexicon] = []
    lexicon_by_name: Dict[str, Lexicon] = {}
    seen_lex_refs: Set[str] = set()
    loaded_modules: Set[str] = set()
    for use in script.uses:
        if use.kind == "module":
            if script.header.version == "0.1":
                add_err(
                    f"'use module {use.ref}' requires 'stfx 0.2' (not part of core v0.1).",
                    use.span,
                )
                continue
            if use.ref in loaded_modules:
                add_err(f"Duplicate module import '{use.ref}'.", use.span)
                continue
            if use.ref != "mapper@1":
                add_err(
                    f"Unknown module '{use.ref}'; known modules: mapper@1.",
                    use.span,
                )
                continue
            loaded_modules.add(use.ref)
            continue

        if use.ref in seen_lex_refs:
            add_err(f"Duplicate lexicon import '{use.ref}'.", use.span)
            continue
        seen_lex_refs.add(use.ref)
        lex = get_lexicon(use.ref)
        if lex is None:
            add_err(
                f"Unknown lexicon '{use.ref}'; known lexicons: ifa_odu@1.",
                use.span,
            )
            continue
        loaded_lexicons.append(lex)
        lexicon_by_name[lex.name] = lex

    # 3. Seeds
    resolved_seeds: Dict[str, ResolvedSeed] = {}
    for seed_decl in script.seeds:
        if seed_decl.name in resolved_seeds:
            add_err(f"Duplicate seed declaration '{seed_decl.name}'.", seed_decl.span)
            continue

        r_dim = seed_decl.rows_dim
        c_dim = seed_decl.cols_dim
        if r_dim < 1 or c_dim < 1:
            add_err(
                f"Seed '{seed_decl.name}' dimensions must satisfy R >= 1 and C >= 1; got [{r_dim}, {c_dim}].",
                seed_decl.span,
            )
            continue

        resolved_rows: List[Tuple[int, ...]] = []
        label_to_index: Dict[str, int] = {}
        index_to_label: Dict[int, str] = {}
        seed_ok = True

        if seed_decl.family_body is not None:
            fb = seed_decl.family_body
            lex = lexicon_by_name.get(fb.lexicon)
            if lex is None:
                add_err(
                    f"Seed '{seed_decl.name}' references lexicon '{fb.lexicon}' which was not imported via 'use lexicon'.",
                    fb.span,
                )
                continue
            fam_symbols = lex.families.get(fb.family)
            if fam_symbols is None:
                add_err(
                    f"Lexicon '{lex.ref}' has no seed family '{fb.family}'.",
                    fb.span,
                )
                continue
            if len(fam_symbols) != r_dim or lex.signature_length != c_dim:
                add_err(
                    f"Family '{fb.family}' of '{lex.ref}' has shape [{len(fam_symbols)}, {lex.signature_length}], "
                    f"which does not match declared seed shape [{r_dim}, {c_dim}].",
                    fb.span,
                )
                continue
            for idx, sym in enumerate(fam_symbols):
                resolved_rows.append(lex.signatures[sym])
                label_to_index[sym] = idx
                index_to_label[idx] = sym
        else:
            assert seed_decl.rows is not None
            if len(seed_decl.rows) != r_dim:
                add_err(
                    f"Seed '{seed_decl.name}' declares {r_dim} rows, but {len(seed_decl.rows)} rows were given.",
                    seed_decl.span,
                )
                seed_ok = False

            for idx, row in enumerate(seed_decl.rows):
                canonical_label: Optional[str] = None
                lex_sig: Optional[Tuple[int, ...]] = None

                if row.label is not None:
                    canonical_label = _resolve_symbol(row.label, loaded_lexicons)
                    if canonical_label in label_to_index:
                        add_err(
                            f"Duplicate row label '{row.label}' (resolves to '{canonical_label}') in seed '{seed_decl.name}'.",
                            row.span,
                        )
                        seed_ok = False
                    else:
                        label_to_index[canonical_label] = idx
                        index_to_label[idx] = canonical_label

                    for lex in loaded_lexicons:
                        sig = lex.resolve_signature(row.label)
                        if sig is not None:
                            lex_sig = sig
                            break

                if row.bits is None:
                    # Label-only row: bits must come from a loaded lexicon
                    if lex_sig is None:
                        add_err(
                            f"Label-only seed row '{row.label}' in seed '{seed_decl.name}' "
                            "could not be resolved from any loaded lexicon.",
                            row.span,
                        )
                        seed_ok = False
                        continue
                    row_bits = lex_sig
                else:
                    row_bits = row.bits
                    if lex_sig is not None and row_bits != lex_sig:
                        expected_str = "".join(str(b) for b in lex_sig)
                        actual_str = "".join(str(b) for b in row_bits)
                        add_err(
                            f"Row '{row.label}' in seed '{seed_decl.name}' has bits '{actual_str}', "
                            f"which does not match lexicon signature '{expected_str}'.",
                            row.span,
                        )
                        seed_ok = False

                if len(row_bits) != c_dim:
                    add_err(
                        f"Row {idx} of seed '{seed_decl.name}' has {len(row_bits)} columns, expected {c_dim}.",
                        row.span,
                    )
                    seed_ok = False
                    continue

                resolved_rows.append(row_bits)

        if seed_ok and len(resolved_rows) == r_dim:
            resolved_seeds[seed_decl.name] = ResolvedSeed(
                name=seed_decl.name,
                rows_dim=r_dim,
                cols_dim=c_dim,
                rows=tuple(resolved_rows),
                label_to_index=label_to_index,
                index_to_label=index_to_label,
            )

    # 4. Fields
    resolved_fields: Dict[str, ResolvedField] = {}
    for field_decl in script.fields:
        if field_decl.name in resolved_fields:
            add_err(f"Duplicate field declaration '{field_decl.name}'.", field_decl.span)
            continue
        if field_decl.name in resolved_seeds:
            add_err(
                f"Field name '{field_decl.name}' collides with a declared seed name.",
                field_decl.span,
            )
            continue

        expr = field_decl.expr
        if isinstance(expr, ExpandExpr):
            seed = resolved_seeds.get(expr.seed)
            if seed is None:
                add_err(
                    f"Field '{field_decl.name}' references undeclared or invalid seed '{expr.seed}'.",
                    expr.span,
                )
                continue
            if expr.operator not in BUILTIN_OPERATORS:
                add_err(
                    f"Unsupported operator '{expr.operator}' in field '{field_decl.name}'; "
                    f"supported v0.1 operators: {', '.join(BUILTIN_OPERATORS)}.",
                    expr.span,
                )
                continue
            if expr.depth < 0:
                add_err(
                    f"Depth must be >= 0 in field '{field_decl.name}'; got {expr.depth}.",
                    expr.span,
                )
                continue
            resolved_fields[field_decl.name] = ResolvedField(
                name=field_decl.name,
                seed=seed,
                depth=expr.depth,
                k=expr.depth + 1,
                polarity="original",
            )
        elif isinstance(expr, MirrorExpr):
            if expr.field in resolved_seeds and expr.field not in resolved_fields:
                add_err(
                    f"'mirror' operand '{expr.field}' is a seed, not a field; "
                    "canon restricts 'mirror' to fields (negating a seed negates the field only for odd k).",
                    expr.span,
                )
                continue
            src = resolved_fields.get(expr.field)
            if src is None:
                add_err(
                    f"Field '{field_decl.name}' mirrors undeclared field '{expr.field}'.",
                    expr.span,
                )
                continue
            new_polarity = "mirror" if src.polarity == "original" else "original"
            resolved_fields[field_decl.name] = ResolvedField(
                name=field_decl.name,
                seed=src.seed,
                depth=src.depth,
                k=src.k,
                polarity=new_polarity,
            )

    # 5. Laws (law ibeji)
    for law in script.laws:
        if law.law != "ibeji":
            add_err(
                f"Unknown law '{law.law}'; only 'ibeji' is defined in STFX v0.1.",
                law.span,
            )
            continue
        target_seed: Optional[ResolvedSeed] = None
        if law.target in resolved_fields:
            target_seed = resolved_fields[law.target].seed
        elif law.target in resolved_seeds:
            target_seed = resolved_seeds[law.target]
        else:
            add_err(
                f"Law 'ibeji' references undeclared field or seed '{law.target}'.",
                law.span,
            )
            continue

        if not seed_complement_closed(target_seed.rows):
            row_set = set(target_seed.rows)
            missing = [
                "".join(str(b) for b in r)
                for r in target_seed.rows
                if tuple(1 - b for b in r) not in row_set
            ]
            add_err(
                f"Law 'ibeji {law.target}' fails: seed '{target_seed.name}' is not complement-closed "
                f"(unpaired row(s): {', '.join(missing)}).",
                law.span,
            )

    # 6. Rules (exclude)
    seen_rules: Set[str] = set()
    rules_by_field: Dict[str, List[Tuple[str, RowTest]]] = {}

    def _validate_row_test(test: RowTest, field_info: ResolvedField, rule_name: str) -> bool:
        ok = True
        if isinstance(test, ConstantTest):
            return True
        if isinstance(test, LevelTest):
            if test.level < 1 or test.level > field_info.k:
                add_err(
                    f"Rule '{rule_name}': level {test.level} is out of bounds for field '{field_info.name}' "
                    f"(valid levels: 1..{field_info.k}).",
                    test.span,
                )
                ok = False
            canon = _resolve_symbol(test.label, loaded_lexicons)
            if canon not in field_info.seed.label_to_index:
                add_err(
                    f"Rule '{rule_name}': label '{test.label}' is not a row label of seed '{field_info.seed.name}'.",
                    test.span,
                )
                ok = False
            return ok
        if isinstance(test, EveryDigitTest):
            for lbl in test.labels:
                canon = _resolve_symbol(lbl, loaded_lexicons)
                if canon not in field_info.seed.label_to_index:
                    add_err(
                        f"Rule '{rule_name}': label '{lbl}' in 'every digit in {{...}}' "
                        f"is not a row label of seed '{field_info.seed.name}'.",
                        test.span,
                    )
                    ok = False
            return ok
        if isinstance(test, NotTest):
            return _validate_row_test(test.operand, field_info, rule_name)
        if isinstance(test, (AndTest, OrTest)):
            left_ok = _validate_row_test(test.left, field_info, rule_name)
            right_ok = _validate_row_test(test.right, field_info, rule_name)
            return left_ok and right_ok
        return ok

    for rule in script.rules:
        if rule.name in seen_rules:
            add_err(f"Duplicate rule declaration '{rule.name}'.", rule.span)
            continue
        seen_rules.add(rule.name)
        field_info = resolved_fields.get(rule.field)
        if field_info is None:
            add_err(
                f"Rule '{rule.name}' references undeclared field '{rule.field}'.",
                rule.span,
            )
            continue
        if _validate_row_test(rule.test, field_info, rule.name):
            rules_by_field.setdefault(rule.field, []).append((rule.name, rule.test))

    # 7. Closures (close)
    declared_closes: Set[str] = set()

    def _resolve_row_addr_items(
        items: Sequence[AddrItem],
        field_info: ResolvedField,
        close_name: str,
        span: Span,
    ) -> Optional[List[int]]:
        digits: List[int] = []
        ok = True
        for item in items:
            if isinstance(item, int):
                if item < 0 or item >= field_info.seed.rows_dim:
                    add_err(
                        f"Closure '{close_name}': row index {item} out of bounds for seed "
                        f"'{field_info.seed.name}' (valid: 0..{field_info.seed.rows_dim - 1}).",
                        span,
                    )
                    ok = False
                else:
                    digits.append(item)
            else:
                canon = _resolve_symbol(item, loaded_lexicons)
                idx = field_info.seed.label_to_index.get(canon)
                if idx is None:
                    add_err(
                        f"Closure '{close_name}': label '{item}' is not a row label of seed '{field_info.seed.name}'.",
                        span,
                    )
                    ok = False
                else:
                    digits.append(idx)
        return digits if ok else None

    for close in script.closes:
        if close.name in declared_closes:
            add_err(f"Duplicate closure declaration '{close.name}'.", close.span)
            continue
        declared_closes.add(close.name)

        target = close.target
        field_info = resolved_fields.get(target.field)
        if field_info is None:
            add_err(
                f"Closure '{close.name}' targets undeclared field '{target.field}'.",
                target.span,
            )
            continue

        if isinstance(target, RowTarget):
            if len(target.address) != field_info.k:
                add_err(
                    f"Closure '{close.name}': row address has {len(target.address)} items, "
                    f"expected k = {field_info.k} (depth {field_info.depth} + 1).",
                    target.span,
                )
                continue
            digits = _resolve_row_addr_items(target.address, field_info, close.name, target.span)
            if digits is not None and check_exclusions:
                for rname, rtest in rules_by_field.get(target.field, []):
                    if _evaluate_row_test(rtest, digits, field_info.seed, loaded_lexicons):
                        add_err(
                            f"Closure '{close.name}' hits row excluded by rule '{rname}'.",
                            close.span,
                        )
        elif isinstance(target, CellTarget):
            if len(target.pairs) != field_info.k:
                add_err(
                    f"Closure '{close.name}': cell address has {len(target.pairs)} pairs, "
                    f"expected k = {field_info.k} (depth {field_info.depth} + 1).",
                    target.span,
                )
                continue
            for pair in target.pairs:
                if pair.row < 0 or pair.row >= field_info.seed.rows_dim:
                    add_err(
                        f"Closure '{close.name}': cell row digit {pair.row} out of bounds "
                        f"(valid: 0..{field_info.seed.rows_dim - 1}).",
                        pair.span,
                    )
                if pair.col < 0 or pair.col >= field_info.seed.cols_dim:
                    add_err(
                        f"Closure '{close.name}': cell column digit {pair.col} out of bounds "
                        f"(valid: 0..{field_info.seed.cols_dim - 1}).",
                        pair.span,
                    )
        elif isinstance(target, TileTarget):
            if len(target.address) > field_info.k:
                add_err(
                    f"Closure '{close.name}': tile address prefix has {len(target.address)} items, "
                    f"at most k = {field_info.k} allowed.",
                    target.span,
                )
                continue
            _resolve_row_addr_items(target.address, field_info, close.name, target.span)

    # 8. Keeps
    for keep in script.keeps:
        for item in keep.items:
            if item.kind == "twins":
                assert item.target is not None
                if item.target not in declared_closes:
                    add_err(
                        f"'keep twins of {item.target}' references undeclared closure '{item.target}'.",
                        item.span,
                    )

    # 9. Renders
    for render in script.renders:
        if render.target not in declared_closes and render.target not in resolved_fields:
            add_err(
                f"Render target '{render.target}' is not a declared closure or field.",
                render.span,
            )
        seen_bits: Set[int] = set()
        for entry in render.palette:
            if entry.bit in seen_bits:
                add_err(
                    f"Duplicate palette entry for bit '{entry.bit}' in render of '{render.target}'.",
                    entry.span,
                )
            seen_bits.add(entry.bit)
        missing_bits = {0, 1} - seen_bits
        if missing_bits:
            missing_str = ", ".join(str(b) for b in sorted(missing_bits))
            add_err(
                f"Render palette for '{render.target}' must cover both 0 and 1 (missing: {missing_str}).",
                render.span,
            )

    # 10. Mapper statements (STFX v0.2, use module mapper@1)
    if script.mapper_stmts:
        if "mapper@1" not in loaded_modules:
            add_err(
                "Mapper statements ('latent', 'mask', 'apply', 'read') require 'use module mapper@1'.",
                script.mapper_stmts[0].span,
            )

        sha256_re = re.compile(r"^sha256:[0-9a-fA-F]{64}$")
        declared_latents: Set[str] = set()
        declared_masks: Set[str] = set()

        for stmt in script.mapper_stmts:
            if isinstance(stmt, LatentDecl):
                if stmt.name in declared_latents:
                    add_err(f"Duplicate latent declaration '{stmt.name}'.", stmt.span)
                else:
                    declared_latents.add(stmt.name)
                if not stmt.uri.strip():
                    add_err(f"Latent '{stmt.name}' path/URI must be non-empty.", stmt.span)
                if not sha256_re.match(stmt.sha256):
                    add_err(
                        f"Latent '{stmt.name}' has invalid SHA-256 hash {stmt.sha256!r}; "
                        "expected 'sha256:' followed by exactly 64 hex digits.",
                        stmt.span,
                    )

            elif isinstance(stmt, MaskDecl):
                if stmt.name in declared_masks:
                    add_err(f"Duplicate mask declaration '{stmt.name}'.", stmt.span)
                else:
                    declared_masks.add(stmt.name)
                if stmt.field not in resolved_fields:
                    add_err(
                        f"Mask '{stmt.name}' references undeclared field '{stmt.field}'.",
                        stmt.span,
                    )
                else:
                    finfo = resolved_fields[stmt.field]
                    if finfo.seed.rows_dim != finfo.seed.cols_dim:
                        add_err(
                            f"Mask '{stmt.name}': mask_from_field requires a square seed field, "
                            f"but '{stmt.field}' has seed shape [{finfo.seed.rows_dim}, {finfo.seed.cols_dim}].",
                            stmt.span,
                        )
                if stmt.resample not in ("exact", "block_repeat", "pool_sign"):
                    add_err(
                        f"Mask '{stmt.name}': unsupported resample mode {stmt.resample!r}; "
                        "expected 'exact', 'block_repeat', or 'pool_sign'.",
                        stmt.span,
                    )
                if stmt.target_size is not None and stmt.target_size < 1:
                    add_err(
                        f"Mask '{stmt.name}': target size must be >= 1, got {stmt.target_size}.",
                        stmt.span,
                    )

            elif isinstance(stmt, ApplyDecl):
                if stmt.mask not in declared_masks:
                    add_err(
                        f"'apply' references undeclared mask '{stmt.mask}'.",
                        stmt.span,
                    )
                if stmt.latent not in declared_latents:
                    add_err(
                        f"'apply' references undeclared latent '{stmt.latent}'.",
                        stmt.span,
                    )
                if stmt.latent_b is not None:
                    if stmt.latent_b not in declared_latents:
                        add_err(
                            f"'apply ... with {stmt.latent_b}' references undeclared latent '{stmt.latent_b}'.",
                            stmt.span,
                        )
                    if stmt.mode != "blend":
                        add_err(
                            f"'apply ... with {stmt.latent_b}' is only valid with mode 'blend' (got {stmt.mode!r}).",
                            stmt.span,
                        )
                if stmt.mode not in ("flip", "blend", "gate"):
                    add_err(
                        f"Unsupported apply mode {stmt.mode!r}; expected 'flip', 'blend', or 'gate'.",
                        stmt.span,
                    )
                if stmt.strength is not None and stmt.mode in ("flip", "blend"):
                    if not (0.0 <= stmt.strength <= 1.0):
                        add_err(
                            f"Apply strength for mode '{stmt.mode}' must lie in [0.0, 1.0], got {stmt.strength}.",
                            stmt.span,
                        )

            elif isinstance(stmt, ReadDecl):
                if stmt.latent not in declared_latents:
                    add_err(
                        f"'read' references undeclared latent '{stmt.latent}'.",
                        stmt.span,
                    )
                if stmt.depth < 0:
                    add_err(
                        f"'read' depth must be >= 0, got {stmt.depth}.",
                        stmt.span,
                    )
                if stmt.base < 2:
                    add_err(
                        f"'read' base must be >= 2, got {stmt.base}.",
                        stmt.span,
                    )

    return errors


def validate_script(script: Script) -> None:
    """Validate a parsed Script, raising the first StfxValidationError if any check fails."""
    errors = check_script(script)
    if errors:
        raise errors[0]

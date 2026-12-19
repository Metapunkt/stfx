"""Line- and column-aware lexer for STFX v0.1 / v0.2 scripts.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import List

from .errors import StfxLexError


@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    line: int
    col: int


_SINGLE_CHAR_TOKENS = {
    ":": "COLON",
    "=": "EQ",
    ",": "COMMA",
    "[": "LBRACKET",
    "]": "RBRACKET",
    "{": "LBRACE",
    "}": "RBRACE",
    "(": "LPAREN",
    ")": "RPAREN",
    "<": "LT",
    ">": "GT",
    "*": "STAR",
}

_REMOVED_UNICODE_MESSAGES = {
    "⊛": "Unicode operator alias '⊛' was removed in STFX v0.1; use ASCII 'expand ... by xnor_kron@1 depth ...'.",
    "⊠": "Unicode operator alias '⊠' is not valid in STFX v0.1 scripts; use ASCII 'expand ... by xnor_kron@1 depth ...'.",
    "⊗": "Unicode operator alias '⊗' is not valid in STFX v0.1 scripts; use ASCII 'expand ... by xnor_kron@1 depth ...'.",
    "¬": "Unicode operator alias '¬' was removed in STFX v0.1; use ASCII 'not' or 'mirror'.",
    "∀": "Unicode quantifier '∀' was removed in STFX v0.1; use ASCII 'every digit in {...}'.",
    "∈": "Unicode membership symbol '∈' was removed in STFX v0.1; use ASCII 'every digit in {...}'.",
}

_SUPERSCRIPTS = frozenset("⁰¹²³⁴⁵⁶⁷⁸⁹")
_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def normalize_source(text: str) -> str:
    """Normalise line endings to LF (\n) per the STFX v0.1 specification."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _is_id_start(ch: str) -> bool:
    return unicodedata.category(ch).startswith("L")


def _is_id_cont(ch: str) -> bool:
    if ch == "_" or ("0" <= ch <= "9"):
        return True
    cat = unicodedata.category(ch)
    return cat.startswith("L") or cat.startswith("M")


def _is_valid_int_lexeme(s: str) -> bool:
    return s == "0" or (len(s) > 0 and s[0] != "0" and s.isdigit())


def tokenize(text: str, *, filename: str = "<string>") -> List[Token]:
    """Tokenise an STFX v0.1 source string into a stream of Tokens ending with EOF."""
    normalized = normalize_source(text)
    lines = normalized.split("\n")
    tokens: List[Token] = []

    for line_no, line in enumerate(lines, start=1):
        n = len(line)
        idx = 0

        # Measure leading horizontal whitespace (spaces / tabs)
        while idx < n and line[idx] in (" ", "\t"):
            idx += 1

        # Skip blank or comment-only lines (trivia)
        if idx >= n or (idx + 1 < n and line[idx : idx + 2] == "--"):
            continue

        if idx > 0:
            tokens.append(Token("IND", line[:idx], line_no, 1))

        while idx < n:
            ch = line[idx]

            # Horizontal whitespace
            if ch in (" ", "\t"):
                idx += 1
                continue

            # Line comment
            if ch == "-" and idx + 1 < n and line[idx + 1] == "-":
                break

            col = idx + 1

            # Removed Unicode aliases
            if ch in _REMOVED_UNICODE_MESSAGES:
                raise StfxLexError(
                    _REMOVED_UNICODE_MESSAGES[ch],
                    line=line_no,
                    col=col,
                    filename=filename,
                )
            if ch in _SUPERSCRIPTS:
                raise StfxLexError(
                    f"Unicode superscript {ch!r} was removed in STFX v0.1; use ASCII 'depth N'.",
                    line=line_no,
                    col=col,
                    filename=filename,
                )

            # Arrow ->
            if ch == "-" and idx + 1 < n and line[idx + 1] == ">":
                tokens.append(Token("ARROW", "->", line_no, col))
                idx += 2
                continue

            # ±1 literal (+1 or -1)
            if ch in ("+", "-"):
                if idx + 1 < n and line[idx + 1] == "1":
                    if idx + 2 >= n or not line[idx + 2].isdigit():
                        tokens.append(Token("PM1", line[idx : idx + 2], line_no, col))
                        idx += 2
                        continue
                raise StfxLexError(
                    f"Unexpected {ch!r}; only '+1', '-1', '->', and '--' comments use signs.",
                    line=line_no,
                    col=col,
                    filename=filename,
                )

            # String literal
            if ch == '"':
                idx += 1
                chars: List[str] = []
                closed = False
                while idx < n:
                    c = line[idx]
                    if c == "\\":
                        if idx + 1 >= n:
                            raise StfxLexError(
                                "Unterminated escape sequence in string literal.",
                                line=line_no,
                                col=idx + 1,
                                filename=filename,
                            )
                        nxt = line[idx + 1]
                        if nxt in ('"', "\\"):
                            chars.append(nxt)
                            idx += 2
                            continue
                        raise StfxLexError(
                            f"Unsupported string escape '\\{nxt}'; only '\\\"' and '\\\\' are supported.",
                            line=line_no,
                            col=idx + 1,
                            filename=filename,
                        )
                    if c == '"':
                        closed = True
                        idx += 1
                        break
                    chars.append(c)
                    idx += 1
                if not closed:
                    raise StfxLexError(
                        "Unterminated string literal.",
                        line=line_no,
                        col=col,
                        filename=filename,
                    )
                tokens.append(Token("STRING", "".join(chars), line_no, col))
                continue

            # Hex colour #RRGGBB
            if ch == "#":
                hex_part = line[idx + 1 : idx + 7]
                if len(hex_part) == 6 and all(h in _HEX_DIGITS for h in hex_part):
                    # Make sure a 7th hex/alnum char isn't attached
                    if idx + 7 < n and (line[idx + 7].isalnum() or line[idx + 7] == "_"):
                        raise StfxLexError(
                            f"Invalid hex colour starting at #{hex_part}; expected exactly 6 hex digits.",
                            line=line_no,
                            col=col,
                            filename=filename,
                        )
                    tokens.append(Token("HEX_COLOUR", "#" + hex_part, line_no, col))
                    idx += 7
                    continue
                raise StfxLexError(
                    "Invalid hex colour; expected '#' followed by exactly 6 hex digits (e.g. #11182b).",
                    line=line_no,
                    col=col,
                    filename=filename,
                )

            # Single-character punctuation
            if ch in _SINGLE_CHAR_TOKENS:
                tokens.append(Token(_SINGLE_CHAR_TOKENS[ch], ch, line_no, col))
                idx += 1
                continue

            # Integer, Bit string, Version, or Cell Pair (Int.Int)
            if "0" <= ch <= "9":
                start = idx
                while idx < n and "0" <= line[idx] <= "9":
                    idx += 1
                left = line[start:idx]

                if idx < n and line[idx] == ".":
                    dot_idx = idx
                    idx += 1
                    rstart = idx
                    while idx < n and "0" <= line[idx] <= "9":
                        idx += 1
                    right = line[rstart:idx]
                    if not right or not _is_valid_int_lexeme(left):
                        raise StfxLexError(
                            f"Invalid dotted pair or version '{line[start:idx]}'.",
                            line=line_no,
                            col=col,
                            filename=filename,
                        )
                    if idx < n and line[idx] == ".":
                        raise StfxLexError(
                            "Unexpected second '.' in version or pair literal.",
                            line=line_no,
                            col=idx + 1,
                            filename=filename,
                        )
                    if _is_valid_int_lexeme(right):
                        tokens.append(Token("DOT_PAIR", f"{left}.{right}", line_no, col))
                    else:
                        tokens.append(Token("FLOAT", f"{left}.{right}", line_no, col))
                    continue

                if len(left) > 1 and left[0] == "0":
                    if all(c in ("0", "1") for c in left):
                        tokens.append(Token("BITS", left, line_no, col))
                    else:
                        raise StfxLexError(
                            f"Invalid integer literal {left!r} with leading zero.",
                            line=line_no,
                            col=col,
                            filename=filename,
                        )
                else:
                    tokens.append(Token("INT", left, line_no, col))
                continue

            # Identifier or VersionedRef (Ident@Int)
            if _is_id_start(ch):
                start = idx
                idx += 1
                while idx < n and _is_id_cont(line[idx]):
                    idx += 1
                ident = unicodedata.normalize("NFC", line[start:idx])

                if (
                    ident == "sha256"
                    and idx < n
                    and line[idx] == ":"
                    and idx + 1 < n
                    and (line[idx + 1].isalnum() or line[idx + 1] == "_")
                ):
                    idx += 1
                    hstart = idx
                    while idx < n and (line[idx].isalnum() or line[idx] == "_"):
                        idx += 1
                    digest = line[hstart:idx]
                    tokens.append(Token("SHA256", f"sha256:{digest}", line_no, col))
                    continue

                if idx < n and line[idx] == "@":
                    idx += 1
                    vstart = idx
                    while idx < n and "0" <= line[idx] <= "9":
                        idx += 1
                    ver = line[vstart:idx]
                    if not ver or not _is_valid_int_lexeme(ver):
                        raise StfxLexError(
                            f"Invalid versioned reference '{ident}@{ver}'; expected integer version after '@'.",
                            line=line_no,
                            col=col,
                            filename=filename,
                        )
                    tokens.append(Token("VERSIONED_REF", f"{ident}@{ver}", line_no, col))
                else:
                    tokens.append(Token("IDENT", ident, line_no, col))
                continue

            raise StfxLexError(
                f"Unexpected character {ch!r}.",
                line=line_no,
                col=col,
                filename=filename,
            )

        tokens.append(Token("NL", "\n", line_no, n + 1))

    tokens.append(Token("EOF", "", len(lines) + 1, 1))
    return tokens

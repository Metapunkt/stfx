"""Diagnostic exception hierarchy for STFX parsing, validation, interpretation, and log verification.

STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*.
"""

from __future__ import annotations

from typing import Optional


class StfxError(Exception):
    """Base error for all STFX language diagnostics."""

    def __init__(
        self,
        message: str,
        *,
        line: Optional[int] = None,
        col: Optional[int] = None,
        filename: Optional[str] = None,
    ) -> None:
        self.message = message
        self.line = line
        self.col = col
        self.filename = filename
        super().__init__(self._format())

    def _format(self) -> str:
        loc_parts = []
        if self.filename:
            loc_parts.append(self.filename)
        if self.line is not None:
            if self.col is not None:
                loc_parts.append(f"{self.line}:{self.col}")
            else:
                loc_parts.append(str(self.line))
        if loc_parts:
            return f"{':'.join(loc_parts)}: {self.message}"
        return self.message


class StfxLexError(StfxError):
    """Raised when the lexer encounters invalid characters or malformed tokens."""


class StfxParseError(StfxError):
    """Raised when the parser encounters a syntax error or removed/reserved construct."""


class StfxValidationError(StfxError):
    """Raised when a parsed STFX script violates static semantic constraints."""


class StfxRuntimeError(StfxError):
    """Raised when executing an STFX script fails at runtime (e.g. excluded closure or missing twin)."""


class StfxLogError(StfxError):
    """Raised when a .stfxl log file fails structural, hash-chain, or fingerprint checks."""

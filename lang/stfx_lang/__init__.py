"""stfx_lang — Reference parser, static validator, O(k) interpreter, .stfxl log emitter/verifier, and CLI for STFX v0.1.

STFX (Seed To Field Expansion) draws on Moyo Okediji's *Artrithmetic*.
"""

from .ast import (
    AndTest,
    CellPair,
    CellTarget,
    CloseDecl,
    ConstantTest,
    DirectionSetting,
    EveryDigitTest,
    ExpandExpr,
    FamilySeedBody,
    FieldDecl,
    Header,
    KeepDecl,
    KeepItem,
    LawDecl,
    LevelTest,
    Metadata,
    MirrorExpr,
    NotTest,
    OrTest,
    PaletteEntry,
    RenderDecl,
    RowTarget,
    RuleDecl,
    Script,
    SeedDecl,
    SeedRow,
    Span,
    TileTarget,
    UseDecl,
)
from .errors import (
    StfxError,
    StfxLexError,
    StfxLogError,
    StfxParseError,
    StfxRuntimeError,
    StfxValidationError,
)
from .interpreter import (
    ClosureResult,
    ExecutionResult,
    FieldSpec,
    RenderResult,
    SummaryResult,
    TwinResult,
    eval_row_test,
    render_ascii,
    run_file,
    run_script,
)
from .lexer import Token, normalize_source, tokenize
from .lexicons import BUILTIN_LEXICONS, BUILTIN_OPERATORS, IFA_ODU_V1, Lexicon, get_lexicon
from .log import (
    build_close_entry,
    build_genesis_entry,
    canonical_json,
    compute_entry_id,
    fingerprint_source,
    format_log,
    parse_log,
    verify_log,
)
from .parser import parse_file, parse_script
from .validator import check_script, seed_complement_closed, validate_script

__version__ = "0.1.0"

__all__ = [
    "__version__",
    # Errors
    "StfxError",
    "StfxLexError",
    "StfxParseError",
    "StfxValidationError",
    "StfxRuntimeError",
    "StfxLogError",
    # Lexer & Parser
    "Token",
    "normalize_source",
    "tokenize",
    "parse_script",
    "parse_file",
    # Validator
    "check_script",
    "validate_script",
    "seed_complement_closed",
    # Interpreter
    "FieldSpec",
    "ClosureResult",
    "TwinResult",
    "SummaryResult",
    "RenderResult",
    "ExecutionResult",
    "eval_row_test",
    "render_ascii",
    "run_script",
    "run_file",
    # Lexicons
    "Lexicon",
    "IFA_ODU_V1",
    "BUILTIN_LEXICONS",
    "BUILTIN_OPERATORS",
    "get_lexicon",
    # Log
    "canonical_json",
    "compute_entry_id",
    "fingerprint_source",
    "parse_log",
    "verify_log",
    "build_genesis_entry",
    "build_close_entry",
    "format_log",
    # AST
    "Span",
    "Header",
    "Metadata",
    "UseDecl",
    "DirectionSetting",
    "SeedRow",
    "FamilySeedBody",
    "SeedDecl",
    "ExpandExpr",
    "MirrorExpr",
    "FieldDecl",
    "LawDecl",
    "ConstantTest",
    "LevelTest",
    "EveryDigitTest",
    "NotTest",
    "AndTest",
    "OrTest",
    "RuleDecl",
    "RowTarget",
    "CellPair",
    "CellTarget",
    "TileTarget",
    "CloseDecl",
    "KeepItem",
    "KeepDecl",
    "PaletteEntry",
    "RenderDecl",
    "Script",
]

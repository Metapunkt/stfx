"""Parser and verifier for STFX .stfxl append-only JSON Lines logs.

Implements the v0.1 fingerprint rule (UTF-8 normalised to LF) and RFC 8785-style
canonical JSON entry hashing, hash-chain continuity, and optional cross-checks
against the parsed Script AST.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Sequence

from .ast import Script
from .errors import StfxLogError
from .lexer import normalize_source

_HASH_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
_FIRST_OPS = frozenset({"genesis", "branch"})
_ENTRY_OPS = frozenset({"close", "supersede", "annotate", "realise", "checkpoint"})


def fingerprint_source(text: str) -> str:
    """Compute the canonical 'sha256:...' fingerprint of an STFX script.

    Per STFX v0.1 §7, line endings are normalised to LF (\\n) before UTF-8
    encoding and SHA-256 hashing.
    """
    norm = normalize_source(text)
    digest = hashlib.sha256(norm.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def canonical_json(obj: Dict[str, Any]) -> bytes:
    """Serialise a JSON object into sorted-key compact UTF-8 canonical JSON bytes."""
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def compute_entry_id(entry: Dict[str, Any]) -> str:
    """Compute the 'sha256:...' id of a log entry by hashing its canonical JSON without 'id'."""
    without_id = {k: v for k, v in entry.items() if k != "id"}
    digest = hashlib.sha256(canonical_json(without_id)).hexdigest()
    return f"sha256:{digest}"


def parse_log(text: str, *, filename: str = "<log>") -> List[Dict[str, Any]]:
    """Parse a .stfxl JSON Lines log into a list of entry dictionaries."""
    norm = normalize_source(text)
    lines = norm.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]

    entries: List[Dict[str, Any]] = []
    for line_no, raw in enumerate(lines, start=1):
        if not raw.strip():
            raise StfxLogError(
                "Blank line not allowed inside .stfxl log.",
                line=line_no,
                filename=filename,
            )
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise StfxLogError(
                f"Invalid JSON on log line {line_no}: {exc.msg}.",
                line=line_no,
                col=exc.colno,
                filename=filename,
            ) from exc
        if not isinstance(obj, dict):
            raise StfxLogError(
                f"Expected JSON object on log line {line_no}, got {type(obj).__name__}.",
                line=line_no,
                filename=filename,
            )
        entries.append(obj)
    return entries


def _is_valid_hash(value: Any) -> bool:
    return isinstance(value, str) and bool(_HASH_RE.match(value))


def _check_by(by: Any, line_no: int, filename: str, errors: List[StfxLogError]) -> None:
    if not isinstance(by, dict):
        errors.append(StfxLogError("Field 'by' must be a JSON object.", line=line_no, filename=filename))
        return
    kind = by.get("kind")
    if kind == "person":
        if not isinstance(by.get("name"), str) or not by["name"]:
            errors.append(
                StfxLogError("Person 'by' requires non-empty string 'name'.", line=line_no, filename=filename)
            )
    elif kind == "model":
        for req in ("model", "version", "invoked_by", "output"):
            if not isinstance(by.get(req), str):
                errors.append(
                    StfxLogError(f"Model 'by' requires string '{req}'.", line=line_no, filename=filename)
                )
        if not _is_valid_hash(by.get("input_hash")):
            errors.append(
                StfxLogError("Model 'by' requires valid sha256 'input_hash'.", line=line_no, filename=filename)
            )
    elif kind == "external":
        for req in ("event_id", "source"):
            if not isinstance(by.get(req), str):
                errors.append(
                    StfxLogError(f"External 'by' requires string '{req}'.", line=line_no, filename=filename)
                )
        if not _is_valid_hash(by.get("payload_hash")):
            errors.append(
                StfxLogError("External 'by' requires valid sha256 'payload_hash'.", line=line_no, filename=filename)
            )
    else:
        errors.append(
            StfxLogError(
                f"Invalid 'by.kind' {kind!r}; expected 'person', 'model', or 'external'.",
                line=line_no,
                filename=filename,
            )
        )


def _check_choice(choice: Any, label: str, line_no: int, filename: str, errors: List[StfxLogError]) -> None:
    if not isinstance(choice, dict):
        errors.append(StfxLogError(f"Field '{label}' must be a JSON object.", line=line_no, filename=filename))
        return
    for req in ("field", "name"):
        if not isinstance(choice.get(req), str) or not choice[req]:
            errors.append(
                StfxLogError(f"'{label}.{req}' must be a non-empty string.", line=line_no, filename=filename)
            )
    if choice.get("target") not in ("row", "cell", "tile"):
        errors.append(
            StfxLogError(
                f"'{label}.target' must be 'row', 'cell', or 'tile'; got {choice.get('target')!r}.",
                line=line_no,
                filename=filename,
            )
        )
    addr = choice.get("address")
    if (
        not isinstance(addr, list)
        or not addr
        or not all(isinstance(x, (str, int)) and not isinstance(x, bool) for x in addr)
    ):
        errors.append(
            StfxLogError(
                f"'{label}.address' must be a non-empty list of strings or integers.",
                line=line_no,
                filename=filename,
            )
        )


def verify_log(
    log_text: str,
    *,
    script_text: Optional[str] = None,
    script: Optional[Script] = None,
    filename: str = "<log>",
) -> List[StfxLogError]:
    """Verify a .stfxl log's structure, seq continuity, hash chain, and optional script match.

    Returns a list of StfxLogError instances (empty list means verification succeeded).
    """
    errors: List[StfxLogError] = []
    try:
        entries = parse_log(log_text, filename=filename)
    except StfxLogError as exc:
        return [exc]

    if not entries:
        return [StfxLogError("Log file is empty; expected a 'genesis' or 'branch' entry.", filename=filename)]

    expected_fp = fingerprint_source(script_text) if script_text is not None else None
    declared_fields = {f.name for f in script.fields} if script is not None else None

    prev_id: Optional[str] = None
    for idx, entry in enumerate(entries):
        line_no = idx + 1
        op = entry.get("op")
        seq = entry.get("seq")

        if seq != idx:
            errors.append(
                StfxLogError(
                    f"Expected seq={idx}, got seq={seq!r}.",
                    line=line_no,
                    filename=filename,
                )
            )

        if not isinstance(entry.get("stfx_log"), str):
            errors.append(
                StfxLogError("Missing or invalid 'stfx_log' version string.", line=line_no, filename=filename)
            )
        if not isinstance(entry.get("at"), str) or not entry["at"]:
            errors.append(
                StfxLogError("Missing or invalid 'at' timestamp string.", line=line_no, filename=filename)
            )
        _check_by(entry.get("by"), line_no, filename, errors)

        entry_id = entry.get("id")
        if not _is_valid_hash(entry_id):
            errors.append(
                StfxLogError(
                    f"Missing or malformed 'id' hash: {entry_id!r}.",
                    line=line_no,
                    filename=filename,
                )
            )
        else:
            recomputed = compute_entry_id(entry)
            if entry_id != recomputed:
                errors.append(
                    StfxLogError(
                        f"Entry id mismatch: recorded {entry_id}, recomputed {recomputed}.",
                        line=line_no,
                        filename=filename,
                    )
                )

        if idx == 0:
            if op not in _FIRST_OPS:
                errors.append(
                    StfxLogError(
                        f"First log entry must be 'genesis' or 'branch', got {op!r}.",
                        line=line_no,
                        filename=filename,
                    )
                )
            if "prev" in entry:
                errors.append(
                    StfxLogError(
                        f"First entry ('{op}') must not contain 'prev'.",
                        line=line_no,
                        filename=filename,
                    )
                )
            if op == "branch" and not _is_valid_hash(entry.get("from")):
                errors.append(
                    StfxLogError(
                        "Branch entry requires a valid sha256 'from' hash.",
                        line=line_no,
                        filename=filename,
                    )
                )
            decl = entry.get("decl")
            if not isinstance(decl, dict):
                errors.append(
                    StfxLogError("First entry requires a 'decl' object.", line=line_no, filename=filename)
                )
            else:
                if not isinstance(decl.get("file"), str) or not decl["file"]:
                    errors.append(
                        StfxLogError("'decl.file' must be a non-empty string.", line=line_no, filename=filename)
                    )
                decl_src = decl.get("source")
                if not _is_valid_hash(decl_src):
                    errors.append(
                        StfxLogError(
                            f"'decl.source' must be a valid sha256 hash, got {decl_src!r}.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                elif expected_fp is not None and decl_src != expected_fp:
                    errors.append(
                        StfxLogError(
                            f"Script fingerprint mismatch: log decl.source is {decl_src}, "
                            f"but script hashes to {expected_fp}.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if "modules" in decl:
                    mods = decl["modules"]
                    if not isinstance(mods, list):
                        errors.append(
                            StfxLogError(
                                "'decl.modules' must be a list of module descriptors.",
                                line=line_no,
                                filename=filename,
                            )
                        )
                    else:
                        for m_idx, mod in enumerate(mods):
                            if not isinstance(mod, dict):
                                errors.append(
                                    StfxLogError(
                                        f"'decl.modules[{m_idx}]' must be an object.",
                                        line=line_no,
                                        filename=filename,
                                    )
                                )
                                continue
                            if not isinstance(mod.get("name"), str) or not mod["name"]:
                                errors.append(
                                    StfxLogError(
                                        f"'decl.modules[{m_idx}].name' must be a non-empty string.",
                                        line=line_no,
                                        filename=filename,
                                    )
                                )
                            ver = mod.get("version")
                            if not isinstance(ver, int) or isinstance(ver, bool) or ver < 1:
                                errors.append(
                                    StfxLogError(
                                        f"'decl.modules[{m_idx}].version' must be an integer >= 1.",
                                        line=line_no,
                                        filename=filename,
                                    )
                                )
                            if "package_version" in mod and not isinstance(mod["package_version"], str):
                                errors.append(
                                    StfxLogError(
                                        f"'decl.modules[{m_idx}].package_version' must be a string.",
                                        line=line_no,
                                        filename=filename,
                                    )
                                )
        else:
            if op not in _ENTRY_OPS:
                errors.append(
                    StfxLogError(
                        f"Invalid entry op {op!r} at seq {idx}; expected one of {sorted(_ENTRY_OPS)}.",
                        line=line_no,
                        filename=filename,
                    )
                )
            rec_prev = entry.get("prev")
            if rec_prev != prev_id:
                errors.append(
                    StfxLogError(
                        f"Broken hash chain at seq {idx}: prev is {rec_prev!r}, expected {prev_id!r}.",
                        line=line_no,
                        filename=filename,
                    )
                )

            if op == "close":
                choice = entry.get("choice")
                _check_choice(choice, "choice", line_no, filename, errors)
                if declared_fields is not None and isinstance(choice, dict):
                    fname = choice.get("field")
                    if isinstance(fname, str) and fname not in declared_fields:
                        errors.append(
                            StfxLogError(
                                f"Log close targets undeclared field '{fname}'.",
                                line=line_no,
                                filename=filename,
                            )
                        )
            elif op == "supersede":
                if not _is_valid_hash(entry.get("target")):
                    errors.append(
                        StfxLogError(
                            "Supersede entry requires valid sha256 'target' hash.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                choice = entry.get("with")
                _check_choice(choice, "with", line_no, filename, errors)
                if declared_fields is not None and isinstance(choice, dict):
                    fname = choice.get("field")
                    if isinstance(fname, str) and fname not in declared_fields:
                        errors.append(
                            StfxLogError(
                                f"Log supersede targets undeclared field '{fname}'.",
                                line=line_no,
                                filename=filename,
                            )
                        )
            elif op == "annotate":
                if not isinstance(entry.get("note"), str):
                    errors.append(
                        StfxLogError(
                            "Annotate entry requires string 'note'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
            elif op == "realise":
                if not isinstance(entry.get("module"), str) or not entry["module"]:
                    errors.append(
                        StfxLogError(
                            "Realise entry requires non-empty string 'module'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if not isinstance(entry.get("operation"), str) or not entry["operation"]:
                    errors.append(
                        StfxLogError(
                            "Realise entry requires non-empty string 'operation'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if not isinstance(entry.get("params"), dict):
                    errors.append(
                        StfxLogError(
                            "Realise entry requires JSON object 'params'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if not _is_valid_hash(entry.get("input_sha256")):
                    errors.append(
                        StfxLogError(
                            "Realise entry requires valid sha256 'input_sha256'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if not _is_valid_hash(entry.get("map_trace_sha256")):
                    errors.append(
                        StfxLogError(
                            "Realise entry requires valid sha256 'map_trace_sha256'.",
                            line=line_no,
                            filename=filename,
                        )
                    )
                if "output_sha256" in entry and not _is_valid_hash(entry.get("output_sha256")):
                    errors.append(
                        StfxLogError(
                            "Realise entry 'output_sha256' must be a valid sha256 hash when present.",
                            line=line_no,
                            filename=filename,
                        )
                    )
            elif op == "checkpoint":
                if not _is_valid_hash(entry.get("covers_through")):
                    errors.append(
                        StfxLogError("Checkpoint requires valid sha256 'covers_through'.", line=line_no, filename=filename)
                    )
                if not isinstance(entry.get("engine"), str):
                    errors.append(
                        StfxLogError("Checkpoint requires string 'engine'.", line=line_no, filename=filename)
                    )
                if not _is_valid_hash(entry.get("state")):
                    errors.append(
                        StfxLogError("Checkpoint requires valid sha256 'state'.", line=line_no, filename=filename)
                    )

        prev_id = entry_id if isinstance(entry_id, str) else None

    return errors


def _default_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def build_genesis_entry(
    source_text: str,
    *,
    file: str,
    by: Dict[str, Any],
    at: Optional[str] = None,
    stfx_log: str = "0.1",
    lineage: str = "main",
    modules: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Build a verifiable seq=0 genesis entry for a .stfxl log."""
    decl: Dict[str, Any] = {
        "file": file,
        "source": fingerprint_source(source_text),
    }
    if modules:
        decl["modules"] = [dict(m) for m in modules]
    entry: Dict[str, Any] = {
        "stfx_log": stfx_log,
        "seq": 0,
        "op": "genesis",
        "lineage": lineage,
        "at": at if at is not None else _default_timestamp(),
        "by": dict(by),
        "decl": decl,
    }
    entry["id"] = compute_entry_id(entry)
    return entry


def build_close_entry(
    prev_entry: Dict[str, Any],
    *,
    choice: Dict[str, Any],
    by: Dict[str, Any],
    at: Optional[str] = None,
    why: Optional[str] = None,
    stfx_log: str = "0.1",
) -> Dict[str, Any]:
    """Build a verifiable 'close' entry chained to prev_entry."""
    prev_seq = prev_entry.get("seq")
    prev_id = prev_entry.get("id")
    if not isinstance(prev_seq, int) or not _is_valid_hash(prev_id):
        raise StfxLogError("Previous log entry must have an integer 'seq' and valid sha256 'id'.")
    entry: Dict[str, Any] = {
        "stfx_log": stfx_log,
        "seq": prev_seq + 1,
        "op": "close",
        "prev": prev_id,
        "at": at if at is not None else _default_timestamp(),
        "by": dict(by),
        "choice": dict(choice),
    }
    if why is not None:
        entry["why"] = why
    entry["id"] = compute_entry_id(entry)
    return entry


def build_realise_entry(
    prev_entry: Dict[str, Any],
    *,
    module: str,
    operation: str,
    params: Dict[str, Any],
    input_sha256: str,
    map_trace_sha256: str,
    by: Dict[str, Any],
    output_sha256: Optional[str] = None,
    at: Optional[str] = None,
    stfx_log: str = "0.1",
) -> Dict[str, Any]:
    """Build a verifiable 'realise' entry for a module operation (never raw tensors)."""
    prev_seq = prev_entry.get("seq")
    prev_id = prev_entry.get("id")
    if not isinstance(prev_seq, int) or not _is_valid_hash(prev_id):
        raise StfxLogError("Previous log entry must have an integer 'seq' and valid sha256 'id'.")
    entry: Dict[str, Any] = {
        "stfx_log": stfx_log,
        "seq": prev_seq + 1,
        "op": "realise",
        "prev": prev_id,
        "at": at if at is not None else _default_timestamp(),
        "by": dict(by),
        "module": module,
        "operation": operation,
        "params": dict(params),
        "input_sha256": input_sha256,
        "map_trace_sha256": map_trace_sha256,
    }
    if output_sha256 is not None:
        entry["output_sha256"] = output_sha256
    entry["id"] = compute_entry_id(entry)
    return entry


def format_log(entries: Sequence[Dict[str, Any]]) -> str:
    """Serialise log entries as canonical sorted-key JSON Lines with trailing newline."""
    if not entries:
        return ""
    lines = [canonical_json(entry).decode("utf-8") for entry in entries]
    return "\n".join(lines) + "\n"

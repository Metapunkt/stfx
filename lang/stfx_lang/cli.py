"""Command-line interface for STFX (check, run, verify-log).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import List, Optional, Sequence

from .errors import StfxError
from .interpreter import ExecutionResult, run_file
from .log import verify_log
from .parser import parse_file
from .validator import check_script


def _format_human_result(result: ExecutionResult) -> str:
    lines: List[str] = []
    title = result.script.metadata.title or result.script.filename
    lines.append(f"STFX: {title}")
    lines.append(f"Source: {result.source_fingerprint}")
    lines.append(f"Direction: {result.script.effective_direction}")

    if result.summary is not None:
        lines.append("")
        lines.append("Summary:")
        for f in result.summary.fields:
            shape = f"{f['shape'][0]}x{f['shape'][1]}"
            pol = "mirror" if f["mirrored"] else "original"
            ibeji = "ibeji" if f["seed_complement_closed"] else "unpaired"
            lines.append(
                f"  field {f['name']}: seed={f['seed_name']} depth={f['depth']} "
                f"shape={shape} polarity={pol} ({ibeji})"
            )
        lines.append(
            f"  rules={result.summary.rule_count} closures={result.summary.closure_count} "
            f"laws_verified={len(result.summary.laws_verified)}"
        )

    if result.closures:
        lines.append("")
        lines.append("Closures:")
        for name, c in result.closures.items():
            loc = ""
            if c.row_index is not None and c.col_index is not None:
                loc = f" (row={c.row_index}, col={c.col_index})"
            elif c.row_index is not None:
                loc = f" (row={c.row_index})"
            lines.append(
                f"  {name}: {c.target} {c.field_name}{loc} "
                f"hash={c.pattern_hash} density={c.density:.4f}"
            )

    if result.twins:
        lines.append("")
        lines.append("Twins:")
        for name, t in result.twins.items():
            addrs = ", ".join(str(list(a)) for a in t.twin_addresses)
            lines.append(
                f"  twins of {name} ({t.field_name}): hash={t.pattern_hash} "
                f"addresses=[{addrs}]"
            )

    if result.renders:
        lines.append("")
        lines.append("Renders:")
        for r in result.renders:
            pal = ", ".join(f"{k}->{v}" for k, v in sorted(r.palette.items()))
            lines.append(f"  {r.target} as {r.medium}: {pal}")

    if result.masks:
        lines.append("")
        lines.append("Masks:")
        for name, m in result.masks.items():
            lines.append(
                f"  {name}: field={m.field_name} size={m.target_size} "
                f"resample={m.resample} sha={m.output_sha256[:19]}..."
            )

    if result.applies:
        lines.append("")
        lines.append("Applies:")
        for a in result.applies:
            lines.append(
                f"  {a.mask_name} -> {a.latent_name} (mode={a.mode}): "
                f"var {a.var_before:.4f} -> {a.var_after:.4f} sha={a.output_sha256[:19]}..."
            )

    if result.reads:
        lines.append("")
        lines.append("Reads:")
        for rd in result.reads:
            lines.append(
                f"  {rd.latent_name} at depth {rd.depth}: "
                f"samples={rd.n_samples} occupied={rd.occupied_cells}/{rd.total_cells} "
                f"max={rd.max_occupancy}"
            )

    return "\n".join(lines)


def _cmd_check(args: argparse.Namespace) -> int:
    path = Path(args.script)
    try:
        script = parse_file(path)
    except (OSError, StfxError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    errors = check_script(script)
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1

    print(f"OK: {path} ({len(script.seeds)} seed(s), {len(script.fields)} field(s), {len(script.closes)} closure(s))")
    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    path = Path(args.script)
    by = {"kind": "person", "name": args.by_name} if args.by_name else None
    try:
        result = run_file(path, by=by, emit_log=True)
    except (OSError, StfxError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.log:
        log_path = Path(args.log)
        try:
            log_path.write_text(result.format_log(), encoding="utf-8")
        except OSError as exc:
            print(f"error: failed to write log '{log_path}': {exc}", file=sys.stderr)
            return 1

    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(_format_human_result(result))
    return 0


def _cmd_verify_log(args: argparse.Namespace) -> int:
    log_path = Path(args.log)
    try:
        log_text = log_path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    script_text: Optional[str] = None
    script = None
    if args.script:
        script_path = Path(args.script)
        try:
            script_text = script_path.read_text(encoding="utf-8")
            script = parse_file(script_path)
        except (OSError, StfxError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1

    errors = verify_log(
        log_text,
        script_text=script_text,
        script=script,
        filename=str(log_path),
    )
    if errors:
        for err in errors:
            print(f"error: {err}", file=sys.stderr)
        return 1

    print(f"OK: {log_path} verified")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="stfx",
        description="STFX (Seed To Field Expansion) CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Parse and statically validate an STFX script.")
    p_check.add_argument("script", help="Path to .stfx script file.")
    p_check.set_defaults(func=_cmd_check)

    p_run = sub.add_parser("run", help="Execute an STFX script via stfx_core O(k) addressing.")
    p_run.add_argument("script", help="Path to .stfx script file.")
    p_run.add_argument("--log", metavar="OUT.stfxl", help="Write verifiable .stfxl log to path.")
    p_run.add_argument("--by-name", metavar="NAME", help="Person name recorded in .stfxl log 'by'.")
    p_run.add_argument("--json", action="store_true", help="Print execution output as JSON.")
    p_run.set_defaults(func=_cmd_run)

    p_vlog = sub.add_parser("verify-log", help="Verify a .stfxl log hash chain and optional script match.")
    p_vlog.add_argument("log", help="Path to .stfxl log file.")
    p_vlog.add_argument("--script", metavar="SCRIPT.stfx", help="Cross-check against .stfx script.")
    p_vlog.set_defaults(func=_cmd_verify_log)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())

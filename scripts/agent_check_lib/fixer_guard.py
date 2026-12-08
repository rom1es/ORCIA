#!/usr/bin/env python3
"""Stateful fixer-dispatch and consecutive-failure hard-cap guard (`REQ-11`)."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[2]
MAX_FIXER_CALLS = 3
MAX_CONSECUTIVE_FAILURES = 2
SCHEMA_VERSION = 1
_STATE_REL_DIR = Path(".agent_check") / "state"


class FixerGuardError(ValueError):
    """Raised when fixer-guard inputs or persisted state are invalid."""


def sanitize_story_id(story_id: str) -> str:
    """Sanitize `story_id` into a safe single-segment filename stem."""
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", story_id.strip()).lstrip(".")
    if not cleaned or cleaned in {".", ".."}:
        raise FixerGuardError(f"Invalid empty or traversal story_id: {story_id!r}")
    return cleaned


def resolve_guard_state_path(repo_root: Path, story_id: str) -> tuple[str, Path]:
    """Return `(sanitized_story_id, state_file_path)` confined to `.agent_check/state/`."""
    safe_id = sanitize_story_id(story_id)
    state_dir = repo_root / _STATE_REL_DIR
    state_path = state_dir / f"{safe_id}.json"
    if state_path.resolve().parent != state_dir.resolve():
        raise FixerGuardError(f"Story state path escaped state directory: {story_id!r}")
    return safe_id, state_path


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _default_state(safe_id: str) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "story_id": safe_id,
        "fixer_calls": 0,
        "consecutive_failures": 0,
        "updated_at_utc": _utc_now_iso(),
        "entries": [],
    }


def _load_state(state_path: Path, safe_id: str) -> dict[str, Any]:
    if not state_path.exists():
        return _default_state(safe_id)
    try:
        raw = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise FixerGuardError(f"Corrupt fixer-guard state at {state_path}: {exc}") from exc
    if not isinstance(raw, dict):
        raise FixerGuardError(f"Invalid fixer-guard state object at {state_path}")
    calls = raw.get("fixer_calls", 0)
    failures = raw.get("consecutive_failures", 0)
    entries = raw.get("entries", [])
    bad_num = any(isinstance(v, bool) or not isinstance(v, int) or v < 0 for v in (calls, failures))
    if bad_num or not isinstance(entries, list):
        raise FixerGuardError(f"Invalid fixer-guard counters in {state_path}")
    return {
        "schema_version": SCHEMA_VERSION,
        "story_id": safe_id,
        "fixer_calls": calls,
        "consecutive_failures": failures,
        "updated_at_utc": str(raw.get("updated_at_utc") or _utc_now_iso()),
        "entries": entries,
    }


def _write_state_atomic(state_path: Path, payload: dict[str, Any]) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=state_path.parent, prefix=f".{state_path.stem}_", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, state_path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def _build_summary(safe_id: str, state_path: Path, state: dict[str, Any]) -> dict[str, Any]:
    calls = int(state["fixer_calls"])
    failures = int(state["consecutive_failures"])
    breached = calls >= MAX_FIXER_CALLS or failures >= MAX_CONSECUTIVE_FAILURES
    return {
        "story_id": safe_id,
        "state_path": str(state_path),
        "fixer_calls": calls,
        "consecutive_failures": failures,
        "max_fixer_calls": MAX_FIXER_CALLS,
        "max_consecutive_failures": MAX_CONSECUTIVE_FAILURES,
        "cap_breached": breached,
        "status": "HALT_OPERATOR_REQUIRED" if breached else "OK",
    }


def evaluate_fixer_guard_state(repo_root: Path, story_id: str) -> dict[str, Any]:
    """Read and evaluate persisted fixer-guard cap state for `story_id`."""
    safe_id, state_path = resolve_guard_state_path(repo_root, story_id)
    return _build_summary(safe_id, state_path, _load_state(state_path, safe_id))


def evaluate_gate_fixer_guard(
    repo_root: Path,
    story_id: str,
    *,
    profile: str,
    checks_passed: bool,
) -> tuple[dict[str, Any], str | None]:
    """Evaluate fixer-guard cap state for deterministic gate profiles."""
    try:
        fg = evaluate_fixer_guard_state(repo_root, story_id)
    except FixerGuardError as exc:
        return (
            {
                "story_id": story_id,
                "cap_breached": True,
                "status": "INVALID_STATE",
                "error": str(exc),
            },
            f"Invalid fixer-guard state: {exc}",
        )
    calls = int(fg["fixer_calls"])
    failures = int(fg["consecutive_failures"])
    if profile == "post-fixer":
        gate_breached = (
            calls > MAX_FIXER_CALLS
            or failures >= MAX_CONSECUTIVE_FAILURES
            or (calls >= MAX_FIXER_CALLS and not checks_passed)
        )
    else:
        gate_breached = bool(fg["cap_breached"])
    return fg, "HALT_OPERATOR_REQUIRED: fixer guard cap breached" if gate_breached else None


def _record_transition(
    repo_root: Path, story_id: str, *, action: str, reason: str
) -> dict[str, Any]:
    safe_id, state_path = resolve_guard_state_path(repo_root, story_id)
    state = _load_state(state_path, safe_id)
    if action == "dispatch":
        state["fixer_calls"] += 1
    elif action == "outcome_success":
        state["consecutive_failures"] = 0
    elif action == "outcome_failure":
        state["consecutive_failures"] += 1
    elif action == "reset":
        state["fixer_calls"] = 0
        state["consecutive_failures"] = 0
    else:
        raise FixerGuardError(f"Unsupported fixer-guard action: {action!r}")

    now = _utc_now_iso()
    state["updated_at_utc"] = now
    state["entries"].append(
        {
            "timestamp_utc": now,
            "action": action,
            "reason": reason,
            "fixer_calls": state["fixer_calls"],
            "consecutive_failures": state["consecutive_failures"],
        }
    )
    _write_state_atomic(state_path, state)
    return _build_summary(safe_id, state_path, state)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent_check.py fixer-guard",
        description="Enforce and update per-story fixer dispatch and failure caps.",
    )
    parser.add_argument("--story", required=True, help="Story identifier.")
    parser.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    parser.add_argument("--reason", default="", help="Optional transition reason.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="Verify fixer caps are not breached.")
    mode.add_argument("--record-dispatch", action="store_true", help="Increment fixer_calls.")
    mode.add_argument("--record-outcome", action="store_true", help="Record fixer outcome.")
    mode.add_argument("--reset", action="store_true", help="Reset counters (--operator-ack).")
    parser.add_argument("--success", action="store_true", help="Outcome flag: reset failures.")
    parser.add_argument("--failure", action="store_true", help="Outcome flag: increment failures.")
    parser.add_argument("--operator-ack", action="store_true", help="Required for --reset.")
    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `agent_check.py fixer-guard`."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if (args.success or args.failure) and not args.record_outcome:
        parser.error("--success and --failure require --record-outcome.")
    if args.record_outcome and (bool(args.success) == bool(args.failure)):
        parser.error("--record-outcome requires exactly one of --success or --failure.")
    if args.reset and not args.operator_ack:
        print("FAIL [fixer-guard]: --reset requires --operator-ack.", file=sys.stderr)
        return 2

    try:
        if args.check:
            summary = evaluate_fixer_guard_state(args.root, args.story)
            if summary["cap_breached"]:
                msg = (
                    f"HALT_OPERATOR_REQUIRED [fixer-guard]: story={summary['story_id']} "
                    f"fixer_calls={summary['fixer_calls']}/{MAX_FIXER_CALLS} "
                    f"consecutive_failures={summary['consecutive_failures']}"
                    f"/{MAX_CONSECUTIVE_FAILURES} state={summary['state_path']}"
                )
                print(msg, file=sys.stderr)
                return 2
            print(json.dumps(summary))
            return 0

        action = (
            "dispatch"
            if args.record_dispatch
            else ("outcome_success" if args.success else "outcome_failure")
            if args.record_outcome
            else "reset"
        )
        summary = _record_transition(args.root, args.story, action=action, reason=args.reason)
    except FixerGuardError as exc:
        print(f"FAIL [fixer-guard]: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Atomic persistence and fail-closed reuse for `pre-merge-fast` gate verdicts."""

from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.gate_contracts import GateCheckResult, GateCheckSpec

DEFAULT_FAST_VERDICT_REL = Path(".agent_check/pre_merge_fast_verdict.json")
COVERAGE_GATE_NAMES: frozenset[str] = frozenset({"coverage-gate", "diff-cover"})


def write_json_atomic(payload: dict[str, Any], target_path: Path) -> Path:
    """Atomically write `payload` as JSON using a sibling temp file + `os.replace`."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=target_path.parent, prefix=".verdict_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target_path)
    except Exception:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    return target_path


def write_fast_verdict(
    repo_root: Path,
    *,
    worktree_digest: str,
    base_rev: str,
    skip_docs_site: bool,
    checks: tuple[GateCheckResult, ...],
) -> Path:
    """Persist digest-verified `pre-merge-fast` check results atomically."""
    payload: dict[str, Any] = {
        "schema_version": 1,
        "profile": "pre-merge",
        "passed": True,
        "skip_coverage": True,
        "worktree_digest": worktree_digest,
        "base_rev": base_rev.strip(),
        "skip_docs_site": bool(skip_docs_site),
        "checks": [chk.to_dict() for chk in checks],
    }
    return write_json_atomic(payload, repo_root / DEFAULT_FAST_VERDICT_REL)


def clear_fast_verdict(repo_root: Path) -> None:
    """Remove any prior `pre-merge-fast` verdict file fail-closed."""
    (repo_root / DEFAULT_FAST_VERDICT_REL).unlink(missing_ok=True)


def _validate_fast_check_entry(raw: object, spec: GateCheckSpec) -> GateCheckResult | None:
    if not isinstance(raw, dict):
        return None
    if raw.get("name") != spec.name:
        return None
    if raw.get("passed") is not True:
        return None
    exit_code = raw.get("exit_code")
    if type(exit_code) is not int or exit_code != 0:
        return None
    if raw.get("timed_out") is not False or raw.get("missing") is not False:
        return None
    if raw.get("command") != list(spec.command):
        return None
    duration = raw.get("duration_s")
    if not isinstance(duration, (int, float)) or isinstance(duration, bool):
        return None
    duration_f = float(duration)
    if not math.isfinite(duration_f) or duration_f < 0.0:
        return None
    excerpt = raw.get("excerpt")
    if not isinstance(excerpt, str):
        return None
    return GateCheckResult(
        name=spec.name,
        command=list(spec.command),
        exit_code=exit_code,
        passed=True,
        duration_s=duration_f,
        timed_out=False,
        missing=False,
        excerpt=excerpt,
    )


def load_reusable_fast_checks(
    repo_root: Path,
    *,
    worktree_digest: str,
    base_rev: str,
    skip_docs_site: bool,
    expected_specs: list[GateCheckSpec],
) -> list[GateCheckResult] | None:
    """Validate prior `pre-merge-fast` verdict fail-closed; return checks or `None`."""
    if not (repo_root / ".git").exists() or not worktree_digest:
        return None
    fast_path = repo_root / DEFAULT_FAST_VERDICT_REL
    if not fast_path.is_file():
        return None
    try:
        data = json.loads(fast_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if (
        type(data.get("schema_version")) is not int
        or data.get("schema_version") != 1
        or data.get("profile") != "pre-merge"
        or data.get("passed") is not True
        or data.get("skip_coverage") is not True
    ):
        return None
    if data.get("worktree_digest") != worktree_digest:
        return None
    if data.get("base_rev") != base_rev.strip():
        return None
    recorded_skip = data.get("skip_docs_site")
    if not isinstance(recorded_skip, bool) or recorded_skip is not bool(skip_docs_site):
        return None
    raw_checks = data.get("checks")
    if not isinstance(raw_checks, list) or len(raw_checks) != len(expected_specs):
        return None

    validated: list[GateCheckResult] = []
    for spec, raw in zip(expected_specs, raw_checks, strict=True):
        parsed = _validate_fast_check_entry(raw, spec)
        if parsed is None:
            return None
        validated.append(parsed)
    return validated

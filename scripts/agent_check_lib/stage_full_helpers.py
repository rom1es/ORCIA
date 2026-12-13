"""Stage 3 (`full`) bounded PG18 worker scaling and `(code_digest, base_rev)` granular receipts."""

from __future__ import annotations

import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

from scripts.agent_check_lib.receipts import (
    SKIPPABLE_STAGES,
    has_matching_receipt,
    non_empty_sha256,
    receipt_path_for,
)

PG18_MIN_WORKERS = 1
PG18_MAX_WORKERS = 8
PG18_SMALL_SUITE_WORKERS = 4
PG18_LARGE_SUITE_WORKERS = 6
PG18_LARGE_SUITE_THRESHOLD = 24
PG18_MARKER_EXPR = "not contract_fuzz and not perf and not eval_live"

GRANULAR_BASE_REV_STAGES: frozenset[str] = frozenset({"full-pg18", "full-diff-cover"})


def resolve_pg18_workers(impacted_count: int, *, env: Mapping[str, str] | None = None) -> int:
    """Resolve PG18 xdist worker count adaptively, clamped to `1 <= n <= 8` (`worker_idx % 8`)."""
    default_workers = (
        PG18_LARGE_SUITE_WORKERS
        if impacted_count >= PG18_LARGE_SUITE_THRESHOLD
        else PG18_SMALL_SUITE_WORKERS
    )
    source_env = env if env is not None else os.environ
    raw = source_env.get("ORCIA_PG18_WORKERS", "").strip()
    if raw:
        try:
            parsed = int(raw)
        except ValueError:
            parsed = default_workers
    else:
        parsed = default_workers
    return max(PG18_MIN_WORKERS, min(PG18_MAX_WORKERS, parsed))


def build_pg18_pytest_args(
    impacted_count: int, *, env: Mapping[str, str] | None = None
) -> list[str]:
    """Build pytest args for PG18 integration runs with bounded `-n` parallelism."""
    if impacted_count <= 1:
        return ["-m", PG18_MARKER_EXPR]
    workers = resolve_pg18_workers(impacted_count, env=env)
    return ["-n", str(workers), "--dist", "loadfile", "-m", PG18_MARKER_EXPR]


def write_granular_receipt(
    repo_root: Path,
    stage: str,
    digest: str,
    *,
    base_rev: str | None,
    summary: str,
    coverage_xml_path: Path | None = None,
) -> Path:
    """Persist a Stage 3 granular receipt bound to `(code_digest, base_rev)` and `coverage.xml`."""
    if stage not in GRANULAR_BASE_REV_STAGES:
        raise ValueError(f"Unsupported granular receipt stage: {stage!r}")
    cov_path = coverage_xml_path or (repo_root / ".agent_check" / "coverage.xml")
    target = receipt_path_for(repo_root, stage, digest)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "stage": stage,
        "digest": digest,
        "summary": summary,
        "base_rev": (base_rev or "").strip(),
        "coverage_xml_sha256": non_empty_sha256(cov_path),
    }
    target.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return target


def has_matching_granular_receipt(
    repo_root: Path,
    stage: str,
    digest: str,
    *,
    base_rev: str | None,
    require_coverage_xml: bool = False,
    coverage_xml_path: Path | None = None,
) -> bool:
    """Fail-closed validation of a granular receipt against `digest`, `base_rev`, and cov XML."""
    if stage not in GRANULAR_BASE_REV_STAGES or stage not in SKIPPABLE_STAGES:
        return False
    target = receipt_path_for(repo_root, stage, digest)
    if not target.is_file():
        return False
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    if data.get("stage") != stage or data.get("digest") != digest:
        return False
    recorded_base = data.get("base_rev")
    if not isinstance(recorded_base, str) or recorded_base != (base_rev or "").strip():
        return False
    recorded_cov = data.get("coverage_xml_sha256")
    cov_path = coverage_xml_path or (repo_root / ".agent_check" / "coverage.xml")
    if recorded_cov is not None:
        if not isinstance(recorded_cov, str) or not recorded_cov:
            return False
        if non_empty_sha256(cov_path) != recorded_cov:
            return False
    elif require_coverage_xml:
        return False
    return True


def can_skip_stage_full_coverage_bundle(
    repo_root: Path,
    digest: str,
    *,
    no_skip: bool,
    base_rev: str | None,
    has_py_changes: bool,
    impacted_pg18: Sequence[str],
    coverage_xml_path: Path | None = None,
) -> bool:
    """Return True only when the entire coupled coverage bundle matches `(digest, base_rev)`."""
    if no_skip:
        return False
    if not has_matching_receipt(repo_root, "full-unit", digest):
        return False
    if has_py_changes and not has_matching_granular_receipt(
        repo_root,
        "full-diff-cover",
        digest,
        base_rev=base_rev,
        require_coverage_xml=True,
        coverage_xml_path=coverage_xml_path,
    ):
        return False
    return not (
        impacted_pg18
        and not has_matching_granular_receipt(
            repo_root,
            "full-pg18",
            digest,
            base_rev=base_rev,
            require_coverage_xml=has_py_changes,
            coverage_xml_path=coverage_xml_path,
        )
    )

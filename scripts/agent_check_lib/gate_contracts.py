"""Shared deterministic gate contracts (leaf module preventing runner import cycles)."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from pathlib import Path

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.runner_exec import CommandResult

SPINE_SCRIPT_REL = "scripts/lint_spine.py"
SPINE_WORKSPACE_REL = "docs/architecture"
FULL_MYPY_PKGS = ("packages/orcia-core", "packages/orcia-connectors", "apps/api", "apps/worker")
PRE_MERGE_OPTIONAL_SCRIPTS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("rules-lint", "scripts/check_agent_rules.py", ()),
    ("governance-lint", "scripts/lint_agent_governance.py", ()),
    ("fixture-index", "scripts/generate_test_fixture_index.py", ("--check",)),
    ("implementation-docs", "scripts/check_implementation_docs.py", ()),
    ("openapi-check", "scripts/export_openapi.py", ("--check",)),
    ("vitest-openapi-mocks", "scripts/generate_vitest_openapi_mocks.py", ("--check",)),
)


def _norm_rel(path_str: str) -> str:
    return normalize_rel_posix_path(path_str)


def should_trigger_site_check(touched_files: list[str]) -> bool:
    """Return True iff any touched file impacts capabilities, spine, or web/API routes."""
    return any(
        rel.startswith("docs/product/capabilities")
        or rel.endswith("ARCHITECTURE-SPINE.md")
        or rel.startswith("apps/web/src/routes/")
        or rel == "apps/web/src/router.tsx"
        or rel.startswith("apps/api/src/orcia_api/routers/")
        for rel in (_norm_rel(raw) for raw in touched_files)
    )


def validate_gate_result(gate_name: str, res: CommandResult) -> CommandResult:
    """Validate structured JSON output for gates whose CLI contract always exits 0."""
    if gate_name != "lint-spine" or res.returncode != 0:
        return res
    try:
        payload = json.loads(res.stdout)
    except json.JSONDecodeError as exc:
        err = res.stderr or f"lint-spine produced invalid JSON output: {exc}"
        return CommandResult(returncode=1, stdout=res.stdout, stderr=err)
    if not isinstance(payload, dict):
        return CommandResult(
            returncode=1,
            stdout=res.stdout,
            stderr=res.stderr or "lint-spine JSON must be an object",
        )
    ok = payload.get("ok") is True
    findings_cnt = int(payload.get("total_findings", 0) or 0)
    if not ok or findings_cnt > 0:
        err = res.stderr or f"lint-spine failed: ok={payload.get('ok')}, findings={findings_cnt}"
        return CommandResult(returncode=1, stdout=res.stdout, stderr=err)
    return res


def run_auto_format(
    ruff_bin: Path,
    root: Path,
    sub_env: dict[str, str],
    touched_files: list[str],
    runner: Callable[[list[str], Path, dict[str, str], int], CommandResult],
    timeout_s: int,
) -> None:
    """Deterministically run `ruff check --fix` and `ruff format` before gate specs."""
    if not ruff_bin.exists():
        return
    py_targets = [
        rel
        for rel in (_norm_rel(f) for f in touched_files)
        if rel.endswith(".py") and (root / rel).is_file()
    ]
    if py_targets:
        targets = py_targets
    elif not touched_files:
        targets = ["."]
    else:
        return
    ruff = str(ruff_bin)
    for cmd in ([ruff, "check", "--fix", *targets], [ruff, "format", *targets]):
        try:
            runner(cmd, root, sub_env, timeout_s)
        except (OSError, subprocess.TimeoutExpired):
            continue

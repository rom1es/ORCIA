"""Shared deterministic gate contracts (leaf module preventing runner import cycles)."""

from __future__ import annotations

import json

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.runner_exec import CommandResult

SPINE_SCRIPT_REL = "scripts/lint_spine.py"
SPINE_WORKSPACE_REL = "docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24"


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

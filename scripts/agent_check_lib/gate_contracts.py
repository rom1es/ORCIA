"""Shared deterministic gate contracts (leaf module preventing runner import cycles)."""

from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import normalize_rel_posix_path
from scripts.agent_check_lib.runner_exec import CommandResult

SPINE_SCRIPT_REL = "scripts/lint_spine.py"
SPINE_WORKSPACE_REL = "docs/architecture"
MAX_EXCERPT_CHARS = 800
FULL_MYPY_PKGS = ("packages/orcia-core", "packages/orcia-connectors", "apps/api", "apps/worker")
TS_CODE_EXTS: tuple[str, ...] = (".ts", ".tsx", ".js", ".mjs", ".json", ".css")
_UI_AUDIT_TEST_SUFFIXES: tuple[str, ...] = ("-audit.test.ts", "-audit.test.tsx")
PRE_MERGE_OPTIONAL_SCRIPTS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("rules-lint", "scripts/check_agent_rules.py", ()),
    ("governance-lint", "scripts/lint_agent_governance.py", ()),
    ("fixture-index", "scripts/generate_test_fixture_index.py", ("--check",)),
    ("implementation-docs", "scripts/check_implementation_docs.py", ()),
    ("openapi-check", "scripts/export_openapi.py", ("--check",)),
    ("vitest-openapi-mocks", "scripts/generate_vitest_openapi_mocks.py", ("--check",)),
)


@dataclass(frozen=True, slots=True)
class GateCheckSpec:
    """Single deterministic check to execute inside the gate runner."""

    name: str
    command: list[str]
    required_path: Path | None = None
    timeout_s: int = 120


@dataclass(frozen=True, slots=True)
class GateCheckResult:
    """Recorded execution outcome for a single deterministic gate check."""

    name: str
    command: list[str]
    exit_code: int
    passed: bool
    duration_s: float
    timed_out: bool = False
    missing: bool = False
    excerpt: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Serialize check result into a JSON-compatible dictionary."""
        return asdict(self)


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


def extract_worker_claim_passed(worker_finish: dict[str, Any] | None) -> bool | None:
    """Extract worker narrative claim solely for contradiction telemetry."""
    if not isinstance(worker_finish, dict):
        return None
    if isinstance(raw_passed := worker_finish.get("passed"), bool):
        return raw_passed
    if isinstance(raw_status := worker_finish.get("status"), str):
        norm = raw_status.strip().lower()
        if norm in {"pass", "passed", "success", "succeeded", "ok", "green"}:
            return True
        return False if norm in {"fail", "failed", "failure", "error", "red"} else None
    return None


def has_changed_python_sources(touched_files: list[str]) -> bool:
    """Return True if any touched file is a Python source under packages/, apps/, or scripts/."""
    return any(
        r.endswith(".py") and r.startswith(("packages/", "apps/", "scripts/"))
        for r in (_norm_rel(f) for f in touched_files)
    )


def resolve_gate_mypy_targets(
    root: Path, profile: str, touched_files: list[str], extra_mypy_targets: list[str] | None
) -> list[str]:
    """Resolve mypy `--strict` targets for `post-worker`, `post-fixer`, or `pre-merge`."""
    is_pre = profile == "pre-merge"
    targets = {pkg for pkg in FULL_MYPY_PKGS if is_pre and (root / pkg).is_dir()}
    prefixes = ("scripts/", "tests/") if is_pre else ("packages/", "apps/", "scripts/", "tests/")
    for raw in touched_files:
        rel = _norm_rel(raw)
        if not rel.endswith(".py") or not (root / rel).is_file():
            continue
        pkg = next(
            (p for p in FULL_MYPY_PKGS if rel.startswith(f"{p}/") and (root / p).is_dir()), None
        )
        if profile != "pre-merge" and pkg is not None:
            targets.add(pkg)
        elif rel.startswith(prefixes):
            targets.add(rel)
    targets.update(c for extra in (extra_mypy_targets or ()) if (c := _norm_rel(extra)))
    return sorted(targets)


def format_gate_excerpt(stdout: str | bytes | None, stderr: str | bytes | None) -> str:
    """Combine and truncate gate command output to `MAX_EXCERPT_CHARS`."""
    raw = [
        c.decode("utf-8", errors="replace") if isinstance(c, bytes) else c
        for c in (stdout, stderr)
        if c
    ]
    return "\n".join(raw).strip()[:MAX_EXCERPT_CHARS]


def expand_ts_consumer_packages(repo_root: Path, selected: list[str]) -> list[str]:
    """Deduplicate selected TS packages and append transitive `@orcia/web` consumer if present."""
    expanded = list(dict.fromkeys(selected))
    if (
        "@orcia/web" not in expanded
        and any(pkg in {"@orcia/ui", "@orcia/api-client"} for pkg in expanded)
        and (repo_root / "apps" / "web" / "package.json").is_file()
    ):
        expanded.append("@orcia/web")
    return expanded


def resolve_ui_audit_test_files(repo_root: Path, touched_files: list[str]) -> list[str]:
    """Return sorted web-relative POSIX paths for UI audit tests when UI code is touched."""
    web_root = repo_root / "apps" / "web"
    if not (web_root / "package.json").is_file():
        return []
    has_ui_touch = any(
        rel.startswith(("packages/ui/", "apps/web/")) and rel.endswith(TS_CODE_EXTS)
        for rel in (_norm_rel(raw) for raw in touched_files)
    )
    if not has_ui_touch:
        return []
    tests_dir = web_root / "src" / "__tests__"
    if not tests_dir.is_dir():
        return []
    return sorted(
        p.relative_to(web_root).as_posix()
        for p in tests_dir.rglob("*")
        if p.is_file() and p.name.endswith(_UI_AUDIT_TEST_SUFFIXES)
    )

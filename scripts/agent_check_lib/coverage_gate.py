"""Stage 3 combined Unit + PG18 coverage (`coverage combine` + `diff-cover >= 80%`)."""

from __future__ import annotations

import argparse
import os
import subprocess
import time
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from scripts.agent_check_lib.changes import detect_changed_files
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.impact import select_impacted_targets
from scripts.agent_check_lib.output import format_pass_line
from scripts.agent_check_lib.runner_exec import CommandResult, emit_check_failure

COV_SOURCE_DIRS: tuple[str, ...] = ("packages", "apps", "scripts")
DIFF_COVER_MIN_PERCENT = 80
TIER1_TARGET_BRANCH_PERCENT = 80.0
TIER1_DEFAULT_ENFORCED_DOMAINS: frozenset[str] = frozenset(
    {"auth_iam", "destructive_isolation", "core_worker_packs_rag", "llm_safety"}
)
TIER1_ENFORCED_DOMAINS: frozenset[str] = TIER1_DEFAULT_ENFORCED_DOMAINS

# Exact 18 Wave 1 hardened modules (34.6a1 [6], 34.6a2 [6], 34.6b [6]):
# always enforced at hard-blocking >= TIER1_TARGET_BRANCH_PERCENT (80.0%).
TIER1_WAVE1_HARDENED_MODULES: frozenset[str] = frozenset(
    {
        # 34.6a1 (Auth, OIDC, 2FA & PG IAM)
        "orcia_api/routers/_auth_oidc_helpers.py",
        "orcia_api/routers/_auth_pg_helpers.py",
        "orcia_api/routers/_auth_policy_runtime.py",
        "orcia_api/routers/_iam_accounts_pg_cleanup.py",
        "orcia_api/routers/_auth_2fa_helpers.py",
        "orcia_api/routers/auth.py",
        # 34.6a2 (Destructive Ops & Tenant Isolation)
        "orcia_api/routers/_workflows_delete_routes.py",
        "orcia_api/routers/_personal_workspace_sync.py",
        "orcia_core/storage/entity_delete_tx.py",
        "orcia_api/routers/_org_units_helpers.py",
        "orcia_core/permissions/_broker_access_channel.py",
        "orcia_core/permissions/hierarchical_rbac.py",
        # 34.6b (Core/Worker SQL & Daemon)
        "orcia_core/bootstrap/_internal/sql_declarative_packs.py",
        "orcia_core/workflows/_internal/sql_vsm_v2.py",
        "orcia_core/packs/_internal/_sql_pack_composer_scope.py",
        "orcia_worker/trigger_dispatcher_daemon.py",
        "orcia_api/dependencies/finops_and_triggers.py",
        "orcia_core/storage/claim_check.py",
    }
)

# Non-regression branch coverage ratchet floors for the 16 unhardened modules
# (< 80.0%) inside Wave 1 enforced domains: floor(measured_live_branch) - 2.0pp.
TIER1_MODULE_RATCHET_FLOORS: dict[str, tuple[float, str]] = {
    # auth_iam (9 unhardened modules pending dedicated hardening)
    "orcia_api/routers/_auth_bearer_rehydration.py": (69.0, "pending-hardening"),  # live 71.4%
    "orcia_api/routers/_auth_passthrough_routes.py": (48.0, "pending-hardening"),  # live 50.0%
    "orcia_api/routers/_auth_session_routes.py": (70.0, "pending-hardening"),  # live 72.7%
    "orcia_api/routers/_iam_accounts_passwords.py": (66.0, "pending-hardening"),  # live 68.8%
    "orcia_api/routers/_iam_accounts_routes_helpers.py": (66.0, "pending-hardening"),  # live 68.8%
    "orcia_core/bootstrap/_internal/sql_auth_policy.py": (64.0, "pending-hardening"),  # live 66.7%
    "orcia_core/bootstrap/_internal/sql_iam_account_helpers.py": (
        63.0,
        "pending-hardening",
    ),  # live 65.6%
    "orcia_core/bootstrap/_internal/sql_iam_grants.py": (75.0, "pending-hardening"),  # live 77.3%
    "orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py": (
        67.0,
        "pending-hardening",
    ),  # live 69.2%
    # destructive_isolation (4 unhardened; assistant_folders deferred past Epic 33 Story 33.3)
    "orcia_api/routers/_org_units_evaluator_ops.py": (48.0, "pending-hardening"),  # live 50.0%
    "orcia_api/routers/_org_units_users.py": (44.0, "pending-hardening"),  # live 46.7%
    "orcia_core/bootstrap/_internal/sql_org_units_queries.py": (
        70.0,
        "pending-hardening",
    ),  # live 72.2%
    "orcia_core/orchestration/assistant_folders_and_sharing.py": (
        62.0,
        "post-33.3",
    ),  # live 64.3%; must not hard-block before Epic 33 Story 33.3
    # core_worker_packs_rag (3 unhardened export helper modules pending hardening)
    "orcia_core/packs/_internal/_pack_export_infra_loader.py": (
        67.0,
        "pending-hardening",
    ),  # live 69.0%
    "orcia_core/packs/_internal/_pack_export_views.py": (54.0, "pending-hardening"),  # live 56.2%
    "orcia_core/packs/_internal/_pack_export_workflow_scrubber.py": (
        76.0,
        "pending-hardening",
    ),  # live 78.2%
}

TIER1_DOMAIN_SPECS: dict[str, tuple[str, ...]] = {
    "auth_iam": (
        "orcia_api/routers/auth.py",
        "orcia_api/routers/_auth_",
        "orcia_api/routers/_iam_",
        "orcia_api/routers/_finops_auth_guards.py",
        "orcia_core/permissions/hierarchical_rbac.py",
        "orcia_core/bootstrap/_internal/sql_auth_policy.py",
        "orcia_core/bootstrap/_internal/sql_iam_",
        "orcia_core/bootstrap/_internal/sql_org_iam_role_sync.py",
    ),
    "destructive_isolation": (
        "orcia_api/routers/_workflows_delete_routes.py",
        "orcia_api/routers/_personal_workspace_sync.py",
        "orcia_api/routers/_org_units_",
        "orcia_core/storage/entity_delete_tx.py",
        "orcia_core/permissions/_broker_access_channel.py",
        "orcia_core/orchestration/assistant_folders_and_sharing.py",
        "orcia_core/bootstrap/_internal/_sql_org_units_",
        "orcia_core/bootstrap/_internal/sql_org_units_",
    ),
    "core_worker_packs_rag": (
        "orcia_core/packs/_internal/_pack_closure_analyzer.py",
        "orcia_core/packs/_internal/_pack_export_",
        "orcia_core/rag/reindex.py",
        "orcia_core/bootstrap/_internal/sql_declarative_packs.py",
        "orcia_core/workflows/_internal/sql_vsm_v2.py",
        "orcia_core/packs/_internal/_sql_pack_composer_scope.py",
        "orcia_worker/trigger_dispatcher_daemon.py",
        "orcia_api/dependencies/finops_and_triggers.py",
        "orcia_core/storage/claim_check.py",
    ),
    "llm_safety": (
        "orcia_api/routers/assistant_llm_",
        "orcia_api/routers/_assistant_llm_",
        "orcia_api/routers/_assistant_prompt_sanitization.py",
        "orcia_api/routers/_assistant_context_assembly.py",
        "orcia_core/orchestration/assistant_three_speed_steps.py",
    ),
}


@dataclass(frozen=True)
class Tier1ModuleCoverage:
    """Measured branch and line coverage for a single Tier-1 module."""

    filename: str
    branch_percent: float
    line_percent: float


SITECUSTOMIZE_HOOK = """\"\"\"Auto-start coverage in xdist worker subprocesses during Stage 3.\"\"\"
import os

if os.environ.get("COVERAGE_PROCESS_START"):
    try:
        import coverage

        coverage.process_startup()
    except Exception:
        pass
"""


def prepare_coverage_env(repo_root: Path, base_env: dict[str, str]) -> dict[str, str]:
    """Create `.agent_check/cov_hook/sitecustomize.py` and return subprocess coverage env."""
    hook_dir = repo_root / ".agent_check" / "cov_hook"
    hook_dir.mkdir(parents=True, exist_ok=True)
    hook_file = hook_dir / "sitecustomize.py"
    if not hook_file.is_file() or hook_file.read_text(encoding="utf-8") != SITECUSTOMIZE_HOOK:
        hook_file.write_text(SITECUSTOMIZE_HOOK, encoding="utf-8")

    env = dict(base_env)
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{hook_dir}{os.pathsep}{existing_pp}" if existing_pp else str(hook_dir)
    env["COVERAGE_PROCESS_START"] = str(repo_root / "pyproject.toml")
    env["COVERAGE_FILE"] = str(repo_root / ".coverage")
    return env


def cleanup_coverage_artifacts(repo_root: Path) -> None:
    """Remove `.coverage` and `.coverage.*` data files from `repo_root`."""
    cov_main = repo_root / ".coverage"
    if cov_main.is_file():
        cov_main.unlink(missing_ok=True)
    for item in repo_root.glob(".coverage.*"):
        if item.is_file():
            item.unlink(missing_ok=True)


def _git_output(repo_root: Path, args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode, proc.stdout


def _extract_untracked_py_diff(repo_root: Path, rel_path: str) -> str:
    proc = subprocess.run(
        ["git", "diff", "--no-index", "--", "/dev/null", rel_path],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    out = proc.stdout or ""
    if not out:
        return ""
    return out.replace(f"+++ b/{rel_path}", f"+++ b/{rel_path}").replace(
        f"diff --git a/dev/null b/{rel_path}", f"diff --git a/{rel_path} b/{rel_path}"
    )


def _patch_has_python_changes(patch_text: str) -> bool:
    for line in patch_text.splitlines():
        if line.startswith(("+++ b/", "--- a/")) and line.endswith(".py"):
            return True
    return False


def _committed_branch_diff_range(repo_root: Path) -> str:
    base_ref: str | None = None
    for candidate in ("origin/main", "main"):
        rc_mb, mb_out = _git_output(repo_root, ["merge-base", candidate, "HEAD"])
        if rc_mb == 0 and mb_out.strip():
            base_ref = mb_out.strip()
            break
    return f"{base_ref}..HEAD" if base_ref else "HEAD~1..HEAD"


def build_diff_cover_patch(repo_root: Path, *, out_path: Path) -> bool:
    """Write unified diff for changed `.py` files under `packages/`, `apps/`, `scripts/`."""
    if not (repo_root / ".git").exists():
        return False
    rc_status, status_out = _git_output(
        repo_root, ["status", "--porcelain", "-uall", "--", *COV_SOURCE_DIRS]
    )
    chunks: list[str] = []
    if rc_status == 0 and status_out.strip():
        _rc_diff, diff_out = _git_output(repo_root, ["diff", "HEAD", "--", *COV_SOURCE_DIRS])
        if diff_out:
            chunks.append(diff_out)
        for line in status_out.splitlines():
            if line.startswith("?? "):
                rel = line[3:].strip().strip('"')
                if rel.endswith(".py") and (repo_root / rel).is_file():
                    untracked_diff = _extract_untracked_py_diff(repo_root, rel)
                    if untracked_diff:
                        chunks.append(untracked_diff)
    else:
        diff_range = _committed_branch_diff_range(repo_root)
        rc_cmp, cmp_out = _git_output(repo_root, ["diff", diff_range, "--", *COV_SOURCE_DIRS])
        if rc_cmp == 0 and cmp_out:
            chunks.append(cmp_out)

    combined = "\n".join(c for c in chunks if c.strip())
    if not _patch_has_python_changes(combined):
        return False
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(combined + "\n", encoding="utf-8")
    return True


def run_combined_diff_cover(
    env_info: ToolchainEnv,
    *,
    run_cmd_fn: Callable[[list[str], Path, dict[str, str]], CommandResult],
    cov_env: dict[str, str],
) -> tuple[int, str]:
    """Combine parallel `.coverage.*` files, emit XML, and run `diff-cover --fail-under=80`."""
    root = env_info.repo_root
    t0 = time.monotonic()
    patch_path = root / ".agent_check" / "diff_cover.patch"
    if not build_diff_cover_patch(root, out_path=patch_path):
        return 0, format_pass_line("full-diff-cover", "0 Python source lines changed", 0.0)

    combine_res = run_cmd_fn([str(env_info.python_bin), "-m", "coverage", "combine"], root, cov_env)
    if combine_res.returncode != 0:
        rc = emit_check_failure(
            root, "full", "coverage-combine", combine_res, time.monotonic() - t0
        )
        return rc, ""

    xml_path = root / ".agent_check" / "coverage.xml"
    xml_path.parent.mkdir(parents=True, exist_ok=True)
    xml_res = run_cmd_fn(
        [str(env_info.python_bin), "-m", "coverage", "xml", "-o", str(xml_path)],
        root,
        cov_env,
    )
    if xml_res.returncode != 0:
        rc = emit_check_failure(root, "full", "coverage-xml", xml_res, time.monotonic() - t0)
        return rc, ""

    dc_res = run_cmd_fn(
        [
            str(env_info.python_bin),
            "-m",
            "diff_cover.diff_cover_tool",
            str(xml_path),
            "--diff-file",
            str(patch_path),
            f"--fail-under={DIFF_COVER_MIN_PERCENT}",
        ],
        root,
        cov_env,
    )
    elapsed = time.monotonic() - t0
    if dc_res.returncode != 0:
        rc = emit_check_failure(root, "full", "diff-cover", dc_res, elapsed)
        return rc, ""

    cov_line = next(
        (ln.strip() for ln in dc_res.stdout.splitlines() if "Coverage:" in ln),
        f">={DIFF_COVER_MIN_PERCENT}%",
    )
    tier1_rc, tier1_report = evaluate_tier1_coverage_xml(
        xml_path, enforce_domains=TIER1_DEFAULT_ENFORCED_DOMAINS
    )
    if tier1_report:
        print(tier1_report)
    if tier1_rc != 0:
        rc = emit_check_failure(
            root,
            "full",
            "tier1-coverage",
            CommandResult(tier1_rc, tier1_report, ""),
            time.monotonic() - t0,
        )
        return rc, ""
    return 0, format_pass_line("full-diff-cover", cov_line, elapsed)


def _match_tier1_domain(filename: str) -> str | None:
    normalized = filename.replace("\\", "/")
    for domain, patterns in TIER1_DOMAIN_SPECS.items():
        if any(pattern in normalized for pattern in patterns):
            return domain
    return None


def _parse_rate_percent(raw_rate: str | None) -> float | None:
    if raw_rate is None:
        return None
    try:
        return float(raw_rate) * 100.0
    except ValueError:
        return None


def _resolve_module_floor(
    filename: str,
    *,
    target_percent: float,
    ratchet_floors: dict[str, tuple[float, str]],
) -> tuple[float, str | None]:
    """Return `(required_branch_floor, ratchet_note)` for `filename`."""
    normalized = filename.replace("\\", "/")
    for suffix, (floor_pct, note) in ratchet_floors.items():
        if normalized.endswith(suffix):
            return min(floor_pct, target_percent), note
    return target_percent, None


def evaluate_tier1_coverage_xml(
    xml_path: Path,
    *,
    enforce_domains: frozenset[str] = frozenset(),
    target_percent: float = TIER1_TARGET_BRANCH_PERCENT,
    ratchet_floors: dict[str, tuple[float, str]] | None = None,
    fail_on_missing: bool = False,
) -> tuple[int, str]:
    """Report Tier-1 per-module branch coverage; fail on `enforce_domains` floor violations."""
    if not xml_path.is_file():
        if fail_on_missing:
            return 1, f"[tier1-coverage] failed: missing coverage XML at {xml_path}"
        return 0, f"[tier1-coverage] skipped: missing coverage XML at {xml_path}"

    active_floors = TIER1_MODULE_RATCHET_FLOORS if ratchet_floors is None else ratchet_floors
    tree = ET.parse(xml_path)
    root = tree.getroot()
    by_domain: dict[str, dict[str, Tier1ModuleCoverage]] = {
        domain: {} for domain in TIER1_DOMAIN_SPECS
    }

    for cls_elem in root.findall(".//class"):
        filename = cls_elem.attrib.get("filename", "")
        if not filename:
            continue
        domain = _match_tier1_domain(filename)
        if domain is None:
            continue
        normalized = filename.replace("\\", "/")
        line_pct = _parse_rate_percent(cls_elem.attrib.get("line-rate")) or 0.0
        branch_pct = _parse_rate_percent(cls_elem.attrib.get("branch-rate"))
        effective_branch = line_pct if branch_pct is None else branch_pct
        by_domain[domain][normalized] = Tier1ModuleCoverage(
            filename=normalized,
            branch_percent=effective_branch,
            line_percent=line_pct,
        )

    lines: list[str] = [
        f"[tier1-coverage] target>={target_percent:.1f}% "
        f"(enforce={','.join(sorted(enforce_domains)) or 'none (report-only)'})"
    ]
    failed = False
    for domain in TIER1_DOMAIN_SPECS:
        modules = sorted(by_domain[domain].values(), key=lambda m: m.filename)
        enforced = domain in enforce_domains
        mode_tag = "ENFORCE" if enforced else "REPORT-ONLY"
        if not modules:
            lines.append(f"  - {domain} [{mode_tag}]: 0 matched modules")
            continue
        mean_branch = sum(m.branch_percent for m in modules) / len(modules)
        min_mod = min(modules, key=lambda m: m.branch_percent)

        hard_failures: list[tuple[Tier1ModuleCoverage, float, str | None]] = []
        ratcheted_gaps: list[tuple[Tier1ModuleCoverage, float, str]] = []
        below_target_count = 0
        for mod in modules:
            req_floor, note = _resolve_module_floor(
                mod.filename,
                target_percent=target_percent,
                ratchet_floors=active_floors,
            )
            if mod.branch_percent < target_percent:
                below_target_count += 1
            if enforced:
                if mod.branch_percent < req_floor:
                    hard_failures.append((mod, req_floor, note))
                elif note is not None and mod.branch_percent < target_percent:
                    ratcheted_gaps.append((mod, req_floor, note))
            elif mod.branch_percent < target_percent:
                hard_failures.append((mod, target_percent, note))

        status = "PASS"
        if enforced and hard_failures:
            status = "FAIL"
            failed = True
        elif not enforced and hard_failures:
            status = "BELOW_TARGET"

        lines.append(
            f"  - {domain} [{mode_tag}] {status}: modules={len(modules)}, "
            f"mean_branch={mean_branch:.1f}%, min_branch={min_mod.branch_percent:.1f}% "
            f"({min_mod.filename}), below_floor={len(hard_failures) if enforced else 0}, "
            f"below_target={below_target_count}"
        )
        for mod, req_floor, note in hard_failures:
            if enforced:
                note_suffix = f" [{note}]" if note else ""
                lines.append(
                    f"      * [FAIL]{note_suffix} {mod.filename}: "
                    f"branch={mod.branch_percent:.1f}% < floor={req_floor:.1f}% "
                    f"(line={mod.line_percent:.1f}%)"
                )
            else:
                lines.append(
                    f"      * {mod.filename}: branch={mod.branch_percent:.1f}% "
                    f"(line={mod.line_percent:.1f}%)"
                )
        for mod, req_floor, note in ratcheted_gaps:
            gap = target_percent - mod.branch_percent
            lines.append(
                f"      ~ [RATCHET:{note}] {mod.filename}: "
                f"branch={mod.branch_percent:.1f}% (floor={req_floor:.1f}%, "
                f"gap to {target_percent:.1f}%: -{gap:.1f}pp, line={mod.line_percent:.1f}%)"
            )

    return (1 if failed else 0), "\n".join(lines)


def resolve_impacted_pg18_tests(repo_root: Path) -> list[str]:
    """Return impacted `tests/integration/` files for changed worktree or branch files."""
    if not (repo_root / ".git").exists():
        return []
    touched = detect_changed_files(repo_root)
    if not touched:
        diff_range = _committed_branch_diff_range(repo_root)
        rc_cmp, cmp_out = _git_output(repo_root, ["diff", "--name-only", diff_range])
        if rc_cmp == 0 and cmp_out.strip():
            touched = [ln.strip() for ln in cmp_out.splitlines() if ln.strip()]
    if not touched:
        return []
    return select_impacted_targets(repo_root, touched_files=touched).integration_tests


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for reporting or enforcing Tier-1 branch coverage from Cobertura XML."""
    parser = argparse.ArgumentParser(description="ORCIA Tier-1 branch coverage gate.")
    parser.add_argument("--xml", required=True, type=Path, help="Path to Cobertura coverage XML.")
    parser.add_argument(
        "--mode",
        choices=("report-only", "enforce"),
        default="report-only",
        help="report-only exits 0; enforce fails when --enforce-domain modules are below target.",
    )
    parser.add_argument(
        "--enforce-domain",
        action="append",
        default=[],
        choices=tuple(TIER1_DOMAIN_SPECS.keys()),
        help="Tier-1 domain to enforce when --mode=enforce.",
    )
    parser.add_argument(
        "--target",
        type=float,
        default=TIER1_TARGET_BRANCH_PERCENT,
        help="Minimum branch coverage percent (default: 80.0).",
    )
    parser.add_argument(
        "--fail-on-missing",
        action="store_true",
        help="Exit non-zero if the coverage XML file does not exist.",
    )
    args = parser.parse_args(argv)
    enforced = (
        frozenset(args.enforce_domain)
        if args.mode == "enforce" and args.enforce_domain
        else (TIER1_ENFORCED_DOMAINS if args.mode == "enforce" else frozenset())
    )
    rc, report = evaluate_tier1_coverage_xml(
        args.xml,
        enforce_domains=enforced,
        target_percent=args.target,
        fail_on_missing=bool(args.fail_on_missing),
    )
    print(report)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

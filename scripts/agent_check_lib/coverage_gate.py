"""Stage 3 combined Unit + PG18 coverage (`coverage combine` + `diff-cover >= 80%`)."""

from __future__ import annotations

import argparse
import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from scripts.agent_check_lib.changes import detect_changed_files
from scripts.agent_check_lib.env import ToolchainEnv
from scripts.agent_check_lib.guardrails_config import GuardrailsConfig, load_guardrails_config
from scripts.agent_check_lib.impact import select_impacted_targets
from scripts.agent_check_lib.output import format_pass_line
from scripts.agent_check_lib.runner_exec import CommandResult, emit_check_failure
from scripts.agent_check_lib.tier1_risk import (
    TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT as TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_DEFAULT_ENFORCED_DOMAINS as TIER1_DEFAULT_ENFORCED_DOMAINS,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_DOMAIN_SPECS as TIER1_DOMAIN_SPECS,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_ENFORCED_DOMAINS as TIER1_ENFORCED_DOMAINS,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_MODULE_RATCHET_FLOORS as TIER1_MODULE_RATCHET_FLOORS,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_TARGET_BRANCH_PERCENT as TIER1_TARGET_BRANCH_PERCENT,
)
from scripts.agent_check_lib.tier1_risk import (
    TIER1_WAVE1_HARDENED_MODULES as TIER1_WAVE1_HARDENED_MODULES,
)
from scripts.agent_check_lib.tier1_risk import (
    Tier1ModuleCoverage as Tier1ModuleCoverage,
)
from scripts.agent_check_lib.tier1_risk import (
    evaluate_tier1_coverage_xml as evaluate_tier1_coverage_xml,
)
from scripts.agent_check_lib.tier1_risk import (
    match_tier1_domain as match_tier1_domain,
)

COV_SOURCE_DIRS: tuple[str, ...] = ("packages", "apps", "scripts")
DIFF_COVER_MIN_PERCENT = 80
_match_tier1_domain = match_tier1_domain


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
    cmd = [
        "git",
        "-c",
        "diff.noprefix=false",
        "diff",
        "--no-index",
        "--src-prefix=a/",
        "--dst-prefix=b/",
        "--",
        "/dev/null",
        rel_path,
    ]
    proc = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True, check=False)
    out = proc.stdout or ""
    if not out:
        return ""
    header = f"diff --git a/{rel_path} b/{rel_path}"
    return out.replace(f"diff --git a//dev/null b/{rel_path}", header).replace(
        f"diff --git a/dev/null b/{rel_path}", header
    )


def _patch_has_python_changes(patch_text: str) -> bool:
    for line in patch_text.splitlines():
        if line.startswith(("+++ b/", "--- a/")) and line.endswith(".py"):
            return True
    return False


def _find_merge_base(repo_root: Path) -> str | None:
    for candidate in ("origin/main", "main"):
        rc_mb, mb_out = _git_output(repo_root, ["merge-base", candidate, "HEAD"])
        if rc_mb == 0 and mb_out.strip():
            return mb_out.strip()
    return None


def _committed_branch_diff_range(repo_root: Path) -> str | None:
    rc_head, head_out = _git_output(repo_root, ["rev-parse", "--verify", "HEAD"])
    head_sha = head_out.strip() if rc_head == 0 else ""
    base_ref = _find_merge_base(repo_root)
    if base_ref and head_sha and base_ref != head_sha:
        return f"{base_ref}..HEAD"
    if base_ref and head_sha and base_ref == head_sha:
        return None
    rc_prev, _ = _git_output(repo_root, ["rev-parse", "--verify", "HEAD~1"])
    if rc_prev == 0:
        return "HEAD~1..HEAD"
    return None


def _resolve_base_rev(repo_root: Path, base_rev: str) -> str:
    rev = base_rev.strip()
    rc, out = _git_output(repo_root, ["rev-parse", "--verify", f"{rev}^{{commit}}"])
    if rc != 0 or not out.strip():
        raise ValueError(f"Invalid --base-rev: {base_rev!r}")
    return out.strip()


def _git_diff_cov(repo_root: Path, *git_args: str) -> str:
    rc, out = _git_output(
        repo_root, ["-c", "diff.noprefix=false", "diff", *git_args, "--", *COV_SOURCE_DIRS]
    )
    return out if rc == 0 and out else ""


def build_diff_cover_patch(repo_root: Path, *, out_path: Path, base_rev: str | None = None) -> bool:
    """Write unified diff for changed `.py` files under `packages/`, `apps/`, `scripts/`."""
    if not (repo_root / ".git").exists():
        return False
    rc_status, status_out = _git_output(
        repo_root, ["status", "--porcelain", "-uall", "--", *COV_SOURCE_DIRS]
    )
    is_dirty = rc_status == 0 and bool(status_out.strip())

    chunks: list[str] = []
    if base_rev is not None and base_rev.strip():
        chunks.append(_git_diff_cov(repo_root, _resolve_base_rev(repo_root, base_rev)))
    else:
        rc_head, head_out = _git_output(repo_root, ["rev-parse", "--verify", "HEAD"])
        head_sha = head_out.strip() if rc_head == 0 else ""
        merge_base = _find_merge_base(repo_root) if head_sha else None
        if merge_base and head_sha and merge_base != head_sha:
            chunks.append(_git_diff_cov(repo_root, merge_base))
        elif is_dirty:
            if head_sha:
                chunks.append(_git_diff_cov(repo_root, "HEAD"))
            else:
                chunks.append(_git_diff_cov(repo_root, "--cached"))
                chunks.append(_git_diff_cov(repo_root))
        elif (
            merge_base is None
            and head_sha
            and _git_output(repo_root, ["rev-parse", "--verify", "HEAD~1"])[0] == 0
        ):
            chunks.append(_git_diff_cov(repo_root, "HEAD~1..HEAD"))

    if is_dirty:
        for line in status_out.splitlines():
            if line.startswith("?? "):
                rel = line[3:].strip().strip('"')
                if rel.endswith(".py") and (repo_root / rel).is_file():
                    untracked_diff = _extract_untracked_py_diff(repo_root, rel)
                    if untracked_diff:
                        chunks.append(untracked_diff)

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
    guardrails: GuardrailsConfig | None = None,
    base_rev: str | None = None,
) -> tuple[int, str]:
    """Combine parallel `.coverage.*` files, emit XML, and run `diff-cover`."""
    root = env_info.repo_root
    cfg = guardrails if guardrails is not None else load_guardrails_config(root)
    t0 = time.monotonic()
    patch_path = root / ".agent_check" / "diff_cover.patch"
    if not build_diff_cover_patch(root, out_path=patch_path, base_rev=base_rev):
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
            f"--fail-under={cfg.diff_cover_min}",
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
        f">={cfg.diff_cover_min}%",
    )
    tier1_rc, tier1_report = evaluate_tier1_coverage_xml(
        xml_path,
        enforce_domains=TIER1_DEFAULT_ENFORCED_DOMAINS,
        target_percent=cfg.tier1_branch_min,
        absolute_module_floor=TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT,
        domain_specs=cfg.tier1_domain_specs,
        touched_files=(
            _resolve_branch_touched_files(root, base_rev=base_rev)
            if (root / ".git").exists()
            else None
        ),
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


def _resolve_branch_touched_files(repo_root: Path, *, base_rev: str | None = None) -> list[str]:
    """Return deduplicated changed worktree and committed branch files vs base or merge-base."""
    if not (repo_root / ".git").exists():
        return []
    touched = set(detect_changed_files(repo_root))
    if base_rev is not None and base_rev.strip():
        resolved_base = _resolve_base_rev(repo_root, base_rev)
        rc_cmp, cmp_out = _git_output(repo_root, ["diff", "--name-only", resolved_base])
        if rc_cmp == 0 and cmp_out.strip():
            touched.update(ln.strip() for ln in cmp_out.splitlines() if ln.strip())
    elif diff_range := _committed_branch_diff_range(repo_root):
        rc_cmp, cmp_out = _git_output(repo_root, ["diff", "--name-only", diff_range])
        if rc_cmp == 0 and cmp_out.strip():
            touched.update(ln.strip() for ln in cmp_out.splitlines() if ln.strip())
    return sorted(touched)


def resolve_impacted_pg18_tests(repo_root: Path, *, base_rev: str | None = None) -> list[str]:
    """Return impacted `tests/integration/` files for changed worktree or branch files."""
    touched = _resolve_branch_touched_files(repo_root, base_rev=base_rev)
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
        help="Tier-1 domain to enforce when --mode=enforce.",
    )
    parser.add_argument(
        "--target",
        type=float,
        default=None,
        help="Minimum branch coverage percent (default: from config or 80.0).",
    )
    parser.add_argument(
        "--absolute-module-floor",
        type=float,
        default=TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT,
        help=(
            "Hard per-module branch coverage floor percent regardless of ratchets (default: 70.0)."
        ),
    )
    parser.add_argument("--config", type=Path, default=None, help="Optional guardrails TOML path.")
    parser.add_argument("--repo-root", type=Path, default=None, help="Optional repository root.")
    parser.add_argument("--fail-on-missing", action="store_true", help="Fail if XML is missing.")
    parser.add_argument("--touched-files", nargs="*", default=None, help="Repo-relative files.")
    parser.add_argument(
        "--touched-only", action="store_true", help="Enforce on changed files only."
    )
    parser.add_argument("--base-rev", default=None, help="Base Git revision for --touched-only.")
    args = parser.parse_args(argv)
    cfg = (
        load_guardrails_config(args.repo_root or Path.cwd(), config_path=args.config)
        if (args.config is not None or args.repo_root is not None)
        else GuardrailsConfig()
    )
    invalid = [d for d in args.enforce_domain if d not in cfg.tier1_domain_specs]
    if invalid:
        parser.error(f"unknown --enforce-domain {invalid!r}")
    enforced = (
        frozenset(args.enforce_domain)
        if args.mode == "enforce" and args.enforce_domain
        else (frozenset(cfg.tier1_domain_specs) if args.mode == "enforce" else frozenset())
    )
    touched: list[str] | None = None
    if args.touched_only or args.touched_files is not None:
        merged_touched: list[str] = list(args.touched_files or [])
        if args.touched_only:
            merged_touched.extend(
                _resolve_branch_touched_files(args.repo_root or Path.cwd(), base_rev=args.base_rev)
            )
        touched = sorted(set(merged_touched))
    rc, report = evaluate_tier1_coverage_xml(
        args.xml,
        enforce_domains=enforced,
        target_percent=cfg.tier1_branch_min if args.target is None else args.target,
        absolute_module_floor=args.absolute_module_floor,
        domain_specs=cfg.tier1_domain_specs,
        fail_on_missing=bool(args.fail_on_missing),
        touched_files=touched,
    )
    print(report)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())

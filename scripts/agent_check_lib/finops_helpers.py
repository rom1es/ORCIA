"""Synchronous `phase0` and composite `fmt-check` CLI helpers (`FinOps Wave 1`)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from scripts.agent_check_lib.changes import normalize_file_args
from scripts.agent_check_lib.env import ToolchainEnv, resolve_toolchain_env
from scripts.agent_check_lib.gitnexus_client import (
    BlastRadiusResult,
    query_blast_radius,
    write_phase0_impact_json,
)
from scripts.agent_check_lib.guardrails_config import is_diff_excluded, load_guardrails_config
from scripts.agent_check_lib.runner_exec import CommandResult, run_cmd
from scripts.agent_check_lib.scout_story import ScoutStoryError, resolve_story_scout_inputs
from scripts.agent_check_lib.token_kpi import is_test_path
from scripts.preflight_story_scope import evaluate_story_scope
from scripts.scout_pack import build_scout_pack
from scripts.tlr_generator_lib.parsers import parse_yaml_frontmatter

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MAX_SOURCE_LINES = 400
RunnerFn = Callable[[list[str], Path, dict[str, str]], CommandResult]


def _default_cmd_runner(cmd: list[str], cwd: Path, env: dict[str, str]) -> CommandResult:
    return run_cmd(cmd, cwd, env, timeout_s=120.0)


def _resolve_ticket_info(
    root: Path,
    story_path: Path,
    fm: dict[str, Any],
    *,
    runner: RunnerFn,
    sub_env: dict[str, str],
) -> dict[str, Any]:
    tickets_py = root / "_bmad" / "method" / "scripts" / "tickets.py"
    container = story_path.parents[1] if story_path.parent.name == "tickets" else story_path.parent
    has_store = (container / "tickets.toml").is_file() or (
        container / "tickets" / "tickets.toml"
    ).is_file()
    if not tickets_py.is_file() or not has_store:
        return {"status": "skipped", "reason": "no tickets.py or tickets.toml container"}
    ref = str(fm.get("id") or fm.get("ticket") or "").strip() or story_path.stem
    cmd = [
        sys.executable,
        str(tickets_py),
        "--project-root",
        str(root),
        "find",
        str(container),
        ref,
    ]
    res = runner(cmd, root, sub_env)
    if res.returncode != 0:
        err = (res.stderr or res.stdout).strip()
        return {"status": "error", "returncode": res.returncode, "ref": ref, "error": err[:300]}
    try:
        parsed: Any = json.loads(res.stdout) if res.stdout.strip() else {}
    except json.JSONDecodeError:
        parsed = {"raw": res.stdout.strip()[:300]}
    return {"status": "ok", "ref": ref, "ticket": parsed}


def run_phase0(
    *,
    story_path: Path,
    repo_root: Path,
    max_files: int | None = None,
    allow_oversize: bool = False,
    reason: str = "",
    out_path: Path | None = None,
    config_path: Path | None = None,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    """Run preflight, scout_pack, and ticket lookup synchronously in one process."""
    t0 = time.monotonic()
    root = repo_root.resolve()
    story = story_path if story_path.is_absolute() else (root / story_path)
    cfg = load_guardrails_config(root, config_path=config_path)
    story_inputs = None
    targets: list[str] = []
    blast: BlastRadiusResult | None = None
    impact_path: Path | None = None
    scout_err: str | None = None
    try:
        story_inputs = resolve_story_scout_inputs(story, repo_root=root)
        targets = [t for t in story_inputs.targets if not is_diff_excluded(t, cfg.diff_excludes)]
        try:
            blast = query_blast_radius(root, targets, diff_excludes=cfg.diff_excludes)
            impact_path = write_phase0_impact_json(
                root, story_id=story_inputs.story_id, blast=blast
            )
        except OSError:
            impact_path = None
    except ScoutStoryError as exc:
        scout_err = str(exc)

    preflight = evaluate_story_scope(
        story_path=story,
        repo_root=root,
        impact_json=impact_path,
        max_files=max_files,
        allow_oversize=allow_oversize,
        reason=reason,
        config_path=config_path,
    )

    def _rel(p: Path) -> str:
        return p.relative_to(root).as_posix() if p.is_relative_to(root) else str(p)

    if story_inputs is not None:
        try:
            pack_md = build_scout_pack(
                root,
                targets=targets,
                queries=story_inputs.queries,
                max_files=max_files,
                config_path=config_path,
                story_id=story_inputs.story_id,
                story_source=story_inputs.story_source,
                blast_radius=blast,
            )
            default_out = root / ".agent_check" / "tmp" / f"scout_pack-{story_inputs.story_id}.md"
            target_out = (
                (out_path if out_path.is_absolute() else root / out_path)
                if out_path
                else default_out
            )
            target_out.parent.mkdir(parents=True, exist_ok=True)
            target_out.write_text(pack_md, encoding="utf-8")
            story_id = story_inputs.story_id
            scout_info: dict[str, Any] = {
                "passed": True,
                "story_id": story_id,
                "out": _rel(target_out),
                "targets": len(targets),
                "bytes": len(pack_md.encode("utf-8")),
            }
        except (ScoutStoryError, OSError) as exc:
            story_id = story.stem
            scout_info = {"passed": False, "error": str(exc)}
    else:
        story_id = story.stem
        scout_info = {"passed": False, "error": scout_err or "scout failed"}

    fm: dict[str, Any] = {}
    if story.is_file():
        fm, _ = parse_yaml_frontmatter(story.read_text(encoding="utf-8"))
    active_runner = runner or _default_cmd_runner
    try:
        sub_env = resolve_toolchain_env(root).subprocess_env()
    except RuntimeError:
        sub_env = {}
    ticket_info = _resolve_ticket_info(root, story, fm, runner=active_runner, sub_env=sub_env)
    passed = (
        bool(preflight.get("passed"))
        and bool(scout_info.get("passed"))
        and ticket_info.get("status") != "error"
    )
    return {
        "passed": passed,
        "story": _rel(story),
        "story_id": story_id,
        "elapsed_s": round(time.monotonic() - t0, 3),
        "impact_json": _rel(impact_path) if impact_path is not None else None,
        "preflight": preflight,
        "scout_pack": scout_info,
        "ticket_resolve": ticket_info,
    }


def phase0_main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `agent_check.py phase0 --story <path>`."""
    p = argparse.ArgumentParser(
        prog="agent_check.py phase0",
        description="Run Phase 0 preflight, scout_pack, and ticket lookup synchronously.",
    )
    p.add_argument("--story", type=Path, required=True, help="Story Markdown path.")
    p.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    p.add_argument("--max-files", type=int, default=None, help="Scope ceiling override.")
    p.add_argument("--allow-oversize", action="store_true", help="Allow > max-files w/ reason.")
    p.add_argument("--reason", default="", help="Override rationale for --allow-oversize.")
    p.add_argument("--out", type=Path, default=None, help="Optional scout pack output path.")
    p.add_argument("--config", type=Path, default=None, help="Optional guardrails TOML path.")
    args = p.parse_args(argv)
    payload = run_phase0(
        story_path=args.story,
        repo_root=args.root,
        max_files=args.max_files,
        allow_oversize=bool(args.allow_oversize),
        reason=args.reason,
        out_path=args.out,
        config_path=args.config,
    )
    print(json.dumps(payload, indent=2))
    return 0 if payload["passed"] else 1


def _classify_line_limit(rel: str, lines: int, max_lines: int) -> str:
    if lines <= max_lines:
        return "ok"
    norm = rel.replace("\\", "/")
    if norm.startswith(("docs/", "infra/migrations/")):
        return "exempt"
    if is_test_path(norm):
        return "warn"
    return "fail"


def _run_fmt_pipeline(
    *,
    raw_files: list[str],
    repo_root: Path,
    max_lines: int,
    build_cmds: Callable[[ToolchainEnv, list[str]], list[tuple[str, list[str]]]],
    env_info: ToolchainEnv | None = None,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    root = repo_root.resolve()
    files = normalize_file_args(root, raw_files)
    existing = [rel for rel in files if (root / rel).is_file()]
    missing = [rel for rel in files if not (root / rel).is_file()]
    py_files = [rel for rel in existing if rel.endswith(".py")]

    checks: list[dict[str, Any]] = []
    if py_files:
        active_env = env_info or resolve_toolchain_env(root)
        sub_env = active_env.subprocess_env()
        active_runner = runner or _default_cmd_runner
        for name, cmd in build_cmds(active_env, py_files):
            try:
                res = active_runner(cmd, root, sub_env)
            except (FileNotFoundError, subprocess.TimeoutExpired) as exc:
                res = CommandResult(returncode=1, stdout="", stderr=str(exc))
            detail = (res.stderr or res.stdout).strip()
            checks.append(
                {
                    "name": name,
                    "passed": res.returncode == 0,
                    "returncode": res.returncode,
                    "excerpt": detail[:400] if res.returncode != 0 else "",
                }
            )

    line_counts = [
        {
            "path": rel,
            "lines": (cnt := len((root / rel).read_text("utf-8", "replace").splitlines())),
            "status": _classify_line_limit(rel, cnt, max_lines),
        }
        for rel in existing
    ]
    passed = (
        not missing
        and all(bool(c["passed"]) for c in checks)
        and not any(lc["status"] == "fail" for lc in line_counts)
    )
    return {
        "passed": passed,
        "files": existing,
        "missing_files": missing,
        "checks": checks,
        "line_counts": line_counts,
        "max_lines": max_lines,
    }


def _emit_fmt_result(label: str, payload: dict[str, Any], *, json_out: bool) -> int:
    if json_out:
        print(json.dumps(payload, indent=2))
    else:
        status = "PASS" if payload["passed"] else "FAIL"
        print(f"{status} [{label}]: {len(payload['files'])} file(s)")
        for miss in payload["missing_files"]:
            print(f"  MISSING: {miss}")
        for lc in payload["line_counts"]:
            if lc["status"] in {"warn", "fail"}:
                tag = "WARN" if lc["status"] == "warn" else "FAIL"
                print(f"  {tag} [>{payload['max_lines']}L]: {lc['path']} ({lc['lines']} L)")
        for chk in payload["checks"]:
            if not chk["passed"]:
                print(f"  FAIL [{chk['name']}]: {chk['excerpt']}")
    return 0 if payload["passed"] else 1


def run_fmt_check(
    *,
    raw_files: list[str],
    repo_root: Path,
    max_lines: int = DEFAULT_MAX_SOURCE_LINES,
    no_format: bool = False,
    env_info: ToolchainEnv | None = None,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    """Run ruff format, ruff check, mypy --strict, and <=400L reporting in one call."""

    def _build_cmds(active_env: ToolchainEnv, py_files: list[str]) -> list[tuple[str, list[str]]]:
        planned: list[tuple[str, list[str]]] = []
        if not no_format:
            planned.append(("ruff-format", [str(active_env.ruff_bin), "format", *py_files]))
        planned.append(("ruff-check", [str(active_env.ruff_bin), "check", *py_files]))
        planned.append(("mypy", [str(active_env.mypy_bin), "--strict", *py_files]))
        return planned

    return _run_fmt_pipeline(
        raw_files=raw_files,
        repo_root=repo_root,
        max_lines=max_lines,
        build_cmds=_build_cmds,
        env_info=env_info,
        runner=runner,
    )


def run_fmt_fix(
    *,
    raw_files: list[str],
    repo_root: Path,
    max_lines: int = DEFAULT_MAX_SOURCE_LINES,
    env_info: ToolchainEnv | None = None,
    runner: RunnerFn | None = None,
) -> dict[str, Any]:
    """Run ruff check --fix, ruff format, and <=400L verification in one bounded call."""

    def _build_cmds(active_env: ToolchainEnv, py_files: list[str]) -> list[tuple[str, list[str]]]:
        return [
            ("ruff-check-fix", [str(active_env.ruff_bin), "check", "--fix", *py_files]),
            ("ruff-format", [str(active_env.ruff_bin), "format", *py_files]),
        ]

    return _run_fmt_pipeline(
        raw_files=raw_files,
        repo_root=repo_root,
        max_lines=max_lines,
        build_cmds=_build_cmds,
        env_info=env_info,
        runner=runner,
    )


def fmt_check_main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `agent_check.py fmt-check <files...>`."""
    p = argparse.ArgumentParser(
        prog="agent_check.py fmt-check",
        description="Run ruff format, ruff check, mypy --strict, and line-count reporting.",
    )
    p.add_argument("files", nargs="+", help="File paths to format, lint, typecheck, and count.")
    p.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    p.add_argument("--max-lines", type=int, default=DEFAULT_MAX_SOURCE_LINES)
    p.add_argument("--no-format", action="store_true", help="Skip `ruff format` pass.")
    p.add_argument("--json", action="store_true", dest="json_out", help="Emit JSON output.")
    args = p.parse_args(argv)
    try:
        payload = run_fmt_check(
            raw_files=args.files,
            repo_root=args.root,
            max_lines=max(1, args.max_lines),
            no_format=bool(args.no_format),
        )
    except RuntimeError as exc:
        print(f"FAIL [fmt-check]: {exc}", file=sys.stderr)
        return 1
    return _emit_fmt_result("fmt-check", payload, json_out=bool(args.json_out))


def fmt_fix_main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `agent_check.py fmt-fix <files...>`."""
    p = argparse.ArgumentParser(
        prog="agent_check.py fmt-fix",
        description="Run ruff check --fix, ruff format, and <=400L line-count verification.",
    )
    p.add_argument("files", nargs="+", help="File paths to lint-fix, format, and line-check.")
    p.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    p.add_argument("--max-lines", type=int, default=DEFAULT_MAX_SOURCE_LINES)
    p.add_argument("--json", action="store_true", dest="json_out", help="Emit JSON output.")
    args = p.parse_args(argv)
    try:
        payload = run_fmt_fix(
            raw_files=args.files,
            repo_root=args.root,
            max_lines=max(1, args.max_lines),
        )
    except RuntimeError as exc:
        print(f"FAIL [fmt-fix]: {exc}", file=sys.stderr)
        return 1
    return _emit_fmt_result("fmt-fix", payload, json_out=bool(args.json_out))

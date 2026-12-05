#!/usr/bin/env python3
"""ORCIA-internal thin CLI adapter for the `bmod-eng-guardrails` BMAD v7.2 module."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

SUBCOMMAND_SCRIPTS: dict[str, tuple[str, tuple[str, ...]]] = {
    "preflight": ("scripts/preflight_story_scope.py", ()),
    "scout": ("scripts/scout_pack.py", ()),
    "gate": ("scripts/agent_check.py", ("gate",)),
    "lint-tests": ("scripts/lint_tests.py", ()),
    "lint-rules": ("scripts/check_agent_rules.py", ()),
    "lint-governance": ("scripts/lint_agent_governance.py", ()),
    "lint-spine": ("scripts/lint_spine.py", ()),
    "budget": ("scripts/agent_check.py", ("budget",)),
    "stage-diff": ("scripts/agent_check.py", ("stage-diff",)),
    "token-report": ("scripts/agent_token_report.py", ()),
    "generate-tlr": ("scripts/generate_story_tlr.py", ()),
}


def resolve_repo_root(start: Path | None = None) -> Path:
    """Locate repository root by walking upward for `scripts/` or `.git`."""
    anchor = (start or Path.cwd()).resolve()
    for candidate in (anchor, *anchor.parents):
        if (candidate / ".git").exists() or (candidate / "scripts" / "agent_check.py").is_file():
            return candidate
    return anchor


def resolve_python_bin(repo_root: Path) -> Path:
    """Prefer `<repo>/.venv/bin/python` when present, falling back to `sys.executable`."""
    venv_py = repo_root / ".venv" / "bin" / "python"
    return venv_py if venv_py.is_file() else Path(sys.executable)


def build_target_command(
    subcommand: str,
    passthrough: list[str],
    *,
    repo_root: Path,
) -> tuple[list[str], Path]:
    """Resolve the underlying script command and validate its existence in `repo_root`."""
    rel_script, prefix_args = SUBCOMMAND_SCRIPTS[subcommand]
    script_path = repo_root / rel_script
    if not script_path.is_file():
        raise FileNotFoundError(
            f"ORCIA-internal guardrail script not found for '{subcommand}' "
            f"(requires ORCIA repo root with scripts/): {script_path}"
        )
    py_bin = resolve_python_bin(repo_root)
    return [str(py_bin), str(script_path), *prefix_args, *passthrough], script_path


def main(argv: list[str] | None = None) -> int:
    """Dispatch `eng_guardrails_cli.py <subcommand> [args...]` to the host repo's guardrails."""
    parser = argparse.ArgumentParser(
        description=(
            "ORCIA-internal CLI adapter dispatching bmod-eng-guardrails checks to scripts/."
        )
    )
    parser.add_argument("--repo-root", type=Path, default=None, help="Host repository root.")
    parser.add_argument(
        "--list",
        action="store_true",
        help="List supported guardrails subcommands and exit 0.",
    )
    parser.add_argument(
        "subcommand",
        nargs="?",
        choices=tuple(SUBCOMMAND_SCRIPTS.keys()),
        help="Guardrail subcommand to dispatch.",
    )
    parser.add_argument(
        "args",
        nargs=argparse.REMAINDER,
        help="Arguments forwarded verbatim to the underlying guardrail script.",
    )
    parsed = parser.parse_args(argv)
    if parsed.list:
        for name, (script_rel, prefix) in SUBCOMMAND_SCRIPTS.items():
            extra = f" {' '.join(prefix)}" if prefix else ""
            print(f"{name}: {script_rel}{extra}")
        return 0
    if not parsed.subcommand:
        parser.error("subcommand is required unless --list is passed")

    repo_root = (parsed.repo_root or resolve_repo_root()).resolve()
    passthrough = list(parsed.args)
    if passthrough and passthrough[0] == "--":
        passthrough = passthrough[1:]

    try:
        cmd, _ = build_target_command(parsed.subcommand, passthrough, repo_root=repo_root)
    except FileNotFoundError as exc:
        print(f"ERROR [eng-guardrails]: {exc}", file=sys.stderr)
        return 2

    env = dict(os.environ)
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{repo_root}{os.pathsep}{existing_pp}" if existing_pp else str(repo_root)
    proc = subprocess.run(cmd, cwd=repo_root, env=env, check=False)
    return int(proc.returncode)


if __name__ == "__main__":
    raise SystemExit(main())

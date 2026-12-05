#!/usr/bin/env python3
"""Governance drift linter for AGENTS.md, playbooks, AD-17 thresholds, and BMAD v7.2 configs."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

MAX_AGENTS_BYTES = 4096
_SCAN_ROOTS = (
    "AGENTS.md",
    ".github/workflows/ci.yml",
    ".agents",
    "docs/agent-playbooks",
    "docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md",
    "_bmad/custom",
    "scripts/agent_check_lib",
    "scripts/scout_pack.py",
)
_GOV_DOC_ROOTS = (
    "AGENTS.md",
    ".github/workflows/ci.yml",
    "docs/agent-playbooks",
    "docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md",
    "_bmad/custom",
    ".agents/rules",
)
_RETIRED_V6_TOKENS = (
    "verifier.md",
    "orchestrator.md",
    ".agents/bmad-custom",
    "[[workflow.review_layers]]",
)
_PCT_PATTERNS = tuple(
    re.compile(p, re.I)
    for p in (
        r"\bdiff[-_ ]?cover\b[^\n]{0,35}?(?:>=|<=|==|=|:|\s)\s*(\d+(?:\.\d+)?)\s*%",
        r"\bdiff[-_ ]?cover\b[^\n]{0,20}?(?:>=|<=|==|=)\s*(\d+(?:\.\d+)?)\b",
        r"--fail-under(?:=|\s+)(\d+(?:\.\d+)?)\b",
        r"\b(?:DIFF_COVER_MIN_PERCENT|TIER1_TARGET_BRANCH_PERCENT)\s*=\s*(\d+(?:\.\d+)?)",
        r"\bTier-1[^\n]{0,40}?branch(?:es)?[^\n]{0,20}?(?:>=|==|=|:|\s)\s*(\d+(?:\.\d+)?)\s*%",
        r"\bbranches\s*(?:>=|==|=)\s*(\d+(?:\.\d+)?)\s*%?",
        r"\bBranch coverage[^\n]{0,40}?Tier-1[^\n]{0,30}?(\d+(?:\.\d+)?)\s*%",
    )
)
_CUSTOM_CORE_STEMS = frozenset({"config", "rules", "ticketing-store-config", "eng-guardrails"})


def _iter_files(root: Path, rels: tuple[str, ...], exts: set[str]) -> list[Path]:
    out: list[Path] = []
    for rel in rels:
        t = root / rel
        candidates = [t] if t.is_file() else sorted(t.rglob("*")) if t.is_dir() else []
        for path in candidates:
            if path.is_file() and "__pycache__" not in path.parts and path.suffix in exts:
                out.append(path)
    return out


def _check_retired_v6_references(root: Path) -> list[str]:
    errors: list[str] = []
    exts = {".md", ".toml", ".yml", ".yaml"}
    for path in _iter_files(root, _GOV_DOC_ROOTS, exts):
        rel_path = path.relative_to(root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for token in _RETIRED_V6_TOKENS:
                if token in line:
                    errors.append(f"{rel_path}:{lineno}: references retired v6 artifact '{token}'")
    return errors


def _check_threshold_drift(root: Path) -> list[str]:
    errors: list[str] = []
    exts = {".md", ".toml", ".py", ".yml", ".yaml"}
    for path in _iter_files(root, _SCAN_ROOTS, exts):
        rel_path = path.relative_to(root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for pat in _PCT_PATTERNS:
                for m in pat.finditer(line):
                    if float(m.group(1)) != 80.0:
                        errors.append(f"{rel_path}:{lineno}: {m.group(1)}% contradicts 80%")
    return errors


def _run_bmad_checker(cmd: list[str], cwd: Path, label: str) -> list[str]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    stdout = proc.stdout.strip()
    if stdout:
        try:
            payload = json.loads(stdout)
        except json.JSONDecodeError:
            payload = None
        if isinstance(payload, dict) and payload.get("ok") is False:
            errs = payload.get("errors") or []
            if errs:
                return [
                    f"{label}: {e.get('message', e) if isinstance(e, dict) else e}" for e in errs
                ]
    if proc.returncode != 0:
        detail = (proc.stderr or stdout or f"exit {proc.returncode}").strip()
        return [f"{label}: {detail}"]
    return []


def _find_skill_dir(root: Path, skill_name: str) -> Path | None:
    for skills_root in (root / ".agents" / "skills", root / ".agent" / "skills"):
        cand = skills_root / skill_name
        if (cand / "customize.toml").is_file():
            return cand
    return None


def _check_bmad_v7_customizations(root: Path) -> list[str]:
    custom_dir = root / "_bmad" / "custom"
    if not custom_dir.is_dir():
        return []
    team_tomls = sorted(
        p for p in custom_dir.glob("*.toml") if p.is_file() and not p.name.endswith(".user.toml")
    )
    if not team_tomls:
        return []

    errors: list[str] = []
    for path in team_tomls:
        try:
            tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as exc:
            errors.append(f"_bmad/custom/{path.name}: invalid TOML syntax ({exc})")
    if errors:
        return errors

    scripts_dir = root / "_bmad" / "scripts"
    resolve_cfg = scripts_dir / "resolve_config.py"
    if (custom_dir / "config.toml").is_file() and resolve_cfg.is_file():
        cfg_cmd = [
            sys.executable,
            str(resolve_cfg),
            "--project-root",
            str(root),
            "--no-workspace",
            "--check",
        ]
        errors.extend(_run_bmad_checker(cfg_cmd, root, "_bmad/custom/config.toml"))

    resolve_cust = scripts_dir / "resolve_customization.py"
    skill_targets: dict[str, Path] = {}
    has_rules = (custom_dir / "rules.toml").is_file()
    for path in team_tomls:
        stem = path.stem
        if stem in _CUSTOM_CORE_STEMS:
            continue
        skill_dir = _find_skill_dir(root, stem)
        if skill_dir is None:
            errors.append(
                f"_bmad/custom/{path.name}: no matching skill with customize.toml for '{stem}'"
            )
        else:
            skill_targets[stem] = skill_dir
    if has_rules and (skills_dir := root / ".agents" / "skills").is_dir():
        for cand in sorted(skills_dir.iterdir()):
            if cand.is_dir() and (cand / "customize.toml").is_file():
                skill_targets.setdefault(cand.name, cand)

    if resolve_cust.is_file():
        for name, skill_dir in sorted(skill_targets.items()):
            errors.extend(
                _run_bmad_checker(
                    [
                        sys.executable,
                        str(resolve_cust),
                        "--project-root",
                        str(root),
                        "--no-workspace",
                        "--skill",
                        str(skill_dir),
                        "--check",
                    ],
                    root,
                    f"_bmad/custom ({name})",
                )
            )
    return errors


def lint_agent_governance(repo_root: Path) -> list[str]:
    """Run all BMAD v7.2 governance drift checks and return a list of violation strings."""
    root = repo_root.resolve()
    agents_md = root / "AGENTS.md"
    if not agents_md.is_file():
        return ["Missing AGENTS.md at repository root."]
    errors: list[str] = []
    if (size := len(agents_md.read_bytes())) > MAX_AGENTS_BYTES:
        errors.append(f"AGENTS.md byte size {size} B exceeds {MAX_AGENTS_BYTES} B cap.")
    errors.extend(_check_retired_v6_references(root))
    errors.extend(_check_threshold_drift(root))
    errors.extend(_check_bmad_v7_customizations(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint returning 0 with PASS summary or 1 with FAIL lines."""
    p = argparse.ArgumentParser(description="Lint ORCIA agent governance consistency.")
    p.add_argument("--root", type=Path, default=_REPO_ROOT, help="Repository root path.")
    root = p.parse_args(argv).root.resolve()
    errors = lint_agent_governance(root)
    if errors:
        print("\n".join(f"FAIL [governance-lint]: {err}" for err in errors))
        return 1
    sz = len((root / "AGENTS.md").read_bytes())
    print(f"PASS [governance-lint]: AGENTS.md={sz} B (<= {MAX_AGENTS_BYTES} B), 0 drift")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

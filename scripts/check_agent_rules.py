#!/usr/bin/env python3
"""Stage 1 hygiene gate for always-on rule budgets, `@[...]` includes, and Rule ID uniqueness."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.guardrails_config import load_guardrails_config  # noqa: E402

MAX_RULE_FILE_BYTES = 20_480  # 20 KiB safety margin strictly below 24,000 B Antigravity cap
MAX_ALWAYS_ON_TOTAL_BYTES = 20_480
HARD_TRUNCATION_BYTES = 24_000
MAX_AGENTS_CORE_BYTES = 4_096

INCLUDE_RE = re.compile(
    r"@\[[^\]]*\]\(([^)]+)\)|^[ \t]*@([A-Za-z0-9_./-]+\.md)[ \t]*$",
    re.MULTILINE,
)
RULE_ID_RE = re.compile(r"\[R-[A-Z0-9]+-\d{2,3}\]")
TRUNCATED_MARKER_RE = re.compile(r"<truncated\b", re.IGNORECASE)


class RuleLintError(ValueError):
    """Raised when an `@[label](path)` or bare `@path.md` rule include is invalid or cyclic."""


def _resolve_include_target(raw_target: str, current_file: Path, repo_root: Path) -> Path:
    cleaned = raw_target.strip()
    if cleaned.startswith("file://"):
        cleaned = cleaned[7:]
    candidate = Path(cleaned)
    if candidate.is_absolute():
        if candidate.is_symlink() and not candidate.exists():
            return candidate
        return candidate.resolve()
    rel_to_file = current_file.parent / candidate
    if rel_to_file.is_symlink() and not rel_to_file.exists():
        return rel_to_file
    if rel_to_file.resolve().is_file():
        return rel_to_file.resolve()
    repo_rel = repo_root / candidate
    if repo_rel.is_symlink() and not repo_rel.exists():
        return repo_rel
    return repo_rel.resolve()


def expand_rule_includes(
    file_path: Path,
    repo_root: Path,
    *,
    seen: set[Path] | None = None,
    visited: set[Path] | None = None,
) -> str:
    """Recursively expand `@[label](path)` and bare `@path.md` directives with cycle detection."""
    if file_path.is_symlink() and not file_path.exists():
        raise RuleLintError(f"Broken symlink: {file_path}")
    resolved = file_path.resolve()
    active = set() if seen is None else set(seen)
    if resolved in active:
        raise RuleLintError(f"Circular rule include detected at {resolved}")
    active.add(resolved)
    if visited is not None:
        visited.add(resolved)

    text = resolved.read_text(encoding="utf-8")

    def _replace(match: re.Match[str]) -> str:
        raw_target = match.group(1) if match.group(1) is not None else match.group(2)
        target = _resolve_include_target(raw_target, resolved, repo_root)
        if target.is_symlink() and not target.exists():
            raise RuleLintError(
                f"Broken symlink include target '{raw_target}' referenced by {resolved}"
            )
        if not target.is_file():
            raise RuleLintError(
                f"Missing rule include target '{raw_target}' referenced by {resolved}"
            )
        return expand_rule_includes(target, repo_root, seen=active, visited=visited)

    return INCLUDE_RE.sub(_replace, text)


def discover_always_on_rule_files(repo_root: Path) -> list[Path]:
    """Return always-on rule files (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/rules/*.md`)."""
    files: list[Path] = []
    for name in ("AGENTS.md", "CLAUDE.md", "GEMINI.md"):
        candidate = repo_root / name
        if candidate.exists() or candidate.is_symlink():
            files.append(candidate)
    rules_dir = repo_root / ".agents" / "rules"
    if rules_dir.is_dir():
        files.extend(
            sorted(
                p
                for p in rules_dir.glob("*.md")
                if (p.exists() or p.is_symlink()) and not p.is_dir()
            )
        )
    return files


def discover_playbook_files(repo_root: Path) -> list[Path]:
    """Return all on-demand role and layer playbooks under `docs/agent-playbooks/**/*.md`."""
    playbooks_dir = repo_root / "docs" / "agent-playbooks"
    if not playbooks_dir.is_dir():
        return []
    return sorted(p for p in playbooks_dir.rglob("*.md") if p.is_file())


def extract_rule_ids(text: str) -> list[str]:
    """Extract all `[R-<GROUP>-<NN>]` rule identifiers from Markdown text."""
    return RULE_ID_RE.findall(text)


def _rel(path: Path, repo_root: Path) -> str:
    try:
        return path.relative_to(repo_root).as_posix()
    except ValueError:
        return path.as_posix()


def _collect_always_on_total_bytes(always_on: list[Path], repo_root: Path) -> int:
    unique_paths: set[Path] = set()
    for rule_file in always_on:
        if rule_file.is_symlink() and not rule_file.exists():
            continue
        try:
            expand_rule_includes(rule_file, repo_root, visited=unique_paths)
        except RuleLintError:
            continue
    return sum(len(p.read_bytes()) for p in unique_paths if p.is_file())


def lint_agent_rules(repo_root: Path, *, config_path: Path | None = None) -> list[str]:
    """Validate rule file byte caps, zero truncation markers, and global Rule ID uniqueness."""
    errors: list[str] = []
    agents_md = repo_root / "AGENTS.md"
    if not (agents_md.exists() or agents_md.is_symlink()):
        return ["Missing canonical AGENTS.md at repository root."]

    cfg = load_guardrails_config(repo_root, config_path=config_path)
    max_agents = cfg.max_agents_bytes
    max_always_on = cfg.max_always_on_bytes
    max_rule_file = min(HARD_TRUNCATION_BYTES, max_always_on)

    always_on = discover_always_on_rule_files(repo_root)
    unique_always_on_paths: set[Path] = set()
    for rule_file in always_on:
        rel_name = _rel(rule_file, repo_root)
        if rule_file.is_symlink() and not rule_file.exists():
            errors.append(f"[{rel_name}] Broken symlink (target does not exist)")
            continue
        visited_files: set[Path] = set()
        try:
            expanded = expand_rule_includes(rule_file, repo_root, visited=visited_files)
        except RuleLintError as exc:
            errors.append(f"[{rel_name}] {exc}")
            continue
        unique_always_on_paths.update(visited_files)

        expanded_bytes = len(expanded.encode("utf-8"))
        if expanded_bytes >= HARD_TRUNCATION_BYTES or expanded_bytes > max_rule_file:
            errors.append(
                f"[{rel_name}] expanded size {expanded_bytes} B exceeds "
                f"{max_rule_file:,} B margin (< {HARD_TRUNCATION_BYTES:,} B cap)"
            )
        if rule_file == agents_md and expanded_bytes > max_agents:
            errors.append(
                f"[AGENTS.md] expanded size {expanded_bytes} B exceeds "
                f"{max_agents:,} B ({max_agents / 1024:.1f} KiB) canonical core budget"
            )
        if TRUNCATED_MARKER_RE.search(expanded):
            errors.append(f"[{rel_name}] contains '<truncated' marker (truncation risk)")

    total_always_on_bytes = sum(len(p.read_bytes()) for p in unique_always_on_paths if p.is_file())
    if total_always_on_bytes > max_always_on:
        errors.append(
            f"[always-on] cumulative unique size {total_always_on_bytes} B exceeds "
            f"{max_always_on:,} B ({max_always_on / 1024:.1f} KiB) budget"
        )

    # Global Rule ID uniqueness across always-on files (deduped by resolved path) + role playbooks
    seen_ids: dict[str, str] = {}
    scanned_paths: set[Path] = set()
    for path in [*always_on, *discover_playbook_files(repo_root)]:
        if path.is_symlink() and not path.exists():
            continue
        resolved = path.resolve()
        if resolved in scanned_paths:
            continue
        scanned_paths.add(resolved)
        rel_name = _rel(path, repo_root)
        text = path.read_text(encoding="utf-8")
        for rid in extract_rule_ids(text):
            if rid in seen_ids:
                errors.append(
                    f"Duplicate Rule ID {rid}: defined in both '{seen_ids[rid]}' and '{rel_name}'"
                )
            else:
                seen_ids[rid] = rel_name

    return errors


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint returning 0 on clean rules and 1 on any budget/ID violation."""
    parser = argparse.ArgumentParser(description="Validate ORCIA always-on rules and playbooks.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Repository root directory.",
    )
    parser.add_argument("--config", type=Path, default=None, help="Optional guardrails TOML path.")
    args = parser.parse_args(argv)
    root = args.root.resolve()
    errors = lint_agent_rules(root, config_path=args.config)
    if errors:
        for err in errors:
            print(f"FAIL [rules-lint]: {err}")
        return 1
    cfg = load_guardrails_config(root, config_path=args.config)
    agents_bytes = len((root / "AGENTS.md").read_bytes())
    total_bytes = _collect_always_on_total_bytes(discover_always_on_rule_files(root), root)
    print(
        f"PASS [rules-lint]: AGENTS.md={agents_bytes} B (<= {cfg.max_agents_bytes} B), "
        f"always-on={total_bytes} B (<= {cfg.max_always_on_bytes} B)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

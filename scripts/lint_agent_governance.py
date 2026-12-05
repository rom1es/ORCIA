#!/usr/bin/env python3
"""Governance drift linter for AGENTS.md, playbooks, AD-17 thresholds, and escalation."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.preflight_story_scope import expand_braces  # noqa: E402

MAX_AGENTS_BYTES = 4096
_EDIT_TOOLS = frozenset({"write_to_file", "replace_file_content", "multi_replace_file_content"})
_SCAN_ROOTS = (
    "AGENTS.md",
    ".github/workflows/ci.yml",
    ".agents",
    "docs/agent-playbooks",
    "docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md",
    "scripts/agent_check_lib",
    "scripts/scout_pack.py",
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
_NEG_RE = re.compile(r"\b(?:never|do not|don't|must not|zero)\b", re.I)
_ROUTE_RE = re.compile(r"\b(?:escalat\w*|route|dispatch|assign)\b|->", re.I)
_CODE_RE = re.compile(r"\b(?:code|test|tests|runtime|execution|debug|compile|build|lint)\b", re.I)
_DESIGN_RE = re.compile(r"\b(?:design|contract|spec|tlr|review|docs-only|ambiguity)\b", re.I)
_PRO_RE = re.compile(r"(?:\bto\s+|->\s*|\bfor\s+)`?pro`?\b", re.I)
_AGENT_REF_RE = re.compile(r"\b(bmad-[a-z0-9-]+)\b")
_NON_AGENT_IDS = frozenset(
    {
        "bmad-model-routing",
        "bmad-project-context",
        "bmad-build",
        "bmad-build-auto",
        "bmad-code-review",
        "bmad-review",
        "bmad-sprint-planning",
        "bmad-architecture",
        "bmad-create-epics-and-stories",
    }
)


@dataclass(frozen=True)
class AgentDef:
    name: str
    tools: frozenset[str]
    permission_mode: str
    text: str


def _parse_agent(path: Path) -> AgentDef:
    text = path.read_text(encoding="utf-8")
    meta: dict[str, str] = {}
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    tools = frozenset(t.strip() for t in meta.get("tools", "").strip("[] ").split(",") if t.strip())
    return AgentDef(meta.get("name", path.stem), tools, meta.get("permissionMode", ""), text)


def _expand_tokens(text: str) -> set[str]:
    return {
        tok
        for raw in re.findall(r"[A-Za-z0-9_./{},-]+", text)
        for tok in (expand_braces(raw) if "{" in raw and "}" in raw else [raw])
    }


def _extract_playbooks(agents_text: str) -> list[str]:
    in_sec, lines = False, []
    for line in agents_text.splitlines():
        s = line.strip()
        if s.lower().startswith("## on-demand playbooks"):
            in_sec = True
        elif in_sec and s.startswith("## "):
            break
        elif in_sec or "On-Demand Playbooks" in line:
            lines.append(line)
    return sorted(
        {
            f"docs/agent-playbooks/{c}" if c.startswith("layers/") else c
            for tok in _expand_tokens("\n".join(lines))
            if (c := tok.strip(".,;:`'\"()[]")).endswith(".md") and "/" in c
        }
    )


def _check_playbooks(root: Path, agents_text: str, agents: dict[str, AgentDef]) -> list[str]:
    errors = ["AGENTS.md references retired 'verifier.md'."] if "verifier.md" in agents_text else []
    for name, a in agents.items():
        if "verifier.md" in a.text and (
            a.tools & _EDIT_TOOLS or a.permission_mode == "acceptEdits"
        ):
            errors.append(f"Edit-capable agent '{name}' wires retired 'verifier.md'.")
    playbooks = _extract_playbooks(agents_text)
    if not playbooks:
        return [*errors, "AGENTS.md missing On-Demand Playbooks entries."]
    tok_sources = {
        k: _expand_tokens((root / p).read_text(encoding="utf-8")) if (root / p).is_file() else set()
        for k, p in (
            ("orchestrator", "docs/agent-playbooks/orchestrator.md"),
            ("coder", "docs/agent-playbooks/coder.md"),
            ("fixer", "docs/agent-playbooks/fixer.md"),
            ("routing", ".agents/rules/bmad-model-routing.md"),
        )
    }
    tok_sources["agents"] = set().union(*(_expand_tokens(a.text) for a in agents.values()))
    for pb in playbooks:
        short = pb.removeprefix("docs/agent-playbooks/")
        if not (root / pb).is_file():
            errors.append(f"On-Demand Playbook listed in AGENTS.md does not exist: {pb}")
        elif pb != "docs/agent-playbooks/orchestrator.md":
            keys = ("orchestrator", "coder", "fixer") if "/layers/" in pb else tuple(tok_sources)
            if pb.endswith("/GOVERNANCE-SSOT.md"):
                keys = ("orchestrator", "routing")
            if not any(pb in tok_sources[k] or short in tok_sources[k] for k in keys):
                errors.append(f"On-Demand Playbook '{pb}' is not wired in orchestrator/role rules.")
    return errors


def _check_threshold_drift(root: Path) -> list[str]:
    errors: list[str] = []
    exts = {".md", ".toml", ".py", ".yml", ".yaml"}
    for rel in _SCAN_ROOTS:
        t = root / rel
        paths = [t] if t.is_file() else sorted(t.rglob("*")) if t.is_dir() else []
        for path in paths:
            if not path.is_file() or "__pycache__" in path.parts or path.suffix not in exts:
                continue
            rel_path = path.relative_to(root).as_posix()
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                for pat in _PCT_PATTERNS:
                    for m in pat.finditer(line):
                        if float(m.group(1)) != 80.0:
                            errors.append(f"{rel_path}:{lineno}: {m.group(1)}% contradicts 80%")
    return errors


def _check_escalation_rules(root: Path, agents: dict[str, AgentDef]) -> list[str]:
    errors: list[str] = []
    targets = [p for p in [root / ".agents" / "rules" / "bmad-model-routing.md"] if p.is_file()]
    if (pb_dir := root / "docs" / "agent-playbooks").is_dir():
        targets.extend(sorted(pb_dir.rglob("*.md")))
    for path in targets:
        rel_path = path.relative_to(root).as_posix()
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for clause in re.split(r";|\.\s+", line):
                if _NEG_RE.search(clause) or not _ROUTE_RE.search(clause):
                    continue
                refs = [r for r in _AGENT_REF_RE.findall(clause) if r not in _NON_AGENT_IDS]
                refs = [r for r in refs if not r.startswith("bmad-agent-")]
                is_code = bool(_CODE_RE.search(clause) and not _DESIGN_RE.search(clause))
                if is_code and _PRO_RE.search(clause):
                    errors.append(f"{rel_path}:{lineno}: invalid code/test escalation to 'pro'")
                for ref in refs:
                    if ref not in agents:
                        errors.append(f"{rel_path}:{lineno}: unknown agent '{ref}'")
                    elif is_code and "run_command" not in agents[ref].tools:
                        msg = f"code/test targets docs-only agent '{ref}'"
                        errors.append(f"{rel_path}:{lineno}: {msg}")
    return errors


def lint_agent_governance(repo_root: Path) -> list[str]:
    """Run all 4 governance drift checks and return a list of violation strings."""
    root = repo_root.resolve()
    agents_md = root / "AGENTS.md"
    if not agents_md.is_file():
        return ["Missing AGENTS.md at repository root."]
    errors: list[str] = []
    if (size := len(agents_md.read_bytes())) > MAX_AGENTS_BYTES:
        errors.append(f"AGENTS.md byte size {size} B exceeds {MAX_AGENTS_BYTES} B cap.")
    agents = {
        a.name: a
        for a in (_parse_agent(p) for p in sorted((root / ".agents" / "agents").glob("*.md")))
    }
    errors.extend(_check_playbooks(root, agents_md.read_text(encoding="utf-8"), agents))
    errors.extend(_check_threshold_drift(root))
    errors.extend(_check_escalation_rules(root, agents))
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

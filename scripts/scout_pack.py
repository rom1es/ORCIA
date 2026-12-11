#!/usr/bin/env python3
"""Deterministic zero-token Phase 0 scout pack generator for ORCIA TLR §1.2 / §2.5."""

from __future__ import annotations

import argparse
import ast
import re
import sys
import time
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.agent_check_lib.changes import normalize_file_args  # noqa: E402
from scripts.agent_check_lib.env import resolve_repo_root  # noqa: E402
from scripts.agent_check_lib.guardrails_config import (  # noqa: E402
    is_diff_excluded,
    load_guardrails_config,
)
from scripts.agent_check_lib.impact import select_impacted_targets  # noqa: E402
from scripts.agent_check_lib.scout_story import (  # noqa: E402
    ScoutStoryError,
    resolve_story_scout_inputs,
)
from scripts.agent_check_lib.tier1_risk import match_tier1_domain  # noqa: E402

TS_EXPORT_RE = re.compile(
    r"^\s*export\s+(?:default\s+)?(?:async\s+)?"
    r"(?:function|const|class|interface|type|enum)\s+([A-Za-z0-9_]+)"
)
SHARED_TOPO_MARKERS: tuple[str, ...] = (
    "SharedIntegrationTopology",
    "shared_integration_topology",
    "_shared_topology_fixture",
)


def _fold(text: str) -> str:
    norm = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def _tokenize(raw_queries: list[str], targets: list[str]) -> list[str]:
    tokens: set[str] = set()
    for item in raw_queries:
        for tok in re.split(r"[\s,;/._-]+", _fold(item)):
            if len(tok) >= 3:
                tokens.add(tok)
    if not tokens:
        stop = {"test", "story", "routes", "helpers", "index"}
        for rel in targets:
            for tok in re.split(r"[_-]+", _fold(Path(rel).stem)):
                if len(tok) >= 4 and tok not in stop:
                    tokens.add(tok)
    return sorted(tokens)


def _extract_py_symbols(path: Path, *, limit: int = 18) -> tuple[int, list[str]]:
    text = path.read_text(encoding="utf-8", errors="replace")
    line_count = len(text.splitlines())
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return line_count, ["<syntax-error>"]
    symbols: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            end = node.end_lineno or node.lineno
            symbols.append(f"class `{node.name}` (L{node.lineno}-L{end})")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("__") and node.name.endswith("__"):
                continue
            end = node.end_lineno or node.lineno
            prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
            symbols.append(f"{prefix} `{node.name}` (L{node.lineno}-L{end})")
        if len(symbols) >= limit:
            break
    return line_count, symbols


def _extract_ts_symbols(path: Path, *, limit: int = 18) -> tuple[int, list[str]]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    symbols: list[str] = []
    for idx, line in enumerate(lines, start=1):
        match = TS_EXPORT_RE.match(line)
        if match:
            symbols.append(f"export `{match.group(1)}` (L{idx})")
            if len(symbols) >= limit:
                break
    return len(lines), symbols


def _has_parametrize(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for dec in node.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        if isinstance(target, ast.Attribute) and target.attr == "parametrize":
            return True
        if isinstance(target, ast.Name) and target.id == "parametrize":
            return True
    return False


def _inspect_py_test(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="replace")
    tags: list[str] = ["legacy-story-file" if path.name.startswith("test_story_") else "canonical"]
    if "tests/integration/" in path.as_posix():
        uses_shared = any(m in text for m in SHARED_TOPO_MARKERS)
        tags.append("shared-topology" if uses_shared else "standalone-container")
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError:
        return "; ".join(tags)
    matrices: list[str] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
            and _has_parametrize(node)
        ):
            matrices.append(f"`{node.name}`:L{node.lineno}")
    if matrices:
        shown = ", ".join(matrices[:4])
        extra = f" (+{len(matrices) - 4})" if len(matrices) > 4 else ""
        tags.append(f"parametrize: {shown}{extra}")
    return "; ".join(tags)


def _match_markdown_table(path: Path, tokens: list[str], *, limit: int = 8) -> list[str]:
    if not path.is_file() or not tokens:
        return []
    scored: list[tuple[int, str]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.startswith("| `"):
            continue
        folded = _fold(line)
        score = sum(1 for tok in tokens if tok in folded)
        if score > 0:
            scored.append((score, line.strip()))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [row for _, row in scored[:limit]]


def _find_query_tests(repo_root: Path, tokens: list[str], *, limit: int = 12) -> list[str]:
    if not tokens:
        return []
    roots = (
        repo_root / "tests",
        repo_root / "apps" / "web" / "src" / "__tests__",
        repo_root / "packages" / "ui" / "src" / "__tests__",
        repo_root / "apps" / "web" / "e2e",
    )
    scored: list[tuple[int, str]] = []
    for base in roots:
        if not base.is_dir():
            continue
        for cand in base.rglob("*"):
            if not cand.is_file():
                continue
            rel = cand.relative_to(repo_root).as_posix()
            if "/fakes/" in rel or "/setup/" in rel or "/__pycache__/" in rel:
                continue
            name = cand.name
            is_test = (
                (name.startswith("test_") and name.endswith(".py"))
                or ".test." in name
                or ".spec." in name
            )
            if not is_test:
                continue
            folded = _fold(rel)
            score = sum(1 for tok in tokens if tok in folded)
            if score > 0:
                scored.append((score, rel))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [rel for _, rel in scored[:limit]]


def _rank_tests(paths: list[str], tokens: list[str], reasons: dict[str, list[str]]) -> list[str]:
    def _key(rel: str) -> tuple[int, int, str]:
        folded = _fold(rel)
        tok_hits = sum(1 for tok in tokens if tok in folded)
        rlist = reasons.get(rel, [])
        direct = int(any(r.startswith(("touched_test:", "reverse_import:")) for r in rlist))
        return (-tok_hits, -direct, rel)

    return sorted(paths, key=_key)


def build_scout_pack(
    repo_root: Path,
    *,
    targets: list[str],
    queries: list[str],
    max_tests: int = 20,
    max_files: int | None = None,
    config_path: Path | None = None,
    story_id: str | None = None,
    story_source: str | None = None,
    generated_at: str | None = None,
) -> str:
    """Build compact Markdown scout pack for TLR §1.2 and §2.5."""
    cfg = load_guardrails_config(repo_root, config_path=config_path)
    effective_max_files = max_files if max_files is not None else cfg.max_story_files
    targets = [t for t in targets if not is_diff_excluded(t, cfg.diff_excludes)]
    tokens = _tokenize(queries, targets)
    plan = select_impacted_targets(
        repo_root, touched_files=targets, barrel_hub_modules=cfg.barrel_hub_modules
    )
    tier1_hits = [t for t in targets if match_tier1_domain(t, domain_specs=cfg.tier1_domain_specs)]
    mutmut_hint = "mutmut>=75%"
    risk_hint = (
        f"Tier-1 (branches>={cfg.tier1_branch_min:g}%, {mutmut_hint})"
        if tier1_hits
        else f"Standard (diff-cover>={cfg.diff_cover_min}%)"
    )
    scope_suffix = " (OVER CEILING)" if len(targets) > effective_max_files else ""

    lines: list[str] = ["# Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)", ""]
    if story_id or story_source or generated_at:
        ts = generated_at or datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        lines.append(f"- **Generated At (UTC)**: `{ts}`")
        if story_source:
            lines.append(f"- **Story Source**: `{story_source}`")
        if story_id:
            lines.append(f"- **Story ID**: `{story_id}`")
    lines.extend(
        [
            f"- **Targets**: `{len(targets)}` | **Query tokens**: `{', '.join(tokens) or 'none'}`",
            f"- **Scope Ceiling**: `{len(targets)}/{effective_max_files}` files{scope_suffix}",
            f"- **Risk Tier Hint**: `{risk_hint}`",
        ]
    )
    if tier1_hits:
        lines.append(f"- **Tier-1 Files**: {', '.join(f'`{t}`' for t in tier1_hits)}")

    lines.extend(["", "## 1. Target Symbols & Line Ranges"])
    if not targets:
        lines.append("- *(no target files passed; pass `--targets ...` or modify worktree)*")
    for rel in targets:
        abs_path = repo_root / rel
        if not abs_path.is_file():
            lines.append(f"- `{rel}` *(missing on disk)*")
            continue
        if rel.endswith(".py"):
            n_lines, syms = _extract_py_symbols(abs_path)
        elif rel.endswith((".ts", ".tsx")):
            n_lines, syms = _extract_ts_symbols(abs_path)
        else:
            n_lines = len(abs_path.read_text(encoding="utf-8", errors="replace").splitlines())
            syms = []
        read_hint = "bounded-read required (>200 L)" if n_lines > 200 else "compact"
        sym_str = ", ".join(syms) if syms else "*(no top-level exported symbols)*"
        lines.append(f"- `{rel}` (`{n_lines}` L, {read_hint}): {sym_str}")

    impacted_domain = [
        rel for rel in plan.python_tests if plan.reasons.get(rel) != ["always_run_audit"]
    ]
    query_hits = _find_query_tests(repo_root, tokens, limit=max_tests)
    merged_py = sorted(set(impacted_domain) | {p for p in query_hits if p.endswith(".py")})
    merged_ts = sorted({p for p in query_hits if not p.endswith(".py")})

    unit_tests = _rank_tests(
        [p for p in merged_py if p.startswith("tests/unit/")], tokens, plan.reasons
    )
    sec_tests = _rank_tests(
        [p for p in merged_py if p.startswith("tests/security/")], tokens, plan.reasons
    )
    other_fast = _rank_tests(
        [p for p in merged_py if p.startswith(("tests/contract/", "tests/evals/"))],
        tokens,
        plan.reasons,
    )
    pg18_tests = _rank_tests(
        list(
            set(plan.integration_tests)
            | {p for p in merged_py if p.startswith("tests/integration/")}
        ),
        tokens,
        plan.reasons,
    )

    lines.extend(["", "## 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)"])
    if unit_tests and sec_tests:
        lines.append(
            "- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — "
            "enforce Single Canonical Layer (no mirror duplication)."
        )
    buckets = (
        ("Security (`tests/security/`)", sec_tests),
        ("Unit (`tests/unit/`)", unit_tests),
        ("Contract & Evals", other_fast),
        ("PG18 Integration (`tests/integration/`)", pg18_tests),
    )
    for label, items in buckets:
        if not items:
            continue
        lines.append(f"### {label}")
        for rel in items[:max_tests]:
            abs_path = repo_root / rel
            meta = _inspect_py_test(abs_path) if abs_path.is_file() else "missing"
            why = ", ".join(plan.reasons.get(rel, ["query-match"])[:2])
            lines.append(f"- `{rel}` [{meta}] *(via {why})*")
        if len(items) > max_tests:
            lines.append(f"- *(+{len(items) - max_tests} more)*")

    if plan.vitest_files_by_pkg or merged_ts:
        lines.append("### Frontend (`Vitest` / `Playwright`)")
        for pkg, files in plan.vitest_files_by_pkg.items():
            lines.append(f"- Vitest related `{pkg}`: {', '.join(f'`{f}`' for f in files[:6])}")
        for rel in merged_ts[:max_tests]:
            lines.append(f"- `{rel}` *(query-match)*")

    caps = _match_markdown_table(repo_root / "docs" / "product" / "capabilities-index.md", tokens)
    lines.extend(["", "## 3. Candidate Capabilities (`docs/product/capabilities-index.md`)"])
    lines.extend(caps if caps else ["- *(no capability rows matched query tokens)*"])

    fixtures = _match_markdown_table(repo_root / "tests" / "README.md", tokens)
    lines.extend(["", "## 4. Reusable Fixtures & Fakes (`tests/README.md`)"])
    lines.extend(fixtures if fixtures else ["- *(no fixture rows matched query tokens)*"])

    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint writing scout pack Markdown and printing a 1-line summary."""
    parser = argparse.ArgumentParser(
        description="Zero-token deterministic Phase 0 scout pack generator."
    )
    parser.add_argument("--story", type=Path, default=None, help="Story/plan Markdown path.")
    parser.add_argument("--targets", nargs="+", default=None, help="Target repo-relative files.")
    parser.add_argument("--query", action="append", default=[], help="Domain/capability keywords.")
    parser.add_argument("--out", default=None, help="Output Markdown path (use '-' for stdout).")
    parser.add_argument("--max-tests", type=int, default=8, help="Max tests listed per layer.")
    parser.add_argument("--max-files", type=int, default=None, help="Scope ceiling override.")
    parser.add_argument("--config", type=Path, default=None, help="Optional guardrails TOML path.")
    args = parser.parse_args(argv)

    t0 = time.monotonic()
    repo_root = resolve_repo_root(_REPO_ROOT)
    story_id: str | None = None
    story_source: str | None = None
    if args.story is not None:
        try:
            story_inputs = resolve_story_scout_inputs(args.story, repo_root=repo_root)
        except ScoutStoryError as exc:
            print(f"ERROR [scout-pack]: {exc}", file=sys.stderr)
            return 2
        explicit = normalize_file_args(repo_root, args.targets) if args.targets else []
        targets = sorted(set(story_inputs.targets) | set(explicit))
        queries = [*story_inputs.queries, *args.query]
        story_id, story_source = story_inputs.story_id, story_inputs.story_source
    else:
        targets = normalize_file_args(repo_root, args.targets)
        queries = list(args.query)

    cfg = load_guardrails_config(repo_root, config_path=args.config)
    targets = [t for t in targets if not is_diff_excluded(t, cfg.diff_excludes)]

    pack = build_scout_pack(
        repo_root,
        targets=targets,
        queries=queries,
        max_tests=max(1, args.max_tests),
        max_files=args.max_files,
        config_path=args.config,
        story_id=story_id,
        story_source=story_source,
    )
    out_raw = args.out or (
        f".agent_check/tmp/scout_pack-{story_id}.md" if story_id else ".agent_check/scout_pack.md"
    )
    if out_raw == "-":
        print(pack, end="")
        return 0
    out_path = Path(out_raw) if Path(out_raw).is_absolute() else repo_root / out_raw
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(pack, encoding="utf-8")
    elapsed = time.monotonic() - t0
    rel_out = (
        out_path.relative_to(repo_root).as_posix()
        if out_path.is_relative_to(repo_root)
        else str(out_path)
    )
    size_b = len(pack.encode("utf-8"))
    print(
        f"PASS [scout-pack]: {rel_out} ({size_b:,} B, {len(targets)} target(s)) in {elapsed:.2f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

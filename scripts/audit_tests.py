#!/usr/bin/env python3
"""Deterministic pytest quality and redundancy audit (reusing `lint_tests_lib.anti_padding`)."""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from scripts.lint_tests_lib.anti_padding import (  # noqa: E402
    count_test_assertion_signals,
    dotted_name,
    is_pytest_fixture,
)
from scripts.lint_tests_lib.coverage_audit import (  # noqa: E402
    CoverageAudit,
    run_coverage_audit,
)

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".gitnexus",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".agent",
    ".agents",
    ".bmad-archive",
    ".claude",
    "generated",
    "dist",
    "build",
    ".orcia-run",
    "mutants",
}


@dataclass
class TestMetrics:
    """Static AST assertion, mock, and clone metrics for a single test function."""

    node_id: str
    file: str
    line: int
    real_assertions: int = 0
    weak_assertions: int = 0
    mock_assertions: int = 0
    mock_setups: int = 0
    is_parametrized: bool = False
    ast_nodes: int = 0
    structure_hash: str = ""
    flags: list[str] = field(default_factory=list)


@dataclass
class CloneGroup:
    """Group of structurally identical test functions within one file."""

    file: str
    structure_hash: str
    tests: list[str]


def _is_parametrize_decorator(dec: ast.AST) -> bool:
    target = dec.func if isinstance(dec, ast.Call) else dec
    return dotted_name(target).endswith("parametrize")


class _StructureNormalizer(ast.NodeTransformer):
    """Normalize literals and assigned variable names to detect structural test clones."""

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        return ast.copy_location(ast.Constant(value=f"<{type(node.value).__name__}>"), node)

    def visit_Name(self, node: ast.Name) -> ast.AST:
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            return ast.copy_location(ast.Name(id="_var", ctx=node.ctx), node)
        return node


def _copy_ast(node: ast.AST) -> ast.AST:
    if not isinstance(node, ast.AST):
        return node
    kwargs: dict[str, object] = {}
    for field_name in node._fields:
        val = getattr(node, field_name)
        kwargs[field_name] = (
            [_copy_ast(x) for x in val] if isinstance(val, list) else _copy_ast(val)
        )
    return type(node)(**kwargs)


def _compute_structure_hash(func: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    body = list(func.body)
    if (
        body
        and isinstance(body[0], ast.Expr)
        and isinstance(body[0].value, ast.Constant)
        and isinstance(body[0].value.value, str)
    ):
        body = body[1:]
    clone_mod = ast.Module(
        body=ast.fix_missing_locations(ast.Module(body=body, type_ignores=[])).body, type_ignores=[]
    )
    copied = _copy_ast(clone_mod)
    normalized = _StructureNormalizer().visit(copied)
    dumped = ast.dump(normalized, include_attributes=False)
    return hashlib.sha1(dumped.encode("utf-8")).hexdigest()[:12]


def analyze_test_function(
    func: ast.FunctionDef | ast.AsyncFunctionDef,
    rel_file: str,
    class_name: str | None,
    min_mocks: int,
    mock_ratio: float,
    helpers: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] | None = None,
) -> TestMetrics:
    """Compute assertion, mock, and clone metrics for one test function using shared AST rules."""
    node_id = f"{rel_file}::{class_name}::{func.name}" if class_name else f"{rel_file}::{func.name}"
    m = TestMetrics(node_id=node_id, file=rel_file, line=func.lineno)
    m.ast_nodes = sum(1 for _ in ast.walk(func))
    m.structure_hash = _compute_structure_hash(func)
    m.is_parametrized = any(_is_parametrize_decorator(dec) for dec in func.decorator_list)

    mock_setups, real_asserts, weak_asserts, mock_asserts = count_test_assertion_signals(
        func, helpers
    )
    m.mock_setups = mock_setups
    m.real_assertions = real_asserts
    m.weak_assertions = weak_asserts
    m.mock_assertions = mock_asserts

    total_asserts = m.real_assertions + m.weak_assertions + m.mock_assertions
    if total_asserts == 0:
        m.flags.append("NO_ASSERTION")
    elif m.real_assertions == 0 and m.mock_assertions == 0 and m.weak_assertions > 0:
        m.flags.append("WEAK_ASSERTION_ONLY")

    if m.mock_setups >= min_mocks and m.real_assertions == 0 and m.mock_assertions > 0:
        m.flags.append("TAUTOLOGICAL_MOCK_TEST")
    elif m.mock_setups >= min_mocks and (
        m.real_assertions == 0 or (m.mock_setups / m.real_assertions) >= mock_ratio
    ):
        m.flags.append("OVER_MOCKED")

    return m


def iter_test_files(root: Path, excluded_dirs: set[str]) -> Iterable[Path]:
    """Yield Python test files under `root` outside `excluded_dirs`."""
    for path in sorted(root.rglob("*.py")):
        if any(part in excluded_dirs for part in path.parts):
            continue
        name = path.name
        if name.startswith("test_") or name.endswith("_test.py"):
            yield path


def run_static_audit(
    root: Path, excluded_dirs: set[str], min_mocks: int, mock_ratio: float
) -> tuple[list[TestMetrics], list[CloneGroup]]:
    """Run AST assertion/mock/clone audit across all test files in `root`."""
    all_metrics: list[TestMetrics] = []
    clones_by_file: dict[tuple[str, str], list[str]] = defaultdict(list)

    for file_path in iter_test_files(root, excluded_dirs):
        rel = file_path.relative_to(root).as_posix()
        try:
            tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=rel)
        except (SyntaxError, UnicodeDecodeError) as exc:
            print(f"[WARN] Unable to parse {rel}: {exc}", file=sys.stderr)
            continue

        helpers: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {
            node.name: node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        for node in tree.body:
            if (
                isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name.startswith("test_")
                and not is_pytest_fixture(node)
            ):
                tm = analyze_test_function(node, rel, None, min_mocks, mock_ratio, helpers)
                all_metrics.append(tm)
                if tm.ast_nodes >= 12:
                    clones_by_file[(rel, tm.structure_hash)].append(tm.node_id)
            elif isinstance(node, ast.ClassDef):
                for item in node.body:
                    if (
                        isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                        and item.name.startswith("test_")
                        and not is_pytest_fixture(item)
                    ):
                        tm = analyze_test_function(
                            item, rel, node.name, min_mocks, mock_ratio, helpers
                        )
                        all_metrics.append(tm)
                        if tm.ast_nodes >= 12:
                            clones_by_file[(rel, tm.structure_hash)].append(tm.node_id)

    clone_groups = [
        CloneGroup(file=f, structure_hash=h, tests=tests)
        for (f, h), tests in sorted(clones_by_file.items())
        if len(tests) >= 3
    ]
    return all_metrics, clone_groups


def print_report(
    metrics: list[TestMetrics],
    clones: list[CloneGroup],
    cov: CoverageAudit | None,
    top: int,
) -> None:
    """Print human-readable test quality and coverage redundancy summary."""
    by_flag: dict[str, list[TestMetrics]] = defaultdict(list)
    for m in metrics:
        for f in m.flags:
            by_flag[f].append(m)

    print(f"=== STATIC AUDIT ({len(metrics)} tests analyzed) ===")
    for flag in ("NO_ASSERTION", "WEAK_ASSERTION_ONLY", "TAUTOLOGICAL_MOCK_TEST", "OVER_MOCKED"):
        items = by_flag[flag]
        print(f"\n[{flag}] : {len(items)} test(s)")
        for m in items[:top]:
            print(
                f"  - {m.node_id}:{m.line} "
                f"(real={m.real_assertions}, weak={m.weak_assertions}, "
                f"mock_assert={m.mock_assertions}, mocks={m.mock_setups})"
            )

    print(f"\n[STRUCTURAL_CLONES] : {len(clones)} group(s) of >= 3 near-identical tests")
    for grp in sorted(clones, key=lambda g: len(g.tests), reverse=True)[:top]:
        sample = ", ".join(t.split("::")[-1] for t in grp.tests[:5])
        suffix = f" (+{len(grp.tests) - 5})" if len(grp.tests) > 5 else ""
        print(f"  - {grp.file} ({len(grp.tests)} tests) : {sample}{suffix}")

    if cov is not None:
        print(f"\n=== COVERAGE AUDIT ({cov.total_tests_in_db} tests, mode={cov.mode}) ===")
        print(f"  * Zero-unique tests: {len(cov.zero_unique_tests)}")
        print(f"  * Exact duplicate footprint groups: {len(cov.exact_duplicates)}")
        print(f"  * Strictly subsumed tests (C(T1) < C(T2)): {len(cov.strict_subsumptions)}")

        if cov.exact_duplicates:
            print(f"\n[EXACT_COVERAGE_DUPLICATES] (top {top})")
            for dup_grp in cov.exact_duplicates[:top]:
                print("  - " + " == ".join(dup_grp))

        if cov.strict_subsumptions:
            print(f"\n[STRICT_SUBSUMPTIONS] (top {top})")
            for s in cov.strict_subsumptions[:top]:
                print(
                    f"  - {s['subsumed_test']} ({s['subsumed_items']}) "
                    f"subset of {s['covered_by']} ({s['superset_items']})"
                )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for static AST test audit and optional `.coverage` redundancy audit."""
    parser = argparse.ArgumentParser(description="Python test quality and redundancy audit.")
    parser.add_argument("--root", type=Path, default=Path("."), help="Repository root.")
    parser.add_argument(
        "--coverage-db", type=Path, default=None, help="Path to SQLite `.coverage` file."
    )
    parser.add_argument("--min-mocks", type=int, default=3, help="Mock threshold before flagging.")
    parser.add_argument(
        "--mock-ratio", type=float, default=2.0, help="Mock-to-real-assertion ratio threshold."
    )
    parser.add_argument(
        "--exclude", action="append", default=[], help="Additional directory names to exclude."
    )
    parser.add_argument("--top", type=int, default=25, help="Max entries displayed per category.")
    parser.add_argument(
        "--json-out", type=Path, default=None, help="Optional JSON report output path."
    )
    args = parser.parse_args(argv)

    excluded = DEFAULT_EXCLUDED_DIRS | set(args.exclude)
    metrics, clones = run_static_audit(
        args.root.resolve(), excluded, args.min_mocks, args.mock_ratio
    )

    cov_audit: CoverageAudit | None = None
    if args.coverage_db is not None:
        if not args.coverage_db.exists():
            print(f"[ERROR] Coverage database not found: {args.coverage_db}", file=sys.stderr)
            return 2
        cov_audit = run_coverage_audit(args.coverage_db)

    print_report(metrics, clones, cov_audit, args.top)

    if args.json_out:
        payload = {
            "summary": {
                "total_tests": len(metrics),
                "flagged_tests": sum(1 for m in metrics if m.flags),
                "clone_groups": len(clones),
            },
            "flagged": [asdict(m) for m in metrics if m.flags],
            "clones": [asdict(c) for c in clones],
            "coverage": asdict(cov_audit) if cov_audit else None,
        }
        args.json_out.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        print(f"\nJSON report written to: {args.json_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

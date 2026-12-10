"""Strict validation for `@pytest.mark.no_throw_invariant(reason=..., category=...)`."""

from __future__ import annotations

import ast
from pathlib import Path

from scripts.lint_tests_lib.fast_suite_app import parse_python_ast_cached

ALLOWED_NO_THROW_CATEGORIES: frozenset[str] = frozenset({"idempotence", "parser_acceptance"})


def _dotted_name(node: ast.AST) -> str:
    parts: list[str] = []
    cur = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def _iter_python_test_files(repo_root: Path) -> list[Path]:
    tests_dir = repo_root / "tests"
    if not tests_dir.is_dir():
        return []
    files: list[Path] = []
    for path in sorted(tests_dir.rglob("*.py")):
        if "__pycache__" in path.parts or "fakes" in path.parts:
            continue
        if path.name.startswith("test_"):
            files.append(path)
    return files


def _iter_test_functions(
    tree: ast.Module,
) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    tests: list[ast.FunctionDef | ast.AsyncFunctionDef] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(
            "test_"
        ):
            tests.append(node)
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for item in node.body:
                if isinstance(
                    item, (ast.FunctionDef, ast.AsyncFunctionDef)
                ) and item.name.startswith("test_"):
                    tests.append(item)
    return tests


def _is_no_throw_marker_target(target: ast.AST) -> bool:
    name = _dotted_name(target)
    return name in {"pytest.mark.no_throw_invariant", "mark.no_throw_invariant"}


def inspect_no_throw_invariant_marker(
    fn: ast.FunctionDef | ast.AsyncFunctionDef,
) -> tuple[bool, str | None]:
    """Return `(is_valid_exempt, diagnostic)` for `@pytest.mark.no_throw_invariant` on `fn`."""
    for dec in fn.decorator_list:
        target = dec.func if isinstance(dec, ast.Call) else dec
        if not _is_no_throw_marker_target(target):
            continue
        if not isinstance(dec, ast.Call):
            return False, "missing explicit reason= and category="
        if dec.args:
            return False, "positional arguments are forbidden; use keyword reason= and category="
        kw = {k.arg: k.value for k in dec.keywords if k.arg is not None}
        reason_node = kw.get("reason")
        if (
            not isinstance(reason_node, ast.Constant)
            or not isinstance(reason_node.value, str)
            or not reason_node.value.strip()
        ):
            return False, "missing non-empty string reason="
        category_node = kw.get("category")
        if (
            not isinstance(category_node, ast.Constant)
            or not isinstance(category_node.value, str)
            or category_node.value not in ALLOWED_NO_THROW_CATEGORIES
        ):
            allowed = ", ".join(sorted(ALLOWED_NO_THROW_CATEGORIES))
            return False, f"category= must be one of ({allowed})"
        return True, None
    return False, None


def find_invalid_no_throw_invariant_markers(repo_root: Path) -> list[str]:
    """Return sorted `<rel>::<test_fn> (<reason>)` for malformed `no_throw_invariant` markers."""
    flagged: list[str] = []
    for path in _iter_python_test_files(repo_root):
        tree = parse_python_ast_cached(path)
        if tree is None:
            continue
        rel = path.relative_to(repo_root).as_posix()
        for fn in _iter_test_functions(tree):
            _valid, diagnostic = inspect_no_throw_invariant_marker(fn)
            if diagnostic is not None:
                flagged.append(f"{rel}::{fn.name} ({diagnostic})")
    return sorted(set(flagged))


def check_invalid_no_throw_invariant_markers(repo_root: Path) -> list[str]:
    """Fail on any malformed `@pytest.mark.no_throw_invariant` usage (zero allowlist)."""
    return find_invalid_no_throw_invariant_markers(repo_root)

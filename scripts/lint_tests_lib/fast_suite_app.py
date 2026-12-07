"""AST check forbidding unallowlisted create_app(), lazy app, and openapi() in fast suites."""

from __future__ import annotations

import ast
import functools
from pathlib import Path

FAST_SUITE_ROOTS: tuple[str, ...] = ("tests/unit", "tests/security", "tests/evals")
EXEMPT_FACTORY_FILES: frozenset[str] = frozenset({"tests/unit/fakes/test_app_helpers.py"})
FORBIDDEN_APP_FACTORIES: frozenset[str] = frozenset({"create_app", "create_seeded_test_app"})


def _is_fastapi_ctor(node: ast.AST | None) -> bool:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    return (isinstance(func, ast.Name) and func.id == "FastAPI") or (
        isinstance(func, ast.Attribute) and func.attr == "FastAPI"
    )


def _collect_synthetic_fastapi_vars(fn_node: ast.AST) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(fn_node):
        if isinstance(node, ast.Assign) and _is_fastapi_ctor(node.value):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and _is_fastapi_ctor(node.value)
        ):
            names.add(node.target.id)
    return names


def _is_forbidden_factory_call(node: ast.Call) -> bool:
    func = node.func
    if isinstance(func, ast.Name) and func.id in FORBIDDEN_APP_FACTORIES:
        return True
    return isinstance(func, ast.Attribute) and func.attr in FORBIDDEN_APP_FACTORIES


def _is_lazy_app_import(node: ast.ImportFrom) -> bool:
    if node.module not in {"orcia_api.main", "orcia_api"}:
        return False
    return any(alias.name == "app" for alias in node.names)


def _iter_module_level_nodes(tree: ast.Module) -> list[ast.AST]:
    """Yield AST nodes at module scope without descending into classes or functions."""
    stack: list[ast.AST] = list(tree.body)
    nodes: list[ast.AST] = []
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        nodes.append(node)
        stack.extend(ast.iter_child_nodes(node))
    return nodes


def _scan_scope(
    scope_node: ast.Module,
    *,
    scope_label: str,
    rel_posix: str,
    check_openapi: bool,
    synthetic_vars: set[str],
    violations: set[str],
) -> None:
    for node in _iter_module_level_nodes(scope_node):
        if isinstance(node, ast.Call):
            if _is_forbidden_factory_call(node):
                violations.add(f"{rel_posix}::{scope_label}")
            elif (
                check_openapi
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "openapi"
            ):
                recv = node.func.value
                if not (isinstance(recv, ast.Name) and recv.id in synthetic_vars):
                    violations.add(f"{rel_posix}::{scope_label}")
        elif isinstance(node, ast.ImportFrom) and _is_lazy_app_import(node):
            violations.add(f"{rel_posix}::{scope_label}")


def _scan_function_tree(
    fn_node: ast.FunctionDef | ast.AsyncFunctionDef,
    *,
    scope_label: str,
    rel_posix: str,
    check_openapi: bool,
    violations: set[str],
) -> None:
    synthetic_vars = _collect_synthetic_fastapi_vars(fn_node) if check_openapi else set()
    for node in ast.walk(fn_node):
        if isinstance(node, ast.Call):
            if _is_forbidden_factory_call(node):
                violations.add(f"{rel_posix}::{scope_label}")
            elif (
                check_openapi
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "openapi"
            ):
                recv = node.func.value
                if not (isinstance(recv, ast.Name) and recv.id in synthetic_vars):
                    violations.add(f"{rel_posix}::{scope_label}")
        elif isinstance(node, ast.ImportFrom) and _is_lazy_app_import(node):
            violations.add(f"{rel_posix}::{scope_label}")


def parse_python_ast_cached(path: Path) -> ast.Module | None:
    """Return a stat-cached AST for `path`, or `None` on read/syntax failure."""
    try:
        st = path.stat()
    except OSError:
        return None
    return _parse_cached_ast_by_stat(str(path), st.st_mtime_ns, st.st_size)


@functools.lru_cache(maxsize=2048)
def _parse_cached_ast_by_stat(
    path_str: str,
    mtime_ns: int,  # noqa: ARG001 - cache key invalidation on file modification
    size: int,  # noqa: ARG001 - cache key invalidation on size change
) -> ast.Module | None:
    try:
        source = Path(path_str).read_text(encoding="utf-8", errors="replace")
        return ast.parse(source, filename=path_str)
    except (OSError, SyntaxError):
        return None


def find_fast_suite_app_violations(repo_root: Path) -> list[str]:
    """Return sorted `<rel>::<fn_or_module>` entries calling `create_app()` or lazy `app`."""
    found: set[str] = set()
    for rel_dir in FAST_SUITE_ROOTS:
        root_dir = repo_root / rel_dir
        if not root_dir.is_dir():
            continue
        for path in sorted(root_dir.rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            rel_posix = path.relative_to(repo_root).as_posix()
            if rel_posix in EXEMPT_FACTORY_FILES:
                continue
            check_openapi = rel_posix.startswith("tests/unit/")
            try:
                source = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if (
                "create_app" not in source
                and "create_seeded_test_app" not in source
                and "orcia_api" not in source
                and not (check_openapi and "openapi" in source)
            ):
                continue
            tree = parse_python_ast_cached(path)
            if tree is None:
                continue
            _scan_scope(
                tree,
                scope_label="<module>",
                rel_posix=rel_posix,
                check_openapi=check_openapi,
                synthetic_vars=set(),
                violations=found,
            )
            for item in tree.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    _scan_function_tree(
                        item,
                        scope_label=item.name,
                        rel_posix=rel_posix,
                        check_openapi=check_openapi,
                        violations=found,
                    )
                elif isinstance(item, ast.ClassDef):
                    for member in item.body:
                        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            _scan_function_tree(
                                member,
                                scope_label=f"{item.name}.{member.name}",
                                rel_posix=rel_posix,
                                check_openapi=check_openapi,
                                violations=found,
                            )
    return sorted(found)


def check_fast_suite_app_violations(repo_root: Path, allowlist: set[str]) -> list[str]:
    """Return fast-suite create_app() / lazy app / app.openapi() hits outside allowlist."""
    return [entry for entry in find_fast_suite_app_violations(repo_root) if entry not in allowlist]

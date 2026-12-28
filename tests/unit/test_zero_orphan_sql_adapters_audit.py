"""AST audit ensuring zero orphan SQL adapter modules in `packages/orcia-core`.

Traverses the static import graph starting from `apps/api/src/` and `apps/worker/src/`
(including transitive imports across `orcia_core`, `orcia_kernel`, and `orcia_connectors`)
and verifies that 100 % of `packages/orcia-core/src/orcia_core/**/_internal/*sql*.py`
SQL adapter modules have at least one active runtime caller outside `tests/`.
"""

from __future__ import annotations

import ast
import re
from collections import deque
from pathlib import Path

from tests.unit.fakes.test_app_helpers import RepoSourceIndex, get_repo_source_index

REPO_ROOT = Path(__file__).resolve().parents[2]
ORCIA_CORE_PKG_DIR = REPO_ROOT / "packages" / "orcia-core" / "src" / "orcia_core"

RUNTIME_ENTRY_REL_DIRS: tuple[str, ...] = (
    "apps/api/src",
    "apps/worker/src",
)

WORKSPACE_SRC_REL_DIRS: tuple[str, ...] = (
    "packages/orcia-core/src",
    "packages/orcia-kernel/src",
    "packages/orcia-connectors/src",
    "apps/api/src",
    "apps/worker/src",
)


def _build_module_index(
    idx: RepoSourceIndex,
) -> tuple[dict[str, Path], dict[Path, str]]:
    mod_to_file: dict[str, Path] = {}
    file_to_mod: dict[Path, str] = {}
    for rel_dir in WORKSPACE_SRC_REL_DIRS:
        root = (idx.repo_root / rel_dir).resolve()
        for py_file in idx.files_under(rel_dir, suffix=".py"):
            rel = py_file.relative_to(root)
            parts = list(rel.parts)
            if parts[-1] == "__init__.py":
                mod_name = ".".join(parts[:-1])
            else:
                parts[-1] = parts[-1][:-3]
                mod_name = ".".join(parts)
            if mod_name:
                mod_to_file[mod_name] = py_file
                file_to_mod[py_file] = mod_name
    return mod_to_file, file_to_mod


_REL_IMPORT_RE = re.compile(r"\bfrom\s+\.")
_STMT_CONTAINER_ATTRS = ("body", "orelse", "finalbody", "handlers", "cases")


def _iter_import_nodes(tree: ast.Module) -> list[ast.Import | ast.ImportFrom]:
    imports: list[ast.Import | ast.ImportFrom] = []
    stack: list[ast.AST] = list(tree.body)
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imports.append(node)
            continue
        for attr in _STMT_CONTAINER_ATTRS:
            children = getattr(node, attr, None)
            if isinstance(children, list):
                stack.extend(children)
    return imports


def _extract_imported_modules(
    idx: RepoSourceIndex,
    py_file: Path,
    current_mod: str,
    mod_to_file: dict[str, Path],
) -> list[str]:
    text = idx.read_text(py_file)
    if "orcia_" not in text and not _REL_IMPORT_RE.search(text):
        return []
    tree = idx.parse_ast(py_file)
    targets: set[str] = set()
    is_pkg = py_file.name == "__init__.py"
    pkg_parts = current_mod.split(".") if is_pkg else current_mod.split(".")[:-1]

    for node in _iter_import_nodes(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                targets.add(alias.name)
        else:
            base = node.module or ""
            if node.level > 0:
                up = pkg_parts[: len(pkg_parts) - (node.level - 1)]
                base = ".".join([*up, base]) if base else ".".join(up)
            if base:
                targets.add(base)
                for alias in node.names:
                    candidate = f"{base}.{alias.name}"
                    if candidate in mod_to_file:
                        targets.add(candidate)

    return sorted(t for t in targets if t in mod_to_file)


def _collect_reachable_runtime_modules(
    idx: RepoSourceIndex,
    mod_to_file: dict[str, Path],
    file_to_mod: dict[Path, str],
) -> set[str]:
    queue: deque[str] = deque()
    visited: set[str] = set()

    for rel_dir in RUNTIME_ENTRY_REL_DIRS:
        for py_file in idx.files_under(rel_dir, suffix=".py"):
            mod = file_to_mod[py_file]
            if mod not in visited:
                visited.add(mod)
                queue.append(mod)

    while queue:
        current = queue.popleft()
        for dep in _extract_imported_modules(idx, mod_to_file[current], current, mod_to_file):
            if dep not in visited:
                visited.add(dep)
                queue.append(dep)

    return visited


def test_every_core_internal_sql_adapter_is_wired_to_api_or_worker_runtime() -> None:
    """Verify 100 % of `orcia_core/**/_internal/{sql_,_sql_}*.py` adapters have runtime callers."""
    idx = get_repo_source_index(REPO_ROOT)
    mod_to_file, file_to_mod = _build_module_index(idx)
    reachable = _collect_reachable_runtime_modules(idx, mod_to_file, file_to_mod)

    sql_adapter_files = sorted(
        path
        for path in idx.files_under("packages/orcia-core/src/orcia_core", suffix=".py")
        if path.parent.name == "_internal" and path.name.startswith(("sql_", "_sql_"))
    )
    assert len(sql_adapter_files) >= 50

    orphans = [
        f"{file_to_mod[path]} ({path.relative_to(REPO_ROOT)})"
        for path in sql_adapter_files
        if file_to_mod[path] not in reachable
    ]
    assert orphans == [], (
        "Orphan SQL adapter module(s) found in `packages/orcia-core` without active caller "
        "in `apps/api/src/` or `apps/worker/src/`:\n" + "\n".join(orphans)
    )

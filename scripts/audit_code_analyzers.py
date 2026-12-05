"""Language-specific static complexity and SLOC analyzers for `scripts/audit_code.py`."""

from __future__ import annotations

import ast
import re
from pathlib import Path
from typing import TypedDict

from scripts.audit_code_constants import (
    CODE_PY_EXTS as CODE_PY_EXTS,
)
from scripts.audit_code_constants import (
    CODE_TS_EXTS as CODE_TS_EXTS,
)
from scripts.audit_code_constants import (
    EXCLUDED_DIRS as EXCLUDED_DIRS,
)
from scripts.audit_code_constants import (
    EXCLUDED_EXTS as EXCLUDED_EXTS,
)
from scripts.audit_code_constants import (
    EXCLUDED_FILES as EXCLUDED_FILES,
)
from scripts.audit_code_constants import (
    HASH_FILENAME_RE as HASH_FILENAME_RE,
)
from scripts.audit_code_constants import (
    INTERNAL_PY_PREFIXES as INTERNAL_PY_PREFIXES,
)
from scripts.audit_code_constants import (
    INTERNAL_TS_PREFIXES as INTERNAL_TS_PREFIXES,
)
from scripts.audit_code_constants import (
    PYTHON_STDLIB as PYTHON_STDLIB,
)
from scripts.audit_code_constants import (
    VALID_NPM_PKG_RE as VALID_NPM_PKG_RE,
)

TS_IMPORT_LINE_RE = re.compile(
    r"""^\s*(?:import|export)\s+(?:type\s+)?(?:[^'"\n]*?\s+from\s+)?['"]([^'"\n]+)['"]""",
    re.MULTILINE,
)
TS_CLASS_RE = re.compile(
    r"""^\s*(?:export\s+)?(?:default\s+)?(?:abstract\s+)?class\s+([A-Za-z0-9_$]+)"""
)
TS_FUNC_PATTERNS = [
    re.compile(
        r"""^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+([A-Za-z0-9_$]+)\s*[<(]"""
    ),
    re.compile(
        r"""^\s*(?:export\s+)?const\s+([A-Za-z0-9_$]+)\s*(?::\s*[^=]+)?=\s*(?:async\s+)?(?:\([^)]*\)|[A-Za-z0-9_$]+)\s*=>"""
    ),
    re.compile(
        r"""^\s*(?:public|private|protected|static|async|\s)*([A-Za-z0-9_$]+)\s*\([^;]*\)\s*(?::\s*[^{]+)?\{$"""
    ),
]


class FunctionMetric(TypedDict):
    """Metrics recorded for a Python or TypeScript/JS function."""

    name: str
    lang: str
    is_test: bool
    length: int
    complexity: int
    max_depth: int


def is_excluded_dir(dirname: str) -> bool:
    """Return True if a directory should be pruned from repository walking."""
    return (
        dirname in EXCLUDED_DIRS or dirname.endswith(".egg-info") or dirname.startswith(".coverage")
    )


def is_test_path(rel_path: str) -> bool:
    """Return True if `rel_path` belongs to a test suite or fixture helper."""
    p = rel_path.replace("\\", "/")
    return (
        p.startswith("tests/")
        or "/__tests__/" in p
        or "/tests/" in p
        or "/e2e/" in p
        or ".test." in p
        or ".spec." in p
        or "vitest" in Path(p).name.lower()
    )


def count_lines_by_lang(filepath: Path, ext: str) -> tuple[int, int, int, int]:
    """Count total lines, SLOC, comment lines, and blank lines for a source file."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0, 0, 0, 0
    lines = content.splitlines()
    blank = comments = sloc = 0
    in_block = False
    block_delim: str | None = None
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            blank += 1
            continue
        if ext == ".py":
            if in_block and block_delim is not None:
                comments += 1
                if block_delim in line:
                    in_block = False
                continue
            if line.startswith("#"):
                comments += 1
                continue
            if line.startswith(('"""', "'''")):
                delim = line[:3]
                comments += 1
                if line.count(delim) == 1:
                    in_block, block_delim = True, delim
                continue
            sloc += 1
        elif ext in CODE_TS_EXTS or ext == ".css":
            if in_block:
                comments += 1
                if "*/" in line:
                    in_block = False
                continue
            if line.startswith("//"):
                comments += 1
                continue
            if line.startswith("/*"):
                comments += 1
                if "*/" not in line[2:]:
                    in_block = True
                continue
            sloc += 1
        elif ext in {".html", ".md"}:
            if in_block:
                comments += 1
                if "-->" in line:
                    in_block = False
                continue
            if line.startswith("<!--"):
                comments += 1
                if "-->" not in line[4:]:
                    in_block = True
                continue
            sloc += 1
        elif ext in {".yaml", ".yml", ".toml", ".sh", ".ini"} or filepath.name.startswith(".env"):
            comments += 1 if line.startswith("#") else 0
            sloc += 0 if line.startswith("#") else 1
        else:
            sloc += 1
    return len(lines), sloc, comments, blank


def _calc_py_nesting_depth(node: ast.AST, current: int = 0) -> int:
    max_d = current
    for ch in ast.iter_child_nodes(node):
        if isinstance(
            ch,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.Try,
                ast.With,
                ast.AsyncWith,
                ast.Match,
            ),
        ):
            max_d = max(max_d, _calc_py_nesting_depth(ch, current + 1))
        elif not isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            max_d = max(max_d, _calc_py_nesting_depth(ch, current))
    return max_d


class PythonAnalyzer(ast.NodeVisitor):
    """AST visitor collecting class counts, imports, and function complexity."""

    def __init__(self, rel_path: str) -> None:
        self.rel_path = rel_path
        self.is_test = is_test_path(rel_path)
        self.classes = 0
        self.functions: list[FunctionMetric] = []
        self.imports: list[str] = []

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.imports.append(alias.name.split(".")[0])
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level == 0 and node.module:
            self.imports.append(node.module.split(".")[0])
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.classes += 1
        self.generic_visit(node)

    def _analyze_func(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        start = node.lineno
        end = node.end_lineno if node.end_lineno is not None else start
        length = max(1, end - start + 1)
        complexity = 1
        for child in ast.walk(node):
            if isinstance(
                child,
                (
                    ast.If,
                    ast.While,
                    ast.For,
                    ast.AsyncFor,
                    ast.ExceptHandler,
                    ast.With,
                    ast.AsyncWith,
                    ast.IfExp,
                    ast.match_case,
                ),
            ):
                complexity += 1
            elif isinstance(child, ast.BoolOp):
                complexity += len(child.values) - 1
        self.functions.append(
            {
                "name": f"{self.rel_path}::{node.name}",
                "lang": "Python",
                "is_test": self.is_test,
                "length": length,
                "complexity": complexity,
                "max_depth": _calc_py_nesting_depth(node, 0),
            }
        )
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._analyze_func(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._analyze_func(node)


def analyze_ts_file(filepath: Path, rel_path: str) -> tuple[int, list[FunctionMetric], list[str]]:
    """Analyze TypeScript/JavaScript classes, functions, complexity, and NPM imports."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0, [], []
    is_test = is_test_path(rel_path)
    lines = content.splitlines()
    classes = 0
    functions: list[FunctionMetric] = []
    imports: list[str] = []
    for match in TS_IMPORT_LINE_RE.finditer(content):
        mod = match.group(1).strip()
        if mod.startswith("node:") or mod.startswith(INTERNAL_TS_PREFIXES):
            continue
        pkg = "/".join(mod.split("/")[:2]) if mod.startswith("@") else mod.split("/")[0]
        if VALID_NPM_PKG_RE.match(pkg):
            imports.append(pkg)

    n = len(lines)
    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith(("//", "/*", "*")):
            continue
        if TS_CLASS_RE.match(line):
            classes += 1
        func_name: str | None = None
        for pat in TS_FUNC_PATTERNS:
            m = pat.match(line)
            if m and m.group(1) not in {"if", "for", "while", "switch", "catch", "return"}:
                func_name = m.group(1)
                break
        if not func_name:
            continue
        brace_balance, started, end_idx = 0, False, i
        for j in range(i, n):
            clean_l = re.sub(r"""(['"`])(?:\\.|(?!\1).)*\1""", '""', lines[j])
            clean_l = re.sub(r"//.*$", "", clean_l)
            opens, closes = clean_l.count("{"), clean_l.count("}")
            if opens > 0:
                started = True
            brace_balance += opens - closes
            end_idx = j
            if (started and brace_balance <= 0) or (not started and j - i > 6):
                break
        func_lines = lines[i : end_idx + 1]
        block_text = "\n".join(func_lines)
        cc = 1 + len(re.findall(r"\b(?:if|for|while|case|catch)\b", block_text))
        cc += block_text.count("&&") + block_text.count("||") + block_text.count("??")
        cc += len(re.findall(r"\?[^.:]", block_text))
        max_depth = cur_depth = local_brace = 0
        control_stack: list[int] = []
        for fl in func_lines:
            cl = re.sub(r"//.*$", "", fl).strip()
            if (
                re.match(r"^(?:}\s*)?(?:else\s+if|if|for|while|switch|try|catch)\b", cl)
                and "{" in cl
            ):
                cur_depth += 1
                max_depth = max(max_depth, cur_depth)
                control_stack.append(local_brace + cl.count("{") - cl.count("}"))
            local_brace += cl.count("{") - cl.count("}")
            while control_stack and local_brace < control_stack[-1]:
                control_stack.pop()
                cur_depth = max(0, cur_depth - 1)
        functions.append(
            {
                "name": f"{rel_path}::{func_name}",
                "lang": "TS/JS",
                "is_test": is_test,
                "length": len(func_lines),
                "complexity": cc,
                "max_depth": max_depth,
            }
        )
    return classes, functions, imports

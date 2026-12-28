"""Self-contained AST invariant preventing fake SQL engines in unit tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]

FAKE_SQL_CLASS_NAMES: frozenset[str] = frozenset(
    {"FakeSqlEngine", "_FakeEngine", "FakeSqlResult", "_FakeSqlResult"}
)
SQL_DISPATCH_VERBS: tuple[str, ...] = ("SELECT ", "INSERT ", "UPDATE ", "DELETE ", "FROM ")
SQL_METHODS: frozenset[str] = frozenset(
    {
        "execute",
        "scalars",
        "scalar",
        "scalar_one",
        "scalar_one_or_none",
        "mappings",
        "fetchall",
        "fetchone",
        "begin",
        "connect",
        "commit",
        "rollback",
    }
)


def _has_fake_sql_engine_ast(source: str) -> bool:
    """Return True if Python source defines or imports a fake SQL engine or SQL dispatcher."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            if node.name in FAKE_SQL_CLASS_NAMES:
                return True
            name_low = node.name.lower()
            is_inmemory = "inmemory" in name_low or "in_memory" in name_low
            has_fake_prefix = "fake" in name_low
            has_stub_or_mock_sql = (
                ("stub" in name_low or "mock" in name_low) and "sql" in name_low and not is_inmemory
            )
            if has_fake_prefix or has_stub_or_mock_sql:
                if any(
                    k in name_low
                    for k in (
                        "engine",
                        "session",
                        "sqlresult",
                        "sql_result",
                        "sqlconn",
                        "mappingsresult",
                    )
                ):
                    return True
                if "sql" in name_low:
                    method_names = {
                        item.name
                        for item in node.body
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                    }
                    if method_names & SQL_METHODS:
                        return True
        elif isinstance(node, ast.ImportFrom):
            if node.module and "_fake_sql_engine" in node.module:
                return True
            if any(alias.name in FAKE_SQL_CLASS_NAMES for alias in node.names):
                return True
        elif isinstance(node, ast.AsyncFunctionDef) and node.name == "execute":
            seg = ast.get_source_segment(source, node) or ""
            upper_seg = seg.upper()
            if sum(1 for v in SQL_DISPATCH_VERBS if v in upper_seg) >= 2:
                return True
    return False


def find_fake_sql_engine_files(repo_root: Path) -> list[str]:
    """Return sorted `tests/unit/` relative paths containing fake SQL engines."""
    unit_dir = repo_root / "tests" / "unit"
    if not unit_dir.is_dir():
        return []
    found: list[str] = []
    for path in sorted(unit_dir.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if _has_fake_sql_engine_ast(text):
            found.append(path.relative_to(repo_root).as_posix())
    return found


@pytest.mark.security
def test_unit_tests_contain_no_fake_sql_engines() -> None:
    assert find_fake_sql_engine_files(REPO_ROOT) == []


@pytest.mark.security
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("class FakeSqlEngine:\n    pass\n", True),
        ("class _StubSqlSession:\n    pass\n", True),
        ("class _MockSqlRepo:\n    async def execute(self): ...\n", True),
        ("from tests.helpers._fake_sql_engine import make_engine\n", True),
        (
            "class Dispatcher:\n"
            "    async def execute(self, stmt):\n"
            "        if 'SELECT ' in stmt or 'FROM ' in stmt:\n"
            "            return []\n",
            True,
        ),
        ("class _InMemoryRagStub:\n    def search(self): ...\n", False),
        ("class _InMemorySqlStub:\n    def get(self): ...\n", False),
    ],
)
def test_fake_sql_engine_ast_detector_cases(source: str, expected: bool) -> None:
    assert _has_fake_sql_engine_ast(source) is expected


@pytest.mark.security
def test_find_fake_sql_engine_files_flags_synthetic_unit_file(tmp_path: Path) -> None:
    unit_dir = tmp_path / "tests" / "unit"
    unit_dir.mkdir(parents=True)
    (unit_dir / "test_bad.py").write_text("class FakeSqlEngine:\n    pass\n", encoding="utf-8")
    (unit_dir / "test_good.py").write_text(
        "class InMemoryRepository:\n    def get(self): return None\n",
        encoding="utf-8",
    )
    assert find_fake_sql_engine_files(tmp_path) == ["tests/unit/test_bad.py"]

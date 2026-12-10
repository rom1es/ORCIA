"""Unit tests for `scripts/lint_tests.py` (`T-D10` ratchet mode, `<= 350 L`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.lint_tests import generate_baseline, run_ratchet
from scripts.lint_tests import main as lint_tests_main
from scripts.lint_tests_lib.checks import _has_fake_sql_engine_ast
from scripts.lint_tests_lib.diff_and_routes import check_removed_assertions

pytestmark = pytest.mark.story("32.3")
REPO_ROOT = Path(__file__).resolve().parents[3]


def _init_mini_repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "mini_repo"
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "apps" / "api" / "src" / "orcia_api" / "routers").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "src").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "src" / "core.py").write_text("x = 1\n", encoding="utf-8")
    ratchet = repo / "lint_tests_ratchet.json"
    ratchet.write_text(
        json.dumps(
            {
                "fake_sql_engine_files": ["tests/unit/test_legacy_fake.py"],
                "legacy_story_test_files": ["tests/unit/test_story_1_1_legacy.py"],
                "redundancy_audit_exempt_files": ["tests/unit/test_audited.py"],
                "unguarded_routes_allowlist": [
                    "apps/api/src/orcia_api/routers/legacy.py:legacy_route"
                ],
            }
        ),
        encoding="utf-8",
    )
    (repo / "tests" / "unit" / "test_legacy_fake.py").write_text(
        "class FakeSqlEngine:\n    pass\n", encoding="utf-8"
    )
    (repo / "tests" / "unit" / "test_story_1_1_legacy.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    (repo / "apps" / "api" / "src" / "orcia_api" / "routers" / "legacy.py").write_text(
        "@router.get('/ws/{workspace_id}')\ndef legacy_route(workspace_id: str):\n    return {}\n",
        encoding="utf-8",
    )
    return repo, ratchet


def test_ratchet_passes_when_only_allowlisted_legacy_exists(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    rc, lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc == 0
    assert any("INFO [lint-tests] proportionality:" in ln for ln in lines)
    assert any("PASS [lint-tests]: 0 ratchet violations" in ln for ln in lines)


def test_strict_default_ignores_fake_sql_and_redundancy_allowlists(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    diff_removed = "\n".join(
        [
            "diff --git a/tests/unit/test_audited.py b/tests/unit/test_audited.py",
            "--- a/tests/unit/test_audited.py",
            "+++ b/tests/unit/test_audited.py",
            "@@ -10,1 +10,0 @@",
            "-    assert ok is True",
        ]
    )
    rc, lines = run_ratchet(repo, ratchet, diff_text=diff_removed)
    assert rc == 1
    joined = "\n".join(lines)
    assert "[fake-sql]" in joined and "test_legacy_fake.py" in joined
    assert "[removed-assert]" in joined and "test_audited.py" in joined


def test_fake_sql_ast_catches_stub_and_mock_sql_without_inmemory_false_positive() -> None:
    assert _has_fake_sql_engine_ast("class _StubSqlSession:\n    pass\n") is True
    assert (
        _has_fake_sql_engine_ast("class _MockSqlRepo:\n    async def execute(self): ...\n") is True
    )
    assert _has_fake_sql_engine_ast("class _InMemoryRagStub:\n    def search(self): ...\n") is False
    assert _has_fake_sql_engine_ast("class _InMemorySqlStub:\n    def get(self): ...\n") is False


def test_ratchet_blocks_new_fake_sql_engine_and_new_story_file(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    (repo / "tests" / "unit" / "test_new_bad.py").write_text(
        "class _FakeEngine:\n    async def execute(self, sql):\n        return None\n",
        encoding="utf-8",
    )
    (repo / "tests" / "unit" / "test_story_99_1_bad.py").write_text(
        "def test_x():\n    assert True\n", encoding="utf-8"
    )
    rc, lines = run_ratchet(repo, ratchet, diff_text="")
    assert rc == 1
    joined = "\n".join(lines)
    assert "[fake-sql]" in joined and "test_new_bad.py" in joined
    assert "[story-filename]" in joined and "test_story_99_1_bad.py" in joined


def test_ratchet_blocks_removed_assertions_unless_redundancy_allowlisted() -> None:
    diff_removed = "\n".join(
        [
            "diff --git a/tests/unit/test_existing.py b/tests/unit/test_existing.py",
            "--- a/tests/unit/test_existing.py",
            "+++ b/tests/unit/test_existing.py",
            "@@ -10,1 +10,0 @@",
            "-    assert result == 42",
        ]
    )
    violations = check_removed_assertions(diff_removed, redundancy_audit_allowlist=set())
    assert len(violations) == 1
    assert "test_existing.py" in violations[0]

    # Refactoring 1 assert into 1 replacement assert is allowed
    diff_replaced = diff_removed + "\n+    assert result == 43\n"
    assert check_removed_assertions(diff_replaced, redundancy_audit_allowlist=set()) == []

    # Redundancy audit allowlist exempts pruned assertions in legacy ratchet mode only
    assert (
        check_removed_assertions(
            diff_removed, redundancy_audit_allowlist={"tests/unit/test_existing.py"}
        )
        == []
    )

    # Deleted file requires cumulative >= removed_cnt in new files within same directory
    diff_deleted_short = "\n".join(
        [
            "diff --git a/tests/unit/test_old.py b/tests/unit/test_old.py",
            "deleted file mode 100644",
            "-    assert a == 1",
            "-    assert b == 2",
            "diff --git a/tests/unit/test_split.py b/tests/unit/test_split.py",
            "new file mode 100644",
            "+    assert a == 1",
        ]
    )
    assert len(check_removed_assertions(diff_deleted_short, redundancy_audit_allowlist=set())) == 1
    diff_deleted_full = diff_deleted_short + "\n+    assert b == 2\n"
    assert check_removed_assertions(diff_deleted_full, redundancy_audit_allowlist=set()) == []


def test_ratchet_blocks_new_unguarded_route_and_allows_guarded_route(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    (repo / "apps" / "api" / "src" / "orcia_api" / "routers" / "new_routes.py").write_text(
        "@router.post('/runs/{run_id}')\n"
        "async def unguarded_run(run_id: str):\n"
        "    return {'run_id': run_id}\n\n"
        "@router.get('/ws/{workspace_id}')\n"
        "async def guarded_ws(workspace_id: str):\n"
        "    ScopeAccessGuard.check(workspace_id)\n"
        "    return {'workspace_id': workspace_id}\n",
        encoding="utf-8",
    )
    rc, lines = run_ratchet(repo, ratchet, diff_text="")
    assert rc == 1
    joined = "\n".join(lines)
    assert "new_routes.py:unguarded_run" in joined
    assert "guarded_ws" not in joined


def test_repo_ratchet_passes_live() -> None:
    live_ratchet = REPO_ROOT / "scripts" / "lint_tests_ratchet.json"
    live_cfg = json.loads(live_ratchet.read_text(encoding="utf-8"))
    assert live_cfg["mutmut_verified_consolidations"] == []
    rc, lines = run_ratchet(REPO_ROOT, live_ratchet, diff_text="")
    assert rc == 0
    assert any(
        "PASS [lint-tests]: 0 strict violations" in ln
        and "consolidations=0" in ln
        and "tautological_mock=0" in ln
        and "e2e_skip=0" in ln
        and "fast_suite_app=" in ln
        for ln in lines
    )


def test_lint_tests_cli_flags_on_mini_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    monkeypatch.setattr("scripts.lint_tests.collect_git_test_diff", lambda _root: "")
    orig_run_ratchet = run_ratchet
    monkeypatch.setattr(
        "scripts.lint_tests.run_ratchet",
        lambda _root, r_path, *, strict=True: orig_run_ratchet(
            repo, r_path, strict=strict, diff_text=""
        ),
    )
    rc_strict, _ = run_ratchet(repo, ratchet, strict=True, diff_text="")
    assert rc_strict == 1
    assert lint_tests_main(["--ratchet-file", str(ratchet)]) in (0, 1)


def _single_file_diff(rel_path: str, body_lines: list[str]) -> str:
    return "\n".join(
        [
            f"diff --git a/{rel_path} b/{rel_path}",
            f"--- a/{rel_path}",
            f"+++ b/{rel_path}",
            "@@ -10,1 +10,0 @@",
            *body_lines,
        ]
    )


@pytest.mark.parametrize(
    ("rel_path", "removed_line"),
    [
        ("apps/web/e2e/sample.spec.ts", "    await expect(locator).toBeVisible()"),
        ("apps/web/e2e/sample.spec.ts", "    await expect.soft(loc).toHaveText('x')"),
        ("apps/web/e2e/sample.spec.ts", "    await expect.poll(() => n).toBeGreaterThan(0)"),
        ("apps/web/e2e/sample.spec.ts", "    expect.soft(x).toBe(1)"),
        ("apps/web/e2e/sample.spec.ts", "    expect.poll(() => n).toBe(1)"),
        ("apps/web/e2e/sample.spec.ts", "    return expect(x).toBe(1)"),
        ("apps/web/e2e/sample.spec.ts", "    return await expect(loc).toBeVisible()"),
        ("apps/web/e2e/sample.spec.ts", "    return expect.soft(x).toBe(1)"),
        ("apps/web/e2e/sample.spec.ts", "    return expect.poll(() => n).toBe(1)"),
        ("tests/unit/test_existing.py", "    with pytest.raises(ValueError):"),
        ("tests/unit/test_existing.py", "    with pytest.warns(UserWarning):"),
        ("tests/unit/test_existing.py", "    pytest.raises(ValueError)"),
        ("tests/unit/test_existing.py", "    pytest.warns(UserWarning)"),
    ],
)
def test_removed_assertions_catches_playwright_async_and_pytest_guards(
    rel_path: str, removed_line: str
) -> None:
    diff_text = _single_file_diff(rel_path, [f"-{removed_line}"])
    violations = check_removed_assertions(diff_text, redundancy_audit_allowlist=set())
    assert len(violations) == 1
    assert rel_path in violations[0]


def test_removed_assertions_allows_playwright_refactor_replacement() -> None:
    diff_text = _single_file_diff(
        "apps/web/e2e/sample.spec.ts",
        [
            "-    await expect(loc).toBeVisible()",
            "+    await expect.poll(() => ok).toBe(true)",
        ],
    )
    assert check_removed_assertions(diff_text, redundancy_audit_allowlist=set()) == []


@pytest.mark.parametrize(
    ("rel_path", "removed_line"),
    [
        ("apps/web/e2e/sample.spec.ts", "    // await expect(x).toBe(1)"),
        ("apps/web/e2e/sample.spec.ts", "    /* expect(x).toBe(1) */"),
        ("apps/web/e2e/sample.spec.ts", "    * expect(x).toBe(1)"),
        ("tests/unit/test_existing.py", "    # assert x == 1"),
        ("tests/unit/test_existing.py", "    # with pytest.raises(ValueError):"),
        ("apps/web/e2e/sample.spec.ts", "    const expected = expectValue()"),
        ("apps/web/e2e/sample.spec.ts", "    expectHelper(x)"),
    ],
)
def test_removed_assertions_ignores_comments_and_non_assertions(
    rel_path: str, removed_line: str
) -> None:
    diff_text = _single_file_diff(rel_path, [f"-{removed_line}"])
    assert check_removed_assertions(diff_text, redundancy_audit_allowlist=set()) == []


@pytest.mark.parametrize(
    "spec_body",
    [
        'test.skip("untracked", async () => {});\n',
        'test.fixme("untracked", async () => {});\n',
        'describe.skip("untracked", () => {});\n',
        'describe.fixme("untracked", () => {});\n',
        'test.skip(testInfo.project.name !== "desktop-cockpit", "desktop only");\n',
        (
            '// TODO(ORCIA-1)\ntest.skip("tracked", async () => {});\n'
            'test.fixme("untracked", async () => {});\n'
        ),
        '// TODO()\ntest.skip("empty todo key", async () => {});\n',
        '// TODO( )\ntest.skip("whitespace todo key", async () => {});\n',
    ],
)
def test_e2e_untracked_skip_blocks_untracked_and_masks(tmp_path: Path, spec_body: str) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    e2e_dir = repo / "apps" / "web" / "e2e"
    e2e_dir.mkdir(parents=True)
    (e2e_dir / "sample.spec.ts").write_text(spec_body, encoding="utf-8")
    rc, lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc == 1
    joined = "\n".join(lines)
    assert "[e2e-skip]" in joined and "apps/web/e2e/sample.spec.ts" in joined


@pytest.mark.parametrize(
    "spec_body",
    [
        '// test.skip("commented out", async () => {});\n',
        '/**\n * test.fixme("jsdoc comment", async () => {});\n */\n',
        'test.skip(true, "TODO(ORCIA-42) waiting on fix");\n',
        'describe.fixme("suite", () => {}); // ACTION_ITEM-23.6\n',
        '// TODO(ORCIA-42)\ntest.skip("preceding line ref", async () => {});\n',
        '// ACTION_ITEM-23.6\n\ndescribe.skip("after blank line", () => {});\n',
    ],
)
def test_e2e_untracked_skip_allows_tracked_and_comments(tmp_path: Path, spec_body: str) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    e2e_dir = repo / "apps" / "web" / "e2e"
    e2e_dir.mkdir(parents=True)
    (e2e_dir / "sample.spec.ts").write_text(spec_body, encoding="utf-8")
    rc, lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc == 0, "\n".join(lines)


def test_e2e_untracked_skip_respects_allowlist_and_generate_baseline(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    e2e_dir = repo / "apps" / "web" / "e2e"
    e2e_dir.mkdir(parents=True)
    (e2e_dir / "legacy.spec.ts").write_text(
        'test.skip(testInfo.project.name !== "desktop-cockpit", "desktop");\n',
        encoding="utf-8",
    )
    payload = generate_baseline(repo, ratchet)
    assert payload["e2e_untracked_skip_allowlist"] == ["apps/web/e2e/legacy.spec.ts"]
    rc, lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc == 0
    assert any("e2e_skip=1" in ln for ln in lines)


def test_cleared_consolidations_block_removed_assert_on_former_exempt_file(
    tmp_path: Path,
) -> None:
    live_ratchet = REPO_ROOT / "scripts" / "lint_tests_ratchet.json"
    live_cfg = json.loads(live_ratchet.read_text(encoding="utf-8"))
    assert live_cfg["mutmut_verified_consolidations"] == []
    repo, _ = _init_mini_repo(tmp_path)
    diff_removed = _single_file_diff(
        "tests/security/test_api_security_baseline.py",
        ["-    assert response.status_code == 403"],
    )
    rc, lines = run_ratchet(repo, live_ratchet, strict=True, diff_text=diff_removed)
    assert rc == 1
    joined = "\n".join(lines)
    assert "[removed-assert]" in joined
    assert "tests/security/test_api_security_baseline.py" in joined


def test_tautological_mock_test_blocks_mock_only_and_allows_real_assertion(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    bad_file = repo / "tests" / "unit" / "test_tautological.py"
    bad_file.write_text(
        "from unittest.mock import MagicMock\n\n"
        "def test_mock_only():\n"
        "    a, b, c = MagicMock(), MagicMock(), MagicMock()\n"
        "    a.run()\n"
        "    a.run.assert_called_once()\n\n"
        "def test_with_real_assert():\n"
        "    a, b, c = MagicMock(), MagicMock(), MagicMock()\n"
        "    assert len([a, b, c]) == 3\n",
        encoding="utf-8",
    )
    rc, lines = run_ratchet(repo, ratchet, strict=True, diff_text="")
    assert rc == 1
    joined = "\n".join(lines)
    assert "[tautological-mock]" in joined
    assert "test_tautological.py::test_mock_only" in joined
    assert "test_with_real_assert" not in joined

    payload = generate_baseline(repo, ratchet)
    assert payload["tautological_mock_tests_allowlist"] == [
        "tests/unit/test_tautological.py::test_mock_only"
    ]
    rc_ok, ok_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_ok == 0, "\n".join(ok_lines)


def test_fast_suite_app_ratchet_blocks_create_app_lazy_app_and_openapi(tmp_path: Path) -> None:
    repo, ratchet = _init_mini_repo(tmp_path)
    unit_bad = repo / "tests" / "unit" / "test_bad_app.py"
    unit_bad.write_text(
        "from fastapi import FastAPI\n"
        "from orcia_api.main import app, create_app\n"
        "from tests.unit.fakes.test_app_helpers import create_seeded_test_app\n\n"
        "def test_bad_calls():\n"
        "    a = create_app()\n"
        "    b = create_seeded_test_app()\n"
        "    a.openapi()\n"
        "    assert app is not None and b is not None\n\n"
        "def test_synthetic_openapi_allowed():\n"
        "    mini_app = FastAPI()\n"
        "    assert mini_app.openapi() is not None\n",
        encoding="utf-8",
    )
    rc, lines = run_ratchet(repo, ratchet, strict=True, diff_text="")
    assert rc == 1
    joined = "\n".join(lines)
    assert "[fast-suite-app]" in joined
    assert "test_bad_app.py::<module>" in joined
    assert "test_bad_app.py::test_bad_calls" in joined
    assert "test_synthetic_openapi_allowed" not in joined

    payload = generate_baseline(repo, ratchet)
    assert (
        "tests/unit/test_bad_app.py::test_bad_calls" in payload["fast_suite_create_app_allowlist"]
    )
    rc_ok, ok_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_ok == 0, "\n".join(ok_lines)


@pytest.mark.story("AD17-02")
def test_no_throw_invariant_marker_allows_reasoned_cases_and_rejects_abuse(tmp_path: Path) -> None:
    """REQ-07: Only reasoned idempotence/parser_acceptance tests bypass `[no-assertion]`."""
    repo, ratchet = _init_mini_repo(tmp_path)
    good_file = repo / "tests" / "unit" / "test_valid_no_throw.py"
    good_file.write_text(
        "import pytest\n\n"
        '@pytest.mark.no_throw_invariant(reason="Repeated close", category="idempotence")\n'
        "def test_idempotent_close() -> None:\n"
        "    x = 1\n"
        "    _ = x\n\n"
        '@pytest.mark.no_throw_invariant(reason="DSL parses", category="parser_acceptance")\n'
        "def test_parser_accepts() -> None:\n"
        "    y = 2\n"
        "    _ = y\n",
        encoding="utf-8",
    )
    rc_ok, ok_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_ok == 0, "\n".join(ok_lines)

    # Unmarked zero-assertion test still fails [no-assertion]
    unmarked = repo / "tests" / "unit" / "test_unmarked_no_assert.py"
    unmarked.write_text("def test_missing_assert() -> None:\n    x = 1\n", encoding="utf-8")
    rc_unmarked, unmarked_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_unmarked == 1
    assert any("[no-assertion]" in ln and "test_missing_assert" in ln for ln in unmarked_lines)
    unmarked.unlink()

    # Invalid no_throw_invariant usages fail both [no-throw-marker] and [no-assertion]
    bad_file = repo / "tests" / "unit" / "test_invalid_no_throw.py"
    bad_file.write_text(
        "import pytest\n\n"
        "@pytest.mark.no_throw_invariant\n"
        "def test_bare_marker() -> None:\n"
        "    pass\n\n"
        '@pytest.mark.no_throw_invariant("positional", category="idempotence")\n'
        "def test_positional_arg() -> None:\n"
        "    pass\n\n"
        '@pytest.mark.no_throw_invariant(reason="   ", category="idempotence")\n'
        "def test_blank_reason() -> None:\n"
        "    pass\n\n"
        '@pytest.mark.no_throw_invariant(reason="Just checking", category="smoke")\n'
        "def test_bad_category() -> None:\n"
        "    pass\n",
        encoding="utf-8",
    )
    rc_bad, bad_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_bad == 1
    joined_bad = "\n".join(bad_lines)
    for fn_name in (
        "test_bare_marker",
        "test_positional_arg",
        "test_blank_reason",
        "test_bad_category",
    ):
        assert "[no-throw-marker]" in joined_bad
        assert fn_name in joined_bad
        assert (
            f"[no-assertion] Python test lacks assertions: "
            f"tests/unit/test_invalid_no_throw.py::{fn_name}" in joined_bad
        )
    bad_file.unlink()

    # > 10 mocks ban remains enforced
    over_mocked = repo / "tests" / "unit" / "test_over_mocked_check.py"
    over_mocked.write_text(
        "from unittest.mock import MagicMock\n\n"
        "def test_too_many_mocks() -> None:\n"
        + "".join(f"    m{i} = MagicMock()\n" for i in range(11))
        + "    assert m0 is not None\n",
        encoding="utf-8",
    )
    rc_mocks, mock_lines = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_mocks == 1
    assert any("[over-mocked]" in ln and "test_too_many_mocks" in ln for ln in mock_lines)

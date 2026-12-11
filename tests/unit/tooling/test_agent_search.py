"""Unit tests for noise-directory exclusions in `scripts/agent_search.py`."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.agent_check_lib.guardrails_config import load_guardrails_config
from scripts.agent_search import main as search_main
from scripts.agent_search import search_repo


def test_agent_search_skips_runtime_build_and_audit_noise_dirs(tmp_path: Path) -> None:
    """Exclude local runtime/build/audit noise dirs at root and nested paths."""
    noise_files = [
        ".orcia-run/web.log",
        "apps/web/.next/static/chunks/main.js",
        ".next/server.js",
        "mutants/foo.py",
        "audit-artifacts/out.log",
        ".turbo/cache.log",
        "playwright-report/index.html",
        "test-results/junit.xml",
        "coverage/lcov.info",
        ".hypothesis/constants/a.txt",
    ]
    spam = "\n".join(f"ROUTER_TOKEN noise_{i}" for i in range(15)) + "\n"
    for rel in noise_files:
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(spam, encoding="utf-8")

    real_file = tmp_path / "apps" / "web" / "src" / "router.tsx"
    real_file.parent.mkdir(parents=True, exist_ok=True)
    real_file.write_text(
        "export const routeTag = 'ROUTER_TOKEN_REAL';\n"
        "export const routeSecondary = 'ROUTER_TOKEN_SECOND';\n",
        encoding="utf-8",
    )

    hits = search_repo(pattern="ROUTER_TOKEN", root=tmp_path, max_lines=5)
    assert hits == [
        "apps/web/src/router.tsx:1:export const routeTag = 'ROUTER_TOKEN_REAL';",
        "apps/web/src/router.tsx:2:export const routeSecondary = 'ROUTER_TOKEN_SECOND';",
    ]
    assert (
        search_repo(
            pattern="ROUTER_TOKEN",
            root=tmp_path,
            paths=["apps/web/.next/static/chunks/main.js"],
        )
        == []
    )
    assert search_repo(pattern="ROUTER_TOKEN", root=tmp_path, paths=[".orcia-run"]) == []


def test_agent_search_cli_supports_positional_and_flag_patterns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    target = tmp_path / "src" / "sample.py"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("MARKER_ALPHA = 1\nMARKER_BETA = 2\n", encoding="utf-8")

    assert search_main(["MARKER_", "--root", str(tmp_path)]) == 0
    pos_out = capsys.readouterr().out

    assert search_main(["--pattern", "MARKER_", "--root", str(tmp_path)]) == 0
    flag_out = capsys.readouterr().out
    assert pos_out == flag_out
    assert "src/sample.py:1:MARKER_ALPHA = 1" in pos_out

    assert search_main(["MARKER_", "--pattern", "MARKER_", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == flag_out

    assert search_main(["--regex", "MARKER_", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == flag_out

    assert search_main(["MARKER_", "--regex", "MARKER_", "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out == flag_out

    expected_example = (
        'Example: .venv/bin/python scripts/agent_search.py --pattern "<regex>" --path <subpath>'
    )

    with pytest.raises(SystemExit) as missing_exc:
        search_main(["--root", str(tmp_path)])
    assert missing_exc.value.code != 0
    missing_err = capsys.readouterr().err
    assert "required" in missing_err
    assert expected_example in missing_err

    with pytest.raises(SystemExit) as conflict_exc:
        search_main(["MARKER_", "--pattern", "OTHER", "--root", str(tmp_path)])
    assert conflict_exc.value.code != 0
    conflict_err = capsys.readouterr().err
    assert "conflicting" in conflict_err
    assert expected_example in conflict_err

    with pytest.raises(SystemExit) as regex_conflict_exc:
        search_main(["MARKER_", "--regex", "OTHER", "--root", str(tmp_path)])
    assert regex_conflict_exc.value.code != 0
    regex_conflict_err = capsys.readouterr().err
    assert "conflicting" in regex_conflict_err
    assert expected_example in regex_conflict_err

    with pytest.raises(SystemExit) as unknown_exc:
        search_main(["--unknown-flag"])
    assert unknown_exc.value.code != 0
    assert expected_example in capsys.readouterr().err


def test_agent_search_excludes_cold_archive_dirs_from_repo_rgignore(tmp_path: Path) -> None:
    """Repo `.rgignore` excludes cold archive dirs while preserving prefix-similar siblings."""
    repo_root = Path(__file__).resolve().parents[3]
    (tmp_path / ".rgignore").write_text(
        (repo_root / ".rgignore").read_text(encoding="utf-8"), encoding="utf-8"
    )
    for rel in (
        "docs/implementation-artifacts/archive-v6/old.md",
        "docs/implementation-artifacts/bmad/archive/epic-01.md",
        "docs/implementation-artifacts/tech-lead-reports/archive-v6/old-tlr.md",
        "docs/implementation-artifacts/tech-lead-reports/active-tlr.md",
        "docs/implementation-artifacts/archive-v60/active.md",
        "docs/implementation-artifacts/active.md",
    ):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(f"ARCHIVE_SEARCH_TOK in {Path(rel).name}\n", encoding="utf-8")

    hits = search_repo(pattern="ARCHIVE_SEARCH_TOK", root=tmp_path)
    assert hits == [
        "docs/implementation-artifacts/active.md:1:ARCHIVE_SEARCH_TOK in active.md",
        "docs/implementation-artifacts/archive-v60/active.md:1:ARCHIVE_SEARCH_TOK in active.md",
        "docs/implementation-artifacts/tech-lead-reports/active-tlr.md"
        ":1:ARCHIVE_SEARCH_TOK in active-tlr.md",
    ]
    for excluded_dir in (
        "docs/implementation-artifacts/archive-v6",
        "docs/implementation-artifacts/bmad/archive",
        "docs/implementation-artifacts/tech-lead-reports/archive-v6",
    ):
        assert search_repo(pattern="ARCHIVE_SEARCH_TOK", root=tmp_path, paths=[excluded_dir]) == []

    assert (
        "docs/implementation-artifacts/tech-lead-reports/archive-v6/**"
        in load_guardrails_config(repo_root).diff_excludes
    )

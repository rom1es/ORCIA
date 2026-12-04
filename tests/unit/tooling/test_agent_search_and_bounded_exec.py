"""Unit tests for bounded execution, bounded repo search, and worktree PYTHONPATH resolution."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from scripts.agent_check import main as cli_main
from scripts.agent_check_lib.bounded_exec import (
    MAX_STDOUT_COLS,
    MAX_STDOUT_LINES,
    bound_lines,
    filter_noise_lines,
    run_bounded_command,
)
from scripts.agent_check_lib.env import ToolchainEnv, load_pyproject_pythonpath
from scripts.agent_check_lib.output import FailureDigest, format_failure_digest
from scripts.agent_search import main as search_main
from scripts.agent_search import search_repo


def test_bounded_exec_caps_lines_cols_filters_noise_and_offloads_full_log(tmp_path: Path) -> None:
    script = (
        "import sys\n"
        "print('Warning: An update to Foo inside a test was not wrapped in act(...)')\n"
        "sys.stderr.write('Warning: `--localstorage-file` was provided without a valid path\\n')\n"
        "for i in range(600):\n"
        "    print(f'LINE-{i:03d}-' + ('x' * 1100))\n"
    )
    res = run_bounded_command(
        [sys.executable, "-c", script],
        tmp_path,
        label="noisy/check:run",
        repo_root=tmp_path,
    )
    assert res.returncode == 0
    assert res.timed_out is False

    excerpt_lines = res.excerpt.splitlines()
    assert len(excerpt_lines) <= MAX_STDOUT_LINES
    assert all(len(ln) <= MAX_STDOUT_COLS for ln in excerpt_lines)
    assert "not wrapped in act(" not in res.excerpt
    assert "--localstorage-file" not in res.excerpt
    assert "STATUS: exit=0" in res.excerpt
    assert f"LOG: {res.log_path.as_posix()}" in res.excerpt

    raw_log = (tmp_path / res.log_path).read_text(encoding="utf-8")
    assert "LINE-599-" in raw_log
    assert "not wrapped in act(" in raw_log
    assert "--localstorage-file" in raw_log


def test_bounded_exec_timeout_kills_process_group_and_returns_124(tmp_path: Path) -> None:
    res = run_bounded_command(
        [sys.executable, "-c", "import time; print('before-sleep', flush=True); time.sleep(10)"],
        tmp_path,
        label="slow-cmd",
        timeout_s=0.1,
        kill_grace_s=0.1,
        repo_root=tmp_path,
    )
    assert res.timed_out is True
    assert res.returncode == 124
    assert "TIMEOUT:" in res.excerpt
    assert "STATUS: exit=124 (timed_out)" in res.excerpt
    assert (tmp_path / res.log_path).is_file()


def test_filter_noise_lines_and_format_failure_digest_bounds() -> None:
    noisy = [
        "=== test session starts ===",
        "platform linux -- Python 3.12.0",
        "Warning: An update to Panel inside a test was not wrapped in act(...)",
        "AssertionError: expected 1 == 2",
    ]
    assert filter_noise_lines(noisy) == ["AssertionError: expected 1 == 2"]
    assert len(bound_lines([f"row-{i}-" + ("z" * 300) for i in range(150)])) <= MAX_STDOUT_LINES

    digest_text = format_failure_digest(
        FailureDigest(
            stage="impact",
            summary="120 failed",
            elapsed_s=1.5,
            failing_ids=[f"test_{i}_" + ("a" * 300) for i in range(120)],
            tracebacks=[
                "Warning: An update to X inside a test was not wrapped in act(...)\nE boom"
            ],
            log_path=Path(".agent_check/logs/impact-1.log"),
        )
    )
    lines = digest_text.splitlines()
    assert len(lines) <= MAX_STDOUT_LINES
    assert all(len(ln) <= MAX_STDOUT_COLS for ln in lines)
    assert lines[0].startswith("FAIL [impact]:")
    assert lines[-1] == "LOG: .agent_check/logs/impact-1.log"


def test_agent_search_excludes_dist_generated_and_truncates_wide_lines(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / ".rgignore").write_text("custom_ignored/\n", encoding="utf-8")
    for rel, content in {
        "apps/web/dist/bundle.js": "TARGET_TOKEN in dist\n",
        "packages/ui/dist/index.js": "TARGET_TOKEN in pkg dist\n",
        "packages/api-client/src/generated/client.ts": "TARGET_TOKEN in generated\n",
        "custom_ignored/skip.py": "TARGET_TOKEN in custom ignored\n",
        "pnpm-lock.yaml": "TARGET_TOKEN in lockfile\n",
        "src/match.py": f"TARGET_TOKEN {'w' * 400}\n",
        "src/z_many.py": "\n".join(f"TARGET_TOKEN line {i}" for i in range(100)) + "\n",
    }.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    hits = search_repo(pattern="TARGET_TOKEN", root=tmp_path, max_lines=50, max_cols=200)
    assert len(hits) == 50
    assert all(len(line) <= 200 for line in hits)
    assert all("dist/" not in line and "generated/" not in line for line in hits)
    assert all("custom_ignored/" not in line and "pnpm-lock.yaml" not in line for line in hits)
    assert any(
        line.startswith("src/match.py:1:TARGET_TOKEN") and line.endswith("...") for line in hits
    )

    rc = search_main(
        [
            "--pattern",
            "TARGET_TOKEN",
            "--root",
            str(tmp_path),
            "--path",
            "src/match.py",
            "--max-lines",
            "999",
            "--max-cols",
            "120",
            "--fixed-strings",
        ]
    )
    assert rc == 0
    out_lines = capsys.readouterr().out.splitlines()
    assert len(out_lines) == 1
    assert len(out_lines[0]) == 120


def test_env_combines_pyproject_sources_and_prepends_worktree_pythonpath(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (tmp_path / "packages" / "core" / "src").mkdir(parents=True)
    (tmp_path / "packages" / "extra" / "src").mkdir(parents=True)
    (tmp_path / "apps" / "worker" / "src").mkdir(parents=True)
    (tmp_path / "pyproject.toml").write_text(
        "[tool.pytest.ini_options]\n"
        'pythonpath = ["packages/core/src"]\n'
        "[tool.setuptools.packages.find]\n"
        'where = ["packages/extra/src"]\n'
        "[tool.uv.workspace]\n"
        'members = ["apps/worker"]\n',
        encoding="utf-8",
    )

    resolved = load_pyproject_pythonpath(tmp_path)
    assert resolved == [
        (tmp_path / "packages" / "core" / "src").resolve(),
        (tmp_path / "packages" / "extra" / "src").resolve(),
        (tmp_path / "apps" / "worker" / "src").resolve(),
        tmp_path.resolve(),
    ]

    monkeypatch.setenv(
        "PYTHONPATH",
        f"{tmp_path / 'packages' / 'core' / 'src'}{os.pathsep}/main-repo/packages/core/src",
    )
    env_info = ToolchainEnv(
        repo_root=tmp_path,
        venv_dir=tmp_path / ".venv",
        python_bin=Path(sys.executable),
        ruff_bin=tmp_path / ".venv" / "bin" / "ruff",
        mypy_bin=tmp_path / ".venv" / "bin" / "mypy",
        lint_imports_bin=tmp_path / ".venv" / "bin" / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=os.pathsep.join(str(p) for p in resolved),
    )
    parts = env_info.subprocess_env()["PYTHONPATH"].split(os.pathsep)
    assert parts[:4] == [str(p) for p in resolved]
    assert parts[-1] == "/main-repo/packages/core/src"
    assert len(parts) == len(set(parts))


def test_agent_check_run_and_search_cli_subcommands(capsys: pytest.CaptureFixture[str]) -> None:
    rc_run = cli_main(["run", "--timeout-s", "10", "--", sys.executable, "-c", "print('ok-run')"])
    assert rc_run == 0
    assert "ok-run" in capsys.readouterr().out

    rc_search = cli_main(
        ["search", "--pattern", "run_bounded_command", "--path", "scripts/agent_check.py"]
    )
    assert rc_search == 0
    assert "scripts/agent_check.py:" in capsys.readouterr().out

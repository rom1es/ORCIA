"""Unit tests for `agent_check.py phase0` and `agent_check.py fmt-check` (`FinOps Wave 1`)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.finops_helpers import run_fmt_check, run_fmt_fix
from scripts.agent_check_lib.runner_exec import CommandResult
from scripts.agent_check_lib.token_parser import TEST_CMD_RE


def _seed_phase0_repo(tmp_path: Path, *, ticket_count: int = 2) -> tuple[Path, Path]:
    repo = tmp_path / "repo"
    (repo / ".venv" / "bin").mkdir(parents=True)
    for name in ("python", "ruff", "mypy", "lint-imports"):
        exe = repo / ".venv" / "bin" / name
        exe.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        exe.chmod(0o755)
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath = ["."]\n', encoding="utf-8"
    )
    (repo / "packages" / "orcia_core").mkdir(parents=True)
    for idx in range(ticket_count):
        (repo / "packages" / "orcia_core" / f"mod_{idx}.py").write_text(
            "def fn() -> int:\n    return 1\n", encoding="utf-8"
        )
    story = repo / "docs" / "implementation-artifacts" / "bmad" / "epic-1" / "tickets" / "s1.md"
    story.parent.mkdir(parents=True)
    targets = "\n".join(f"- `packages/orcia_core/mod_{i}.py`" for i in range(ticket_count))
    story.write_text(
        f"---\nid: '1'\ntitle: Sample\n---\n\n## Target Files\n{targets}\n",
        encoding="utf-8",
    )
    return repo, story


def test_agent_check_phase0_runs_synchronously_and_writes_scout_pack(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, story = _seed_phase0_repo(tmp_path, ticket_count=2)
    rc = agent_check_main(
        ["phase0", "--root", str(repo), "--story", str(story), "--max-files", "5"]
    )
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True
    assert payload["preflight"]["passed"] is True
    assert payload["scout_pack"]["passed"] is True
    assert payload["ticket_resolve"]["status"] == "skipped"
    assert (repo / payload["scout_pack"]["out"]).is_file()

    # Preflight failure exits 1 while still returning structured JSON
    rc_fail = agent_check_main(
        ["phase0", "--root", str(repo), "--story", str(story), "--max-files", "1"]
    )
    assert rc_fail == 1
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["passed"] is False
    assert fail_payload["preflight"]["passed"] is False


def test_agent_check_fmt_check_runs_ruff_mypy_and_enforces_400l_only_on_prod(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, _ = _seed_phase0_repo(tmp_path, ticket_count=1)
    prod_ok = repo / "packages" / "orcia_core" / "small.py"
    prod_ok.write_text("X = 1\n", encoding="utf-8")
    test_long = repo / "tests" / "unit" / "test_long_matrix.py"
    test_long.parent.mkdir(parents=True)
    test_long.write_text("assert True\n" * 410, encoding="utf-8")

    # Test file > 400 L warns only and still passes fmt-check
    rc_warn = agent_check_main(
        [
            "fmt-check",
            "--root",
            str(repo),
            "--json",
            "packages/orcia_core/small.py",
            "tests/unit/test_long_matrix.py",
        ]
    )
    assert rc_warn == 0
    warn_data = json.loads(capsys.readouterr().out)
    assert warn_data["passed"] is True
    lc_by_path = {row["path"]: row for row in warn_data["line_counts"]}
    assert lc_by_path["tests/unit/test_long_matrix.py"]["status"] == "warn"
    assert lc_by_path["packages/orcia_core/small.py"]["status"] == "ok"

    # Production source file > 400 L fails fmt-check
    prod_long = repo / "packages" / "orcia_core" / "huge.py"
    prod_long.write_text("X = 1\n" * 405, encoding="utf-8")
    rc_fail = agent_check_main(["fmt-check", "--root", str(repo), "packages/orcia_core/huge.py"])
    assert rc_fail == 1
    out = capsys.readouterr().out
    assert "FAIL [>400L]: packages/orcia_core/huge.py (405 L)" in out

    # Verify command ordering via runner hook
    cmds: list[list[str]] = []

    def _record_check(cmd: list[str], *_a: object) -> CommandResult:
        cmds.append(cmd)
        return CommandResult(0, "", "")

    res = run_fmt_check(
        raw_files=["packages/orcia_core/small.py"],
        repo_root=repo,
        runner=_record_check,
    )
    assert res["passed"] is True
    assert [c[1] for c in cmds] == ["format", "check", "--strict"]


def test_agent_check_fmt_fix_runs_ruff_fix_format_400l_and_telemetry_match(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, _ = _seed_phase0_repo(tmp_path, ticket_count=1)
    prod_ok = repo / "packages" / "orcia_core" / "small.py"
    prod_ok.write_text("X = 1\n", encoding="utf-8")
    test_long = repo / "tests" / "unit" / "test_long_matrix.py"
    test_long.parent.mkdir(parents=True)
    test_long.write_text("assert True\n" * 405, encoding="utf-8")

    rc_ok = agent_check_main(
        [
            "fmt-fix",
            "--root",
            str(repo),
            "--json",
            "packages/orcia_core/small.py",
            "tests/unit/test_long_matrix.py",
        ]
    )
    assert rc_ok == 0
    ok_data = json.loads(capsys.readouterr().out)
    assert ok_data["passed"] is True
    assert [c["name"] for c in ok_data["checks"]] == ["ruff-check-fix", "ruff-format"]

    prod_long = repo / "packages" / "orcia_core" / "huge.py"
    prod_long.write_text("X = 1\n" * 405, encoding="utf-8")
    rc_fail = agent_check_main(["fmt-fix", "--root", str(repo), "packages/orcia_core/huge.py"])
    assert rc_fail == 1
    assert "FAIL [>400L]: packages/orcia_core/huge.py (405 L)" in capsys.readouterr().out

    cmds: list[list[str]] = []

    def _record_fix(cmd: list[str], *_a: object) -> CommandResult:
        cmds.append(cmd)
        return CommandResult(0, "", "")

    res = run_fmt_fix(
        raw_files=["packages/orcia_core/small.py"],
        repo_root=repo,
        runner=_record_fix,
    )
    assert res["passed"] is True
    assert [c[1:3] for c in cmds] == [
        ["check", "--fix"],
        ["format", "packages/orcia_core/small.py"],
    ]
    assert TEST_CMD_RE.search(".venv/bin/python scripts/agent_check.py fmt-fix scripts/a.py")


def test_phase0_emits_impact_json_and_feeds_preflight_transitive_scope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, story = _seed_phase0_repo(tmp_path, ticket_count=1)
    (repo / "packages" / "orcia_core" / "callee_b.py").write_text(
        "def leaf() -> int:\n    return 2\n", encoding="utf-8"
    )
    (repo / "packages" / "orcia_core" / "mod_0.py").write_text(
        "from orcia_core.callee_b import leaf\n\ndef fn() -> int:\n    return leaf()\n",
        encoding="utf-8",
    )
    (repo / "packages" / "orcia_core" / "caller_a.py").write_text(
        "from orcia_core.mod_0 import fn\n\nVAL = fn()\n", encoding="utf-8"
    )

    rc_pass = agent_check_main(
        ["phase0", "--root", str(repo), "--story", str(story), "--max-files", "3"]
    )
    assert rc_pass == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True
    assert payload["impact_json"] == ".agent_check/tmp/impact-s1.json"
    impact_data = json.loads((repo / payload["impact_json"]).read_text(encoding="utf-8"))
    assert impact_data["callers"] == ["packages/orcia_core/caller_a.py"]
    assert impact_data["callees"] == ["packages/orcia_core/callee_b.py"]
    assert payload["preflight"]["estimated_files"] == 3
    pack_text = (repo / payload["scout_pack"]["out"]).read_text(encoding="utf-8")
    assert "## 1b. Transitive Blast Radius (1-hop)" in pack_text
    assert "`packages/orcia_core/caller_a.py`" in pack_text

    # Tighter ceiling fails because phase0 passes the emitted impact_json to preflight
    rc_fail = agent_check_main(
        ["phase0", "--root", str(repo), "--story", str(story), "--max-files", "2"]
    )
    assert rc_fail == 1
    fail_payload = json.loads(capsys.readouterr().out)
    assert fail_payload["passed"] is False
    assert fail_payload["preflight"]["passed"] is False
    assert fail_payload["preflight"]["estimated_files"] == 3


def test_phase0_fail_open_on_impact_write_oserror_and_scout_story_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from scripts.agent_check_lib import finops_helpers

    repo, story = _seed_phase0_repo(tmp_path, ticket_count=1)

    def _boom(*_args: object, **_kwargs: object) -> Path:
        raise OSError("disk full")

    monkeypatch.setattr(finops_helpers, "write_phase0_impact_json", _boom)
    rc_os = agent_check_main(["phase0", "--root", str(repo), "--story", str(story)])
    assert rc_os == 0
    payload_os = json.loads(capsys.readouterr().out)
    assert payload_os["passed"] is True
    assert payload_os["impact_json"] is None
    assert payload_os["preflight"]["passed"] is True

    bad_story = repo / "docs" / "empty-story.md"
    bad_story.write_text("---\nstory_id: s-empty\ntitle: Empty\n---\nNo paths.\n", encoding="utf-8")
    rc_scout = agent_check_main(["phase0", "--root", str(repo), "--story", str(bad_story)])
    assert rc_scout == 1
    payload_scout = json.loads(capsys.readouterr().out)
    assert payload_scout["impact_json"] is None
    assert payload_scout["scout_pack"]["passed"] is False
    assert isinstance(payload_scout["preflight"], dict)

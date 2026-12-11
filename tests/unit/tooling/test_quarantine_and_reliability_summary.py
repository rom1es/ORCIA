"""Unit tests for test quarantine enforcement and CI reliability telemetry (`AD17-09`)."""

from __future__ import annotations

import json
import tomllib
from datetime import date
from pathlib import Path

import pytest
import yaml  # type: ignore[import-untyped]
from scripts.ci_reliability_summary import main as reliability_main
from scripts.lint_tests import main as lint_tests_main
from scripts.lint_tests import run_ratchet
from scripts.lint_tests_lib.quarantine import check_test_quarantine, load_quarantine_registry

pytestmark = pytest.mark.story("AD17-09")
REPO_ROOT = Path(__file__).resolve().parents[3]


def _init_quarantine_repo(tmp_path: Path) -> tuple[Path, Path]:
    repo = tmp_path / "mini_repo"
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "apps" / "web" / "e2e").mkdir(parents=True)
    (repo / "scripts").mkdir(parents=True)
    ratchet = repo / "lint_tests_ratchet.json"
    ratchet.write_text("{}", encoding="utf-8")
    return repo, ratchet


def _q_entry(
    test_id: str,
    owner: str = "alice",
    ticket: str = "ORCIA-101",
    expires_on: str = "2026-12-31",
    **extra: str,
) -> dict[str, str]:
    return {"test_id": test_id, "owner": owner, "ticket": ticket, "expires_on": expires_on, **extra}


@pytest.mark.story("AD17-09")
def test_quarantine_registry_validation_expiry_and_unregistered_markers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-21: Fail closed on expired/invalid quarantine entries and unregistered markers."""
    live_q = json.loads((REPO_ROOT / "scripts" / "test_quarantine.json").read_text("utf-8"))
    assert live_q == {"schema_version": 1, "entries": []}
    assert "retries: 0" in (REPO_ROOT / "apps" / "web" / "playwright.config.ts").read_text("utf-8")
    pyproj = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text("utf-8"))
    assert any(
        m.startswith("quarantine:") for m in pyproj["tool"]["pytest"]["ini_options"]["markers"]
    )

    repo, ratchet = _init_quarantine_repo(tmp_path)
    q_file = repo / "scripts" / "test_quarantine.json"
    rc_missing, lines_missing = run_ratchet(repo, ratchet, strict=False, diff_text="")
    assert rc_missing == 1 and any("[quarantine]" in ln for ln in lines_missing)

    (repo / "tests" / "unit" / "test_q_fn.py").write_text(
        "import pytest\n\n@pytest.mark.quarantine\n"
        "def test_flaky_case() -> None:\n    assert 1 == 1\n",
        encoding="utf-8",
    )
    (repo / "tests" / "unit" / "test_q_mod.py").write_text(
        "import pytest\n\npytestmark = pytest.mark.quarantine\n\n"
        "def test_mod_case() -> None:\n    assert 2 == 2\n",
        encoding="utf-8",
    )
    (repo / "tests" / "unit" / "test_q_cls.py").write_text(
        "import pytest\n\n@pytest.mark.quarantine\nclass TestFlaky:\n"
        "    def test_one(self) -> None:\n        assert True\n",
        encoding="utf-8",
    )
    (repo / "apps" / "web" / "e2e" / "flaky.spec.ts").write_text(
        'test("ui @quarantine", async () => {});\n', encoding="utf-8"
    )
    entries = [
        _q_entry(
            "tests/unit/test_q_fn.py::test_flaky_case",
            reason="Upstream SSE timing fix in progress",
        ),
        _q_entry("tests/unit/test_q_mod.py", owner="bob", ticket="#202"),
        _q_entry("tests/unit/test_q_cls.py::TestFlaky", owner="dave", ticket="ORCIA-303"),
        _q_entry("apps/web/e2e/flaky.spec.ts", owner="carol", ticket="ACTION_ITEM-9"),
    ]
    q_file.write_text(json.dumps({"schema_version": 1, "entries": entries}), encoding="utf-8")
    rc_ok, ok_lines = run_ratchet(
        repo, ratchet, strict=False, diff_text="", today=date(2026, 12, 11)
    )
    assert rc_ok == 0, "\n".join(ok_lines)

    expired_hits = check_test_quarantine(repo, quarantine_path=q_file, today=date(2027, 1, 1))
    assert len(expired_hits) == 4
    assert any("Expired quarantine entry" in h and "ORCIA-101" in h for h in expired_hits)

    bad_q = repo / "bad_q.json"
    bad_q.write_text("{bad", encoding="utf-8")
    _, errs_json = load_quarantine_registry(bad_q)
    assert errs_json and "Invalid quarantine registry JSON" in errs_json[0]

    bad_entries = [
        _q_entry("tests/unit/test_a.py::test_1", "TBD", "nope", "2026/12/31", reason="  "),
        _q_entry("tests/unit/test_a.py::test_1", "alice", "ORCIA-1", "2026-12-31"),
    ]
    bad_q.write_text(json.dumps({"schema_version": 1, "entries": bad_entries}), encoding="utf-8")
    _, errs_schema = load_quarantine_registry(bad_q, today=date(2026, 12, 11))
    for expected in (
        "placeholder owner",
        "Invalid ticket",
        "Invalid expires_on",
        "Optional 'reason'",
        "Duplicate quarantine entry",
    ):
        assert any(expected in e for e in errs_schema)
    orig_run_ratchet = run_ratchet
    monkeypatch.setattr(
        "scripts.lint_tests.run_ratchet",
        lambda _root, r_path, *, strict=True, quarantine_path=None: orig_run_ratchet(
            repo, r_path, strict=strict, diff_text="", quarantine_path=quarantine_path
        ),
    )
    assert lint_tests_main(["--ratchet-file", str(ratchet), "--quarantine-file", str(bad_q)]) == 1


@pytest.mark.story("AD17-09")
def test_quarantine_catches_unregistered_class_multiline_and_comment_skips(
    tmp_path: Path,
) -> None:
    """REQ-21: Unregistered class marks, multi-line/comment skips, and E2E :: bypasses fail."""
    repo, ratchet = _init_quarantine_repo(tmp_path)
    q_file = repo / "scripts" / "test_quarantine.json"

    (repo / "tests" / "unit" / "test_unreg.py").write_text(
        "from pytest import mark\n\n@mark.quarantine\ndef test_unreg() -> None:\n    assert True\n",
        encoding="utf-8",
    )
    (repo / "tests" / "unit" / "test_unreg_cls.py").write_text(
        "import pytest\n\n@pytest.mark.quarantine\nclass TestFlaky:\n"
        "    def test_inner(self) -> None:\n        assert True\n",
        encoding="utf-8",
    )
    (repo / "apps" / "web" / "e2e" / "multiline.spec.ts").write_text(
        'test.fixme(\n  "TODO(ORCIA-77) flaky websocket",\n  async () => {},\n);\n',
        encoding="utf-8",
    )
    (repo / "apps" / "web" / "e2e" / "comment_skip.spec.ts").write_text(
        '// TODO(ORCIA-77) flaky\ntest.skip("ws reconnect", async () => {});\n',
        encoding="utf-8",
    )
    (repo / "apps" / "web" / "e2e" / "masked.spec.ts").write_text(
        'test("single_test", async () => {});\ntest("other @quarantine", async () => {});\n',
        encoding="utf-8",
    )
    q_file.write_text(
        json.dumps(
            {"schema_version": 1, "entries": [_q_entry("apps/web/e2e/masked.spec.ts::single_test")]}
        ),
        encoding="utf-8",
    )

    rc_unreg, unreg_lines = run_ratchet(
        repo, ratchet, strict=False, diff_text="", today=date(2026, 12, 11)
    )
    assert rc_unreg == 1
    joined = "\n".join(unreg_lines)
    assert (
        "[quarantine] Unregistered test quarantine marker: tests/unit/test_unreg.py::test_unreg"
        in joined
    )
    assert (
        "[quarantine] Unregistered class quarantine marker: tests/unit/test_unreg_cls.py::TestFlaky"
        in joined
    )
    for e2e_rel in (
        "apps/web/e2e/multiline.spec.ts",
        "apps/web/e2e/comment_skip.spec.ts",
        "apps/web/e2e/masked.spec.ts",
    ):
        assert f"[quarantine] Unregistered Playwright quarantine/flake marker: {e2e_rel}" in joined


@pytest.mark.story("AD17-09")
def test_ci_reliability_summary_e2e_nightly_and_docs_contracts(tmp_path: Path) -> None:
    """REQ-22/REQ-23/OKR-4: Telemetry CLI handles shards/nightly/bad JSON and docs stay aligned."""
    e2e_dir = tmp_path / "e2e"
    e2e_dir.mkdir()
    shard1 = {
        "suites": [
            {
                "title": "01-day0.spec.ts",
                "specs": [
                    {"title": "boots cleanly", "tests": [{"status": "expected"}]},
                    {"title": "sidebar", "tests": [{"status": "flaky"}]},
                    {"title": "bad_tests_scalar", "tests": 42},
                ],
                "suites": [
                    {
                        "title": "nested",
                        "specs": [
                            {"title": "broken", "tests": [{"status": "unexpected"}]},
                            {"title": "later", "tests": [{"status": "skipped"}]},
                        ],
                        "suites": "scalar-not-list",
                    }
                ],
            },
            {"title": "02-scalar-specs.spec.ts", "specs": "scalar-not-list"},
        ]
    }
    (e2e_dir / "playwright-results-shard-1.json").write_text(json.dumps(shard1), encoding="utf-8")
    (e2e_dir / "playwright-results-shard-2.json").write_text("{corrupt", encoding="utf-8")
    (e2e_dir / "shot.png").write_bytes(b"png")
    e2e_out, merged_out, step_md = (
        tmp_path / "e2e-summary.json",
        tmp_path / "merged.json",
        tmp_path / "step_summary.md",
    )

    assert (
        reliability_main(
            [
                "e2e",
                "--input-dir",
                str(e2e_dir),
                "--output",
                str(e2e_out),
                "--merged-output",
                str(merged_out),
                "--github-step-summary",
                str(step_md),
            ]
        )
        == 0
    )
    e2e_data = json.loads(e2e_out.read_text("utf-8"))
    assert e2e_data["retries_policy"] == 0
    assert e2e_data["shards_found"] == 2 and e2e_data["shards_parsed"] == 1
    assert e2e_data["totals"] == {"total": 4, "passed": 1, "failed": 1, "flaky": 1, "skipped": 1}
    assert e2e_data["pass_rate_percent"] == 33.33 and e2e_data["flake_rate_percent"] == 33.33
    assert e2e_data["flaky_tests"] == [{"suite": "01-day0.spec.ts", "title": "sidebar"}]
    assert len(e2e_data["parse_errors"]) == 1
    assert json.loads(merged_out.read_text("utf-8"))["shards"] == 1
    assert "E2E Reliability Summary" in step_md.read_text("utf-8")

    nightly_dir = tmp_path / "nightly"
    nightly_dir.mkdir()
    (nightly_dir / "perf_benchmarks_report.json").write_text('{"p95_ms": 12.4}', encoding="utf-8")
    (nightly_dir / "mutmut-triage-apps-api.json").write_text(
        '{"tier1_survived": 2, "standard_survived": 1}', encoding="utf-8"
    )
    (nightly_dir / "l4b_live_eval_report.json").write_text('{"passed": true}', encoding="utf-8")
    (nightly_dir / "e2e-reliability-summary.json").write_text(e2e_out.read_text("utf-8"), "utf-8")
    (nightly_dir / "mutmut-triage-bad.json").write_text("[1, 2]", encoding="utf-8")
    nightly_out = tmp_path / "nightly-summary.json"
    assert (
        reliability_main(
            [
                "nightly",
                "--input-dir",
                str(nightly_dir),
                "--output",
                str(nightly_out),
                "--github-step-summary",
                str(step_md),
            ]
        )
        == 0
    )
    nightly_data = json.loads(nightly_out.read_text("utf-8"))
    assert nightly_data["mutmut_tier1_survivors_total"] == 2
    assert len(nightly_data["parse_errors"]) == 1
    assert "Nightly Reliability & Triage Summary" in step_md.read_text("utf-8")

    e2e_wf = yaml.safe_load((REPO_ROOT / ".github" / "workflows" / "e2e.yml").read_text("utf-8"))
    shard_run = next(
        s["run"]
        for s in e2e_wf["jobs"]["playwright-e2e-sharded"]["steps"]
        if "playwright test" in s.get("run", "")
    )
    assert "--retries=0" in shard_run
    merge_run = "\n".join(s.get("run", "") for s in e2e_wf["jobs"]["e2e-merge-and-check"]["steps"])
    assert "scripts/ci_reliability_summary.py e2e" in merge_run

    strategy = (REPO_ROOT / "docs" / "testing-strategy.md").read_text("utf-8")
    for tok in (
        "### 4.6 Flake Quarantine Protocol",
        "### 4.7 Test Data Strategy & Golden Dataset Hygiene",
        "scripts/test_quarantine.json",
        "tests/evals/golden/*.jsonl",
        "PII & Canary Secret Hygiene",
        "| `quarantine`",
    ):
        assert tok in strategy
    assert "biject" not in strategy.lower()

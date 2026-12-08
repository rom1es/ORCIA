"""Hermetic unit tests for Lot 2b TLR mutmut table, triage fallback, and scout-pack resolution."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from scripts import check_implementation_docs, generate_story_tlr

_AD17 = (
    "### AD-17 Test Delta\n"
    "| AD-17 Layer | Status | Target File(s) | Invariant |\n"
    "| :--- | :--- | :--- | :--- |\n"
    "| **L1a — Python Unit** | Create | `tests/unit/tooling/test_tlr_mutmut_and_triage.py` "
    "| Unit |\n"
    "| **L1b — TS / Vitest** | N/A | — | N/A: Python tooling |\n"
    "| **L2 — PG18 / Redis / S3** | N/A | — | N/A: No DB |\n"
    "| **L3 — Contract & Conformance** | N/A | — | N/A: No schema |\n"
    "| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: No LLM |\n"
    "| **Security / Red-Team** | N/A | — | N/A: No auth |\n"
    "| **L5 — Playwright E2E** | N/A | — | N/A: No UI |\n"
)


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _seed_repo(
    tmp_path: Path, *, status_line: str | None = "built", triage_section: str = ""
) -> dict[str, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "tlr@orcia.local")
    _git(repo, "config", "user.name", "TLR Test")
    (repo / "AGENTS.md").write_text("# ORCIA\n", encoding="utf-8")
    (repo / "scripts").mkdir()
    (repo / "scripts" / "tool.py").write_text("x = 1\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "baseline")
    base_rev = _git(repo, "rev-parse", "HEAD")

    (repo / "scripts" / "tool.py").write_text("x = 2\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "feat: update tool")

    plan_path = repo / "docs" / "implementation-artifacts" / "tickets" / "story-orc-03-plan.md"
    plan_path.parent.mkdir(parents=True)
    status_row = f"status: {status_line}\n" if status_line is not None else ""
    triage_block = f"## Review Triage Log\n{triage_section}\n\n" if triage_section else ""
    plan_path.write_text(
        f"---\ntitle: 'ORC-03 Hardening'\ntype: feature\nticket: 'orc-03'\ncreated: '2026-12-08'\n"
        f"{status_row}baseline_revision: '{base_rev}'\nroute: full\nrisk: medium\n"
        f"lenses_ran: [verification-gap]\nreview_loop_iteration: 1\n---\n\n"
        "<frozen-after-approval>\n## Intent\n**Problem:** Gap.\n**Approach:** Fix.\n"
        "</frozen-after-approval>\n\n"
        "## Tasks & Acceptance\n- [x] `scripts/tool.py` -- harden -- tooling\n\n"
        f"{triage_block}## Verification\n\n{_AD17}\n",
        encoding="utf-8",
    )

    ac_dir = repo / ".agent_check"
    ac_dir.mkdir(parents=True)
    (ac_dir / "scout_pack.md").write_text("### Default Scout\n- default target\n", encoding="utf-8")
    verdict = {
        "schema_version": 1,
        "profile": "pre-merge",
        "passed": True,
        "worker_claim_contradicted": False,
        "checks": [],
    }
    (ac_dir / "gate_verdict.json").write_text(json.dumps(verdict), encoding="utf-8")
    return {"repo": repo, "plan": plan_path, "ac": ac_dir}


def _row(pkg: str, om: str, killed: int, survived: int, score: float) -> dict[str, object]:
    return {
        "package": pkg,
        "only_mutate": [om],
        "killed": killed,
        "survived": survived,
        "suspicious": 0,
        "score_percent": score,
        "passed": True,
    }


def test_mutmut_batch_table_triage_fallback_story_scout_and_default_status(tmp_path: Path) -> None:
    paths = _seed_repo(tmp_path, status_line=None, triage_section="")
    repo, tmp_dir = paths["repo"], paths["ac"] / "tmp"
    tmp_dir.mkdir(parents=True)

    (tmp_dir / "scout_pack-orc-03.md").write_text(
        "### Story Scout ORC-03\n- story scoped\n", encoding="utf-8"
    )
    triage = {
        "findings": [
            {
                "severity": "high",
                "action": "fixed",
                "location": "scripts/tool.py:12",
                "summary": "Closed edge case",
            },
            "Manual follow-up verified",
        ]
    }
    (tmp_dir / "triage-orc-03.json").write_text(json.dumps(triage), encoding="utf-8")
    mutmut_payload = {
        "schema_version": 1,
        "story_id": "orc-03",
        "passed": True,
        "totals": {
            "targets": 2,
            "killed": 18,
            "survived": 2,
            "suspicious": 0,
            "score_percent": 90.0,
        },
        "results": [
            _row("packages/orcia-core", "src/a.py", 10, 1, 90.91),
            _row("apps/api", "src/b.py", 8, 1, 88.89),
        ],
    }
    mutmut_path = tmp_dir / "mutmut-results-orc-03.json"
    mutmut_path.write_text(json.dumps(mutmut_payload), encoding="utf-8")

    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(paths["plan"]),
            "--story",
            "orc-03",
            "--mutmut-results",
            str(mutmut_path),
            "--date",
            "2026-12-08",
            "--sync-index",
        ]
    )
    assert rc == 0

    reports_dir = repo / "docs" / "implementation-artifacts" / "tech-lead-reports"
    tlr_files = [p for p in reports_dir.glob("*.md") if p.name != "README.md"]
    assert len(tlr_files) == 1
    content = tlr_files[0].read_text(encoding="utf-8")
    assert "status: built" in content
    assert "Story Scout ORC-03" in content
    assert "Default Scout" not in content
    assert (
        "- **Mutation Testing (`mutmut`)**: `PASS` (2 target(s), score `90.00%`, "
        "killed=`18`, survived=`2`, suspicious=`0`)" in content
    )
    assert "| `packages/orcia-core` | `src/a.py` | 10 | 1 | 0 | 90.91% | `PASS` |" in content
    assert "| `apps/api` | `src/b.py` | 8 | 1 | 0 | 88.89% | `PASS` |" in content
    assert "- [high] [fixed] `scripts/tool.py:12` — Closed edge case" in content
    assert "- Manual follow-up verified" in content
    assert check_implementation_docs.check_docs(reports_dir, legacy_path=None) == 0


def test_plan_triage_precedence_explicit_scout_override_and_single_run_mutmut(
    tmp_path: Path,
) -> None:
    paths = _seed_repo(
        tmp_path,
        status_line="built",
        triage_section="- `verification-gap`: 0 high, kept from plan.",
    )
    repo, tmp_dir = paths["repo"], paths["ac"] / "tmp"
    tmp_dir.mkdir(parents=True)

    (tmp_dir / "scout_pack-orc-03.md").write_text("### Story Scout\n- auto\n", encoding="utf-8")
    override_scout = paths["ac"] / "custom_scout.md"
    override_scout.write_text("### Explicit Override Scout\n- explicit\n", encoding="utf-8")
    (tmp_dir / "triage-orc-03.json").write_text(
        json.dumps([{"severity": "low", "action": "ignored", "summary": "Fallback"}]),
        encoding="utf-8",
    )

    single_mutmut = tmp_dir / "single-survivors.json"
    single_data = _row("packages/orcia-core", "src/c.py", 5, 0, 100.0) | {"survivors": []}
    single_mutmut.write_text(json.dumps(single_data), encoding="utf-8")
    out_file = (
        repo
        / "docs"
        / "implementation-artifacts"
        / "tech-lead-reports"
        / "2026-12-08-orc-03-tech-lead-report.md"
    )
    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(repo),
            "--plan",
            str(paths["plan"]),
            "--story",
            "orc-03",
            "--scout-pack",
            str(override_scout),
            "--mutmut-results",
            str(single_mutmut),
            "--date",
            "2026-12-08",
            "--out",
            str(out_file),
        ]
    )
    assert rc == 0
    content = out_file.read_text(encoding="utf-8")
    assert "Explicit Override Scout" in content
    assert "Story Scout" not in content
    assert "kept from plan." in content
    assert "Fallback" not in content
    assert "| `packages/orcia-core` | `src/c.py` | 5 | 0 | 0 | 100.00% | `PASS` |" in content


@pytest.mark.parametrize("payload", [None, "{not-json", '{"bad": 1}'])
def test_mutmut_results_fails_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], payload: str | None
) -> None:
    paths = _seed_repo(tmp_path)
    mutmut_path = paths["ac"] / "bad_mutmut.json"
    if payload is not None:
        mutmut_path.write_text(payload, encoding="utf-8")

    rc = generate_story_tlr.main(
        [
            "--repo-root",
            str(paths["repo"]),
            "--plan",
            str(paths["plan"]),
            "--mutmut-results",
            str(mutmut_path),
        ]
    )
    assert rc == 1
    assert "mutmut" in capsys.readouterr().err.lower()


def _run_tlr(paths: dict[str, Path], *extra: str) -> int:
    return generate_story_tlr.main(
        ["--repo-root", str(paths["repo"]), "--plan", str(paths["plan"]), *extra]
    )


def test_explicit_triage_json_override_and_whitespace_fallback(tmp_path: Path) -> None:
    paths = _seed_repo(tmp_path, status_line="built", triage_section="")
    repo, tmp_dir = paths["repo"], paths["ac"] / "tmp"
    tmp_dir.mkdir(parents=True)
    (tmp_dir / "triage-orc-03.json").write_text(
        json.dumps([{"severity": "low", "action": "ignored", "summary": "Auto triage"}]),
        encoding="utf-8",
    )
    custom_triage = paths["ac"] / "custom_triage.json"
    findings = [
        {
            "severity": "   ",
            "level": "warn",
            "action": "triaged",
            "location": "scripts/tool.py",
            "line": 7,
            "summary": "Whitespace falls back to level",
        },
        {"severity": "   ", "action": "noted", "summary": "Whitespace falls back to info"},
    ]
    custom_triage.write_text(json.dumps({"findings": findings}), encoding="utf-8")
    out_file = repo / "docs/implementation-artifacts/tech-lead-reports/2026-12-08-orc-03-tlr.md"
    args = ("--story", "orc-03", "--triage-json", str(custom_triage), "--date", "2026-12-08")
    assert _run_tlr(paths, *args, "--out", str(out_file)) == 0
    content = out_file.read_text(encoding="utf-8")
    assert "Auto triage" not in content
    assert "- [warn] [triaged] `scripts/tool.py:7` — Whitespace falls back to level" in content
    assert "- [info] [noted] Whitespace falls back to info" in content


def test_missing_triage_json_fails_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    paths = _seed_repo(tmp_path)
    assert _run_tlr(paths, "--triage-json", str(paths["ac"] / "nonexistent_triage.json")) == 1
    assert "triage" in capsys.readouterr().err.lower()


def test_uppercase_story_auto_resolves_lowercase_triage_json(tmp_path: Path) -> None:
    paths = _seed_repo(tmp_path, status_line="built", triage_section="")
    repo, tmp_dir = paths["repo"], paths["ac"] / "tmp"
    tmp_dir.mkdir(parents=True)
    (tmp_dir / "triage-orc-03.json").write_text(
        json.dumps([{"severity": "medium", "action": "fixed", "summary": "Kebab triage loaded"}]),
        encoding="utf-8",
    )
    out_file = repo / "docs/implementation-artifacts/tech-lead-reports/2026-12-08-orc-03-up.md"
    assert _run_tlr(paths, "--story", "ORC-03", "--date", "2026-12-08", "--out", str(out_file)) == 0
    assert "- [medium] [fixed] Kebab triage loaded" in out_file.read_text(encoding="utf-8")

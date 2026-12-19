"""Hermetic unit tests for `scripts/generate_story_tlr.py` (0-token TLR generator)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from scripts.tlr_generator_lib import derive_tlr_filename

from scripts import check_implementation_docs, generate_story_tlr, generate_tlr_index

_FULL_AD17_TABLE = (
    "### AD-17 Test Delta\n"
    "| AD-17 Layer | Status (`Extend | Create | Consolidate/Delete | N/A`) "
    "| Target File(s) / Matrix | Locked Invariant / `N/A` Justification |\n"
    "| :--- | :--- | :--- | :--- |\n"
    "| **L1a — Python Unit** | Extend | `tests/unit/test_auth.py` | PKCE state validation |\n"
    "| **L1b — TS / Vitest** | N/A | — | N/A: backend-only change |\n"
    "| **L2 — PG18 / Redis / S3** | Extend "
    "| `tests/integration/test_auth_pg18.py` | `SharedIntegrationTopology` |\n"
    "| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI change |\n"
    "| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no LLM eval change |\n"
    "| **Security / Red-Team** | Extend "
    "| `tests/security/test_auth_matrix.py` | Single canonical matrix |\n"
    "| **L5 — Playwright E2E** | N/A | — | N/A: not required by story ACs |\n"
)


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True
    )
    return proc.stdout.strip()


def _seed_story_repo(tmp_path: Path, *, ad17_table: str = _FULL_AD17_TABLE) -> dict[str, Path]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "tlr@orcia.local")
    _git(repo, "config", "user.name", "TLR Test")
    (repo / "AGENTS.md").write_text("# ORCIA\n", encoding="utf-8")
    (repo / "packages" / "orcia-core").mkdir(parents=True)
    (repo / "packages" / "orcia-core" / "auth.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "tests" / "unit" / "test_auth.py").write_text(
        "def test_ok():\n    assert True\n", encoding="utf-8"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "baseline")
    base_rev = _git(repo, "rev-parse", "HEAD")

    (repo / "packages" / "orcia-core" / "auth.py").write_text("x = 2\ny = 3\n", encoding="utf-8")
    (repo / "apps" / "api" / "routers").mkdir(parents=True)
    (repo / "apps" / "api" / "routers" / "auth.py").write_text("route = 1\n", encoding="utf-8")
    (repo / "tests" / "unit" / "test_auth_new.py").write_text(
        "def test_pkce():\n    assert True\n", encoding="utf-8"
    )
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "feat: pkce flow")

    epic_dir = repo / "docs" / "implementation-artifacts" / "tickets" / "epic-35-iam"
    t_dir = epic_dir / "tickets"
    t_dir.mkdir(parents=True)
    (epic_dir / "epic-35-iam.md").write_text("---\nid: 35\n---\n# Epic 35\n", encoding="utf-8")
    (t_dir / "tickets.toml").write_text(
        '[[entry]]\nid = 1\ntype = "story"\ntitle = "OIDC PKCE Hardening"\n'
        'description = "Enforce S256 PKCE verifier | strict state check"\n'
        'verify = "PKCE verifier rejects plain downgrade"\n'
        'covers = ["CAP-101", "FR-35-1"]\nrisk = "high"\n',
        encoding="utf-8",
    )
    plan_path = t_dir / "story-1-oidc-pkce-plan.md"
    plan_path.write_text(
        f"---\ntitle: 'OIDC PKCE Hardening'\ntype: feature\nticket: '1'\n"
        f"created: '2026-12-05'\nstatus: built\nbaseline_revision: '{base_rev}'\n"
        f"route: full\nrisk: high\nlenses_ran: [arch-orcia, verification-gap]\n"
        f"review_loop_iteration: 1\n---\n\n"
        "<frozen-after-approval>\n"
        "## Intent\n**Traces:** CAP-101\n**Problem:** Missing PKCE.\n"
        "**Approach:** Enforce S256.\n\n"
        "## Boundaries & Constraints\n**Always:** S256 only.\n**Never:** Allow plain.\n\n"
        "## I/O & Edge-Case Matrix\n| ID | Scenario | Input | Output | Err |\n"
        "| :--- | :--- | :--- | :--- | :--- |\n| REQ-1 | Valid | S256 | 200 | None |\n"
        "</frozen-after-approval>\n\n"
        "## Tasks & Acceptance\n**Execution:**\n"
        "- [x] `infra/migrations/0001_pkce.py` -- add pkce col -- persistence\n"
        "- [x] `packages/orcia-core/auth.py` -- verify S256 -- core invariant\n"
        "- [x] `apps/api/routers/auth.py` -- bind callback -- API wiring\n"
        "- [x] `apps/web/src/routes/login.tsx` -- send challenge -- UI flow\n"
        "**Acceptance Criteria:**\n- REQ-1: System rejects plain method.\n\n"
        "## Plan Change Log\n- Loop 1: tightened verifier length.\n\n"
        "## Review Triage Log\n- `arch-orcia`: 0 high, 1 low fixed.\n\n"
        "## Verification\n\n"
        f"{ad17_table}\n\n"
        "**Commands:**\n- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge`\n",
        encoding="utf-8",
    )

    ac_dir = repo / ".agent_check"
    ac_dir.mkdir(parents=True)
    (ac_dir / "scout_pack.md").write_text(
        "### GitNexus Impact\n- `verify_pkce`: LOW risk\n", encoding="utf-8"
    )
    verdict_path = ac_dir / "gate_verdict.json"
    checks = [
        {"name": n, "command": c, "exit_code": 0, "passed": True, "duration_s": d, "excerpt": e}
        for n, c, d, e in (
            ("diff-cover", ["python", "-m", "diff_cover"], 1.25, "Coverage: 92%"),
            ("ruff-check", ["ruff", "check", "."], 0.4, ""),
            ("lint-tests", ["python", "scripts/lint_tests.py"], 0.3, ""),
        )
    ]
    verdict = {
        "schema_version": 1,
        "profile": "pre-merge",
        "passed": True,
        "worker_claim_passed": True,
        "worker_claim_contradicted": False,
        "checks": checks,
    }
    verdict_path.write_text(json.dumps(verdict), encoding="utf-8")
    token_path = ac_dir / "token_report.json"
    token_payload = {
        "conversations_matched": 2,
        "matched_conv_ids": ["conv-root-1", "conv-sub-2"],
        "total_input_tokens": 120000,
        "test_related_input_tokens": 30000,
        "cache_hit_rate": 0.85,
        "duplicate_read_rate": 0.05,
        "r_read_02_full_read_count": 0,
        "model_breakdown": {
            "flash": {
                "turns": 4,
                "total_input_tokens": 120000,
                "cache_hit_rate": 0.85,
                "output_tokens": 2000,
            }
        },
        "activity_breakdown": {"write_src": {"turns": 2, "input_tokens": 60000}},
    }
    token_path.write_text(json.dumps(token_payload), encoding="utf-8")
    rules_path = ac_dir / "rules_bytes.json"
    rules_path.write_text(
        json.dumps({"agents_md_bytes": 3394, "always_on_total_bytes": 4010}), encoding="utf-8"
    )
    return {
        "repo": repo,
        "epic_dir": epic_dir,
        "plan": plan_path,
        "verdict": verdict_path,
        "token": token_path,
        "rules": rules_path,
    }


def test_generate_story_tlr_happy_path_ticket_dir_and_downstream_compat(tmp_path: Path) -> None:
    paths = _seed_story_repo(tmp_path)
    repo = paths["repo"]
    reports_dir = repo / "docs" / "implementation-artifacts" / "tech-lead-reports"

    args = ["--repo-root", str(repo), "--ticket-dir", str(paths["epic_dir"]), "--ref", "35.1"]
    args += ["--date", "2026-12-05", "--domain", "IAM | Security (feature)", "--sync-index"]
    rc = generate_story_tlr.main(args)
    assert rc == 0

    expected_tlr = reports_dir / "2026-12-05-story-35-1-oidc-pkce-hardening-tech-lead-report.md"
    assert expected_tlr.is_file()
    content = expected_tlr.read_text(encoding="utf-8")
    assert "CAP-101" in content and "pnpm site:check" in content
    assert "Tier-1 (`high`)" in content
    assert "infra/migrations/0001_pkce.py" in content
    assert "packages/orcia-core/auth.py" in content
    assert "apps/api/routers/auth.py" in content
    assert "apps/web/src/routes/login.tsx" in content
    assert "Coverage: 92%" in content or "92%" in content
    assert "120,000" in content and "conv-root-1" in content
    assert "3394 B" in content
    assert "Loop 1: tightened verifier length." in content

    # Must pass check_implementation_docs & generate_tlr_index roundtrip
    assert check_implementation_docs.check_docs(reports_dir, legacy_path=None) == 0
    entries = generate_tlr_index.collect_entries(reports_dir, legacy_path=None)
    assert len(entries) == 1
    assert entries[0].date == "2026-12-05"
    assert entries[0].story == "35.1"
    assert entries[0].domain == "IAM / Security (feature)"
    assert len(entries[0].summary) <= 200
    assert "|" not in entries[0].summary

    # --check exits 0 when unchanged, 1 on drift or missing output
    check_args = _main_args(
        repo,
        paths["plan"],
        "--date",
        "2026-12-05",
        "--domain",
        "IAM | Security (feature)",
        "--out",
        str(expected_tlr),
        "--check",
    )
    assert generate_story_tlr.main(check_args) == 0
    expected_tlr.write_text(content + "\n<!-- drift -->\n", encoding="utf-8")
    assert generate_story_tlr.main(check_args) == 1


def _main_args(repo: Path, plan: Path, *extra: str) -> list[str]:
    return ["--repo-root", str(repo), "--plan", str(plan), *extra]


@pytest.mark.parametrize(
    ("mutation", "expected_msg"),
    [
        ("missing_plan", "Missing plan file"),
        ("no_vcs", "NO_VCS"),
        ("incomplete_ad17", "missing layers: L4"),
        ("missing_verdict", "Missing pre-merge gate verdict"),
        ("wrong_profile", "must be 'pre-merge'"),
        ("failed_verdict", "passed != true"),
        ("contradicted", "worker_claim_contradicted == true"),
    ],
)
def test_generate_story_tlr_fails_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], mutation: str, expected_msg: str
) -> None:
    paths = _seed_story_repo(tmp_path)
    repo = paths["repo"]
    plan_path = paths["plan"]

    if mutation == "missing_plan":
        plan_path = repo / "missing-plan.md"
    elif mutation == "no_vcs":
        txt = plan_path.read_text(encoding="utf-8")
        lines = [
            "baseline_revision: NO_VCS" if ln.startswith("baseline_revision:") else ln
            for ln in txt.splitlines()
        ]
        plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif mutation == "incomplete_ad17":
        txt = plan_path.read_text(encoding="utf-8")
        lines = [ln for ln in txt.splitlines() if "L4 — Cognitive Evals" not in ln]
        plan_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    elif mutation == "missing_verdict":
        paths["verdict"].unlink()
    else:
        v = json.loads(paths["verdict"].read_text(encoding="utf-8"))
        if mutation == "wrong_profile":
            v["profile"] = "post-worker"
        elif mutation == "failed_verdict":
            v["passed"] = False
        elif mutation == "contradicted":
            v["worker_claim_contradicted"] = True
        paths["verdict"].write_text(json.dumps(v), encoding="utf-8")

    rc = generate_story_tlr.main(["--repo-root", str(repo), "--plan", str(plan_path)])
    assert rc == 1
    assert expected_msg in capsys.readouterr().err


def test_generate_story_tlr_allow_partial_and_missing_token_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    paths = _seed_story_repo(tmp_path)
    repo = paths["repo"]
    paths["verdict"].unlink()
    paths["token"].unlink()
    out_file = (
        repo
        / "docs"
        / "implementation-artifacts"
        / "tech-lead-reports"
        / "2026-12-05-partial-tech-lead-report.md"
    )

    rc = generate_story_tlr.main(
        _main_args(
            repo,
            paths["plan"],
            "--base-rev",
            "NO_VCS",
            "--date",
            "2026-12-05",
            "--out",
            str(out_file),
            "--allow-partial",
            "--sync-index",
        )
    )
    assert rc == 0
    rendered = out_file.read_text(encoding="utf-8")
    assert "ORCIA_TRANSCRIPTS_DIR unset" in rendered
    assert check_implementation_docs.check_docs(out_file.parent, legacy_path=None) == 0


def test_derive_tlr_filename_story_vs_backlog() -> None:
    s_args = {"date": "2026-12-05", "story_ref": "35.1", "title": "OIDC PKCE"}
    assert (
        derive_tlr_filename(**s_args, plan_stem="story-1-oidc-pkce-plan")
        == "2026-12-05-story-35-1-oidc-pkce-tech-lead-report.md"
    )
    b_args = {"date": "2026-12-05", "story_ref": "", "title": "Fix Cache Bug"}
    assert (
        derive_tlr_filename(**b_args, plan_stem="bug-fix-cache-bug-plan")
        == "2026-12-05-fix-cache-bug-tech-lead-report.md"
    )
    dedup_cases = [
        (
            "2026-12-10",
            "story-guardrails-search",
            "Guardrails Search",
            "2026-12-10-story-guardrails-search-tech-lead-report.md",
        ),
        (
            "2026-12-10",
            "story-guardrails-search",
            "Guardrails Search: Archive Exclusions",
            "2026-12-10-story-guardrails-search-archive-exclusions-tech-lead-report.md",
        ),
        (
            "2026-12-08",
            "orc-03",
            "ORC-03: Harden Tooling",
            "2026-12-08-story-orc-03-harden-tooling-tech-lead-report.md",
        ),
        (
            "2026-12-05",
            "story-35-1",
            "Story 35.1: OIDC PKCE",
            "2026-12-05-story-35-1-oidc-pkce-tech-lead-report.md",
        ),
    ]
    for date, story_ref, title, expected in dedup_cases:
        stem = f"story-{story_ref.removeprefix('story-')}-plan"
        got = derive_tlr_filename(date=date, story_ref=story_ref, title=title, plan_stem=stem)
        assert got == expected


def test_recalibrated_multilot_demotion_pragma_weighted_and_head_rev(tmp_path: Path) -> None:
    paths = _seed_story_repo(tmp_path)
    repo = paths["repo"]
    base_rev = _git(repo, "rev-parse", "HEAD~1")
    feat_rev = _git(repo, "rev-parse", "HEAD")
    # Extra commit after feat_rev that --head-rev=feat_rev must exclude.
    (repo / "packages" / "orcia-core" / "extra.py").write_text("z = 9\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "chore: later commit")

    plan_txt = paths["plan"].read_text(encoding="utf-8")
    multi_lot = "**Execution (2-Lot Sequential Plan):**\n\n### Lot 1a — Core\n### Lot 1b — API"
    paths["plan"].write_text(plan_txt.replace("**Execution:**", multi_lot), encoding="utf-8")
    (repo / ".agent_check" / "scout_pack.md").write_text(
        "# Deterministic Scout Pack\n## 1. Symbols\n### GitNexus Impact\n"
        "```markdown\n# keep inside fence\n```\n",
        encoding="utf-8",
    )
    token_data = json.loads(paths["token"].read_text(encoding="utf-8"))
    token_data["weighted_cost_units"] = 123456.78
    token_data["weighted_cost_by_tier"] = {"flash": 60000.0, "pro": 63456.78}
    token_data["model_breakdown"]["flash"]["weighted_cost_units"] = 60000.0
    token_data["model_breakdown"]["flash"]["cost_share_pct"] = 48.6
    paths["token"].write_text(json.dumps(token_data), encoding="utf-8")

    out_file = repo / "docs" / "implementation-artifacts" / "tech-lead-reports" / "recal-tlr.md"
    rc = generate_story_tlr.main(
        _main_args(
            repo,
            paths["plan"],
            "--base-rev",
            base_rev,
            "--head-rev",
            feat_rev,
            "--date",
            "2026-12-05",
            "--out",
            str(out_file),
        )
    )
    assert rc == 0
    rendered = out_file.read_text(encoding="utf-8")
    assert f'baseline_commit: "{base_rev}" # pragma: allowlist secret' in rendered
    assert "#### Deterministic Scout Pack" in rendered
    assert "#### 1. Symbols" in rendered
    assert "##### GitNexus Impact" in rendered
    assert "\n# keep inside fence\n" in rendered
    assert "## 2. Implementation Plan" in rendered
    assert rendered.split("### 2.2")[1].split("### 2.3")[0].count("- [x]") == 1
    assert rendered.split("### 2.3")[1].split("### 2.4")[0].count("- [x]") == 1
    assert "123,456.78` units / `51.4%`" in rendered
    assert "packages/orcia-core/extra.py" not in rendered


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("docs/implementation-artifacts/bmad/backlog/story-4-foo-plan.md", "story-4-foo"),
        ("C:\\repo\\story-4-foo-plan.MD", "story-4-foo"),
        ("story-4-foo-plan", "story-4-foo"),
        (".", ""),
        ("..", ""),
        ("", ""),
        (None, ""),
    ],
)
def test_sanitize_story_slug_variants(raw: str | None, expected: str) -> None:
    from scripts.tlr_generator_lib import sanitize_story_slug

    assert sanitize_story_slug(raw) == expected


def test_generate_story_tlr_sanitizes_story_path_and_distinguishes_zero_matches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    paths = _seed_story_repo(tmp_path)
    repo = paths["repo"]
    fake_home = tmp_path / "home"
    brain_dir = fake_home / ".gemini" / "antigravity" / "brain"
    conv_id = "99999999-aaaa-bbbb-cccc-dddddddddddd"
    tfile = brain_dir / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    tfile.parent.mkdir(parents=True, exist_ok=True)
    tfile.write_text(
        json.dumps(
            {
                "type": "PLANNER_RESPONSE",
                "model": "gemini-helium-high",
                "input_tokens": 500,
                "cache_read_tokens": 100,
                "output_tokens": 50,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)
    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    monkeypatch.setattr(Path, "home", lambda: fake_home)

    plan_txt = paths["plan"].read_text(encoding="utf-8")
    paths["plan"].write_text(
        plan_txt.replace("risk: high\n", f"risk: high\nplan_conv_id: '{conv_id}'\n"),
        encoding="utf-8",
    )
    paths["token"].unlink()
    rc = generate_story_tlr.main(
        _main_args(
            repo,
            paths["plan"],
            "--story",
            "docs/bmad/backlog/story-4-foo-plan.md",
            "--date",
            "2026-12-19",
        )
    )
    assert rc == 0
    tlr_dir = repo / "docs" / "implementation-artifacts" / "tech-lead-reports"
    tlr_files = list(tlr_dir.glob("*-tech-lead-report.md"))
    assert len(tlr_files) == 1
    assert "docs" not in tlr_files[0].name
    assert "story-4-foo" in tlr_files[0].name
    rendered = tlr_files[0].read_text(encoding="utf-8")
    assert conv_id in rendered
    assert "0 conversations matched" not in rendered

    # Missing conv ID in brain produces "0 conversations matched" via auto-collection (not unset)
    paths["plan"].write_text(
        plan_txt.replace("risk: high\n", "risk: high\nplan_conv_id: 'missing-conv-000'\n"),
        encoding="utf-8",
    )
    paths["token"].unlink(missing_ok=True)
    out_zero = tlr_dir / "zero-matches-tech-lead-report.md"
    assert (
        generate_story_tlr.main(
            _main_args(repo, paths["plan"], "--story", "..", "--out", str(out_zero))
        )
        == 0
    )
    zero_md = out_zero.read_text(encoding="utf-8")
    assert "0 conversations matched" in zero_md
    assert "ORCIA_TRANSCRIPTS_DIR unset" not in zero_md
    assert 'story: "35.1"' in zero_md

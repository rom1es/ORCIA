"""Hygiene guard verifying the public OSS repository tree stays free of internal artifacts."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]

PURGED_PATHS = (
    "docs/implementation-artifacts",
    "docs/planning-artifacts",
    "docs/agent-playbooks",
    "_bmad",
    ".bmad-archive",
    ".agents",
    "specs",
    "eng_guardrails",
    "skills-lock.json",
    "scripts/agent_check.py",
    "scripts/check_implementation_docs.py",
    "scripts/generate_tlr_index.py",
    "scripts/tlr_index_legacy.json",
)

REQUIRED_OSS_FILES = (
    "LICENSE",
    "NOTICE",
    "THIRD_PARTY_LICENSES",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "CODE_OF_CONDUCT.md",
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/ISSUE_TEMPLATE/bug_report.md",
    ".github/ISSUE_TEMPLATE/feature_request.md",
)


def test_internal_process_artifacts_and_shims_are_purged() -> None:
    present = [rel for rel in PURGED_PATHS if (REPO_ROOT / rel).exists()]
    assert present == [], f"Purged internal paths still exist: {present}"


def test_required_oss_community_files_are_present() -> None:
    missing = [rel for rel in REQUIRED_OSS_FILES if not (REPO_ROOT / rel).is_file()]
    assert missing == [], f"Missing required OSS community files: {missing}"


def test_manifests_and_lockfile_exclude_eng_guardrails() -> None:
    for rel in ("pyproject.toml", "uv.lock"):
        content = (REPO_ROOT / rel).read_text(encoding="utf-8")
        assert "eng-guardrails" not in content, f"Unexpected eng-guardrails reference in {rel}"
        assert "eng_guardrails" not in content, f"Unexpected eng_guardrails reference in {rel}"

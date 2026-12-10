"""Hygiene guard verifying superseded E2E campaign binaries/dumps stay purged."""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
CAMPAIGNS_ROOT = REPO_ROOT / "docs" / "implementation-artifacts" / "archive-v6"
PURGED_CAMPAIGNS = (
    "e2e-campaign-epic-21",
    "e2e-campaign-epic-22",
    "e2e-campaign-epic-23",
    "e2e-campaign-epic-24",
)


def test_e2e_campaign_screenshots_and_manifests_are_purged() -> None:
    retained_reports = 0
    for folder in PURGED_CAMPAIGNS:
        campaign_dir = CAMPAIGNS_ROOT / folder
        assert campaign_dir.is_dir(), f"Missing campaign folder: {campaign_dir}"
        assert not (campaign_dir / "screenshots").exists(), f"Unexpected screenshots/ in {folder}"
        assert list(campaign_dir.rglob("*.png")) == [], f"Unexpected PNG files in {folder}"
        assert not (campaign_dir / "manifest.jsonl").exists(), (
            f"Unexpected manifest.jsonl in {folder}"
        )
        md_reports = sorted(p.name for p in campaign_dir.glob("*.md"))
        assert len(md_reports) == 4, f"Expected 4 audit .md reports in {folder}, got {md_reports}"
        retained_reports += len(md_reports)
    assert retained_reports == 16


def test_obsolete_playwright_results_purged_across_archived_campaigns() -> None:
    assert CAMPAIGNS_ROOT.is_dir(), f"Missing archive-v6 root: {CAMPAIGNS_ROOT}"
    assert list(CAMPAIGNS_ROOT.rglob("playwright-results.json")) == [], (
        "Unexpected playwright-results.json under archive-v6/"
    )
    live_artifacts_root = REPO_ROOT / "docs" / "implementation-artifacts"
    for folder in PURGED_CAMPAIGNS:
        assert not (CAMPAIGNS_ROOT / folder / "playwright-results.json").exists(), (
            f"Unexpected playwright-results.json in {folder}"
        )
        assert not (live_artifacts_root / folder).exists(), (
            f"Archived campaign folder still present under live artifacts: {folder}"
        )

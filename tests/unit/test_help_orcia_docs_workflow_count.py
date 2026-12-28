"""Unit tests ensuring help workflow counts public architecture ADRs cleanly."""

from __future__ import annotations

from pathlib import Path

import pytest

from orcia_core.orchestration.help_generator_and_validator import (
    HelpGenerationAndHotAttachmentService,
)


@pytest.mark.asyncio
async def test_help_workflow_counts_public_adrs_and_ignores_private_reports(
    tmp_path: Path,
) -> None:
    """Count public ADRs under `docs/architecture/adr/` and ignore `tech-lead-reports/`."""
    adr_dir = tmp_path / "docs" / "architecture" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "archive").mkdir()

    (adr_dir / "AD-01-alpha.md").write_text("# AD-01\n", encoding="utf-8")
    (adr_dir / "ADR-beta.md").write_text("# ADR Beta\n", encoding="utf-8")
    (adr_dir / "00-spine-context.md").write_text("# Context\n", encoding="utf-8")
    (adr_dir / "README.md").write_text("# Index\n", encoding="utf-8")
    (adr_dir / "_draft-adr.md").write_text("# Draft\n", encoding="utf-8")
    (adr_dir / "archive" / "old-adr.md").write_text("# Archived\n", encoding="utf-8")

    # Legacy private reports must never be counted even if present.
    legacy_dir = tmp_path / "docs" / "implementation-artifacts" / "tech-lead-reports"
    legacy_dir.mkdir(parents=True)
    (legacy_dir / "2026-11-27-beta-tech-lead-report.md").write_text("# Ignored\n", encoding="utf-8")

    svc = HelpGenerationAndHotAttachmentService()
    report = await svc.run_generate_orcia_documentation_workflow(
        actor_role="ARCHITECT",
        repo_root=tmp_path,
        export_root_dir=tmp_path / "export",
    )
    assert report.tech_lead_reports_count == 2


@pytest.mark.parametrize(
    ("mode", "expected_present", "expected_en_word", "expected_fr_word"),
    [
        ("docs_architecture", True, "present", "présente"),
        ("fallback_only", True, "present", "présente"),
        ("legacy_only", False, "missing", "absente"),
        ("real_repo", True, "present", "présente"),
    ],
)
@pytest.mark.asyncio
async def test_help_workflow_architecture_faq_resolution(
    tmp_path: Path,
    mode: str,
    expected_present: bool,
    expected_en_word: str,
    expected_fr_word: str,
) -> None:
    """Resolve `docs/architecture/faq-architecture-modele-metier.md` without legacy fallback."""
    repo_root: Path | None
    if mode == "docs_architecture":
        faq = tmp_path / "docs" / "architecture" / "faq-architecture-modele-metier.md"
        faq.parent.mkdir(parents=True)
        faq.write_text("# FAQ\n", encoding="utf-8")
        repo_root = tmp_path
    elif mode == "fallback_only":
        fallback = tmp_path / "docs" / "help" / "fr" / "spaces-sources.md"
        fallback.parent.mkdir(parents=True)
        fallback.write_text("# Spaces & Sources\n", encoding="utf-8")
        repo_root = tmp_path
    elif mode == "legacy_only":
        legacy_dir = "-".join(("architecture", "ORCIA", "2026", "10", "24"))
        legacy_faq = (
            tmp_path
            / "docs"
            / "planning-artifacts"
            / "architecture"
            / legacy_dir
            / "faq-architecture-modele-metier.md"
        )
        legacy_faq.parent.mkdir(parents=True)
        legacy_faq.write_text("# Legacy FAQ\n", encoding="utf-8")
        repo_root = tmp_path
    else:
        repo_root = None

    svc = HelpGenerationAndHotAttachmentService()
    report = await svc.run_generate_orcia_documentation_workflow(
        actor_role="ARCHITECT",
        repo_root=repo_root,
        export_root_dir=tmp_path / "export",
    )

    assert report.faq_architecture_present is expected_present
    assert f"({expected_en_word})" in report.steps[0].summary_en
    assert f"({expected_fr_word})" in report.steps[0].summary_fr
    if mode == "real_repo":
        assert (
            Path(__file__).resolve().parents[2]
            / "docs"
            / "architecture"
            / "faq-architecture-modele-metier.md"
        ).is_file()
        assert report.help_files_inventoried_count > 0
        assert report.tech_lead_reports_count > 0

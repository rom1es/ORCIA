"""Unit tests for `scripts/check_markdown_english.py`."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
from scripts.check_markdown_english import (
    detect_french_signals,
    is_excluded_path,
    main,
    normalize_rel_path,
    run_audit,
    strip_non_prose,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("line", "expected_token"),
    [
        ("Cette plateforme permet de gérer les agents IA.", "gérer"),
        ("Connexion via l'API du serveur.", "l'API"),
        ("Une solution dite « boîte noire » autonome.", "«"),
        ("Pour les utilisateurs dans chaque projet avec gestion des regles.", "les"),
    ],
)
def test_detects_french_prose_signals(tmp_path: Path, line: str, expected_token: str) -> None:
    """Flag accented French words, elisions, guillemets, and stopword phrases."""
    doc = tmp_path / "sample.md"
    doc.write_text(f"# Heading\n\n{line}\n", encoding="utf-8")

    report = run_audit(tmp_path)
    assert report.files_scanned == 1
    assert len(report.hits) == 1
    assert report.hits[0].line == 3
    assert report.hits[0].kind == "prose"
    assert expected_token in report.hits[0].signals
    assert main(["--repo-root", str(tmp_path)]) == 1


@pytest.mark.parametrize(
    "line",
    [
        "This platform orchestrates intelligent agents with full traceability.",
        "Use a clean facade, naive fallback, and resume the workflow.",
        'Preserved UI localization label `"Niveau de modèle"` in inline code.',
        'Preserved nested label `` `"Niveau de modèle"` `` in double backticks.',
        "Reject generic AI clichés in visual mockups.",
        "See faq-architecture-modele-metier.md and 1-1-amorçage-monorepo.md.",
        "Open [the guide](docs/architecture/AD-01-monorepo-hybride-typescript-python-spa-pure.md).",
        "Connector URI: pack://sdlc/skills/redaction-prd-wsjf.md and https://example.org/café.",
    ],
)
def test_allows_english_loanwords_inline_code_and_preserved_filenames(
    tmp_path: Path, line: str
) -> None:
    """Ignore English prose, loanwords, inline code spans, filenames, and URLs."""
    doc = tmp_path / "clean.md"
    doc.write_text(f"# Clean Doc\n\n{line}\n", encoding="utf-8")

    assert detect_french_signals(strip_non_prose(line)) == ()
    assert main(["--repo-root", str(tmp_path)]) == 0


def test_default_exclusions_skip_i18n_help_and_tlr_readme(tmp_path: Path) -> None:
    """Exclude **/help/fr/** and active tech-lead-reports/README.md by default."""
    excluded_paths = [
        "docs/help/fr/guide.md",
        "packs/sdlc/help/fr/spaces-sources.md",
        "docs/implementation-artifacts/tech-lead-reports/README.md",
    ]
    for rel in excluded_paths:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# Guide en français avec gestion des données\n", encoding="utf-8")
        assert is_excluded_path(rel) is True

    active = tmp_path / "docs" / "overview.md"
    active.parent.mkdir(parents=True, exist_ok=True)
    active.write_text("# Overview\n\nEnglish documentation.\n", encoding="utf-8")

    report = run_audit(tmp_path)
    assert report.files_scanned == 1
    assert report.excluded_count == 3
    assert report.hits == ()
    assert main(["--repo-root", str(tmp_path), "--path", "docs/help/fr"]) == 0


def test_inline_ignore_directives_and_remaining_hits(tmp_path: Path) -> None:
    """Honor line, next-line, and block ignore comments while flagging other lines."""
    doc = tmp_path / "mixed.md"
    doc.write_text(
        "\n".join(
            [
                "<!-- markdown-english-ignore-next-line -->",
                "Ligne ignorée par directive suivante.",
                "Ligne ignorée en ligne <!-- markdown-english-ignore -->",
                "<!-- markdown-english-ignore-start -->",
                "Bloc ignoré pour citation française.",
                "<!-- markdown-english-ignore-end -->",
                "Ligne non ignorée en français.",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    report = run_audit(tmp_path)
    assert len(report.hits) == 1
    assert report.hits[0].line == 7


def test_strict_mode_checks_mermaid_labels_and_shell_comments(tmp_path: Path) -> None:
    """Check Mermaid quoted labels and shell/text comments only under --strict."""
    doc = tmp_path / "diagram.md"
    doc.write_text(
        "\n".join(
            [
                "# Architecture",
                "",
                "```mermaid",
                "flowchart TD",
                '    Web["Interface Web (Données)"]',
                "```",
                "",
                "```bash",
                "# Démarrer le serveur local",
                "pnpm dev:web",
                "```",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert main(["--repo-root", str(tmp_path)]) == 0
    strict_report = run_audit(tmp_path, strict=True)
    assert [(h.line, h.kind) for h in strict_report.hits] == [(5, "mermaid"), (9, "comment")]
    assert main(["--repo-root", str(tmp_path), "--strict"]) == 1

    doc.write_text(
        "\n".join(
            [
                "# Architecture",
                "",
                "```mermaid",
                "flowchart TD",
                '    Web["Web Interface (Data)"]',
                "```",
                "",
                "```bash",
                "# Start local dev server",
                "pnpm dev:web",
                "```",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    assert main(["--repo-root", str(tmp_path), "--strict"]) == 0


def test_json_output_and_missing_path_exit_code(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Emit structured JSON with --json and exit 2 when --path does not exist."""
    doc = tmp_path / "bad.md"
    doc.write_text("Une erreur détectée ici.\n", encoding="utf-8")

    code = main(["--repo-root", str(tmp_path), "--path", "bad.md", "--json"])
    assert code == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["files_scanned"] == 1
    assert payload["total_hits"] == 1
    assert payload["hits"][0]["path"] == "bad.md"

    missing_code = main(["--repo-root", str(tmp_path), "--path", "missing.md"])
    assert missing_code == 2
    assert "Path not found" in capsys.readouterr().err


def test_repo_i18n_exclusion_and_story1_translated_docs() -> None:
    """Verify real repo docs/help/fr exclusion and translated Story 1 root documents."""
    assert main(["--repo-root", str(REPO_ROOT), "--path", "docs/help/fr"]) == 0
    assert (
        main(
            [
                "--repo-root",
                str(REPO_ROOT),
                "--strict",
                "--path",
                "README.md",
                "--path",
                "docs/operations/openshift-clusterlogforwarder-contract.md",
                "--path",
                "docs/architecture/ARCHITECTURE-SPINE.md",
            ]
        )
        == 0
    )


def test_git_ls_markdown_discovers_utf8_accented_filenames(tmp_path: Path) -> None:
    """Discover git-tracked UTF-8 accented Markdown files via core.quotepath=false."""
    subprocess.run(["git", "-C", str(tmp_path), "init"], check=True, capture_output=True)
    doc = tmp_path / "spec-1-1-amorçage.md"
    doc.write_text("# Spec\n\nCette étape permet de démarrer la plateforme.\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(tmp_path), "add", doc.name], check=True, capture_output=True)

    report = run_audit(tmp_path)
    assert report.files_scanned == 1
    assert len(report.hits) == 1
    assert report.hits[0].path == "spec-1-1-amorçage.md"

    doc.write_text("# Spec\n\nThis step bootstraps the platform.\n", encoding="utf-8")
    clean_report = run_audit(tmp_path)
    assert clean_report.files_scanned == 1
    assert clean_report.hits == ()


def test_normalize_rel_path_preserves_dot_prefixed_directories(tmp_path: Path) -> None:
    """Keep leading dot on dot-directories like `.agents/` while trimming `./`."""
    dot_doc = tmp_path / ".agents" / "skills" / "doc.md"
    dot_doc.parent.mkdir(parents=True, exist_ok=True)
    dot_doc.write_text("# Agents\n\nCette règle est en français.\n", encoding="utf-8")

    assert normalize_rel_path(dot_doc, tmp_path) == ".agents/skills/doc.md"
    assert normalize_rel_path(Path("./.agents/doc.md"), tmp_path) == ".agents/doc.md"
    assert is_excluded_path("./docs/help/fr/guide.md") is True
    assert is_excluded_path("/./docs/help/fr/guide.md") is True
    assert is_excluded_path("./.agents/doc.md") is False
    assert is_excluded_path(".agents/skills/doc.md") is False

    report = run_audit(tmp_path)
    assert len(report.hits) == 1
    assert report.hits[0].path == ".agents/skills/doc.md"

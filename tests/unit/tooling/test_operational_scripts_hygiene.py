"""Unit tests for operational script hygiene and UI label invariants."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import pytest

from scripts import generate_db_docs

REPO_ROOT = Path(__file__).resolve().parents[3]


def test_generate_db_docs_resolves_tbls_binary_without_home_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    src = Path(generate_db_docs.__file__).read_text(encoding="utf-8")
    assert "/home/" not in src

    custom_bin = tmp_path / "custom-tbls"
    custom_bin.write_text("#!/bin/sh\n", encoding="utf-8")
    custom_bin.chmod(0o755)
    monkeypatch.setenv("TBLS_BIN", str(custom_bin))
    assert generate_db_docs.find_tbls_binary() == str(custom_bin)

    monkeypatch.delenv("TBLS_BIN", raising=False)
    monkeypatch.setattr(generate_db_docs, "BASE_DIR", tmp_path)
    monkeypatch.setattr(os.path, "expanduser", lambda _: str(tmp_path / "missing-tbls"))
    orig_isfile = os.path.isfile
    monkeypatch.setattr(
        os.path,
        "isfile",
        lambda path: False if path == "/usr/local/bin/tbls" else orig_isfile(path),
    )
    monkeypatch.setattr(shutil, "which", lambda name: "/opt/bin/tbls" if name == "tbls" else None)
    assert generate_db_docs.find_tbls_binary() == "/opt/bin/tbls"

    monkeypatch.setattr(shutil, "which", lambda _name: None)
    assert generate_db_docs.find_tbls_binary() == "tbls"


def test_generic_french_my_account_ui_label_is_preserved() -> None:
    """Generic two-word French 'My Account' UI label must remain intact."""
    labels_path = REPO_ROOT / "apps/web/src/i18n/locales/shell_and_search_labels_fr.ts"
    content = labels_path.read_text(encoding="utf-8")
    assert 'myAccountLabel: "Mon Compte"' in content

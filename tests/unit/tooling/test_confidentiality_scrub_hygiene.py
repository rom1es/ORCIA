"""Hygiene guard enforcing zero legacy confidential tokens in tracked files."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
FORBIDDEN_TOKENS = (
    "b" + "gpn",
    "m" + "oncompte",
    "d" + "s3c",
    "m" + "on-compte",
    "m" + "on_compte",
)
FORBIDDEN_RE = re.compile("|".join(re.escape(tok) for tok in FORBIDDEN_TOKENS), re.IGNORECASE)


def _tracked_files() -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=REPO_ROOT)
    return [p.decode("utf-8", errors="surrogateescape") for p in out.split(b"\x00") if p]


def test_tracked_filenames_contain_zero_forbidden_legacy_tokens() -> None:
    """Every tracked filename in git must be free of legacy confidential tokens."""
    violations = [rel for rel in _tracked_files() if FORBIDDEN_RE.search(rel)]
    assert violations == [], f"Forbidden token in tracked filenames: {violations[:20]}"


def test_tracked_text_files_contain_zero_forbidden_legacy_tokens() -> None:
    """Every tracked text file must contain zero matches for legacy confidential tokens."""
    violations: list[str] = []
    for rel in _tracked_files():
        raw = (REPO_ROOT / rel).read_bytes()
        if b"\x00" in raw:
            continue
        text = raw.decode("utf-8", errors="ignore")
        for lineno, line in enumerate(text.splitlines(), 1):
            if FORBIDDEN_RE.search(line):
                violations.append(f"{rel}:{lineno}")
    assert violations == [], f"Forbidden token hits ({len(violations)}): {violations[:20]}"


def test_generic_french_my_account_ui_label_is_preserved() -> None:
    """Generic two-word French 'My Account' UI label must remain intact."""
    labels_path = REPO_ROOT / "apps/web/src/i18n/locales/shell_and_search_labels_fr.ts"
    content = labels_path.read_text(encoding="utf-8")
    assert 'myAccountLabel: "Mon Compte"' in content

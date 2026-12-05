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


def _tracked_files(repo_root: Path = REPO_ROOT, *, existing_only: bool = False) -> list[str]:
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=repo_root)
    paths = [p.decode("utf-8", errors="surrogateescape") for p in out.split(b"\x00") if p]
    if existing_only:
        return [rel for rel in paths if (repo_root / rel).is_file()]
    return paths


def find_forbidden_filename_violations(repo_root: Path = REPO_ROOT) -> list[str]:
    """Return tracked existing filenames matching any legacy confidential token."""
    return [
        rel for rel in _tracked_files(repo_root, existing_only=True) if FORBIDDEN_RE.search(rel)
    ]


def find_forbidden_content_violations(repo_root: Path = REPO_ROOT) -> list[str]:
    """Return `<rel>:<lineno>` hits in existing tracked text files."""
    pattern = "|".join(re.escape(tok) for tok in FORBIDDEN_TOKENS)
    proc = subprocess.run(
        ["git", "grep", "-n", "-I", "-i", "-E", "--no-color", pattern],
        cwd=repo_root,
        capture_output=True,
        text=True,
        errors="ignore",
        check=False,
    )
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"git grep failed ({proc.returncode}): {proc.stderr.strip()}")
    violations: list[str] = []
    for line in proc.stdout.splitlines():
        if not line:
            continue
        parts = line.split(":", 2)
        if len(parts) >= 2 and (repo_root / parts[0]).is_file():
            violations.append(f"{parts[0]}:{parts[1]}")
    return violations


def test_tracked_filenames_contain_zero_forbidden_legacy_tokens() -> None:
    """Every tracked filename in git must be free of legacy confidential tokens."""
    violations = find_forbidden_filename_violations(REPO_ROOT)
    assert violations == [], f"Forbidden token in tracked filenames: {violations[:20]}"


def test_tracked_text_files_contain_zero_forbidden_legacy_tokens() -> None:
    """Every tracked text file must contain zero matches for legacy confidential tokens."""
    violations = find_forbidden_content_violations(REPO_ROOT)
    assert violations == [], f"Forbidden token hits ({len(violations)}): {violations[:20]}"


def test_generic_french_my_account_ui_label_is_preserved() -> None:
    """Generic two-word French 'My Account' UI label must remain intact."""
    labels_path = REPO_ROOT / "apps/web/src/i18n/locales/shell_and_search_labels_fr.ts"
    content = labels_path.read_text(encoding="utf-8")
    assert 'myAccountLabel: "Mon Compte"' in content


def _init_git_repo_with_files(repo_root: Path, files: dict[str, str]) -> None:
    subprocess.run(["git", "init"], cwd=repo_root, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@orcia.local"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "ORCIA Test"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )
    for rel, content in files.items():
        target = repo_root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo_root, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "initial"],
        cwd=repo_root,
        check=True,
        capture_output=True,
    )


def test_confidentiality_scrub_skips_unstaged_deleted_tracked_files(tmp_path: Path) -> None:
    """Unstaged deleted tracked files must not raise FileNotFoundError."""
    _init_git_repo_with_files(
        tmp_path,
        {
            "src/keep.ts": "export const ok = true;\n",
            "src/LegacyFlatRouteShims.tsx": "export const legacy = 1;\n",
        },
    )
    (tmp_path / "src/LegacyFlatRouteShims.tsx").unlink()

    assert find_forbidden_filename_violations(tmp_path) == []
    assert find_forbidden_content_violations(tmp_path) == []


def test_confidentiality_scrub_still_detects_violation_in_remaining_tracked_file(
    tmp_path: Path,
) -> None:
    """Unstaged deletions must not mask confidentiality violations in remaining tracked files."""
    _init_git_repo_with_files(
        tmp_path,
        {
            "deleted.txt": "clean file\n",
            "remaining.txt": f"leak={FORBIDDEN_TOKENS[0]}\n",
        },
    )
    (tmp_path / "deleted.txt").unlink()

    assert find_forbidden_content_violations(tmp_path) == ["remaining.txt:1"]

"""Unit tests for `scripts/export_commit_context.py`."""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

import pytest
from scripts.export_commit_context import (
    BINARY_SKIP_MARKER,
    CONTENT_SECTION_MARKER,
    DELETED_MARKER,
    DIFF_SECTION_MARKER,
    FILE_END_MARKER,
    FILE_START_MARKER,
    main,
)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        [
            "git",
            "-c",
            "user.name=Test Bot",
            "-c",
            "user.email=test@example.com",
            "-c",
            "commit.gpgsign=false",
            *args,
        ],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_repo(repo: Path) -> None:
    _git(repo, "init", "-b", "main")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.unit
def test_root_commit_spaces_special_chars_and_backtick_fences(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)

    special_file = repo / "dir with spaces" / "hello [1].py"
    special_file.parent.mkdir(parents=True)
    special_file.write_text('def greet() -> str:\n    return "hi"\n', encoding="utf-8")

    notes = repo / "notes.md"
    notes.write_text("# Notes\n\n```python\nprint(1)\n```\n", encoding="utf-8")

    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Root commit message")
    full_hash = _git(repo, "rev-parse", "HEAD")
    short_hash = full_hash[:8]

    out_dir = tmp_path / "out"
    code = main([full_hash, "--repo", str(repo), "--out-dir", str(out_dir)])
    assert code == 0

    stdout = capsys.readouterr().out
    assert f"{short_hash}_diff.md" in stdout
    assert f"{short_hash}_files.md" in stdout

    diff_text = (out_dir / f"{short_hash}_diff.md").read_text(encoding="utf-8")
    files_text = (out_dir / f"{short_hash}_files.md").read_text(encoding="utf-8")

    for text, marker in ((diff_text, DIFF_SECTION_MARKER), (files_text, CONTENT_SECTION_MARKER)):
        assert f"`{full_hash}`" in text
        assert "Test Bot <test@example.com>" in text
        assert "(none — root commit)" in text
        assert "Root commit message" in text
        assert "Path: dir with spaces/hello [1].py" in text
        assert "Path: notes.md" in text
        assert FILE_START_MARKER in text
        assert marker in text
        assert FILE_END_MARKER in text

    # Dynamic fence must use 4 backticks around markdown containing 3 backticks.
    assert "````markdown\n# Notes\n\n```python\nprint(1)\n```\n````" in files_text


@pytest.mark.unit
def test_mixed_commit_add_modify_delete_rename_binary_and_exact_snapshot(
    tmp_path: Path,
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)

    (repo / "modify.txt").write_text("line 1\n", encoding="utf-8")
    (repo / "delete.txt").write_text("to be deleted\n", encoding="utf-8")
    (repo / "old_name.txt").write_text("renamed content\nline 2\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Initial commit")

    # Second commit: A, M, D, R, binary
    (repo / "added.txt").write_text("brand new file\n", encoding="utf-8")
    (repo / "modify.txt").write_text("line 1\nline 2 commit state\n", encoding="utf-8")
    (repo / "delete.txt").unlink()
    _git(repo, "mv", "old_name.txt", "new_name.txt")
    (repo / "new_name.txt").write_text("renamed content\nline 2 edited\n", encoding="utf-8")
    (repo / "image.bin").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR\xff")

    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", "Mixed edge-case commit")
    target_hash = _git(repo, "rev-parse", "HEAD")
    short_hash = target_hash[:8]

    # Mutate working tree AFTER commit to prove exporter never reads working tree.
    (repo / "modify.txt").write_text("DIRTY WORKING TREE\n", encoding="utf-8")
    (repo / "added.txt").unlink()

    out_dir = tmp_path / "out"
    code = main([target_hash, "--repo", str(repo), "--out-dir", str(out_dir)])
    assert code == 0

    diff_text = (out_dir / f"{short_hash}_diff.md").read_text(encoding="utf-8")
    files_text = (out_dir / f"{short_hash}_files.md").read_text(encoding="utf-8")

    # Exact commit snapshot used, not mutated working tree.
    assert "brand new file" in files_text
    assert "line 2 commit state" in files_text
    assert "DIRTY WORKING TREE" not in files_text
    assert "DIRTY WORKING TREE" not in diff_text

    # Statuses present.
    assert "Path: added.txt\nStatus: A" in files_text
    assert "Path: modify.txt\nStatus: M" in files_text
    assert "Path: delete.txt\nStatus: D" in files_text
    assert "Path: new_name.txt\nPrevious-Path: old_name.txt\nStatus: R" in files_text
    assert "Path: image.bin\nStatus: A" in files_text

    # Deleted file marker in files artifact; binary skipped in both.
    assert DELETED_MARKER in files_text
    assert files_text.count(BINARY_SKIP_MARKER) == 1
    assert diff_text.count(BINARY_SKIP_MARKER) == 1

    # Diff contains real hunks for modified and renamed files.
    assert "+line 2 commit state" in diff_text
    assert "+line 2 edited" in diff_text
    assert "-to be deleted" in diff_text


@pytest.mark.unit
def test_exclude_globs_and_dry_run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)

    (repo / "keep.py").write_text("x = 1\n", encoding="utf-8")
    (repo / "deps.lock").write_text("locked\n", encoding="utf-8")
    assets = repo / "assets"
    assets.mkdir()
    (assets / "bundle.js").write_text("console.log(1)\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Add files for exclusion test")
    short_hash = _git(repo, "rev-parse", "HEAD")[:8]

    dry_out = tmp_path / "dry-out"
    code = main(
        [
            "HEAD",
            "--repo",
            str(repo),
            "--out-dir",
            str(dry_out),
            "--exclude",
            "*.lock",
            "--exclude",
            "assets/*",
            "--dry-run",
        ]
    )
    assert code == 0
    assert not dry_out.exists()
    out = capsys.readouterr().out
    assert "DRY RUN" in out
    assert "Included files: 1 | Excluded files: 2" in out

    real_out = tmp_path / "real-out"
    code = main(
        [
            "HEAD",
            "--repo",
            str(repo),
            "--out-dir",
            str(real_out),
            "--exclude",
            "*.lock",
            "--exclude",
            "assets/*",
        ]
    )
    assert code == 0
    files_text = (real_out / f"{short_hash}_files.md").read_text(encoding="utf-8")
    diff_text = (real_out / f"{short_hash}_diff.md").read_text(encoding="utf-8")

    for text in (files_text, diff_text):
        assert "Path: keep.py" in text
        assert "Path: deps.lock" not in text
        assert "Path: assets/bundle.js" not in text
        assert "## Excluded Files (2)" in text


@pytest.mark.unit
def test_idempotency_produces_identical_sha256(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    (repo / "app.py").write_text("VALUE = 42\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "Idempotency check")
    short_hash = _git(repo, "rev-parse", "HEAD")[:8]

    out_dir = tmp_path / "out"
    assert main(["HEAD", "--repo", str(repo), "--out-dir", str(out_dir)]) == 0
    first_diff = _sha256(out_dir / f"{short_hash}_diff.md")
    first_files = _sha256(out_dir / f"{short_hash}_files.md")

    assert main(["HEAD", "--repo", str(repo), "--out-dir", str(out_dir)]) == 0
    second_diff = _sha256(out_dir / f"{short_hash}_diff.md")
    second_files = _sha256(out_dir / f"{short_hash}_files.md")

    assert first_diff == second_diff
    assert first_files == second_files


@pytest.mark.unit
def test_fail_fast_invalid_commit_and_non_repo(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    non_repo = tmp_path / "not-a-repo"
    non_repo.mkdir()
    assert main(["HEAD", "--repo", str(non_repo), "--out-dir", str(tmp_path / "o1")]) == 1
    assert "Not inside a Git repository" in capsys.readouterr().err

    repo = tmp_path / "repo"
    repo.mkdir()
    _init_repo(repo)
    (repo / "a.txt").write_text("a\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "init")

    assert main(["deadbeef9999", "--repo", str(repo), "--out-dir", str(tmp_path / "o2")]) == 1
    assert "invalid or unknown commit 'deadbeef9999'" in capsys.readouterr().err

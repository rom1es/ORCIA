"""Unit tests for `scripts/init_worktree.sh` (worktree + post-merge main modes)."""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
INIT_SCRIPT = REPO_ROOT / "scripts" / "init_worktree.sh"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-C", str(cwd), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return res.stdout.strip()


def _seed_main_repo(tmp_path: Path, *, with_bmad_custom: bool = True) -> Path:
    main = tmp_path / "main-repo"
    main.mkdir(parents=True)
    _git(main, "init", "-b", "main")
    _git(main, "config", "user.email", "test@example.com")
    _git(main, "config", "user.name", "Test")
    (main / ".gitignore").write_text(
        ".venv/\n/.venv\n.secrets.baseline\n_bmad/\n.agents/bmad-custom/*.user.toml\n",
        encoding="utf-8",
    )
    if with_bmad_custom:
        (main / ".agents" / "bmad-custom").mkdir(parents=True)
        (main / ".agents" / "bmad-custom" / "config.toml").write_text(
            "[workflow]\npersistent_facts = []\n", encoding="utf-8"
        )
    _git(main, "add", ".")
    _git(main, "commit", "-q", "-m", "init")

    # Ignored local tools in main checkout
    (main / ".venv" / "bin").mkdir(parents=True)
    (main / ".venv" / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
    (main / ".secrets.baseline").write_text("{}\n", encoding="utf-8")
    (main / "_bmad" / "scripts").mkdir(parents=True)
    (main / "_bmad" / "config.toml").write_text("[core]\n", encoding="utf-8")
    (main / "_bmad" / "scripts" / "resolve_config.py").write_text("# r\n", encoding="utf-8")
    (main / "_bmad" / "custom").mkdir(parents=True)
    (main / "_bmad" / "custom" / "config.toml").write_text("[workflow]\n", encoding="utf-8")
    (main / "_bmad" / "custom" / "config.user.toml").write_text(
        "[core]\nuser_name = 'Tester'\n", encoding="utf-8"
    )
    return main


def test_worktree_bootstrap_links_idempotency_and_main_isolation(tmp_path: Path) -> None:
    assert INIT_SCRIPT.is_file(), f"Missing {INIT_SCRIPT}"
    main = _seed_main_repo(tmp_path, with_bmad_custom=True)
    wt = tmp_path / "wt-feature"
    _git(main, "worktree", "add", "-q", "-b", "feat", str(wt))

    env = {**os.environ, "ORCIA_BMAD_BACKUP_DIR": str(tmp_path / "bak1")}
    for _ in range(2):
        res = subprocess.run(
            ["bash", str(INIT_SCRIPT)], cwd=wt, env=env, capture_output=True, text=True
        )
        assert res.returncode == 0, res.stderr

    assert (wt / ".venv").is_dir() and not (wt / ".venv").is_symlink()
    assert (wt / ".venv" / ".orcia-worktree-venv").is_file()
    assert (wt / ".venv" / "_worktree_pythonpath").is_file()
    assert (wt / ".venv" / "bin" / "python").is_file()
    assert not (wt / ".venv" / "bin" / "python").is_symlink()
    assert (wt / ".venv" / "bin" / "python").stat().st_mode & stat.S_IXUSR
    assert not (main / ".venv" / ".orcia-worktree-venv").exists()
    assert (wt / ".secrets.baseline").is_symlink()
    assert (wt / ".secrets.baseline").resolve() == (main / ".secrets.baseline").resolve()
    assert (wt / "_bmad").is_dir() and not (wt / "_bmad").is_symlink()
    assert (wt / "_bmad" / "config.toml").is_symlink()
    assert (wt / "_bmad" / "scripts").is_symlink()
    assert (wt / "_bmad" / "custom").is_symlink()
    assert os.readlink(wt / "_bmad" / "custom") == "../.agents/bmad-custom"
    assert (wt / ".agents" / "bmad-custom" / "config.user.toml").is_symlink()

    # Main checkout must remain completely untouched
    assert (main / "_bmad" / "custom").is_dir()
    assert not (main / "_bmad" / "custom").is_symlink()
    assert _git(wt, "status", "--porcelain") == ""

    # Existing real file is never overwritten
    (wt / ".secrets.baseline").unlink()
    (wt / ".secrets.baseline").write_text('{"local": true}\n', encoding="utf-8")
    res_skip = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt, env=env, capture_output=True, text=True
    )
    assert res_skip.returncode == 0
    assert not (wt / ".secrets.baseline").is_symlink()
    assert '{"local": true}' in (wt / ".secrets.baseline").read_text(encoding="utf-8")


def test_main_checkout_pre_merge_noop_and_post_merge_switchover(tmp_path: Path) -> None:
    assert INIT_SCRIPT.is_file(), f"Missing {INIT_SCRIPT}"
    main_pre = _seed_main_repo(tmp_path / "pre", with_bmad_custom=False)
    (tmp_path / "pre").mkdir(exist_ok=True)
    res_pre = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=main_pre, capture_output=True, text=True
    )
    assert res_pre.returncode == 0
    assert not (main_pre / "_bmad" / "custom").is_symlink()

    backup_dir = tmp_path / "bak-main"
    main_post = _seed_main_repo(tmp_path / "post", with_bmad_custom=True)
    res_post = subprocess.run(
        ["bash", str(INIT_SCRIPT)],
        cwd=main_post,
        env={**os.environ, "ORCIA_BMAD_BACKUP_DIR": str(backup_dir)},
        capture_output=True,
        text=True,
    )
    assert res_post.returncode == 0, res_post.stderr
    assert (main_post / "_bmad" / "custom").is_symlink()
    assert os.readlink(main_post / "_bmad" / "custom") == "../.agents/bmad-custom"
    assert (main_post / ".agents" / "bmad-custom" / "config.user.toml").is_file()
    assert (backup_dir / "config.toml").is_file()
    assert _git(main_post, "status", "--porcelain") == ""


def test_worktree_venv_shadows_main_site_packages_and_preserves_custom_venv(
    tmp_path: Path,
) -> None:
    main = _seed_main_repo(tmp_path, with_bmad_custom=False)
    (main / "pyproject.toml").write_text(
        '[tool.uv.workspace]\nmembers = ["packages/demo"]\n', encoding="utf-8"
    )
    (main / "packages" / "demo" / "src" / "demo_pkg").mkdir(parents=True)
    (main / "packages" / "demo" / "src" / "demo_pkg" / "__init__.py").write_text(
        'ORIGIN = "main_src"\n', encoding="utf-8"
    )
    _git(main, "add", ".")
    _git(main, "commit", "-q", "-m", "add demo")

    # Simulate main .venv with site-packages and executable python delegating to sys.executable
    site_pkg = main / ".venv" / "lib" / "python3.12" / "site-packages" / "demo_pkg"
    site_pkg.mkdir(parents=True)
    (site_pkg / "__init__.py").write_text('ORIGIN = "main_site_packages"\n', encoding="utf-8")
    (main / ".venv" / "pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
    main_py = main / ".venv" / "bin" / "python"
    main_py.write_text(
        f'#!/bin/sh\nPYTHONPATH="${{PYTHONPATH:+${{PYTHONPATH}}:}}{site_pkg.parent}" '
        f'exec "{sys.executable}" "$@"\n',
        encoding="utf-8",
    )
    main_py.chmod(0o755)
    main_py_before = main_py.read_text(encoding="utf-8")

    wt = tmp_path / "wt-shadow"
    _git(main, "worktree", "add", "-q", "-b", "feat-shadow", str(wt))
    (wt / "packages" / "demo" / "src" / "demo_pkg" / "__init__.py").write_text(
        'ORIGIN = "worktree_src"\n', encoding="utf-8"
    )
    # Pre-existing bare .venv symlink should be replaced by proxy dir
    (wt / ".venv").symlink_to(main / ".venv")

    res = subprocess.run(["bash", str(INIT_SCRIPT)], cwd=wt, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert (wt / ".venv").is_dir() and not (wt / ".venv").is_symlink()
    assert (wt / ".venv" / "lib").is_symlink()
    assert (wt / ".venv" / "pyvenv.cfg").is_symlink()

    clean_env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    out = subprocess.run(
        [str(wt / ".venv" / "bin" / "python"), "-c", "import demo_pkg; print(demo_pkg.ORIGIN)"],
        cwd=wt,
        env=clean_env,
        capture_output=True,
        text=True,
        check=True,
    )
    assert out.stdout.strip() == "worktree_src"
    assert main_py.read_text(encoding="utf-8") == main_py_before
    assert not (main / ".venv" / "_worktree_pythonpath").exists()

    # Real non-proxy .venv dir without marker must be warned and left intact
    wt2 = tmp_path / "wt-custom"
    _git(main, "worktree", "add", "-q", "-b", "feat-custom", str(wt2))
    (wt2 / ".venv" / "bin").mkdir(parents=True)
    (wt2 / ".venv" / "bin" / "custom-marker").write_text("keep\n", encoding="utf-8")
    res2 = subprocess.run(["bash", str(INIT_SCRIPT)], cwd=wt2, capture_output=True, text=True)
    assert res2.returncode == 0
    assert "warn: skipping existing non-worktree-proxy" in res2.stderr
    assert (wt2 / ".venv" / "bin" / "custom-marker").read_text(encoding="utf-8") == "keep\n"

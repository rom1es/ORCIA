"""Unit tests for `scripts/init_worktree.sh` (worktree + post-merge main modes)."""

from __future__ import annotations

import os
import shutil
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


def _seed_main_repo(tmp_path: Path, *, with_user_override: bool = True) -> Path:
    main = tmp_path / "main-repo"
    main.mkdir(parents=True)
    _git(main, "init", "-b", "main")
    _git(main, "config", "user.email", "test@example.com")
    _git(main, "config", "user.name", "Test")
    (main / ".gitignore").write_text(
        ".venv/\n/.venv\n.secrets.baseline\n_bmad/custom/*.user.toml\n",
        encoding="utf-8",
    )
    # In BMAD v7.2, _bmad/ is Git-tracked while _bmad/custom/*.user.toml is gitignored
    (main / "_bmad" / "scripts").mkdir(parents=True)
    (main / "_bmad" / "config.toml").write_text(
        '[core]\nproject_name = "ORCIA"\n', encoding="utf-8"
    )
    (main / "_bmad" / "scripts" / "resolve_config.py").write_text("# r\n", encoding="utf-8")
    (main / "_bmad" / "custom").mkdir(parents=True)
    (main / "_bmad" / "custom" / "config.toml").write_text("[core]\n", encoding="utf-8")
    _git(main, "add", ".")
    _git(main, "commit", "-q", "-m", "init")

    # Ignored local tools & personal *.user.toml in main checkout
    (main / ".venv" / "bin").mkdir(parents=True)
    (main / ".venv" / "bin" / "python").write_text("#!/bin/sh\n", encoding="utf-8")
    (main / ".secrets.baseline").write_text("{}\n", encoding="utf-8")
    if with_user_override:
        (main / "_bmad" / "custom" / "config.user.toml").write_text(
            "[core]\nuser_name = 'Tester'\n", encoding="utf-8"
        )
    return main


def test_worktree_bootstrap_links_idempotency_and_main_isolation(tmp_path: Path) -> None:
    assert INIT_SCRIPT.is_file(), f"Missing {INIT_SCRIPT}"
    main = _seed_main_repo(tmp_path, with_user_override=True)
    wt = tmp_path / "wt-feature"
    _git(main, "worktree", "add", "-q", "-b", "feat", str(wt))

    for _ in range(2):
        res = subprocess.run(["bash", str(INIT_SCRIPT)], cwd=wt, capture_output=True, text=True)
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

    # Git-tracked _bmad/ stays real/tracked (never symlinked), only untracked *.user.toml links
    assert (wt / "_bmad").is_dir() and not (wt / "_bmad").is_symlink()
    assert (wt / "_bmad" / "config.toml").is_file()
    assert not (wt / "_bmad" / "config.toml").is_symlink()
    assert not (wt / "_bmad" / "scripts").is_symlink()
    assert (wt / "_bmad" / "custom").is_dir() and not (wt / "_bmad" / "custom").is_symlink()
    assert not (wt / "_bmad" / "custom" / "config.toml").is_symlink()
    assert not (wt / ".agents" / "bmad-custom").exists()
    assert (wt / "_bmad" / "custom" / "config.user.toml").is_symlink()
    assert (wt / "_bmad" / "custom" / "config.user.toml").resolve() == (
        main / "_bmad" / "custom" / "config.user.toml"
    ).resolve()

    # Main checkout must remain completely untouched
    assert (main / "_bmad" / "custom").is_dir() and not (main / "_bmad" / "custom").is_symlink()
    assert not (main / "_bmad" / "custom" / "config.user.toml").is_symlink()
    assert _git(wt, "status", "--porcelain") == ""

    # Existing real file is never overwritten
    (wt / ".secrets.baseline").unlink()
    (wt / ".secrets.baseline").write_text('{"local": true}\n', encoding="utf-8")
    res_skip = subprocess.run(["bash", str(INIT_SCRIPT)], cwd=wt, capture_output=True, text=True)
    assert res_skip.returncode == 0
    assert not (wt / ".secrets.baseline").is_symlink()
    assert '{"local": true}' in (wt / ".secrets.baseline").read_text(encoding="utf-8")


def test_main_checkout_is_noop_for_git_tracked_bmad_v7(tmp_path: Path) -> None:
    assert INIT_SCRIPT.is_file(), f"Missing {INIT_SCRIPT}"
    main_repo = _seed_main_repo(tmp_path / "main", with_user_override=True)
    res = subprocess.run(["bash", str(INIT_SCRIPT)], cwd=main_repo, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr
    assert (main_repo / "_bmad" / "custom").is_dir()
    assert not (main_repo / "_bmad" / "custom").is_symlink()
    assert (main_repo / "_bmad" / "custom" / "config.user.toml").is_file()
    assert _git(main_repo, "status", "--porcelain") == ""


def test_worktree_venv_shadows_main_site_packages_and_preserves_custom_venv(
    tmp_path: Path,
) -> None:
    main = _seed_main_repo(tmp_path, with_user_override=False)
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


def _write_fake_pnpm(bin_dir: Path, log_file: Path, *, exit_code: int = 0) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    pnpm_bin = bin_dir / "pnpm"
    pnpm_bin.write_text(
        "#!/bin/sh\n"
        f'printf "%s\\n" "$PWD|$*" >> "{log_file}"\n'
        f"if [ {exit_code} -ne 0 ]; then\n"
        f"  exit {exit_code}\n"
        "fi\n"
        "mkdir -p node_modules\n"
        ": > node_modules/.ok\n",
        encoding="utf-8",
    )
    pnpm_bin.chmod(0o755)


def _seed_js_manifest(repo: Path, *, include_lockfile: bool = True) -> None:
    gitignore = repo / ".gitignore"
    gitignore.write_text(
        gitignore.read_text(encoding="utf-8") + "node_modules/\n", encoding="utf-8"
    )
    (repo / "package.json").write_text(
        '{"name": "orcia-test", "private": true}\n', encoding="utf-8"
    )
    if include_lockfile:
        (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "add js manifest")


def test_worktree_node_modules_offline_bootstrap_isolation_and_idempotency(tmp_path: Path) -> None:
    main = _seed_main_repo(tmp_path, with_user_override=False)
    _seed_js_manifest(main, include_lockfile=True)

    wt = tmp_path / "wt-js"
    _git(main, "worktree", "add", "-q", "-b", "feat-js", str(wt))

    fake_bin = tmp_path / "fake-bin"
    log_file = tmp_path / "pnpm.log"
    _write_fake_pnpm(fake_bin, log_file, exit_code=0)
    env = {**os.environ, "PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}

    res1 = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt, env=env, capture_output=True, text=True
    )
    assert res1.returncode == 0, res1.stderr
    assert (wt / "node_modules" / ".ok").is_file()
    assert not (main / "node_modules").exists()

    res2 = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt, env=env, capture_output=True, text=True
    )
    assert res2.returncode == 0, res2.stderr
    calls = log_file.read_text(encoding="utf-8").splitlines()
    assert calls == [f"{wt.resolve()}|install --frozen-lockfile --offline"]

    wt_symlink = tmp_path / "wt-js-symlink"
    _git(main, "worktree", "add", "-q", "-b", "feat-js-sym", str(wt_symlink))
    (wt_symlink / "node_modules").symlink_to(tmp_path / "external-nm")
    res_sym = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt_symlink, env=env, capture_output=True, text=True
    )
    assert res_sym.returncode == 0, res_sym.stderr
    assert len(log_file.read_text(encoding="utf-8").splitlines()) == 1


def test_worktree_node_modules_offline_failure_is_non_fatal(tmp_path: Path) -> None:
    main = _seed_main_repo(tmp_path, with_user_override=False)
    _seed_js_manifest(main, include_lockfile=True)
    wt = tmp_path / "wt-js-fail"
    _git(main, "worktree", "add", "-q", "-b", "feat-js-fail", str(wt))

    fake_bin = tmp_path / "fake-bin"
    log_file = tmp_path / "pnpm-fail.log"
    _write_fake_pnpm(fake_bin, log_file, exit_code=1)
    env = {**os.environ, "PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}

    res = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt, env=env, capture_output=True, text=True
    )
    assert res.returncode == 0
    assert "warn: offline pnpm install failed; continuing without node_modules" in res.stderr
    assert (wt / ".venv" / ".orcia-worktree-venv").is_file()
    assert (wt / ".secrets.baseline").is_symlink()


def test_worktree_node_modules_skips_when_pnpm_or_lockfile_missing(tmp_path: Path) -> None:
    main = _seed_main_repo(tmp_path, with_user_override=False)
    _seed_js_manifest(main, include_lockfile=True)
    wt_no_pnpm = tmp_path / "wt-no-pnpm"
    _git(main, "worktree", "add", "-q", "-b", "feat-no-pnpm", str(wt_no_pnpm))

    no_pnpm_bin = tmp_path / "no-pnpm-bin"
    no_pnpm_bin.mkdir()
    for tool in (
        "git",
        "dirname",
        "basename",
        "mkdir",
        "ln",
        "chmod",
        "rm",
        "cat",
        "sh",
        "python3",
    ):
        resolved = shutil.which(tool)
        if resolved:
            (no_pnpm_bin / tool).symlink_to(resolved)

    env_no_pnpm = {k: v for k, v in os.environ.items() if k != "PATH"}
    env_no_pnpm["PATH"] = str(no_pnpm_bin)
    bash_bin = shutil.which("bash") or "bash"
    res_missing_pnpm = subprocess.run(
        [bash_bin, str(INIT_SCRIPT)],
        cwd=wt_no_pnpm,
        env=env_no_pnpm,
        capture_output=True,
        text=True,
    )
    assert res_missing_pnpm.returncode == 0, res_missing_pnpm.stderr
    assert "warn: pnpm not found; skipping node_modules bootstrap" in res_missing_pnpm.stderr

    main_nolock = _seed_main_repo(tmp_path / "nolock-root", with_user_override=False)
    _seed_js_manifest(main_nolock, include_lockfile=False)
    wt_nolock = tmp_path / "wt-nolock"
    _git(main_nolock, "worktree", "add", "-q", "-b", "feat-nolock", str(wt_nolock))

    fake_bin = tmp_path / "fake-bin"
    log_file = tmp_path / "pnpm-nolock.log"
    _write_fake_pnpm(fake_bin, log_file, exit_code=0)
    env_fake = {**os.environ, "PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}
    res_nolock = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=wt_nolock, env=env_fake, capture_output=True, text=True
    )
    assert res_nolock.returncode == 0, res_nolock.stderr
    assert not log_file.exists()
    assert "pnpm" not in res_nolock.stderr


def test_main_checkout_skips_node_modules_bootstrap(tmp_path: Path) -> None:
    main = _seed_main_repo(tmp_path / "main-js", with_user_override=False)
    _seed_js_manifest(main, include_lockfile=True)

    fake_bin = tmp_path / "fake-bin"
    log_file = tmp_path / "pnpm-main.log"
    _write_fake_pnpm(fake_bin, log_file, exit_code=0)
    env = {**os.environ, "PATH": f"{fake_bin}{os.pathsep}{os.environ.get('PATH', '')}"}

    res = subprocess.run(
        ["bash", str(INIT_SCRIPT)], cwd=main, env=env, capture_output=True, text=True
    )
    assert res.returncode == 0, res.stderr
    assert not log_file.exists()
    assert not (main / "node_modules").exists()

"""Hermetic `tmp_path` fixture builders for the GD-01..GD-15 Golden Defects parity suite."""

from __future__ import annotations

import subprocess
from pathlib import Path

from scripts.agent_check_lib.env import ToolchainEnv


def run_git(cwd: Path, *args: str) -> str:
    """Execute a hermetic git command inside `cwd` and assert zero exit status."""
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False)
    assert proc.returncode == 0, f"git {' '.join(args)} failed: {proc.stderr}"
    return proc.stdout.strip()


def init_git_repo(repo: Path) -> str:
    """Initialize a minimal hermetic git repo in `repo` and return initial HEAD SHA."""
    repo.mkdir(parents=True, exist_ok=True)
    run_git(repo, "init", "-q")
    run_git(repo, "config", "user.email", "parity@example.invalid")
    run_git(repo, "config", "user.name", "Parity Gate")
    (repo / ".gitignore").write_text(".agent_check/\n", encoding="utf-8")
    run_git(repo, "add", ".gitignore")
    run_git(repo, "commit", "-q", "-m", "init")
    return run_git(repo, "rev-parse", "HEAD")


def make_dummy_toolchain_env(repo: Path) -> ToolchainEnv:
    """Construct a synthetic `ToolchainEnv` pointing at `repo` without requiring `.venv`."""
    venv_dir = repo / ".venv"
    bin_dir = venv_dir / "bin"
    return ToolchainEnv(
        repo_root=repo,
        venv_dir=venv_dir,
        python_bin=bin_dir / "python",
        ruff_bin=bin_dir / "ruff",
        mypy_bin=bin_dir / "mypy",
        lint_imports_bin=bin_dir / "lint-imports",
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )


def valid_ad17_plan_markdown(base_rev: str) -> str:
    """Return a minimal valid `-plan.md` satisfying `generate_story_tlr.py` AD-17 checks."""
    return (
        "---\n"
        'ticket: "99.1"\n'
        'title: "Golden defect parity check"\n'
        f'baseline_revision: "{base_rev}"\n'
        "---\n\n"
        "## Context & Goal\n\nVerify fail-closed TLR generation.\n\n"
        "## Verification\n\n"
        "### AD-17 Test Delta\n\n"
        "| Layer | Action | Targets | Invariant / Rationale |\n"
        "| :--- | :--- | :--- | :--- |\n"
        "| L1a | Extend | `tests/unit/test_a.py` | Pure unit logic |\n"
        "| L1b | N/A | — | No persistence change |\n"
        "| L2 | N/A | — | No PG18 integration change |\n"
        "| L3 | N/A | — | No API contract change |\n"
        "| L4 | N/A | — | No LLM eval change |\n"
        "| Security | N/A | — | No auth/tenant route change |\n"
        "| L5 | N/A | — | No UI flow change |\n"
    )


def write_file(path: Path, content: str) -> Path:
    """Create parent directories and write UTF-8 text to `path`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def cobertura_xml_for_module(
    *, filename: str, rate: str, lines_xml: str = "", source: Path | None = None
) -> str:
    """Build a minimal Cobertura coverage XML document for diff-cover or Tier-1 checks."""
    src_block = f"  <sources><source>{source}</source></sources>\n" if source else ""
    body = f"<lines>\n{lines_xml}      </lines>\n    " if lines_xml else "<lines/>"
    return (
        '<?xml version="1.0" ?>\n'
        f'<coverage branch-rate="{rate}" line-rate="{rate}">\n'
        f"{src_block}"
        '  <packages><package name="pkg"><classes>\n'
        f'    <class name="mod" filename="{filename}" line-rate="{rate}" branch-rate="{rate}">'
        f"{body}</class>\n"
        "  </classes></package></packages>\n"
        "</coverage>\n"
    )


def seed_gd08_git_diff_and_xml(repo: Path) -> tuple[Path, Path]:
    """Create a 5-line Python diff + 40% Cobertura XML fixture in `repo`."""
    init_git_repo(repo)
    mod_file = write_file(
        repo / "packages" / "orcia-core" / "mod.py",
        "def compute(x: int) -> int:\n    a = x + 1\n    b = a + 2\n    c = b + 3\n    return c\n",
    )
    run_git(repo, "add", "packages/orcia-core/mod.py")
    run_git(repo, "commit", "-q", "-m", "add mod")
    mod_file.write_text(
        "def compute(x: int) -> int:\n"
        "    a = x + 10\n"
        "    b = a + 20\n"
        "    c = b + 30\n"
        "    d = c + 40\n"
        "    return d\n",
        encoding="utf-8",
    )
    lines_xml = "".join(
        f'        <line number="{n}" hits="{1 if n <= 3 else 0}"/>\n' for n in range(1, 7)
    )
    xml_path = write_file(
        repo / "coverage.xml",
        cobertura_xml_for_module(
            filename="packages/orcia-core/mod.py", rate="0.4", lines_xml=lines_xml, source=repo
        ),
    )
    return repo / "diff_cover.patch", xml_path

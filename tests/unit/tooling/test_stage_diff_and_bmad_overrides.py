"""Unit tests for `agent_check.py stage-diff` and BMAD v7.2 custom rule/override contracts."""

from __future__ import annotations

import fnmatch
import importlib.util
import json
import sqlite3
import subprocess
import tomllib
from functools import lru_cache
from pathlib import Path
from typing import Any

import pytest
from scripts.agent_check import main as agent_check_main
from scripts.agent_check_lib.guardrails_config import DEFAULT_DIFF_EXCLUDES, load_guardrails_config
from scripts.agent_check_lib.stage_diff import (
    PLANNING_ARTIFACT_EXCLUDES,
    build_exclude_pathspecs,
    stage_filtered_diff,
)
from scripts.agent_check_lib.token_discovery import (
    resolve_target_transcripts,
    resolve_target_transcripts_with_workflow,
)

from scripts import agent_token_report

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_UTILS_PATH = REPO_ROOT / "_bmad" / "scripts" / "config_utils.py"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _seed_stage_diff_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "sd_repo"
    repo.mkdir()
    _git(repo, "init", "-b", "main")
    _git(repo, "config", "user.email", "test@orcia.local")
    _git(repo, "config", "user.name", "StageDiff Test")

    (repo / "_bmad" / "custom").mkdir(parents=True)
    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        "diff_excludes = [\n"
        '  "packages/api-client/src/generated/**",\n'
        '  "packages/api-client/openapi.json",\n'
        '  "pnpm-lock.yaml",\n'
        '  "uv.lock",\n'
        '  "apps/web/dist/**",\n'
        "]\n",
        encoding="utf-8",
    )
    for rel, content in (
        ("src/app.py", "def run() -> int:\n    return 1\n"),
        ("packages/api-client/src/generated/client.ts", "export const v = 1;\n"),
        ("packages/api-client/openapi.json", '{"version": 1}\n'),
        ("pnpm-lock.yaml", "lockfileVersion: 1\n"),
        ("uv.lock", "version = 1\n"),
        ("apps/web/dist/bundle.js", "console.log(1);\n"),
    ):
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "baseline")
    base_sha = _git(repo, "rev-parse", "HEAD")

    # Committed change after baseline
    (repo / "src" / "app.py").write_text("def run() -> int:\n    return 2\n", encoding="utf-8")
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: 2\n", encoding="utf-8")
    (repo / "packages" / "api-client" / "openapi.json").write_text(
        '{"version": 2}\n', encoding="utf-8"
    )
    _git(repo, "add", "src/app.py", "pnpm-lock.yaml", "packages/api-client/openapi.json")
    _git(repo, "commit", "-q", "-m", "feat: bump app and lockfile")

    # Staged + unstaged tracked changes
    (repo / "src" / "staged.py").write_text("S = 1\n", encoding="utf-8")
    _git(repo, "add", "src/staged.py")
    (repo / "src" / "app.py").write_text("def run() -> int:\n    return 3\n", encoding="utf-8")
    (repo / "packages" / "api-client" / "src" / "generated" / "client.ts").write_text(
        "export const v = 2;\n", encoding="utf-8"
    )
    (repo / "apps" / "web" / "dist" / "bundle.js").write_text("console.log(2);\n", encoding="utf-8")

    # Untracked non-excluded and excluded files
    (repo / "src" / "new_helper.py").write_text(
        "def helper() -> str:\n    return 'ok'\n", encoding="utf-8"
    )
    nested_extra = repo / "packages" / "api-client" / "src" / "generated" / "nested" / "extra.ts"
    nested_extra.parent.mkdir(parents=True, exist_ok=True)
    nested_extra.write_text("export const extra = true;\n", encoding="utf-8")
    (repo / "uv.lock").write_text("version = 2\n", encoding="utf-8")
    return repo, base_sha


def test_stage_diff_writes_under_agent_check_tmp_and_applies_guardrails_excludes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, base_sha = _seed_stage_diff_repo(tmp_path)
    status_before = _git(repo, "status", "--porcelain")

    rc = agent_check_main(["stage-diff", "--root", str(repo), "--base", base_sha])
    assert rc == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    staged_path = Path(captured.out.strip())

    assert staged_path.is_file()
    assert staged_path.parent == (repo / ".agent_check" / "tmp").resolve()
    assert staged_path.name == f"diff-{base_sha[:12]}.diff"

    diff_text = staged_path.read_text(encoding="utf-8")
    # Non-excluded committed, staged, unstaged, and untracked changes are included
    assert "src/app.py" in diff_text
    assert "+    return 3" in diff_text
    assert "src/staged.py" in diff_text
    assert "src/new_helper.py" in diff_text
    assert "+def helper() -> str:" in diff_text

    # Guardrails diff_excludes (exact files, wildcards, and untracked matches) are excluded
    for excluded in (
        "packages/api-client/src/generated/client.ts",
        "packages/api-client/src/generated/nested/extra.ts",
        "packages/api-client/openapi.json",
        "pnpm-lock.yaml",
        "uv.lock",
        "apps/web/dist/bundle.js",
    ):
        assert excluded not in diff_text

    sig_path = staged_path.with_name(f"{staged_path.stem}-signatures.md")
    assert sig_path.is_file()
    sig_text = sig_path.read_text(encoding="utf-8")
    assert "src/app.py" in sig_text
    assert "packages/api-client/src/generated/client.ts" not in sig_text
    assert "packages/api-client/src/generated/nested/extra.ts" not in sig_text

    # Stage-diff must never mutate git index (no `git add`)
    assert _git(repo, "diff", "--cached", "--name-only") == "src/staged.py"
    status_after = [
        ln
        for ln in _git(repo, "status", "--porcelain").splitlines()
        if not ln.startswith("?? .agent_check/")
    ]
    assert status_after == status_before.splitlines()


def test_stage_diff_custom_out_empty_untracked_and_invalid_base_fail_closed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo, base_sha = _seed_stage_diff_repo(tmp_path)
    (repo / "src" / "empty.py").write_text("", encoding="utf-8")
    custom_out = Path(".agent_check/tmp/custom-review.diff")

    res = stage_filtered_diff(repo, base_rev=base_sha, out_path=custom_out)
    assert res.out_path == (repo / custom_out).resolve()
    assert "src/empty.py" in res.untracked_files
    assert "diff --git a/src/empty.py b/src/empty.py" in res.out_path.read_text(encoding="utf-8")

    for bad_base in ("", "NO_VCS", "deadbeef9999"):
        rc = agent_check_main(["stage-diff", "--root", str(repo), "--base", bad_base])
        assert rc == 1
        err = capsys.readouterr().err
        assert "FAIL [stage-diff]:" in err


def test_stage_diff_excludes_planning_artifacts_and_dot_paths_with_opt_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert {
        "docs/implementation-artifacts/archive-v6/**",
        "docs/implementation-artifacts/bmad/archive/**",
    }.issubset(load_guardrails_config(REPO_ROOT).diff_excludes)

    repo, base_sha = _seed_stage_diff_repo(tmp_path)
    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        "diff_excludes = [\n"
        '  "uv.lock", "./.github/workflows/*.yml",\n'
        '  "docs/implementation-artifacts/archive-v6/**",\n'
        '  "docs/implementation-artifacts/bmad/archive/**",\n'
        "]\n",
        encoding="utf-8",
    )
    tracked_files = {
        "docs/implementation-artifacts/bmad/epic-x/tickets/s1-plan.md": "# plan v1\n",
        "docs/implementation-artifacts/bmad/epic-x/tickets/s1-claims.md": "# claims v1\n",
        "docs/implementation-artifacts/tech-lead-reports/2026-12-06-tlr.md": "# tlr v1\n",
        "docs/implementation-artifacts/archive-v6/old-v6.md": "# v6 v1\n",
        "docs/implementation-artifacts/bmad/archive/old-ep.md": "# archive ep v1\n",
        "docs/implementation-artifacts/archive-v60/keep.md": "# keep v1\n",
        ".github/workflows/ci.yml": "name: ci v1\n",
    }
    for rel, text in tracked_files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "seed planning, archive, and dot files")

    for rel, text in tracked_files.items():
        (repo / rel).write_text(text.replace("v1", "v2"), encoding="utf-8")

    untracked_files = {
        "docs/implementation-artifacts/bmad/epic-x/tickets/s2-plan.md": "# new plan\n",
        "docs/implementation-artifacts/bmad/epic-x/tickets/s2-claims.md": "# new claims\n",
        "docs/implementation-artifacts/tech-lead-reports/nested/new-tlr.md": "# new tlr\n",
        "docs/implementation-artifacts/archive-v6/new-v6.md": "# untracked v6\n",
        "docs/implementation-artifacts/bmad/archive/new-ep.md": "# untracked ep\n",
        ".github/workflows/cd.yml": "name: cd\n",
    }
    for rel, text in untracked_files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    default_res = stage_filtered_diff(repo, base_rev=base_sha)
    default_diff = default_res.out_path.read_text(encoding="utf-8")
    assert "src/app.py" in default_diff
    assert "archive-v60/keep.md" in default_diff
    assert set(PLANNING_ARTIFACT_EXCLUDES).issubset(default_res.excludes)
    assert not set(PLANNING_ARTIFACT_EXCLUDES).intersection(DEFAULT_DIFF_EXCLUDES)
    always_omitted = (
        "old-v6.md",
        "new-v6.md",
        "old-ep.md",
        "new-ep.md",
        ".github/workflows/ci.yml",
        ".github/workflows/cd.yml",
    )
    planning_omitted = (
        "s1-plan.md",
        "s2-plan.md",
        "s1-claims.md",
        "s2-claims.md",
        "2026-12-06-tlr.md",
        "new-tlr.md",
    )
    for omitted in (*always_omitted, *planning_omitted):
        assert omitted not in default_diff
        assert all(omitted not in u for u in default_res.untracked_files)

    rc = agent_check_main(
        ["stage-diff", "--root", str(repo), "--base", base_sha, "--include-planning-artifacts"]
    )
    assert rc == 0
    opt_out_diff = Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8")
    for included in ("src/app.py", "archive-v60/keep.md", *planning_omitted):
        assert included in opt_out_diff
    for omitted in always_omitted:
        assert omitted not in opt_out_diff

    dot_specs = build_exclude_pathspecs([".", "./."])
    assert ":(top,exclude)." not in dot_specs
    assert dot_specs == [":(top,exclude).agent_check"]


def test_stage_diff_writes_signature_manifest_for_py_ts_tsx_and_none_when_empty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    tracked_py = repo / "src" / "mod.py"
    tracked_py.write_text("def base_fn() -> int:\n    return 1\n", encoding="utf-8")
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
        ["git", "add", "."],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)
    base_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()

    # No code changes -> signatures_path is None and stale manifest is removed
    stale = repo / ".agent_check" / "tmp" / f"diff-{base_sha[:12]}-signatures.md"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_text("stale\n", encoding="utf-8")
    empty_res = stage_filtered_diff(repo, base_rev=base_sha)
    assert empty_res.signatures_path is None
    assert not stale.exists()

    # Modified tracked .py + untracked .ts and .tsx -> emits <stem>-signatures.md
    tracked_py.write_text(
        "class Worker:\n    def run(self) -> int:\n        return 2\n", encoding="utf-8"
    )
    (repo / "src" / "util.ts").write_text(
        "export function helperFn(x: number): number {\n  return x + 1;\n}\n",
        encoding="utf-8",
    )
    (repo / "src" / "Panel.tsx").write_text(
        "export const Panel = () => {\n  return null;\n};\n",
        encoding="utf-8",
    )
    res = stage_filtered_diff(repo, base_rev=base_sha)
    assert res.signatures_path is not None
    assert res.signatures_path == res.out_path.with_name(f"{res.out_path.stem}-signatures.md")
    assert res.signatures_path.is_file()
    manifest = res.signatures_path.read_text(encoding="utf-8")
    assert "### Symbol & Line-Range Manifest" in manifest
    assert "`src/mod.py:1-3` | `class Worker`" in manifest
    assert "`src/mod.py:2-3` | `Worker.run`" in manifest
    assert "`src/util.ts:1-3` | `export helperFn`" in manifest
    assert "`src/Panel.tsx:1-3` | `export Panel`" in manifest

    # CLI stdout remains strictly the diff path
    assert agent_check_main(["stage-diff", "--root", str(repo), "--base", base_sha]) == 0
    assert capsys.readouterr().out.strip() == str(res.out_path)
    assert "## 1-Hop Caller & Callee Interface Signatures" not in manifest


@pytest.mark.allow_local_socket
def test_stage_diff_enriches_signatures_with_1hop_ast_and_online_gitnexus(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json
    import socket
    import threading

    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "src" / "dep.py").write_text(
        "class Store:\n    def save(self, key: str) -> None:\n        return None\n",
        encoding="utf-8",
    )
    (repo / "src" / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    (repo / "src" / "consumer.py").write_text(
        "from src.helper import VALUE\ndef handle_event(user_id: str) -> int:\n    return VALUE\n",
        encoding="utf-8",
    )
    (repo / "src" / "extra_caller.py").write_text(
        "def remote_hook(event: str) -> None:\n    return None\n", encoding="utf-8"
    )
    (repo / "src" / "ui_dep.ts").write_text(
        "export function formatUsd(cents: number): string {\n  return `$${cents}`;\n}\n",
        encoding="utf-8",
    )
    (repo / "src" / "View.tsx").write_text("export const View = () => null;\n", encoding="utf-8")
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
        ["git", "add", "."],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)
    base_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()

    (repo / "src" / "helper.py").write_text(
        "from src.dep import Store\n\nVALUE = 2\n", encoding="utf-8"
    )
    (repo / "src" / "View.tsx").write_text(
        "import { formatUsd } from './ui_dep';\nexport const View = () => formatUsd(1);\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("GITNEXUS_API_URL", raising=False)
    ast_res = stage_filtered_diff(repo, base_rev=base_sha)
    assert ast_res.signatures_path is not None
    ast_sig = ast_res.signatures_path.read_text(encoding="utf-8")
    assert "## 1-Hop Caller & Callee Interface Signatures" in ast_sig
    assert "`ast_fallback`" in ast_sig
    assert "### `src/consumer.py` (`caller`)" in ast_sig
    assert "`def handle_event(user_id: str) -> int`" in ast_sig
    assert "### `src/dep.py` (`callee`)" in ast_sig
    assert "`Store.save(self, key: str) -> None`" in ast_sig
    assert "### `src/ui_dep.ts` (`callee`)" in ast_sig
    assert "export function formatUsd(cents: number): string" in ast_sig

    # Online mocked GitNexus endpoint also injects remote caller signatures
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.bind(("127.0.0.1", 0))
    srv.listen(2)
    srv.settimeout(0.05)
    port = int(srv.getsockname()[1])
    stop = threading.Event()
    payload = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "result": {"callers": ["src/extra_caller.py"], "callees": []},
        }
    ).encode("utf-8")

    def _serve() -> None:
        try:
            while not stop.is_set():
                try:
                    conn, _ = srv.accept()
                except TimeoutError:
                    continue
                except OSError:
                    break
                with conn:
                    conn.settimeout(0.5)
                    _ = conn.recv(4096)
                    conn.sendall(payload + b"\n")
        finally:
            srv.close()

    t = threading.Thread(target=_serve, daemon=True)
    t.start()
    try:
        monkeypatch.setenv("GITNEXUS_API_URL", f"tcp://127.0.0.1:{port}")
        online_res = stage_filtered_diff(repo, base_rev=base_sha)
    finally:
        stop.set()
        t.join(timeout=1.0)

    assert online_res.signatures_path is not None
    online_sig = online_res.signatures_path.read_text(encoding="utf-8")
    assert "`gitnexus+dirty_ast`" in online_sig
    assert "### `src/extra_caller.py` (`caller`)" in online_sig
    assert "`def remote_hook(event: str) -> None`" in online_sig


def test_stage_diff_respects_diff_excludes_balances_callees_and_skips_empty_neighbors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "repo"
    (repo / "src").mkdir(parents=True)
    (repo / "packages" / "api-client" / "src" / "generated").mkdir(parents=True)
    (repo / "packages" / "api-client" / "src" / "generated" / "client.ts").write_text(
        "export const genClient = () => 1;\n", encoding="utf-8"
    )
    (repo / "src" / "leaf_callee.py").write_text(
        "def leaf_api(x: int) -> int:\n    return x\n", encoding="utf-8"
    )
    (repo / "src" / "empty_mod.py").write_text("CONST_ONLY = 1\n", encoding="utf-8")
    (repo / "src" / "mutual.py").write_text(
        "from src.app import run\n\ndef mutual_fn() -> int:\n    return run()\n",
        encoding="utf-8",
    )
    (repo / "src" / "app.py").write_text("def run() -> int:\n    return 1\n", encoding="utf-8")
    (repo / "src" / "app_ui.ts").write_text("export const v = 1;\n", encoding="utf-8")
    for i in range(13):
        (repo / "src" / f"caller_{i:02d}.py").write_text(
            f"from src.app import run\ndef hook_{i:02d}() -> int:\n    return run()\n",
            encoding="utf-8",
        )
    for cmd in (
        ["git", "init"],
        ["git", "config", "user.email", "test@example.com"],
        ["git", "config", "user.name", "Test"],
        ["git", "add", "."],
        ["git", "commit", "-m", "init"],
    ):
        subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True)
    base_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()

    (repo / "src" / "app.py").write_text(
        "from src.empty_mod import CONST_ONLY\n"
        "from src.leaf_callee import leaf_api\n"
        "from src.mutual import mutual_fn\n\n"
        "def run() -> int:\n    return leaf_api(CONST_ONLY) + mutual_fn()\n",
        encoding="utf-8",
    )
    (repo / "src" / "app_ui.ts").write_text(
        "import { genClient } from '../packages/api-client/src/generated/client';\n"
        "export const v = genClient();\n",
        encoding="utf-8",
    )

    monkeypatch.delenv("GITNEXUS_API_URL", raising=False)
    res = stage_filtered_diff(repo, base_rev=base_sha)
    assert res.signatures_path is not None
    sig_text = res.signatures_path.read_text(encoding="utf-8")
    assert "packages/api-client/src/generated/client.ts" not in sig_text
    assert "src/empty_mod.py" not in sig_text
    assert "### `src/leaf_callee.py` (`callee`)" in sig_text
    assert "`def leaf_api(x: int) -> int`" in sig_text
    assert sig_text.count("### `src/mutual.py`") == 1
    assert "### `src/mutual.py` (`caller/callee`)" in sig_text


@lru_cache(maxsize=1)
def _load_config_utils() -> Any:
    spec = importlib.util.spec_from_file_location("bmad_config_utils", CONFIG_UTILS_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _resolve_skill(skill: str, *, check: bool = False) -> dict[str, object]:
    cfg = _load_config_utils()
    sdir = (REPO_ROOT / ".agents" / "skills" / skill).resolve()
    fn = cfg.check_customization if check else cfg.load_customization_for_roots
    parsed = fn((REPO_ROOT,), sdir)
    assert isinstance(parsed, dict)
    return {str(k): v for k, v in parsed.items()}


_CHECKED_SKILLS = (
    "bmad-build",
    "bmad-build-auto",
    "bmad-code-review",
    "bmad-review",
    "bmad-agent-dev",
)


@pytest.mark.parametrize("skill", _CHECKED_SKILLS)
def test_bmad_custom_overrides_pass_schema_check(skill: str) -> None:
    report = _resolve_skill(skill, check=True)
    assert report["ok"] is True
    assert report["errors"] == []
    assert report["warnings"] == []


@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto", "bmad-code-review"])
def test_bmad_custom_persistent_facts_explicitly_supersede_upstream_defaults(skill: str) -> None:
    merged = _resolve_skill(skill)
    wf = merged["workflow"]
    assert isinstance(wf, dict)
    facts = [str(x) for x in wf["persistent_facts"]]
    assert len(facts) == len(set(facts))
    facts_text = "\n".join(facts)
    assert "SUPERSEDES" in facts_text
    assert 'Model="flash"' in facts_text
    assert 'Model="pro"' in facts_text
    assert "stage-diff" in facts_text
    assert ".agent_check/tmp/" in facts_text
    if skill in ("bmad-build", "bmad-build-auto"):
        assert "review_loop_iteration > 2" in facts_text
        assert "implementation_handoff" in wf
        assert len(wf["quick_lenses"]) >= 1
        assert any(lens["id"] == "arch-orcia" for lens in wf["thorough_lenses"])
        assert "agent_check.py close-story" in wf["on_complete"]
        assert "> .agent_check/token_report.json" not in wf["on_complete"]
        for tok in ("Hybrid", "<= 12", "bmad-dev-worker", "thorough", "Tier-1", "epic closure"):
            assert tok in facts_text


def test_rules_toml_deduplication_and_non_code_skill_scoping() -> None:
    custom_dir = REPO_ROOT / "_bmad" / "custom"
    rules_data = tomllib.loads((custom_dir / "rules.toml").read_text(encoding="utf-8"))
    assert "orcia-q08-checkpoint1-rotation" not in [r["id"] for r in rules_data["rules"]]

    code_rev_raw = (custom_dir / "bmad-code-review.toml").read_text(encoding="utf-8")
    code_rev = tomllib.loads(code_rev_raw)["workflow"]
    assert "persistent_facts" not in code_rev
    assert "quick_lenses" not in code_rev
    assert [lens["id"] for lens in code_rev["thorough_lenses"]] == ["intent-alignment"]
    for fname in ("bmad-build.toml", "bmad-build-auto.toml"):
        raw_txt = (custom_dir / fname).read_text(encoding="utf-8")
        assert "Tiered Reviewer Model Routing" not in raw_txt
        assert "R-READ-05" not in raw_txt

    build_wf = _resolve_skill("bmad-build")["workflow"]
    assert isinstance(build_wf, dict)
    q08_items = [*build_wf["persistent_facts"], *build_wf["activation_steps_append"]]
    assert sum("Approve and stop" in item for item in q08_items) == 1

    excluded = ("bmad-brainstorming", "bmad-party-mode", "bmad-forge-idea") + (
        "bmad-ingest",
        "bmad-shard-pro",
        "bmad-advanced-elicitation",
    )
    for skill in excluded:
        for rule in rules_data["rules"]:
            raw_match = rule["match"]
            patterns = [raw_match] if isinstance(raw_match, str) else list(raw_match)
            assert not any(fnmatch.fnmatchcase(skill, pat) for pat in patterns), (
                f"{skill} unexpectedly matched rule {rule['id']}"
            )
        if not (REPO_ROOT / ".agents" / "skills" / skill / "customize.toml").is_file():
            continue
        wf = _resolve_skill(skill)["workflow"]
        assert isinstance(wf, dict)
        facts_text = "\n".join(wf.get("persistent_facts", []))
        for forbidden in ("GOVERNANCE-SSOT.md", "DEBUG_PRINT_LIMIT", "R-CORE-01", "Q-07"):
            assert forbidden not in facts_text


@pytest.mark.story("ORC-02")
@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto"])
def test_bmad_build_stateless_fixer_precedence_and_worker_hygiene(skill: str) -> None:
    wf = _resolve_skill(skill)["workflow"]
    assert isinstance(wf, dict)
    facts_text = "\n".join(wf["persistent_facts"])
    assert "ORCIA Precedence — Stateless Fixer Only" in facts_text
    assert "step-04-review.md L87" in facts_text and "step-03-implement.md L31" in facts_text
    assert all(t in facts_text for t in ("bmad-dev-worker", "bmad-fixer-worker"))
    assert 'Model="flash"' in facts_text and "1 focused attempt" in facts_text
    steps_text = "\n".join(wf["activation_steps_append"])
    assert "gate_verdict.json" in steps_text and "1-line `post-worker` verdict" in steps_text
    assert "Isolated Gate Turns" in facts_text and "isolated turn" in facts_text
    assert ("Approve and stop" in facts_text) is (skill == "bmad-build")
    assert skill == "bmad-build" or "wave-boundary stop" in facts_text
    assert ".agent_check/tmp/scout_pack-<story_id>.md" in steps_text and "<= 1,300" in steps_text
    assert "baseline_revision:" in steps_text and "# pragma: allowlist secret" in steps_text
    assert "agent_check.py close-story" in str(wf["on_complete"])
    assert "Step 9" in str(wf["on_complete"])
    handoff = wf["implementation_handoff"]
    for tok in (
        "agent_check.py impact --files",
        "never full `tests/integration/ -n 4`",
        "never chain commands with `&&`",
        "1 `.venv/bin/ruff format`",
        "changed hunks",
        "<= 400 L",
        "no `<= 350 L` golfing",
    ):
        assert tok in handoff


@pytest.mark.story("ORC-02")
@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto", "bmad-code-review"])
def test_bmad_review_lenses_enforce_blind_json_and_diff_scoped_guardrails(skill: str) -> None:
    wf = _resolve_skill(skill)["workflow"]
    assert isinstance(wf, dict)
    lenses = {
        lens["id"]: lens["instruction"] for lens in [*wf["quick_lenses"], *wf["thorough_lenses"]]
    }
    guardrails = ("agent_check.py static", "pytest", "ruff", "mypy") + (
        "unmodified governance",
        "re-read diff-visible",
    )
    hunter = lenses["edge-case-hunter"]
    for tok in ("edge-case-hunter.md", "{claims_file}", "Step 5", "raw JSON array", *guardrails):
        assert tok in hunter
    for forbidden in ("Markdown", "{plan_file}", "Code Map", "gate_verdict.json"):
        assert forbidden not in hunter
    for lens_id in ("quick", "arch-orcia", "verification-gap"):
        assert all(
            tok in lenses[lens_id]
            for tok in ("## Code Map", "post-worker", "gate_verdict.json", *guardrails)
        )
    if lenses["intent-alignment"]:
        assert all(tok in lenses["intent-alignment"] for tok in guardrails)


def test_epic_run_workflow_template_and_bmad_agent_dev_hardening() -> None:
    template_md = (
        REPO_ROOT / "docs" / "agent-playbooks" / "epic-run-workflow-template.md"
    ).read_text(encoding="utf-8")
    agent_dev_toml = (REPO_ROOT / "_bmad" / "custom" / "bmad-agent-dev.toml").read_text(
        encoding="utf-8"
    )
    build_auto_toml = (REPO_ROOT / "_bmad" / "custom" / "bmad-build-auto.toml").read_text(
        encoding="utf-8"
    )
    ssot_md = (REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").read_text(
        encoding="utf-8"
    )
    required_tokens = (
        "100k–120k",
        "40–45",
        "{plan_file}",
        ".agent_check/gate_verdict.json",
        "close-story",
        "9a",
        "9d",
        "R-CORE-12",
        "&&",
        "scripts/agent_search.py",
        "gate --profile post-worker",
        "15–20",
        ".agent_check/tmp/diff-*.diff",
        "quick",
        "Q-08b",
    )
    for name, text in (
        ("epic-run-workflow-template.md", template_md),
        ("bmad-agent-dev.toml", agent_dev_toml),
        ("bmad-build-auto.toml", build_auto_toml),
        ("GOVERNANCE-SSOT.md", ssot_md),
    ):
        for tok in required_tokens:
            assert tok in text, f"Missing '{tok}' in {name}"


def test_orcia_run_epic_skill_and_story_scoped_telemetry_contract() -> None:
    template_md = (
        REPO_ROOT / "docs" / "agent-playbooks" / "epic-run-workflow-template.md"
    ).read_text(encoding="utf-8")
    skill_path = REPO_ROOT / ".agents" / "skills" / "orcia-run-epic" / "SKILL.md"
    assert skill_path.is_file()
    skill_md = skill_path.read_text(encoding="utf-8")
    agent_dev_toml = (REPO_ROOT / "_bmad" / "custom" / "bmad-agent-dev.toml").read_text(
        encoding="utf-8"
    )
    assert len(skill_md.splitlines()) <= 60
    assert "name: orcia-run-epic" in skill_md
    assert "STORY_SCHEMA =" not in skill_md
    for tok in (
        "docs/agent-playbooks/epic-run-workflow-template.md",
        "R-CORE-12",
        "run_quick_hotfix",
        "100k",
        "after:",
        "plan_conv_id",
        "baseline_revision",
        "--conv",
        "agent_finops_audit.py",
        "--git-range",
    ):
        assert tok in skill_md, f"Missing '{tok}' in orcia-run-epic SKILL.md"

    shared_tokens = (
        "plan_conv_id",
        "exec_conv_ids",
        "close-story",
        "orchestrator",
        "agent_finops_audit.py --conv",
        "60k",
        "idle_ttl_expiry",
        "bookkeeping",
    )
    for name, text in (
        ("epic-run-workflow-template.md", template_md),
        ("orcia-run-epic/SKILL.md", skill_md),
        ("bmad-agent-dev.toml", agent_dev_toml),
    ):
        assert "/home/" not in text, f"Unexpected /home/ path in {name}"
        for tok in shared_tokens:
            assert tok in text, f"Missing '{tok}' in {name}"


def _write_transcript_rows(brain: Path, conv_id: str, rows: list[dict[str, Any]]) -> Path:
    tpath = brain / conv_id / ".system_generated" / "logs" / "transcript.jsonl"
    tpath.parent.mkdir(parents=True, exist_ok=True)
    tpath.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return tpath


def _planner_row(ts: str) -> dict[str, Any]:
    return {
        "type": "PLANNER_RESPONSE",
        "created_at": ts,
        "model": "gemini-helium-high",
        "input_tokens": 100,
        "cache_read_tokens": 50,
        "output_tokens": 20,
    }


def test_close_story_token_report_does_not_sweep_sibling_run_workflow_workers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    brain = tmp_path / "brain"
    orch_id = "11111111-1111-1111-1111-111111111111"
    s1_worker = "22222222-2222-2222-2222-222222222222"
    s1_research = "33333333-3333-3333-3333-333333333333"
    s1_closure = "44444444-4444-4444-4444-444444444444"
    s2_worker = "55555555-5555-5555-5555-555555555555"
    s2_research = "66666666-6666-6666-6666-666666666666"

    _write_transcript_rows(
        brain,
        orch_id,
        [
            {
                **_planner_row("2026-12-22T10:00:00Z"),
                "tool_calls": [{"name": "run_workflow", "args": {}}],
            },
            {
                "type": "SYSTEM_MESSAGE",
                "created_at": "2026-12-22T10:30:00Z",
                "content": "workflow finished",
            },
        ],
    )
    _write_transcript_rows(brain, s1_worker, [_planner_row("2026-12-22T10:05:00Z")])
    _write_transcript_rows(
        brain,
        s1_research,
        [
            {
                "type": "SYSTEM_MESSAGE",
                "step_index": 0,
                "created_at": "2026-12-22T10:06:00Z",
                "content": f"From sender={s1_worker} inspect diff",
            },
            _planner_row("2026-12-22T10:06:05Z"),
        ],
    )
    _write_transcript_rows(brain, s1_closure, [_planner_row("2026-12-22T10:12:00Z")])
    _write_transcript_rows(brain, s2_worker, [_planner_row("2026-12-22T10:15:00Z")])
    _write_transcript_rows(
        brain,
        s2_research,
        [
            {
                "type": "SYSTEM_MESSAGE",
                "step_index": 0,
                "created_at": "2026-12-22T10:16:00Z",
                "content": f"From sender={s2_worker} inspect diff",
            },
            _planner_row("2026-12-22T10:16:05Z"),
        ],
    )

    db = tmp_path / "conversation_summaries.db"
    conn = sqlite3.connect(db)
    try:
        conn.execute(
            "CREATE TABLE conversation_summaries ("
            "conversation_id TEXT, project_id TEXT, agent_name TEXT, "
            "last_user_input_time TEXT, last_modified_time TEXT)"
        )
        conn.executemany(
            "INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?)",
            [
                (orch_id, "proj-epic", "self", "2026-12-22T10:00:00Z", "2026-12-22T10:30:00Z"),
                (s1_worker, "proj-epic", "self", "2026-12-22T10:05:00Z", "2026-12-22T10:10:00Z"),
                (s1_closure, "proj-epic", "self", "2026-12-22T10:12:00Z", "2026-12-22T10:14:00Z"),
                (s2_worker, "proj-epic", "self", "2026-12-22T10:15:00Z", "2026-12-22T10:20:00Z"),
            ],
        )
        conn.commit()
    finally:
        conn.close()

    monkeypatch.delenv("ANTIGRAVITY_CONVERSATION_ID", raising=False)
    monkeypatch.delenv("ORCIA_TRANSCRIPTS_DIR", raising=False)

    expected_story_ids = {s1_worker, s1_closure, s1_research}
    convs, files = resolve_target_transcripts(
        brain,
        raw_convs=[s1_worker, s1_closure],
        plan_path=None,
        env_conv_id=None,
        summaries_db=db,
        include_subagents=True,
    )
    assert set(convs) == {s1_worker, s1_closure}
    matched_ids = {p.parents[2].name for p in files}
    assert matched_ids == expected_story_ids

    out_json = tmp_path / "story_token_report.json"
    rc = agent_token_report.main(
        [
            "--transcripts-dir",
            str(brain),
            "--summaries-db",
            str(db),
            "--conv",
            s1_worker,
            "--conv",
            s1_closure,
            "--format",
            "json",
            "--output",
            str(out_json),
        ]
    )
    assert rc == 0
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["conversations_matched"] == 3
    assert set(payload["matched_conv_ids"]) == expected_story_ids

    _, _, wf_children = resolve_target_transcripts_with_workflow(
        brain,
        raw_convs=[orch_id],
        plan_path=None,
        env_conv_id=None,
        summaries_db=db,
    )
    assert set(wf_children) == {s1_worker, s1_closure, s2_worker}

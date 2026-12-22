"""Regression tests for BMAD v7.2 output_folder layout and P0-1/P0-2 contracts."""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from types import ModuleType

REPO_ROOT = Path(__file__).resolve().parents[3]
TICKETS_SCRIPT = REPO_ROOT / "_bmad" / "method" / "scripts" / "tickets.py"
RESOLVE_CONFIG_SCRIPT = REPO_ROOT / "_bmad" / "scripts" / "resolve_config.py"


def _load_tickets_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("bmad_tickets_under_test", TICKETS_SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.load_shared(argparse.Namespace(project_root=str(REPO_ROOT), no_workspace=True))
    return mod


def _write_epic(epic_dir: Path, *, title: str) -> None:
    epic_dir.mkdir(parents=True, exist_ok=True)
    (epic_dir / f"{epic_dir.name}.md").write_text(
        f"---\ntype: epic\ntitle: {title}\nstatus: in-progress\n---\n\n# {title}\n",
        encoding="utf-8",
    )
    tdir = epic_dir / "tickets"
    tdir.mkdir(parents=True, exist_ok=True)
    (tdir / "tickets.toml").write_text(
        f'[[entry]]\nid = 1\ntype = "story"\ntitle = "{title} Story 1"\n'
        'description = "Sample story."\nverify = "Sample check."\nrefine = false\n',
        encoding="utf-8",
    )


def test_configured_output_folder_is_not_named_tickets() -> None:
    cfg = tomllib.loads(
        (REPO_ROOT / "_bmad" / "custom" / "config.toml").read_text(encoding="utf-8")
    )
    raw_output = str(cfg["core"]["output_folder"])
    assert Path(raw_output.replace("{project-root}", str(REPO_ROOT))).name != "tickets"
    assert raw_output == "{project-root}/docs/implementation-artifacts/bmad"

    proc = subprocess.run(
        [
            sys.executable,
            str(RESOLVE_CONFIG_SCRIPT),
            "--project-root",
            str(REPO_ROOT),
            "--no-workspace",
            "--root",
            str(REPO_ROOT / ".agents" / "skills"),
            "--key",
            "core.output_folder",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    resolved = json.loads(proc.stdout)["core.output_folder"]
    assert resolved == "{project-root}/docs/implementation-artifacts/bmad"


def test_standalone_epic_under_configured_output_folder_has_no_false_parent(
    tmp_path: Path,
) -> None:
    tickets = _load_tickets_module()
    output_dir = tmp_path / "docs" / "implementation-artifacts" / "bmad"
    output_dir.mkdir(parents=True)
    (output_dir / "brainstorm-notes.md").write_text("# Brainstorm\n", encoding="utf-8")

    epic_dir = output_dir / "epic-sample"
    _write_epic(epic_dir, title="Standalone Sample Epic")

    tree = tickets.load_tree(epic_dir)
    assert tree["initiative"] is None
    assert tree["scope"] == "epic-sample"
    assert list(tree["folders"].keys()) == ["epic-sample"]
    assert len(tree["tickets"]) == 1
    assert tickets.container_of(output_dir) == output_dir


def test_nested_initiative_coexists_with_standalone_epic_without_collision(
    tmp_path: Path,
) -> None:
    tickets = _load_tickets_module()
    output_dir = tmp_path / "docs" / "implementation-artifacts" / "bmad"
    standalone_epic = output_dir / "epic-sample"
    _write_epic(standalone_epic, title="Standalone Sample Epic")

    initiative_dir = output_dir / "initiative-alpha"
    initiative_dir.mkdir(parents=True)
    (initiative_dir / "initiative-alpha.md").write_text(
        "---\ntype: initiative\ntitle: Alpha Initiative\nstatus: in-progress\n---\n\n"
        "# Alpha Initiative\n",
        encoding="utf-8",
    )
    init_tdir = initiative_dir / "tickets"
    init_tdir.mkdir()
    (init_tdir / "tickets.toml").write_text(
        '[[epic]]\nid = 1\nslug = "epic-nested"\ntitle = "Nested Epic"\n',
        encoding="utf-8",
    )
    nested_epic = init_tdir / "epic-nested"
    _write_epic(nested_epic, title="Nested Epic")

    nested_tree = tickets.load_tree(nested_epic)
    assert nested_tree["initiative"] == initiative_dir
    assert nested_tree["scope"] == "epic-nested"
    assert set(nested_tree["folders"].keys()) == {"epic-nested"}
    assert "epic-sample" not in nested_tree["folders"]

    initiative_tree = tickets.load_tree(initiative_dir)
    assert initiative_tree["initiative"] == initiative_dir
    assert list(initiative_tree["containers"].keys()) == ["epic-nested"]


def test_bmad_custom_contracts_p0_1_and_p0_2() -> None:
    rules_text = (REPO_ROOT / "_bmad" / "custom" / "rules.toml").read_text(encoding="utf-8")
    assert "container_of()" not in rules_text
    assert "docs/implementation-artifacts/tickets" not in rules_text

    for filename in ("bmad-build.toml", "bmad-build-auto.toml"):
        data = tomllib.loads(
            (REPO_ROOT / "_bmad" / "custom" / filename).read_text(encoding="utf-8")
        )
        on_complete = str(data["workflow"]["on_complete"])
        assert "{plan_file}" in on_complete
        assert "built" in on_complete
        assert "done" in on_complete
        assert "blocked" in on_complete
        assert "--base-rev" in on_complete
        assert "agent_check.py close-story" in on_complete
        assert "Step 9" in on_complete
        assert "git status --porcelain" in on_complete
        assert "git push" in on_complete
        assert "docs/implementation-artifacts/tickets" not in on_complete

    step9_tokens = (
        "9a",
        "9b",
        "9c",
        "9d",
        "git add",
        "git diff --cached --quiet",
        "git commit",
        "git status --porcelain",
        "&&",
        "git push",
    )
    q08b_fact_tokens = ("Q-08b", "> 200k", "idle > 5 min", "0.35M WtU")
    q08b_md_tokens = ("Q-08b", "> 200k", "idle `> 5 min`", "0.35M WtU")
    for filename in ("bmad-build.toml", "bmad-build-auto.toml"):
        wf = tomllib.loads((REPO_ROOT / "_bmad" / "custom" / filename).read_text(encoding="utf-8"))[
            "workflow"
        ]
        wf_on_complete = str(wf["on_complete"])
        wf_facts = "\n".join(str(x) for x in wf["persistent_facts"])
        assert all(tok in wf_facts for tok in q08b_fact_tokens), (
            f"Q-08b facts missing in {filename}"
        )
        assert all(tok in wf_on_complete for tok in q08b_md_tokens), (
            f"Q-08b on_complete missing in {filename}"
        )
        assert all(tok in wf_on_complete for tok in step9_tokens), (
            f"Step 9 sub-steps missing in {filename}"
        )

    strat_txt = (REPO_ROOT / "docs" / "strategy" / "strategie-agentique-hybride.md").read_text(
        encoding="utf-8"
    )
    assert all(tok in strat_txt for tok in q08b_md_tokens)
    assert all(tok in strat_txt for tok in step9_tokens)
    assert all(
        tok in strat_txt
        for tok in ("ts-typecheck", "ui-vitest-audits", "<plan_uuid>,<exec_a_uuid>,<exec_b_uuid>")
    )

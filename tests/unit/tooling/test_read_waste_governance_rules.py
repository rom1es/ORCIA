"""Unit tests for Axis 2-4 scout symbol manifest and read/edit governance rules."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest
from scripts.check_agent_rules import lint_agent_rules
from scripts.scout_pack import build_scout_pack

REPO_ROOT = Path(__file__).resolve().parents[3]
CONFIG_UTILS_PATH = REPO_ROOT / "_bmad" / "scripts" / "config_utils.py"


def _load_config_utils() -> Any:
    spec = importlib.util.spec_from_file_location("bmad_config_utils", CONFIG_UTILS_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_wf(skill: str) -> dict[str, Any]:
    config_utils = _load_config_utils()
    skill_dir = (REPO_ROOT / ".agents" / "skills" / skill).resolve()
    parsed = config_utils.load_customization_for_roots((REPO_ROOT,), skill_dir)
    assert isinstance(parsed, dict)
    wf = parsed["workflow"]
    assert isinstance(wf, dict)
    return wf


def test_agent_rules_lint_passes_with_unique_read_and_edit_rule_ids() -> None:
    assert lint_agent_rules(REPO_ROOT) == []
    ssot = (REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").read_text(
        encoding="utf-8"
    )
    for rid in (
        "[R-READ-05]",
        "[R-READ-06]",
        "[R-EDIT-01]",
        "[R-READ-07]",
        "[R-READ-08]",
        "[R-READ-09]",
    ):
        assert rid in ssot


@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto"])
def test_build_workflows_enforce_exec_zero_source_read_edit_batching_and_pagination(
    skill: str,
) -> None:
    wf = _load_wf(skill)
    facts_text = "\n".join(str(x) for x in wf["persistent_facts"])
    assert "R-READ-05" in facts_text
    assert "<leaf-stem>-plan.md" in facts_text

    agents_md = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "StartLine=prev_EndLine+1" in agents_md
    assert "scripts/agent_search.py" in agents_md
    assert "gate_verdict.json" in agents_md
    assert "edit_file(Edits=[...])" in agents_md

    handoff = str(wf["implementation_handoff"])
    assert "scout_pack-<story_id>.md" in handoff
    assert "R-READ-07" in handoff
    assert "R-READ-08" in handoff
    assert "R-EDIT-01" in handoff
    assert "edit_file(Edits=[...])" in handoff
    assert "skip confirmatory `read_file`" in handoff


@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto", "bmad-code-review"])
def test_review_lenses_enforce_diff_anchored_inspection_without_full_rereads(
    skill: str,
) -> None:
    wf = _load_wf(skill)
    lenses = [*wf["quick_lenses"], *wf["thorough_lenses"]]
    active = [lens for lens in lenses if lens.get("instruction")]
    assert len(active) >= 4
    for lens in active:
        inst = str(lens["instruction"])
        assert "R-READ-06" in inst
        assert "{diff_file}" in inst
        assert "targeted symbol line ranges" in inst


def test_scout_pack_emits_compact_symbol_and_line_range_manifest_for_py_and_ts(
    tmp_path: Path,
) -> None:
    py_file = tmp_path / "scripts" / "sample_mod.py"
    py_file.parent.mkdir(parents=True, exist_ok=True)
    py_file.write_text(
        "class WidgetSvc:\n"
        "    def run(self) -> int:\n"
        "        return 1\n\n"
        "def helper_fn() -> str:\n"
        "    return 'ok'\n\n"
        "async def async_job() -> None:\n"
        "    return None\n",
        encoding="utf-8",
    )
    ts_file = tmp_path / "apps" / "web" / "src" / "widget.ts"
    ts_file.parent.mkdir(parents=True, exist_ok=True)
    ts_file.write_text(
        "export const LIMIT = 10;\n\n"
        "export function calcTotal(a: number): number {\n"
        "  return a + 1;\n"
        "}\n\n"
        "export interface WidgetProps {\n"
        "  id: string;\n"
        "}\n\n"
        "export const buildLabel = (name: string) => (\n"
        "  name.trim()\n"
        ");\n",
        encoding="utf-8",
    )

    pack = build_scout_pack(
        tmp_path, targets=["scripts/sample_mod.py", "apps/web/src/widget.ts"], queries=[]
    )
    assert "### Symbol & Line-Range Manifest" in pack
    assert "| Slice (`path:start-end`) | Symbol |" in pack
    for expected_row in (
        "| `scripts/sample_mod.py:1-3` | `class WidgetSvc` |",
        "| `scripts/sample_mod.py:2-3` | `WidgetSvc.run` |",
        "| `scripts/sample_mod.py:5-6` | `def helper_fn` |",
        "| `scripts/sample_mod.py:8-9` | `async def async_job` |",
        "| `apps/web/src/widget.ts:1-1` | `export LIMIT` |",
        "| `apps/web/src/widget.ts:3-5` | `export calcTotal` |",
        "| `apps/web/src/widget.ts:7-9` | `export WidgetProps` |",
        "| `apps/web/src/widget.ts:11-13` | `export buildLabel` |",
    ):
        assert expected_row in pack


def test_wave3_fin03_hygiene_and_arch_orcia_td3_caps() -> None:
    build_txt = (REPO_ROOT / "_bmad" / "custom" / "bmad-build.toml").read_text(encoding="utf-8")
    ssot_txt = (REPO_ROOT / "docs" / "agent-playbooks" / "GOVERNANCE-SSOT.md").read_text("utf-8")
    fin03_tokens = (
        "fmt-fix",
        "impact --files",
        "exit_plan_mode",
        "backgrounding",
        "serial raw `pytest`",
        "&&",
        "confirmatory",
    )
    for doc in (build_txt, ssot_txt):
        assert all(tok in doc for tok in fin03_tokens)
        assert "deep <= 7%" in doc and "diff-<short_sha>-signatures.md" in doc

    for skill in ("bmad-build", "bmad-build-auto"):
        wf = _load_wf(skill)
        facts = "\n".join(str(x) for x in wf["persistent_facts"])
        handoff = str(wf["implementation_handoff"])
        assert all(tok in facts for tok in fin03_tokens)
        assert all(
            tok in handoff
            for tok in (
                "fmt-fix",
                "impact --files",
                "exit_plan_mode",
                "backgrounding",
                "serial raw `pytest`",
                "&&",
                "confirmatory",
            )
        )


@pytest.mark.parametrize("skill", ["bmad-build", "bmad-build-auto", "bmad-code-review"])
def test_arch_orcia_caps_and_narrow_triggers(skill: str) -> None:
    wf = _load_wf(skill)
    arch = next(lens for lens in wf["thorough_lenses"] if lens.get("id") == "arch-orcia")
    inst = str(arch["instruction"])
    assert all(
        tok in inst
        for tok in (
            "<= 12 turns",
            "<= 15 `read_file` calls",
            "diff-<short_sha>-signatures.md",
            "deep <= 7%",
            "Tier-1",
            "contract/schema",
            "epic",
        )
    )

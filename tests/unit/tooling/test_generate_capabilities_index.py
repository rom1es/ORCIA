"""Unit tests for `scripts/generate_capabilities_index.py` and v6/v7 archive hygiene."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml  # type: ignore[import-untyped]

REPO_ROOT = Path(__file__).resolve().parents[3]
GEN_SCRIPT = REPO_ROOT / "scripts" / "generate_capabilities_index.py"
LIVE_REGISTRY = REPO_ROOT / "docs" / "product" / "capabilities.yaml"
LIVE_INDEX = REPO_ROOT / "docs" / "product" / "capabilities-index.md"


def _load_generator() -> Any:
    if "generate_capabilities_index" in sys.modules:
        return sys.modules["generate_capabilities_index"]
    spec = importlib.util.spec_from_file_location("generate_capabilities_index", GEN_SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["generate_capabilities_index"] = module
    spec.loader.exec_module(module)
    return module


def test_render_table_sorting_truncation_pipes_and_e2e_counts(tmp_path: Path) -> None:
    gen = _load_generator()
    reg_path = tmp_path / "capabilities.yaml"
    long_title = "A" * 85
    payload = {
        "capabilities": [
            {
                "id": "CAP-10",
                "title": "Feature Ten | With Pipe",
                "kind": "feature",
                "status": "live",
                "verification": "runtime",
                "uj": ["UJ-2", "UJ-5"],
                "tests": [
                    "tests/unit/test_a.py",
                    "apps/web/e2e/11-smoke.spec.ts",
                    "apps/web/e2e/21-feature.spec.ts",
                ],
            },
            {
                "id": "CAP-2",
                "title": long_title,
                "kind": "foundation",
                "status": "planned",
                "verification": "docs",
                "tests": ["tests/unit/test_foundation.py"],
            },
            {
                "id": "CAP-MISC",
                "title": "Misc Cap",
                "kind": "feature",
                "status": "live",
                "verification": "api",
                "uj": [],
            },
        ]
    }
    reg_path.write_text(yaml.safe_dump(payload, sort_keys=False), encoding="utf-8")

    rendered = gen.render_capabilities_index(reg_path)
    assert gen.GENERATED_BANNER in rendered
    assert "Total: **3** capabilities (**2** live, **1** runtime)" in rendered
    assert "Grep `CAP-xxx` in `docs/product/capabilities.yaml`" in rendered

    rows = [line for line in rendered.splitlines() if line.startswith("| `CAP-")]
    assert len(rows) == 3
    # Numeric sort puts CAP-2 before CAP-10, and non-numeric fallback last
    assert rows[0].startswith("| `CAP-2` |")
    assert rows[1].startswith("| `CAP-10` |")
    assert rows[2].startswith("| `CAP-MISC` |")

    # Truncation <= 70 chars with ellipsis & foundation empty UJs -> "—"
    assert ("A" * 69 + "…") in rows[0]
    assert "| foundation | planned | docs | — | 0 |" in rows[0]
    # Pipe sanitized to " / " and E2E spec count == 2
    assert "Feature Ten / With Pipe" in rows[1]
    assert "| feature | live | runtime | UJ-2, UJ-5 | 2 |" in rows[1]


def test_check_mode_passes_when_synced_and_fails_on_drift_or_invalid_yaml(tmp_path: Path) -> None:
    gen = _load_generator()
    reg_path = tmp_path / "capabilities.yaml"
    index_path = tmp_path / "capabilities-index.md"
    reg_path.write_text(
        yaml.safe_dump(
            {
                "capabilities": [
                    {
                        "id": "CAP-001",
                        "title": "Sample",
                        "kind": "feature",
                        "status": "live",
                        "verification": "runtime",
                        "uj": ["UJ-1"],
                        "tests": ["apps/web/e2e/14-auth.spec.ts"],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )

    # Missing index -> exit 1
    assert gen.run(reg_path, index_path, check=True) == 1
    # Generate -> exit 0, then check -> exit 0
    assert gen.run(reg_path, index_path, check=False) == 0
    assert gen.run(reg_path, index_path, check=True) == 0
    # Drift -> exit 1
    index_path.write_text("stale\n", encoding="utf-8")
    assert gen.run(reg_path, index_path, check=True) == 1

    # Invalid YAML structure raises ValueError
    reg_path.write_text("not_a_list: true\n", encoding="utf-8")
    with pytest.raises(ValueError, match="capabilities"):
        gen.collect_rows(reg_path)

    # CLI main check on live repo
    assert gen.main(["--check"]) == 0


def test_live_capabilities_index_parity_and_size_budget() -> None:
    reg_data = yaml.safe_load(LIVE_REGISTRY.read_text(encoding="utf-8"))
    caps = reg_data["capabilities"]
    index_text = LIVE_INDEX.read_text(encoding="utf-8")
    gen = _load_generator()

    assert gen.GENERATED_BANNER in index_text
    assert LIVE_INDEX.stat().st_size <= 10_240

    rows = [line for line in index_text.splitlines() if line.startswith("| `CAP-")]
    assert len(rows) == len(caps)
    for cap in caps:
        assert f"| `{cap['id']}` |" in index_text


def test_v6_and_closed_v7_archive_isolation_hygiene() -> None:
    impl_root = REPO_ROOT / "docs" / "implementation-artifacts"
    planning_root = REPO_ROOT / "docs" / "planning-artifacts"
    archive_v6 = impl_root / "archive-v6"
    bmad_root = impl_root / "bmad"
    bmad_archive = bmad_root / "archive"

    assert not (impl_root / "archive").exists()
    assert list(impl_root.glob("spec-*.md")) == []
    assert list(impl_root.glob("epic-*.md")) == []
    assert list(impl_root.glob("*-status*.yaml")) == []
    assert not (impl_root / "migration-v7").exists()
    assert not (impl_root / "test-optimization-2026-11-27").exists()
    assert not (impl_root / "3-2s-dbos-spike-report.md").exists()
    assert not (planning_root / "epics.md").exists()
    assert not (planning_root / "epics").exists()
    assert not (planning_root / "product-brief.md").exists()
    assert not (planning_root / "research").exists()
    assert list(planning_root.glob("sprint-change-proposal-*.md")) == []
    assert (REPO_ROOT / "docs" / "strategy" / "strategie-agentique-hybride.md").is_file()
    assert (archive_v6 / "product-brief.md").is_file()
    assert len(list(archive_v6.glob("*-status*.yaml"))) == 2
    assert (archive_v6 / "epics.md").is_file()
    assert (archive_v6 / "epics").is_dir()
    assert (archive_v6 / "migration-v7").is_dir()
    assert (archive_v6 / "test-optimization-2026-11-27").is_dir()
    assert (archive_v6 / "3-2s-dbos-spike-report.md").is_file()
    assert (archive_v6 / "research" / "rework-from-exemple-2026-10-30.md").is_file()
    assert (
        bmad_archive / "epic-test-estate-optimization" / "epic-test-estate-optimization.md"
    ).is_file()
    assert not (bmad_archive / "epic-test-estate-optimization" / "deferred-work.md").exists()
    assert (bmad_archive / "epic-test-estate-optimization" / "tickets" / "tickets.toml").is_file()
    assert (
        bmad_archive
        / "epic-agent-orchestration-optimization"
        / "epic-agent-orchestration-optimization.md"
    ).is_file()
    assert "ORC-01 to ORC-03" in (
        bmad_archive
        / "epic-agent-orchestration-optimization"
        / "epic-agent-orchestration-optimization.md"
    ).read_text(encoding="utf-8")
    assert (
        bmad_archive / "epic-agent-orchestration-optimization" / "tickets" / "tickets.toml"
    ).is_file()
    assert not (bmad_root / "epic-test-estate-optimization").exists()
    assert not (bmad_root / "epic-agent-orchestration-optimization").exists()

    ux_dir = planning_root / "ux-designs" / "ux-ORCIA-2026-10-24"
    assert "status: active" in (ux_dir / "DESIGN.md").read_text(encoding="utf-8")
    exp_text = (ux_dir / "EXPERIENCE.md").read_text(encoding="utf-8")
    assert "status: active" in exp_text
    assert "../../../implementation-artifacts/archive-v6/product-brief.md" in exp_text
    assert (
        "../../../implementation-artifacts/archive-v6/research/rework-from-exemple-2026-10-30.md"
        in exp_text
    )
    assert "file://" not in exp_text
    spine_text = (REPO_ROOT / "docs" / "architecture" / "ARCHITECTURE-SPINE.md").read_text(
        encoding="utf-8"
    )
    assert "docs/implementation-artifacts/archive-v6/product-brief.md" in spine_text
    assert "file://" not in spine_text

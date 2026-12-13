"""Unit tests for Story 1 impact router prefix precision and DI hub hygiene."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from scripts.agent_check_lib.env import load_pyproject_pythonpath
from scripts.agent_check_lib.guardrails_config import (
    DEFAULT_BARREL_HUB_MODULES,
    load_guardrails_config,
)
from scripts.agent_check_lib.impact import (
    HUB_WIRING_SMOKE_TESTS,
    LIFESPAN_PG18_SMOKE_TESTS,
    _extract_imported_modules,
    _module_name_for_path,
    select_impacted_targets,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _collect_real_pg18_module_map(roots: list[Path]) -> dict[str, str]:
    module_to_rel: dict[str, str] = {}
    search_roots = [*roots, REPO_ROOT]
    for py_file in (REPO_ROOT / "tests" / "integration").rglob("test_*.py"):
        if "__pycache__" in py_file.parts:
            continue
        mod = _module_name_for_path(py_file, search_roots)
        if mod:
            module_to_rel[mod] = py_file.resolve().relative_to(REPO_ROOT).as_posix()
    return module_to_rel


def test_verified_di_hubs_in_defaults_and_repo_config() -> None:
    expected = {"orcia_api.dependencies._core_providers", "orcia_core.gates"}
    assert expected.issubset(DEFAULT_BARREL_HUB_MODULES)
    repo_cfg = load_guardrails_config(REPO_ROOT)
    assert expected.issubset(repo_cfg.barrel_hub_modules)


def test_repo_single_router_pg18_fanout_ceilings() -> None:
    roots = load_pyproject_pythonpath(REPO_ROOT)
    graph: tuple[dict[str, set[str]], dict[str, str]] = ({}, _collect_real_pg18_module_map(roots))

    health_plan = select_impacted_targets(
        REPO_ROOT,
        touched_files=["apps/api/src/orcia_api/routers/health.py"],
        precomputed_graph=graph,
    )
    assert len(health_plan.integration_tests) < 10
    assert "tests/integration/db/test_shared_topology_pg18.py" in health_plan.integration_tests

    ds_plan = select_impacted_targets(
        REPO_ROOT,
        touched_files=["apps/api/src/orcia_api/routers/workspace_datasources.py"],
        precomputed_graph=graph,
    )
    assert len(ds_plan.integration_tests) <= 15
    assert (
        "tests/integration/api/test_story_18_1_workspace_sources_postgres18.py"
        in ds_plan.integration_tests
    )
    assert (
        "tests/integration/test_story_31_2_pack_import_and_day0_postgres18_s3.py"
        not in ds_plan.integration_tests
    )


def test_repo_di_hub_isolation_for_gates_and_core_providers() -> None:
    roots = load_pyproject_pythonpath(REPO_ROOT)
    search_roots = [*roots, REPO_ROOT]
    reverse_graph: dict[str, set[str]] = defaultdict(set)
    module_to_rel = _collect_real_pg18_module_map(roots)

    scoped_files = (
        list((REPO_ROOT / "packages/orcia-core/src/orcia_core/gates").glob("*.py"))
        + list((REPO_ROOT / "apps/api/src/orcia_api/dependencies").glob("*.py"))
        + [
            REPO_ROOT / "apps/api/src/orcia_api/routers/health.py",
            REPO_ROOT / "apps/api/src/orcia_api/routers/auth.py",
            REPO_ROOT / "apps/api/src/orcia_api/routers/user_profile.py",
            REPO_ROOT / "apps/api/src/orcia_api/routers/workspace_datasources.py",
            REPO_ROOT / "apps/api/src/orcia_api/routers/gates.py",
            REPO_ROOT / "tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py",
        ]
    )
    for py_file in scoped_files:
        if not py_file.is_file():
            continue
        mod = _module_name_for_path(py_file, search_roots)
        if not mod:
            continue
        module_to_rel[mod] = py_file.resolve().relative_to(REPO_ROOT).as_posix()
        for imp in _extract_imported_modules(py_file):
            reverse_graph[imp].add(mod)
            if "." in imp:
                reverse_graph[imp.rsplit(".", 1)[0]].add(mod)

    graph = (reverse_graph, module_to_rel)
    hub_plan = select_impacted_targets(
        REPO_ROOT,
        touched_files=[
            "apps/api/src/orcia_api/dependencies/_core_providers.py",
            "packages/orcia-core/src/orcia_core/gates/__init__.py",
        ],
        precomputed_graph=graph,
    )
    assert hub_plan.integration_tests == []
    for smoke_test in HUB_WIRING_SMOKE_TESTS:
        assert smoke_test in hub_plan.python_tests

    old_hubs = DEFAULT_BARREL_HUB_MODULES - {
        "orcia_api.dependencies._core_providers",
        "orcia_core.gates",
    }
    tier2_old = select_impacted_targets(
        REPO_ROOT,
        touched_files=["packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py"],
        precomputed_graph=graph,
        barrel_hub_modules=old_hubs,
    )
    old_reasons = [r for rs in tier2_old.reasons.values() for r in rs]
    assert "router_prefix:apps/api/src/orcia_api/routers/auth.py" in old_reasons
    assert "router_prefix:apps/api/src/orcia_api/routers/user_profile.py" in old_reasons

    tier2_new = select_impacted_targets(
        REPO_ROOT,
        touched_files=["packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py"],
        precomputed_graph=graph,
    )
    assert "tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py" in tier2_new.python_tests
    new_reasons = [r for rs in tier2_new.reasons.values() for r in rs]
    assert "router_prefix:apps/api/src/orcia_api/routers/gates.py" in new_reasons
    for unrelated_router in (
        "apps/api/src/orcia_api/routers/health.py",
        "apps/api/src/orcia_api/routers/auth.py",
        "apps/api/src/orcia_api/routers/user_profile.py",
        "apps/api/src/orcia_api/routers/workspace_datasources.py",
    ):
        assert f"router_prefix:{unrelated_router}" not in new_reasons


def test_custom_barrel_hub_override_remains_authoritative(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "_bmad" / "custom").mkdir(parents=True)
    (repo / "packages" / "core" / "src" / "my_core").mkdir(parents=True)
    (repo / "tests" / "unit").mkdir(parents=True)
    (repo / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\npythonpath = ["packages/core/src", "."]\n',
        encoding="utf-8",
    )
    (repo / "packages" / "core" / "src" / "my_core" / "__init__.py").write_text(
        "", encoding="utf-8"
    )
    (repo / "packages" / "core" / "src" / "my_core" / "custom_hub.py").write_text(
        "VALUE = 1\n", encoding="utf-8"
    )
    (repo / "packages" / "core" / "src" / "my_core" / "consumer.py").write_text(
        "from my_core.custom_hub import VALUE\n", encoding="utf-8"
    )
    (repo / "tests" / "unit" / "test_consumer.py").write_text(
        "from my_core.consumer import VALUE\ndef test_c(): assert VALUE == 1\n",
        encoding="utf-8",
    )
    (repo / "_bmad" / "custom" / "eng-guardrails.toml").write_text(
        'barrel_hub_modules = ["my_core.custom_hub"]\n',
        encoding="utf-8",
    )

    plan = select_impacted_targets(
        repo,
        touched_files=["packages/core/src/my_core/custom_hub.py"],
        always_run_audits=(),
    )
    assert "tests/unit/test_consumer.py" not in plan.python_tests


def test_repo_lifespan_edits_select_curated_pg18_smoke_not_main_fanout() -> None:
    """REQ-09/INV-1: lifespan edits hit curated PG18 smoke + direct importers, not full fanout."""
    roots = load_pyproject_pythonpath(REPO_ROOT)
    search_roots = [*roots, REPO_ROOT]
    reverse_graph: dict[str, set[str]] = defaultdict(set)
    module_to_rel = _collect_real_pg18_module_map(roots)

    pg18_mods = set(module_to_rel)
    scoped_files = (
        list((REPO_ROOT / "apps/api/src/orcia_api/dependencies").glob("*.py"))
        + [REPO_ROOT / path for path in LIFESPAN_PG18_SMOKE_TESTS]
        + [
            REPO_ROOT / "apps/api/src/orcia_api/main.py",
            REPO_ROOT / "tests/unit/tooling/test_shared_test_infra.py",
            REPO_ROOT / "tests/unit/test_story_26_3_turn_reliability_and_async_loop.py",
            REPO_ROOT / "tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py",
        ]
    )
    for py_file in scoped_files:
        if not py_file.is_file() or "__pycache__" in py_file.parts:
            continue
        mod = _module_name_for_path(py_file, search_roots)
        if not mod:
            continue
        module_to_rel[mod] = py_file.resolve().relative_to(REPO_ROOT).as_posix()
        for imp in _extract_imported_modules(py_file):
            reverse_graph[imp].add(mod)
            if "." in imp:
                reverse_graph[imp.rsplit(".", 1)[0]].add(mod)
    reverse_graph["orcia_api.main"].update(pg18_mods)

    graph = (reverse_graph, module_to_rel)
    infra_plan = select_impacted_targets(
        REPO_ROOT,
        touched_files=["apps/api/src/orcia_api/dependencies/_lifespan_infra.py"],
        precomputed_graph=graph,
    )
    for unit_test in (
        "tests/unit/tooling/test_shared_test_infra.py",
        "tests/unit/test_story_26_3_turn_reliability_and_async_loop.py",
        "tests/unit/test_story_26_7_unified_turn_engine_and_mcp.py",
    ):
        assert unit_test in infra_plan.python_tests
    assert set(LIFESPAN_PG18_SMOKE_TESTS).issubset(infra_plan.integration_tests)
    assert len(infra_plan.integration_tests) < 20

    services_plan = select_impacted_targets(
        REPO_ROOT,
        touched_files=["apps/api/src/orcia_api/dependencies/_lifespan_services.py"],
        precomputed_graph=graph,
    )
    assert set(LIFESPAN_PG18_SMOKE_TESTS).issubset(services_plan.integration_tests)
    assert len(services_plan.integration_tests) < 20

"""Unit tests for Stage 3 combined coverage, xdist subprocess hook, and impact recall."""

from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest
from scripts.agent_check_lib.coverage_gate import (
    DIFF_COVER_MIN_PERCENT,
    TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT,
    TIER1_MODULE_RATCHET_FLOORS,
    TIER1_TARGET_BRANCH_PERCENT,
    TIER1_WAVE1_HARDENED_MODULES,
    cleanup_coverage_artifacts,
    evaluate_tier1_coverage_xml,
    match_tier1_domain,
    prepare_coverage_env,
    run_combined_diff_cover,
)
from scripts.agent_check_lib.env import ToolchainEnv, load_pyproject_pythonpath
from scripts.agent_check_lib.impact import (
    _build_reverse_import_graph,
    _is_public_router_rel,
    select_impacted_targets,
)
from scripts.agent_check_lib.runner_exec import CommandResult
from tests.unit.fakes.test_app_helpers import get_repo_source_index

pytestmark = pytest.mark.story("32.3")
REPO_ROOT = Path(__file__).resolve().parents[3]


def test_prepare_coverage_env_xdist_subprocess_hook_and_cleanup(tmp_path: Path) -> None:
    repo = tmp_path / "cov_repo"
    repo.mkdir()
    (repo / "pyproject.toml").write_text(
        "[tool.coverage.run]\nbranch = true\nparallel = true\n",
        encoding="utf-8",
    )
    (repo / "mod_cov.py").write_text(
        "def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8"
    )
    (repo / "test_mod_cov.py").write_text(
        "from mod_cov import add\n\n"
        "def test_add_one():\n    assert add(1, 2) == 3\n\n"
        "def test_add_two():\n    assert add(3, 4) == 7\n",
        encoding="utf-8",
    )

    cov_env = prepare_coverage_env(
        repo, {"PATH": os.environ.get("PATH", ""), "PYTHONPATH": str(repo)}
    )
    assert (repo / ".agent_check" / "cov_hook" / "sitecustomize.py").is_file()
    assert cov_env["COVERAGE_PROCESS_START"] == str(repo / "pyproject.toml")

    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--parallel-mode",
            "--branch",
            "--source",
            str(repo),
            "-m",
            "pytest",
            "test_mod_cov.py",
            "-n",
            "2",
            "--dist",
            "loadfile",
            "--no-cov",
            "-q",
        ],
        cwd=repo,
        env=cov_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    worker_shards = list(repo.glob(".coverage.*"))
    assert len(worker_shards) >= 2, f"Expected xdist worker shards, found: {worker_shards}"

    comb = subprocess.run(
        [sys.executable, "-m", "coverage", "combine"],
        cwd=repo,
        env=cov_env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert comb.returncode == 0, comb.stdout + comb.stderr
    cleanup_coverage_artifacts(repo)
    assert not (repo / ".coverage").exists()
    assert list(repo.glob(".coverage.*")) == []


def test_run_combined_diff_cover_passes_zero_changes_and_fails_on_low_cov(tmp_path: Path) -> None:
    repo = tmp_path / "dc_repo"
    repo.mkdir()
    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path(sys.executable),
        ruff_bin=Path("ruff"),
        mypy_bin=Path("mypy"),
        lint_imports_bin=Path("lint-imports"),
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )
    rc_skip, msg_skip = run_combined_diff_cover(
        env_info,
        run_cmd_fn=lambda *_a: CommandResult(0, "", ""),
        cov_env={},
    )
    assert rc_skip == 0
    assert "0 Python source lines changed" in msg_skip

    def _fake_dc_cmd(cmd: list[str], cwd: Path, _env: dict[str, str]) -> CommandResult:
        if "xml" in cmd:
            xml_file = cwd / ".agent_check" / "coverage.xml"
            xml_file.parent.mkdir(parents=True, exist_ok=True)
            xml_file.write_text("<coverage/>\n", encoding="utf-8")
        if "diff_cover.diff_cover_tool" in cmd:
            return CommandResult(1, "Total: 50%", "")
        return CommandResult(0, "", "")

    with patch("scripts.agent_check_lib.coverage_gate.build_diff_cover_patch", return_value=True):
        rc_fail, _ = run_combined_diff_cover(env_info, run_cmd_fn=_fake_dc_cmd, cov_env={})
        assert rc_fail == 1


def test_impact_selector_selects_pg18_integration_and_epic30_31_recall(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    idx = get_repo_source_index(REPO_ROOT)

    def _cached_extract_imports(py_file: Path) -> set[str]:
        try:
            tree = idx.parse_ast(py_file)
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
            return set()
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
                for alias in node.names:
                    if alias.name != "*":
                        imported.add(f"{node.module}.{alias.name}")
        return imported

    monkeypatch.setattr(
        "scripts.agent_check_lib.impact._extract_imported_modules",
        _cached_extract_imports,
    )
    graph = _build_reverse_import_graph(REPO_ROOT, load_pyproject_pythonpath(REPO_ROOT))
    hub_files = [
        "apps/api/src/orcia_api/__init__.py",
        "apps/api/src/orcia_api/main.py",
        "apps/api/src/orcia_api/_router_registry.py",
        "apps/api/src/orcia_api/dependencies/__init__.py",
        "apps/api/src/orcia_api/dependencies/_lazy_exports.py",
        "packages/orcia-core/src/orcia_core/bootstrap/__init__.py",
        "packages/orcia-core/src/orcia_core/bootstrap/_lazy_exports.py",
        "packages/orcia-core/src/orcia_core/orchestration/__init__.py",
        "packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py",
    ]
    plan_hub_only = select_impacted_targets(
        REPO_ROOT,
        touched_files=hub_files,
        precomputed_graph=graph,
    )
    assert plan_hub_only.integration_tests == []
    assert "tests/unit/tooling/test_shared_test_infra.py" in plan_hub_only.python_tests
    assert (
        "tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py"
        in plan_hub_only.python_tests
    )
    assert "tests/unit/test_openapi_security.py" in plan_hub_only.python_tests

    plan_hub_plus_pg18 = select_impacted_targets(
        REPO_ROOT,
        touched_files=[*hub_files, "tests/integration/db/test_shared_topology_pg18.py"],
        precomputed_graph=graph,
    )
    assert plan_hub_plus_pg18.integration_tests == [
        "tests/integration/db/test_shared_topology_pg18.py"
    ]

    # Epic 30-31 A2/B 8/8 recall validation (SQL, router, migration, perm, MCP, lifespan, agent)
    recall_cases: list[tuple[str, str, bool]] = [
        (
            "packages/orcia-core/src/orcia_core/workflows/_internal/_sql_workflow_v2_pending_query.py",
            "tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py",
            True,
        ),
        (
            "apps/api/src/orcia_api/routers/workflows.py",
            "tests/integration/api/test_story_30_3_pending_runs_and_live_guard_postgres18.py",
            True,
        ),
        (
            "infra/migrations/versions/20261125_303_workflow_v2_runs.py",
            "tests/integration/db/test_alembic_migrations_core_pg18.py",
            True,
        ),
        (
            "infra/migrations/versions/20261125_303_workflow_v2_runs.py",
            "tests/integration/db/test_alembic_migrations_governance_pg18.py",
            True,
        ),
        (
            "packages/orcia-core/src/orcia_core/permissions/evaluator.py",
            "tests/unit/test_permissions_and_auth.py",
            False,
        ),
        (
            "packages/orcia-core/src/orcia_core/agents/governed_tool_router.py",
            "tests/unit/test_story_26_6b_governed_tool_router_and_catalog.py",
            False,
        ),
        (
            "apps/api/src/orcia_api/dependencies/_lifespan_infra.py",
            "tests/unit/tooling/test_shared_test_infra.py",
            False,
        ),
        (
            "packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py",
            "tests/integration/api/test_story_30_5_agent_governance_and_lifecycle_pg18.py",
            True,
        ),
        (
            "apps/api/src/orcia_api/routers/assistant_workspace_governance.py",
            "tests/unit/test_story_30_1_assistant_settings_empty_instructions.py",
            False,
        ),
    ]
    for touched_rel, expected_test, is_pg18 in recall_cases:
        plan = select_impacted_targets(
            REPO_ROOT,
            touched_files=[touched_rel],
            precomputed_graph=graph,
        )
        pool = plan.integration_tests if is_pg18 else plan.python_tests
        assert expected_test in pool, f"Recall miss for {touched_rel}: expected {expected_test}"

    # AD17-08: Critical Tier-1 recall across unit, security, and PG18 suites (reusing `graph`)
    tier1_recall_cases: list[tuple[str, str, str]] = [
        (
            "apps/api/src/orcia_api/routers/auth.py",
            "tests/security/test_authentication_enforcement.py",
            "tests/integration/api/test_auth_pg_rehydration_postgres18.py",
        ),
        (
            "packages/orcia-core/src/orcia_core/agents/governed_tool_router.py",
            "tests/security/test_agent_authorization_and_tool_execution_matrix.py",
            "tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py",
        ),
        (
            "packages/orcia-core/src/orcia_core/permissions/broker.py",
            "tests/security/test_agent_authorization_and_tool_execution_matrix.py",
            "tests/integration/api/test_auth_pg_rehydration_postgres18.py",
        ),
        (
            "apps/worker/src/orcia_worker/outbox_relay.py",
            "tests/security/test_secret_pii_telemetry_redaction_matrix.py",
            "tests/integration/test_story_3_2c_outbox_postgres18.py",
        ),
    ]
    for touched_rel, expected_sec, expected_pg18 in tier1_recall_cases:
        plan = select_impacted_targets(
            REPO_ROOT, touched_files=[touched_rel], precomputed_graph=graph
        )
        assert any(t.startswith("tests/unit/") for t in plan.python_tests), touched_rel
        assert expected_sec in plan.python_tests, f"Security recall miss for {touched_rel}"
        assert expected_pg18 in plan.integration_tests, f"PG18 recall miss for {touched_rel}"


def test_coverage_gate_tier1_hard_enforcement_and_module_ratchet_floors(
    tmp_path: Path,
) -> None:
    """All 16 former ratchets are burned down (`{}`); explicit `ratchet_floors` engine works."""
    assert DIFF_COVER_MIN_PERCENT == 80
    assert TIER1_TARGET_BRANCH_PERCENT == 80.0
    assert len(TIER1_WAVE1_HARDENED_MODULES) == 18
    assert TIER1_MODULE_RATCHET_FLOORS == {}

    def _write_xml(name: str, entries: list[tuple[str, float, float]]) -> Path:
        cls_lines = "\n".join(
            f'<class filename="{fn}" line-rate="{lr:.4f}" branch-rate="{br:.4f}"/>'
            for fn, br, lr in entries
        )
        p = tmp_path / name
        p.write_text(
            f"<coverage><packages><package><classes>\n{cls_lines}\n"
            "</classes></package></packages></coverage>\n",
            encoding="utf-8",
        )
        return p

    enforced = frozenset({"auth_iam", "destructive_isolation", "core_worker_packs_rag"})
    mod_auth = "orcia_api/routers/auth.py"
    mod_pt = "orcia_api/routers/_auth_passthrough_routes.py"
    mod_fld = "orcia_core/orchestration/assistant_folders_and_sharing.py"

    # 1. Enforced modules below 80.0% fail enforcement (including former ratcheted modules).
    xml_hard_fail = _write_xml("hard_fail.xml", [(mod_auth, 0.799, 0.95), (mod_fld, 0.643, 0.911)])
    rc_fail, rep_fail = evaluate_tier1_coverage_xml(xml_hard_fail, enforce_domains=enforced)
    assert rc_fail == 1
    assert "auth_iam [ENFORCE] FAIL" in rep_fail
    assert f"[FAIL] {mod_auth}" in rep_fail
    assert "destructive_isolation [ENFORCE] FAIL" in rep_fail
    assert f"[FAIL] {mod_fld}" in rep_fail

    # 2. Enforced >= 80.0% pass with empty ratchet floors; llm_safety stays report-only.
    xml_clean_pass = _write_xml(
        "clean_pass.xml",
        [
            (mod_auth, 0.800, 1.0),
            ("orcia_api/routers/_iam_accounts_audit.py", 0.833, 0.927),
            (mod_fld, 0.800, 0.95),
            ("orcia_core/storage/claim_check.py", 1.0, 1.0),
            ("orcia_api/routers/assistant_llm_bridge.py", 0.0, 0.507),
        ],
    )
    rc_clean, rep_clean = evaluate_tier1_coverage_xml(xml_clean_pass, enforce_domains=enforced)
    assert rc_clean == 0
    assert "auth_iam [ENFORCE] PASS" in rep_clean
    assert "destructive_isolation [ENFORCE] PASS" in rep_clean
    assert "core_worker_packs_rag [ENFORCE] PASS" in rep_clean
    assert "llm_safety [REPORT-ONLY] BELOW_TARGET" in rep_clean

    # 3. Explicit `ratchet_floors` overrides enforce per-module floors (>= 70% abs floor).
    explicit_ratchets = {mod_pt: (72.0, "pending-hardening"), mod_fld: (74.0, "post-33.3")}
    xml_pass = _write_xml(
        "pass.xml",
        [
            (mod_auth, 0.8, 1.0),
            (mod_pt, 0.73, 1.0),
            (mod_fld, 0.75, 0.911),
            ("orcia_core/storage/claim_check.py", 1.0, 1.0),
        ],
    )
    rc_pass, rep_pass = evaluate_tier1_coverage_xml(
        xml_pass, enforce_domains=enforced, ratchet_floors=explicit_ratchets
    )
    assert rc_pass == 0
    assert "gap to 80.0%" in rep_pass
    assert f"[RATCHET:pending-hardening] {mod_pt}" in rep_pass
    assert f"[RATCHET:post-33.3] {mod_fld}" in rep_pass

    xml_rf = _write_xml("ratchet_fail.xml", [(mod_auth, 0.800, 1.0), (mod_pt, 0.719, 0.95)])
    rc_rf, rep_rf = evaluate_tier1_coverage_xml(
        xml_rf, enforce_domains=enforced, ratchet_floors=explicit_ratchets
    )
    assert rc_rf == 1
    assert "auth_iam [ENFORCE] FAIL" in rep_rf
    assert f"[FAIL] [pending-hardening] {mod_pt}" in rep_rf


@pytest.mark.story("AD17-02")
def test_tier1_absolute_per_module_floor_blocks_domain_mean_masking_and_expands_specs(
    tmp_path: Path,
) -> None:
    """REQ-06: 95% mean module cannot mask a 55% module; expanded agent/worker specs match."""
    assert TIER1_ABSOLUTE_MODULE_FLOOR_PERCENT == 70.0

    xml_path = tmp_path / "masking_guard.xml"
    xml_path.write_text(
        "<coverage><packages><package><classes>\n"
        '<class filename="orcia_api/routers/auth.py" line-rate="0.98" branch-rate="0.95"/>\n'
        '<class filename="orcia_core/permissions/broker.py" line-rate="0.70" branch-rate="0.55"/>\n'
        "</classes></package></packages></coverage>\n",
        encoding="utf-8",
    )

    rc_no_ratchet, rep_no_ratchet = evaluate_tier1_coverage_xml(
        xml_path, enforce_domains=frozenset({"auth_iam"})
    )
    assert rc_no_ratchet == 1
    assert "below absolute per-module floor 70.0%" in rep_no_ratchet
    assert "orcia_core/permissions/broker.py" in rep_no_ratchet

    # Even if a ratchet below 70.0% is passed, the 70.0% absolute per-module floor still blocks.
    rc_low_ratchet, rep_low_ratchet = evaluate_tier1_coverage_xml(
        xml_path,
        enforce_domains=frozenset({"auth_iam"}),
        ratchet_floors={"orcia_core/permissions/broker.py": (50.0, "too-low")},
    )
    assert rc_low_ratchet == 1
    assert "below absolute per-module floor 70.0%" in rep_low_ratchet

    assert match_tier1_domain("packages/orcia-core/src/orcia_core/permissions/broker.py") == (
        "auth_iam"
    )
    assert match_tier1_domain("apps/worker/src/orcia_worker/outbox_relay.py") == (
        "core_worker_packs_rag"
    )
    assert match_tier1_domain("apps/worker/src/orcia_worker/dbos_workflow_runner.py") == (
        "core_worker_packs_rag"
    )
    for agent_mod in (
        "governed_tool_router.py",
        "_assistant_tool_guards.py",
        "_assistant_tool_execution.py",
        "_assistant_tool_audit.py",
        "_assistant_tool_idempotency.py",
        "_assistant_tool_sanitization.py",
    ):
        assert match_tier1_domain(f"packages/orcia-core/src/orcia_core/agents/{agent_mod}") == (
            "llm_safety"
        )


def test_impact_bfs_traverses_non_apirouter_router_helpers_and_prunes_apirouter(
    tmp_path: Path,
) -> None:
    """Only modules instantiating `APIRouter(...)` act as terminal BFS router boundaries."""
    repo = tmp_path / "router_bfs_repo"
    for rel, content in {
        "pyproject.toml": (
            '[tool.pytest.ini_options]\npythonpath = ["packages/core/src", "apps/api/src", "."]\n'
        ),
        "packages/core/src/my_core/__init__.py": "",
        "packages/core/src/my_core/leaf.py": "def leaf_fn() -> int:\n    return 1\n",
        "apps/api/src/my_api/__init__.py": "",
        "apps/api/src/my_api/routers/__init__.py": "",
        "apps/api/src/my_api/routers/helper_bridge.py": (
            "from my_core.leaf import leaf_fn\ndef bridged() -> int:\n    return leaf_fn()\n"
        ),
        "apps/api/src/my_api/services/__init__.py": "",
        "apps/api/src/my_api/services/helper_consumer.py": (
            "from my_api.routers.helper_bridge import bridged\n"
            "def use_helper() -> int:\n    return bridged()\n"
        ),
        "tests/unit/test_helper_consumer.py": (
            "from my_api.services.helper_consumer import use_helper\n"
            "def test_helper() -> None:\n    assert use_helper() == 1\n"
        ),
        "apps/api/src/my_api/routers/public_items.py": (
            "from fastapi import APIRouter\nfrom my_core.leaf import leaf_fn\n"
            'router = APIRouter(prefix="/api/v1/items")\n'
            "def endpoint_fn() -> int:\n    return leaf_fn()\n"
        ),
        "apps/api/src/my_api/services/router_consumer.py": (
            "from my_api.routers.public_items import endpoint_fn\n"
            "def use_router() -> int:\n    return endpoint_fn()\n"
        ),
        "tests/unit/test_router_consumer.py": (
            "from my_api.services.router_consumer import use_router\n"
            "def test_router_consumer() -> None:\n    assert use_router() == 1\n"
        ),
        "tests/unit/test_public_items_direct.py": (
            "from my_api.routers.public_items import endpoint_fn\n"
            "def test_direct() -> None:\n    assert endpoint_fn() == 1\n"
        ),
    }.items():
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    plan = select_impacted_targets(
        repo,
        touched_files=["packages/core/src/my_core/leaf.py"],
        always_run_audits=(),
    )
    assert "tests/unit/test_helper_consumer.py" in plan.python_tests
    assert "tests/unit/test_public_items_direct.py" in plan.python_tests
    assert "tests/unit/test_router_consumer.py" not in plan.python_tests
    assert (
        _is_public_router_rel("apps/api/src/orcia_api/routers/assistant_llm_bridge.py", REPO_ROOT)
        is False
    )
    assert _is_public_router_rel("apps/api/src/orcia_api/routers/workflows.py", REPO_ROOT) is True


@pytest.mark.story("AD17-08")
def test_tier1_hermetic_impact_recall_and_corrupt_coverage_xml_fail_closed(tmp_path: Path) -> None:
    """Fast hermetic Tier-1 unit/security/PG18 impact recall & fail-closed XML checks."""
    repo = tmp_path / "tier1_hermetic"
    files = {
        "pyproject.toml": (
            '[tool.pytest.ini_options]\npythonpath = ["packages/orcia-core/src", '
            '"apps/api/src", "apps/worker/src", "."]\n'
        ),
        "apps/api/src/orcia_api/routers/auth.py": "def login() -> bool:\n    return True\n",
        "packages/orcia-core/src/orcia_core/agents/governed_tool_router.py": (
            "def route() -> int:\n    return 1\n"
        ),
        "packages/orcia-core/src/orcia_core/permissions/broker.py": (
            "def allow() -> bool:\n    return True\n"
        ),
        "apps/worker/src/orcia_worker/outbox_relay.py": "def relay() -> int:\n    return 1\n",
        "tests/unit/test_tier1_unit.py": (
            "from orcia_api.routers.auth import login\n"
            "from orcia_core.agents.governed_tool_router import route\n"
            "from orcia_core.permissions.broker import allow\n"
            "from orcia_worker.outbox_relay import relay\n"
            "def test_ok(): assert login() and allow() and route() == 1 and relay() == 1\n"
        ),
        "tests/security/test_tier1_sec.py": (
            "from orcia_api.routers.auth import login\n"
            "from orcia_core.agents.governed_tool_router import route\n"
            "from orcia_core.permissions.broker import allow\n"
            "from orcia_worker.outbox_relay import relay\n"
            "def test_sec(): assert login() and allow() and route() == 1 and relay() == 1\n"
        ),
        "tests/integration/test_tier1_pg18.py": (
            "from orcia_api.routers.auth import login\n"
            "from orcia_core.agents.governed_tool_router import route\n"
            "from orcia_core.permissions.broker import allow\n"
            "from orcia_worker.outbox_relay import relay\n"
            "def test_pg(): assert login() and allow() and route() == 1 and relay() == 1\n"
        ),
    }
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

    for tier1_rel in (
        "apps/api/src/orcia_api/routers/auth.py",
        "packages/orcia-core/src/orcia_core/agents/governed_tool_router.py",
        "packages/orcia-core/src/orcia_core/permissions/broker.py",
        "apps/worker/src/orcia_worker/outbox_relay.py",
    ):
        plan = select_impacted_targets(repo, touched_files=[tier1_rel], always_run_audits=())
        assert "tests/unit/test_tier1_unit.py" in plan.python_tests
        assert "tests/security/test_tier1_sec.py" in plan.python_tests
        assert "tests/integration/test_tier1_pg18.py" in plan.integration_tests

    rc_miss, rep_miss = evaluate_tier1_coverage_xml(tmp_path / "missing.xml", fail_on_missing=True)
    assert rc_miss == 1
    assert "[tier1-coverage] failed: missing coverage XML" in rep_miss

    for bad_name, bad_body in (
        ("trunc.xml", "<coverage><broken"),
        ("wrong_root.xml", "<html/>"),
    ):
        bad_xml = tmp_path / bad_name
        bad_xml.write_text(bad_body, encoding="utf-8")
        rc_bad, rep_bad = evaluate_tier1_coverage_xml(bad_xml, fail_on_missing=True)
        assert rc_bad == 1
        assert "[tier1-coverage] failed: corrupt coverage XML" in rep_bad

    env_info = ToolchainEnv(
        repo_root=repo,
        venv_dir=repo / ".venv",
        python_bin=Path(sys.executable),
        ruff_bin=Path("ruff"),
        mypy_bin=Path("mypy"),
        lint_imports_bin=Path("lint-imports"),
        pnpm_bin="pnpm",
        node_bin="node",
        pythonpath=str(repo),
    )
    xml_out = repo / ".agent_check" / "coverage.xml"
    with patch("scripts.agent_check_lib.coverage_gate.build_diff_cover_patch", return_value=True):
        rc_no_xml, _ = run_combined_diff_cover(
            env_info, run_cmd_fn=lambda *_a: CommandResult(0, "", ""), cov_env={}
        )
        assert rc_no_xml == 1
        assert not xml_out.exists()

        def _write_corrupt(cmd: list[str], _cwd: Path, _env: dict[str, str]) -> CommandResult:
            if "xml" in cmd:
                xml_out.write_text("<coverage><broken", encoding="utf-8")
            elif "diff_cover.diff_cover_tool" in cmd:
                return CommandResult(0, "Coverage: 100%", "")
            return CommandResult(0, "", "")

        rc_corrupt, _ = run_combined_diff_cover(env_info, run_cmd_fn=_write_corrupt, cov_env={})
        assert rc_corrupt == 1
        assert not xml_out.exists()

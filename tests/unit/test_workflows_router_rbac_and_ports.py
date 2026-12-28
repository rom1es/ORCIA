"""Unit & security tests for S10 (`REQ-15` / `BL-15` / `PREOSS-S6-004`).

Verifies:
- `REQ-15a`: `enforce_not_observer` blocks non-`"claire"` `READ_ONLY_OBSERVER` actors via roles or
  headers and does not block a non-observer actor solely by persona name (`"claire"`).
- `REQ-15b`: `publish_workflow_outbox_event` fails with RFC 9457 `422` (`ValidationDomainError`)
  when `X-Orcia-Workspace-Id` is missing instead of using fallback UUID
  `0192c4e0-0000-7000-8000-000000000201`.
- `REQ-15c`: Public port methods (`TriggerDispatcherService.publish_outbox_event`,
  `SqlWorkflowV2RunsStore.record_persisted_run_cache` / `has_sql_session`,
  `SqlWorkflowDefinitionsV2Store.evict_cached_prefix`, `SqlVsmDefinitionsV2Store.evict_cached`)
  work cleanly, and workflows routers have zero private attribute access (`_repo`,
  `_outbox_events`, `_strict_sql`, `_memory_fallback`, `_session_maker`) and zero
  `orcia_connectors` imports.
"""

from __future__ import annotations

import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from starlette.requests import Request

from orcia_api.routers._workflows_helpers import (
    enforce_not_observer,
    publish_workflow_outbox_event,
)
from orcia_core.agents.errors import ObserverModeReadOnlyError
from orcia_core.kernel.events import WorkflowPublished
from orcia_core.orchestration.triggers_dispatcher import TriggerDispatcherService
from orcia_core.permissions import (
    AutonomyContractService,
    HierarchicalRbacService,
    UserIdentity,
)
from orcia_core.workflows import (
    SqlVsmDefinitionsV2Store,
    SqlWorkflowDefinitionsV2Store,
    SqlWorkflowV2RunsStore,
)
from orcia_core.workflows.schemas_v2 import (
    ValueStreamMapSpec,
    WorkflowDefinitionV2,
    WorkflowLifecycleStatus,
)
from orcia_kernel.errors import ValidationDomainError

REPO_ROOT = Path(__file__).resolve().parents[2]
WORKFLOW_ROUTER_FILES = (
    REPO_ROOT / "apps/api/src/orcia_api/routers/workflows.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_helpers.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_pending_runs.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_pack_lock_helpers.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_run_state_helpers.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_delete_routes.py",
    REPO_ROOT / "apps/api/src/orcia_api/routers/_workflows_what_if.py",
)
FORBIDDEN_ATTRS = frozenset(
    {"_repo", "_outbox_events", "_strict_sql", "_memory_fallback", "_session_maker"}
)


def _make_request(
    *,
    path: str = "/api/v1/workflows/v2/wf-test",
    headers: dict[str, str] | None = None,
    app_state: SimpleNamespace | None = None,
) -> Request:
    raw_headers = [
        (k.lower().encode("latin-1"), v.encode("latin-1")) for k, v in (headers or {}).items()
    ]
    scope = {
        "type": "http",
        "method": "PUT",
        "path": path,
        "headers": raw_headers,
        "app": SimpleNamespace(state=app_state or SimpleNamespace()),
        "state": {},
    }
    return Request(scope)


def _make_user(
    *,
    user_id: str,
    platform_role: str = "MEMBER",
    roles: tuple[str, ...] = (),
) -> UserIdentity:
    return UserIdentity(
        id=user_id,
        email=f"{user_id}@orcia.io",
        display_name=user_id,
        auth_mode="LOCAL",
        human_profile_archetype="DEVELOPER",
        platform_role=platform_role,  # type: ignore[arg-type]
        primary_org_unit_id="0192c4e0-0000-7000-8000-000000000101",
        roles=roles,
    )


def _sample_workflow() -> WorkflowDefinitionV2:
    return WorkflowDefinitionV2(
        id="wf-s10-test",
        slug="wf-s10-test",
        title="S10 Test Workflow",
        version="1.0.0",
        status=WorkflowLifecycleStatus.PUBLISHED,
        pack_id="orcia-docs",
    )


def test_req_15a_blocks_non_claire_observer_and_ignores_persona_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Role/header observer checks block mutations without matching persona name `'claire'`."""
    observer_user = _make_user(user_id="alex-obs", platform_role="READ_ONLY_OBSERVER")
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.resolve_request_user",
        lambda _req, persona_key=None: observer_user,
    )
    req = _make_request()
    with pytest.raises(ObserverModeReadOnlyError):
        enforce_not_observer(req, persona_key="alex")

    role_observer = _make_user(
        user_id="sam-obs", platform_role="MEMBER", roles=("READ_ONLY_OBSERVER",)
    )
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.resolve_request_user",
        lambda _req, persona_key=None: role_observer,
    )
    with pytest.raises(ObserverModeReadOnlyError):
        enforce_not_observer(req, persona_key="sam")

    # Header-only observer mode must block even for a normal member
    member = _make_user(user_id="claire-editor", platform_role="TEAM_LEAD")
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.resolve_request_user",
        lambda _req, persona_key=None: member,
    )
    obs_hdr_req = _make_request(headers={"x-orcia-access-mode": "READ_ONLY_OBSERVER"})
    with pytest.raises(ObserverModeReadOnlyError):
        enforce_not_observer(obs_hdr_req, persona_key="claire")

    # Persona string "claire" alone MUST NOT trigger ObserverModeReadOnlyError for non-observer role
    allowed = enforce_not_observer(req, persona_key="claire")
    assert allowed.id == "claire-editor"


@pytest.mark.asyncio
async def test_req_15b_publish_workflow_requires_workspace_header(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing/blank `X-Orcia-Workspace-Id` fails with `ValidationDomainError` (RFC 9457 422)."""
    wf = _sample_workflow()
    dispatcher = TriggerDispatcherService(
        contract_service=AutonomyContractService(rbac_service=HierarchicalRbacService())
    )
    help_svc = SimpleNamespace()
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.get_trigger_dispatcher_service",
        lambda _req: dispatcher,
    )
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.get_help_generation_and_attachment_service",
        lambda _req: help_svc,
    )

    with pytest.raises(ValidationDomainError, match="X-Orcia-Workspace-Id"):
        await publish_workflow_outbox_event(_make_request(headers={}), wf)

    with pytest.raises(ValidationDomainError, match="X-Orcia-Workspace-Id"):
        await publish_workflow_outbox_event(
            _make_request(headers={"X-Orcia-Workspace-Id": "   "}), wf
        )

    assert dispatcher.outbox_events == ()


@pytest.mark.asyncio
async def test_req_15c_publish_workflow_uses_public_dispatcher_port(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`publish_workflow_outbox_event` calls public `dispatcher.publish_outbox_event`."""
    ws_id = "0192c4e0-0000-7000-8000-000000000999"
    wf = _sample_workflow()
    dispatcher = TriggerDispatcherService(
        contract_service=AutonomyContractService(rbac_service=HierarchicalRbacService())
    )
    dispatcher.handle_workflow_published = AsyncMock(return_value=[])  # type: ignore[method-assign]
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.get_trigger_dispatcher_service",
        lambda _req: dispatcher,
    )
    monkeypatch.setattr(
        "orcia_api.routers._workflows_helpers.get_help_generation_and_attachment_service",
        lambda _req: SimpleNamespace(),
    )

    await publish_workflow_outbox_event(_make_request(headers={"X-Orcia-Workspace-Id": ws_id}), wf)
    assert len(dispatcher.outbox_events) == 1
    assert dispatcher.outbox_events[0].workspace_id == ws_id
    dispatcher.handle_workflow_published.assert_awaited_once()

    # Repository-backed path calls repo.publish_outbox_event without appending memory buffer
    repo = SimpleNamespace(publish_outbox_event=AsyncMock())
    sql_dispatcher = TriggerDispatcherService(
        contract_service=AutonomyContractService(rbac_service=HierarchicalRbacService()),
        repository=repo,
    )
    evt = WorkflowPublished.create(
        workflow_id=wf.id,
        workspace_id=ws_id,
        version=wf.version,
        pack_slug="orcia-docs",
        title=wf.title,
        trace_id="0" * 32,
    )
    await sql_dispatcher.publish_outbox_event(evt)
    repo.publish_outbox_event.assert_awaited_once_with(evt)
    assert sql_dispatcher.outbox_events == ()


@pytest.mark.asyncio
async def test_req_15c_workflow_store_public_port_methods() -> None:
    """Verify public `record_persisted_run_cache`, `has_sql_session`, and `evict_cached*`."""
    runs_store = SqlWorkflowV2RunsStore(session_maker=None, strict_sql=False)
    assert runs_store.has_sql_session is False
    runs_store.record_persisted_run_cache(
        run_id="run-1",
        workspace_id="0192c4e0-0000-7000-8000-000000000999",
        workflow_id="wf-1",
        workflow_slug="wf-1",
        status="RUNNING",
        payload={"workflow_title": "Test", "actor_slug": "bot", "state": {"run_id": "run-1"}},
    )
    loaded = await runs_store.get_run("run-1")
    assert loaded is not None
    assert loaded["run_id"] == "run-1"

    strict_store = SqlWorkflowV2RunsStore(session_maker=None, strict_sql=True)
    strict_store.record_persisted_run_cache(
        run_id="run-strict",
        workspace_id="0192c4e0-0000-7000-8000-000000000999",
        workflow_id="wf-1",
        workflow_slug="wf-1",
        status="RUNNING",
        payload={"state": {"run_id": "run-strict"}},
    )
    assert await strict_store.get_run("run-strict") is None

    wf_store = SqlWorkflowDefinitionsV2Store(session_maker=None, strict_sql=False)
    wf = _sample_workflow()
    await wf_store.upsert_workflow(wf)
    assert len(await wf_store.list_persisted_workflows()) == 1
    wf_store.evict_cached_prefix(f"{wf.id}:")
    assert await wf_store.list_persisted_workflows() == []

    vsm_store = SqlVsmDefinitionsV2Store(session_maker=None, strict_sql=False)
    vsm = ValueStreamMapSpec(
        id="vsm-s10",
        slug="vsm-s10",
        pack_id="orcia-docs",
        title="S10 VSM",
        subtitle="Test VSM subtitle",
        source_note="unit test",
        guiding_principle="Clean hexagonal ports",
        phases=[],
        nodes=[],
    )
    await vsm_store.upsert_vsm(vsm)
    assert await vsm_store.get_vsm("vsm-s10") is not None
    vsm_store.evict_cached("vsm-s10")
    assert await vsm_store.get_vsm("vsm-s10") is None


def test_req_15c_workflows_routers_have_no_connector_imports_or_private_mutations() -> None:
    """AST guard: workflows routers never import `orcia_connectors` or private store attrs."""
    violations: list[str] = []
    for path in WORKFLOW_ROUTER_FILES:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
                "orcia_connectors"
            ):
                violations.append(f"{path.name}:{node.lineno}: import from {node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("orcia_connectors"):
                        violations.append(f"{path.name}:{node.lineno}: import {alias.name}")
            elif isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
                violations.append(f"{path.name}:{node.lineno}: attr .{node.attr}")
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "getattr"
                and len(node.args) >= 2
                and isinstance(node.args[1], ast.Constant)
                and node.args[1].value in FORBIDDEN_ATTRS
            ):
                violations.append(f"{path.name}:{node.lineno}: getattr({node.args[1].value!r})")
    assert violations == [], "BL-15 violations remain:\n" + "\n".join(violations)

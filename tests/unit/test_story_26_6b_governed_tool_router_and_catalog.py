"""Unit tests for `GovernedAssistantToolRouter`, Dynamic Catalog & Steps A-E (`Story 26.6b`)."""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from orcia_core.agents import (
    GovernedAssistantToolRouter,
    RedisToolIdempotencyStore,
    build_authorized_tool_catalog,
)
from orcia_core.agents._assistant_tool_execution import (
    ToolDispatchDependencies,
    _caller_has_read_source,
    _coerce_int,
    _execute_skill_tool,
    _execute_surgical_tool,
    execute_with_timeout,
    is_unavailable_codegraph_payload,
)
from orcia_core.permissions import build_default_auth_and_org_service
from orcia_core.permissions.broker import PermissionBrokerService
from orcia_core.permissions.models import UserIdentity, WorkspaceMembershipEntity
from orcia_core.permissions.seeds import DEFAULT_PERMISSION_BROKER_POLICY_SEEDS
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolCatalogContext,
    AssistantToolExecutionRequest,
    McpExposedToolSpec,
    SkillCatalogEntry,
)
from orcia_core.ports.surgical_explorer_port import (
    SurgicalExplorerPort,
    SurgicalLineEntry,
    SurgicalObservation,
    SurgicalPrimitiveName,
)
from orcia_kernel.ports import SandboxExecutionRequest, SandboxExecutionResult, SandboxPort


class _StubSurgicalExplorer(SurgicalExplorerPort):
    def __init__(self, *, content: str = "Line 1 content") -> None:
        self.calls: list[str] = []
        self.call_kwargs: list[dict[str, Any]] = []
        self._content = content

    async def execute_primitive(
        self,
        primitive: SurgicalPrimitiveName,
        *,
        resource_uri: str = "",
        query: str = "",
        start_line: int = 1,
        end_line: int = 200,
        max_results: int = 20,
        workspace_id: str | None = None,
        actor_id: str | None = None,
        has_read_source: bool = True,
    ) -> SurgicalObservation:
        self.calls.append(primitive.value)
        self.call_kwargs.append(
            {
                "primitive": primitive.value,
                "resource_uri": resource_uri,
                "query": query,
                "start_line": start_line,
                "end_line": end_line,
                "max_results": max_results,
                "workspace_id": workspace_id,
                "actor_id": actor_id,
                "has_read_source": has_read_source,
            }
        )
        return SurgicalObservation(
            kind=primitive,
            resource_uri=resource_uri,
            display_filename=resource_uri.rsplit("/", 1)[-1] or "doc.md",
            start_line=start_line,
            end_line=end_line,
            summary=self._content,
            lines=[SurgicalLineEntry(line_number=start_line, content=self._content)],
        )

    async def inspect_lines(
        self,
        resource_uri: str,
        *,
        start_line: int = 1,
        end_line: int = 200,
        workspace_id: str | None = None,
        actor_id: str | None = None,
        has_read_source: bool = True,
    ) -> SurgicalObservation:
        return await self.execute_primitive(
            SurgicalPrimitiveName.INSPECT_RESOURCE_LINES,
            resource_uri=resource_uri,
            start_line=start_line,
            end_line=end_line,
            workspace_id=workspace_id,
            actor_id=actor_id,
            has_read_source=has_read_source,
        )


class _StubAuditSink:
    def __init__(self) -> None:
        self.entries: list[Any] = []

    async def record_entry(self, entry: Any) -> str:
        self.entries.append(entry)
        return f"aud-{len(self.entries)}"


class _FakeSandbox(SandboxPort):
    def __init__(self, *, passed: bool = True) -> None:
        self.passed = passed
        self.requests: list[SandboxExecutionRequest] = []

    async def execute(self, request: SandboxExecutionRequest) -> SandboxExecutionResult:
        self.requests.append(request)
        return SandboxExecutionResult(
            passed=self.passed,
            exit_code=0 if self.passed else 1,
            stdout='{"ok": true}' if self.passed else "",
            stderr="" if self.passed else "sandbox error",
            duration_ms=4,
        )


def test_dynamic_catalog_excludes_kb_when_rag_inactive_and_keeps_all_skills() -> None:
    skills = tuple(
        SkillCatalogEntry(
            skill_id=f"sk-{i}",
            slug=f"skill_{i}",
            name=f"Skill {i}",
            objective=f"Objective {i}",
            input_parameters=("artifact_id", "depth"),
            enabled_in_workspace=(i != 12),
        )
        for i in range(13)
    )
    mcp_tools = (
        McpExposedToolSpec(
            tool_name="mcp.none_tool", agent_slug="a", description="Hidden", permission_mode="NONE"
        ),
        McpExposedToolSpec(
            tool_name="mcp.read_tool",
            agent_slug="a",
            description="Read MCP",
            permission_mode="READ_ONLY",
            required_permission="read",
        ),
        McpExposedToolSpec(
            tool_name="mcp.write_tool",
            agent_slug="a",
            description="Write MCP",
            permission_mode="WRITE_PREVIEW",
            is_si_write=True,
            required_permission="execute",
        ),
    )

    cat_no_rag = build_authorized_tool_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-1",
            user_id="u-1",
            user_role="CONTRIBUTOR",
            rag_active=False,
            skills=skills,
            mcp_tools=mcp_tools,
        )
    )
    names_no_rag = {d.tool_name for d in cat_no_rag}
    assert {
        "check_resource_state",
        "outline_resource_structure",
        "search_workspace_snippets",
        "inspect_resource_lines",
        "ontology.lookup",
    }.issubset(names_no_rag)
    assert "kb.search" not in names_no_rag
    assert len([n for n in names_no_rag if n.startswith("skill_")]) == 12
    assert "skill_skill_12" not in names_no_rag
    assert "mcp.none_tool" not in names_no_rag
    assert "mcp.read_tool" in names_no_rag
    assert "mcp.write_tool" in names_no_rag

    sk0 = next(d for d in cat_no_rag if d.tool_name == "skill_skill_0")
    assert set(sk0.parameters_schema["properties"].keys()) == {"artifact_id", "depth"}

    cat_observer = build_authorized_tool_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-1",
            user_id="u-obs",
            user_role="OBSERVER",
            rag_active=True,
            skills=skills[:1],
            mcp_tools=mcp_tools,
        )
    )
    obs_names = {d.tool_name for d in cat_observer}
    assert "kb.search" in obs_names
    assert "mcp.read_tool" in obs_names
    assert "mcp.write_tool" not in obs_names
    assert "skill_skill_0" not in obs_names


@pytest.mark.asyncio
async def test_step_a_permission_broker_observer_scope_and_read_source_denials() -> None:
    auth_svc = build_default_auth_and_org_service()
    ws = auth_svc.evaluator.workspaces[0]
    admin = UserIdentity(
        id="u-admin-266b",
        email="admin@orcia.local",
        display_name="Platform Admin",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="PLATFORM_ADMIN",
        primary_org_unit_id=ws.owner_org_unit_id,
    )
    observer = UserIdentity(
        id="u-obs-266b",
        email="obs@orcia.local",
        display_name="Observer",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="OBSERVER",
        primary_org_unit_id=ws.owner_org_unit_id,
    )
    ws_obs_member = WorkspaceMembershipEntity(
        id="mem-obs-ws",
        workspace_id=ws.id,
        user_id=observer.id,
        role="OBSERVER",
        access_mode="READ_ONLY_OBSERVER",
    )
    contributor = UserIdentity(
        id="u-contrib-266b",
        email="contrib@orcia.local",
        display_name="Contributor",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id=ws.owner_org_unit_id,
    )
    ws_contrib_member = WorkspaceMembershipEntity(
        id="mem-contrib-ws",
        workspace_id=ws.id,
        user_id=contributor.id,
        role="CONTRIBUTOR",
        access_mode="CONTRIBUTOR_ACTION_REQUIRED",
    )
    auth_svc.evaluator._memberships = (
        *auth_svc.evaluator._memberships,
        ws_obs_member,
        ws_contrib_member,
    )

    broker = PermissionBrokerService(
        policies=cast(Any, DEFAULT_PERMISSION_BROKER_POLICY_SEEDS),
        evaluator=auth_svc.evaluator,
    )
    audit_sink = _StubAuditSink()
    router = GovernedAssistantToolRouter(
        permission_broker=broker,
        evaluator=auth_svc.evaluator,
        surgical_explorer=_StubSurgicalExplorer(),
        audit_ledger_sink=audit_sink,
    )
    ctx = AssistantToolCatalogContext(
        workspace_id=ws.id,
        user_id=admin.id,
        user_role=admin.platform_role,
        skills=(
            SkillCatalogEntry(
                skill_id="sk-ro",
                slug="analyze_readonly",
                name="Analyze",
                objective="Analyze artifact",
                enabled_in_workspace=True,
            ),
        ),
    )
    cat = router.build_authorized_catalog(ctx)

    denied_sp = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-1",
            iteration=0,
            tool_call_id="c-sp",
            tool_name="check_resource_state",
            workspace_id=ws.id,
            user_id=admin.id,
            execution_identity="service_principal",
            arguments={"resource_uri": "orcia://workspace/doc.md"},
        ),
        catalog=cat,
    )
    assert denied_sp.verdict == "DENIED"
    assert denied_sp.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert "ERR_CONFUSED_DEPUTY_BLOCKED" in denied_sp.delimited_output
    assert audit_sink.entries[-1].metadata["reason_code"] == "ERR_CONFUSED_DEPUTY_BLOCKED"

    denied_obs = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-1",
            iteration=0,
            tool_call_id="c-obs",
            tool_name="skill_analyze_readonly",
            workspace_id=ws.id,
            user_id=observer.id,
            user_role="OBSERVER",
            arguments={"input_text": "run"},
        ),
        catalog=cat,
    )
    assert denied_obs.verdict == "DENIED"
    assert "ERR_OBSERVER_MODE_READ_ONLY" in denied_obs.delimited_output
    assert audit_sink.entries[-1].metadata["reason_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

    denied_scope = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-1",
            iteration=0,
            tool_call_id="c-scope",
            tool_name="check_resource_state",
            workspace_id=ws.id,
            user_id="u-outsider-never-invited",
            user_role="CONTRIBUTOR",
            arguments={"resource_uri": "orcia://workspace/doc.md"},
        ),
        catalog=cat,
    )
    assert denied_scope.verdict == "DENIED"
    assert "ERR_SCOPE_ACCESS_DENIED" in denied_scope.delimited_output
    assert audit_sink.entries[-1].metadata["reason_code"] == "ERR_SCOPE_ACCESS_DENIED"

    denied_broker = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-1",
            iteration=0,
            tool_call_id="c-ext",
            tool_name="check_resource_state",
            workspace_id=ws.id,
            user_id=contributor.id,
            user_role=contributor.platform_role,
            user_identity=contributor,
            granted_external_roles=(),
            arguments={"resource_uri": "confluence://company/PRIVATE/page-1"},
        ),
        catalog=cat,
    )
    assert denied_broker.verdict == "DENIED"
    assert denied_broker.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert all(e.event_type == "ASSISTANT_TOOL_DENIED" for e in audit_sink.entries)


@pytest.mark.asyncio
async def test_steps_b_c_d_e_v5_anchor_idempotency_timeout_and_sandbox() -> None:
    executed_count = 0
    audit_sink = _StubAuditSink()
    outbox_events: list[Any] = []
    sandbox = _FakeSandbox(passed=True)

    async def _skill_run(desc: Any, args: dict[str, Any], _ws: str) -> dict[str, Any]:
        nonlocal executed_count
        if desc.tool_name == "skill_slow_op":
            await asyncio.sleep(0.3)
        executed_count += 1
        return {"ok": True, "api_token": "secret-token-should-scrub", "echo": args.get("text", "")}

    async def _outbox_enqueue(event: Any) -> str | None:
        outbox_events.append(event)
        return str(event.event_id)

    router = GovernedAssistantToolRouter(
        surgical_explorer=_StubSurgicalExplorer(content="Normal text with write word in docs"),
        sandbox_port=sandbox,
        audit_ledger_sink=audit_sink,
        idempotency_store=RedisToolIdempotencyStore(),
        skill_runner_fn=_skill_run,
        outbox_enqueue_fn=_outbox_enqueue,
        default_timeout_s=0.05,
    )
    ctx = AssistantToolCatalogContext(
        workspace_id="ws-1",
        user_id="u-1",
        user_role="CONTRIBUTOR",
        skills=(
            SkillCatalogEntry(
                skill_id="sk-anchor",
                slug="edit_anchor",
                name="Edit Anchor",
                objective="Mutate human anchor",
                enabled_in_workspace=True,
                is_si_write=True,
                human_authored_required=True,
            ),
            SkillCatalogEntry(
                skill_id="sk-safe",
                slug="safe_summarize",
                name="Safe Summarize",
                objective="Read-only summarize",
                enabled_in_workspace=True,
                is_si_write=False,
            ),
            SkillCatalogEntry(
                skill_id="sk-slow",
                slug="slow_op",
                name="Slow Op",
                objective="Slow task",
                enabled_in_workspace=True,
                is_si_write=False,
            ),
        ),
    )
    cat = router.build_authorized_catalog(ctx)

    # Read-only tool succeeds even when output contains "write" (no lexical trap)
    ro_res = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="turn-9",
            iteration=0,
            tool_call_id="call-ro",
            tool_name="inspect_resource_lines",
            workspace_id="ws-1",
            user_id="u-1",
            user_role="CONTRIBUTOR",
            arguments={
                "resource_uri": "orcia://workspace/readme.md",
                "start_line": 1,
                "end_line": 10,
            },
        ),
        catalog=cat,
    )
    assert ro_res.verdict == "EXECUTED"
    assert [e.event for e in ro_res.sse_events] == ["tool_call", "tool_result"]

    # Step B: Deterministic human-anchor/SI write guard emits approval & outbox event
    v5_res = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="turn-9",
            iteration=0,
            tool_call_id="call-v5",
            tool_name="skill_edit_anchor",
            workspace_id="ws-1",
            user_id="u-1",
            user_role="CONTRIBUTOR",
            arguments={"section_key": "architecture_decision"},
        ),
        catalog=cat,
    )
    assert v5_res.verdict == "APPROVAL_REQUIRED"
    assert v5_res.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert v5_res.approval_proposal is not None
    assert v5_res.approval_proposal["transition_action"] == "CONTINUE_IN_PROCESS"
    assert [e.event for e in v5_res.sse_events] == [
        "tool_call",
        "approval_required",
        "tool_result",
    ]
    assert len(outbox_events) == 1
    assert outbox_events[0].event_type == "HumanArbitrationRequested"

    # Step C & D & E: Executed once + scrubbed + sandboxed + deduplicated on replay
    safe_req = AssistantToolExecutionRequest(
        turn_id="turn-9",
        iteration=1,
        tool_call_id="call-safe-1",
        tool_name="skill_safe_summarize",
        workspace_id="ws-1",
        user_id="u-1",
        user_role="CONTRIBUTOR",
        arguments={"text": "hello", "api_key": "raw-dummy-arg"},  # pragma: allowlist secret
    )
    first_safe = await router.execute_tool_call(safe_req, catalog=cat)
    second_safe = await router.execute_tool_call(safe_req, catalog=cat)
    assert first_safe.verdict == "EXECUTED"
    assert first_safe.audit_event_type == "ASSISTANT_TOOL_INVOKED"
    assert "secret-token-should-scrub" not in first_safe.delimited_output
    assert "[REDACTED_SECRET]" in first_safe.delimited_output
    assert len(sandbox.requests) == 1
    assert second_safe.verdict == "DEDUPLICATED"
    assert executed_count == 1
    invoked_audit = [e for e in audit_sink.entries if e.event_type == "ASSISTANT_TOOL_INVOKED"][-1]
    assert invoked_audit.metadata["masked_arguments"]["api_key"] == "[REDACTED_SECRET]"

    # Step D timeout protection (`asyncio.wait_for`)
    slow_res = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="turn-9",
            iteration=2,
            tool_call_id="call-slow",
            tool_name="skill_slow_op",
            workspace_id="ws-1",
            user_id="u-1",
            user_role="CONTRIBUTOR",
            arguments={},
        ),
        catalog=cat,
    )
    assert slow_res.verdict == "TIMED_OUT"
    assert slow_res.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert slow_res.sse_events[-1].event == "tool_result"


class _FakeAsyncRedis:
    def __init__(self) -> None:
        self.data: dict[str, bytes] = {}

    async def get(self, key: str) -> bytes | None:
        return self.data.get(key)

    async def set(self, key: str, value: str, ex: int | None = None) -> None:
        del ex
        self.data[key] = value.encode("utf-8")


@pytest.mark.asyncio
async def test_edge_branches_redis_store_sandbox_fail_acl_and_error_handling() -> None:
    from orcia_core.agents import build_tool_idempotency_key
    from orcia_core.agents._assistant_profile_guard import resolve_effective_write_gate
    from orcia_core.agents._assistant_tool_audit import record_tool_audit_ledger
    from orcia_core.agents.errors import PolicyDeniedError
    from orcia_core.agents.reflexive_schemas import ReflexiveSessionSnapshot
    from orcia_core.permissions.models import CatalogAclEntry

    snap = ReflexiveSessionSnapshot(
        execution_id="ex-1",
        actor_slug="assistant-agent",
        objective="obj",
        execution_profile="ASSISTANT",
    )
    snap_proc = ReflexiveSessionSnapshot(
        execution_id="ex-2",
        actor_slug="process-agent",
        objective="obj",
        execution_profile="PROCESS",
    )
    with pytest.raises(PolicyDeniedError):
        resolve_effective_write_gate("ASSISTANT", snap, object())  # type: ignore[arg-type]
    with pytest.raises(PolicyDeniedError):
        resolve_effective_write_gate("PROCESS", snap, None)
    assert resolve_effective_write_gate("PROCESS", snap_proc, None) is None

    # RedisToolIdempotencyStore with fake async Redis
    fake_redis = _FakeAsyncRedis()
    store = RedisToolIdempotencyStore()
    store.set_redis_client(fake_redis)
    k = build_tool_idempotency_key(turn_id="t-r", iteration=0, tool_call_id="c-1")
    assert await store.get_cached_result(k) is None
    await store.save_result(k, {"verdict": "EXECUTED", "delimited_output": "ok"})
    cached = await store.get_cached_result(k)
    assert cached is not None and cached["verdict"] == "EXECUTED"

    # Failing audit sink & outbox callbacks log cleanly without crashing
    class _FailingAuditSink:
        async def record_entry(self, entry: Any) -> str:
            del entry
            raise RuntimeError("audit-db-down")

    async def _failing_outbox(evt: Any) -> str | None:
        del evt
        raise RuntimeError("outbox-db-down")

    # READ_SOURCE ACL denial in Step A
    auth_svc = build_default_auth_and_org_service()
    ws = auth_svc.evaluator.workspaces[0]
    contrib = UserIdentity(
        id="u-acl-denied",
        email="acl@orcia.local",
        display_name="ACL User",
        auth_mode="LOCAL",
        human_profile_archetype="ARCHITECT",
        platform_role="CONTRIBUTOR",
        primary_org_unit_id=ws.owner_org_unit_id,
    )
    auth_svc.evaluator._memberships = (
        *auth_svc.evaluator._memberships,
        WorkspaceMembershipEntity(
            id="mem-acl-1",
            workspace_id=ws.id,
            user_id=contrib.id,
            role="CONTRIBUTOR",
            access_mode="CONTRIBUTOR_ACTION_REQUIRED",
        ),
    )
    auth_svc.evaluator._catalog_acls = (
        *auth_svc.evaluator._catalog_acls,
        CatalogAclEntry(
            id="acl-secret-doc",
            resource_id="res-secret-doc",
            resource_uri="orcia://workspace/secret.md",
            title="Secret Doc",
            visibility_scope="SHARED_WORKSPACE",
            owner_org_unit_id=ws.owner_org_unit_id,
            owner_workspace_id=ws.id,
            can_discover=True,
            can_execute=True,
            can_read_source=False,
        ),
    )

    async def _boom_mcp(desc: Any, req: Any) -> dict[str, Any]:
        del desc, req
        raise RuntimeError("mcp-boom")

    router = GovernedAssistantToolRouter(
        evaluator=auth_svc.evaluator,
        sandbox_port=_FakeSandbox(passed=False),
        audit_ledger_sink=_FailingAuditSink(),
        outbox_enqueue_fn=_failing_outbox,
        mcp_tool_runner_fn=_boom_mcp,
    )
    cat = router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id=ws.id,
            user_id=contrib.id,
            user_role="CONTRIBUTOR",
            skills=(
                SkillCatalogEntry(
                    skill_id="sk-sb-fail",
                    slug="sb_fail",
                    name="Sandbox Fail",
                    objective="Test sandbox failure",
                    enabled_in_workspace=True,
                ),
            ),
            mcp_tools=(
                McpExposedToolSpec(
                    tool_name="mcp.boom",
                    agent_slug="a",
                    description="Boom MCP",
                    permission_mode="READ_ONLY",
                    required_permission="read",
                ),
            ),
        )
    )

    unauth = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-edge",
            iteration=0,
            tool_call_id="c-unauth",
            tool_name="nonexistent_tool",
            workspace_id=ws.id,
            user_id=contrib.id,
            arguments={},
        ),
        catalog=cat,
    )
    assert unauth.verdict == "DENIED"

    acl_denied = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-edge",
            iteration=0,
            tool_call_id="c-acl",
            tool_name="check_resource_state",
            workspace_id=ws.id,
            user_id=contrib.id,
            user_identity=contrib,
            arguments={"resource_uri": "orcia://workspace/secret.md"},
        ),
        catalog=cat,
    )
    assert acl_denied.verdict == "DENIED"
    assert "ERR_READ_SOURCE_DENIED" in acl_denied.delimited_output

    sb_fail = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-edge",
            iteration=0,
            tool_call_id="c-sb",
            tool_name="skill_sb_fail",
            workspace_id=ws.id,
            user_id=contrib.id,
            user_role="CONTRIBUTOR",
            arguments={},
        ),
        catalog=cat,
    )
    assert sb_fail.verdict == "ERROR"
    assert "SANDBOX_FAILED" in sb_fail.delimited_output

    mcp_err = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t-edge",
            iteration=0,
            tool_call_id="c-mcp",
            tool_name="mcp.boom",
            workspace_id=ws.id,
            user_id=contrib.id,
            user_role="CONTRIBUTOR",
            arguments={"query": "x"},
        ),
        catalog=cat,
    )
    assert mcp_err.verdict == "ERROR"
    assert "mcp-boom" in mcp_err.delimited_output

    # Direct router without explorer/callbacks handles skill/sandbox/unavailable cleanly
    bare_router = GovernedAssistantToolRouter(sandbox_port=_FakeSandbox(passed=True))
    bare_cat = bare_router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id="",
            user_id="u-bare",
            user_role="CONTRIBUTOR",
            skills=(
                SkillCatalogEntry(
                    skill_id="sk-bare",
                    slug="bare_skill",
                    name="Bare",
                    objective="Bare",
                    enabled_in_workspace=True,
                ),
            ),
            mcp_tools=(
                McpExposedToolSpec(
                    tool_name="mcp.bare",
                    agent_slug="a",
                    description="Bare MCP",
                    permission_mode="READ_ONLY",
                    required_permission="read",
                ),
            ),
        )
    )
    assert (
        await bare_router.execute_tool_call(
            AssistantToolExecutionRequest(
                turn_id="t-bare",
                iteration=0,
                tool_call_id="c-b1",
                tool_name="check_resource_state",
                workspace_id="",
                user_id="u-bare",
                arguments={"resource_uri": "orcia://doc"},
            ),
            catalog=bare_cat,
        )
    ).verdict == "EXECUTED"
    assert (
        await bare_router.execute_tool_call(
            AssistantToolExecutionRequest(
                turn_id="t-bare",
                iteration=0,
                tool_call_id="c-b2",
                tool_name="skill_bare_skill",
                workspace_id="",
                user_id="u-bare",
                user_role="CONTRIBUTOR",
                arguments={},
            ),
            catalog=bare_cat,
        )
    ).verdict == "EXECUTED"
    assert (
        await bare_router.execute_tool_call(
            AssistantToolExecutionRequest(
                turn_id="t-bare",
                iteration=0,
                tool_call_id="c-b3",
                tool_name="mcp.bare",
                workspace_id="",
                user_id="u-bare",
                user_role="CONTRIBUTOR",
                arguments={},
            ),
            catalog=bare_cat,
        )
    ).verdict == "EXECUTED"
    assert (
        await record_tool_audit_ledger(
            sink=None,
            request=AssistantToolExecutionRequest(
                turn_id="t-bare",
                iteration=0,
                tool_call_id="c-b4",
                tool_name="mcp.bare",
                workspace_id="",
                user_id="u-bare",
                arguments={},
            ),
            event_type="ASSISTANT_TOOL_INVOKED",
            verdict="EXECUTED",
            latency_ms=1.0,
        )
        is None
    )


@pytest.mark.asyncio
async def test_codegraph_catalog_and_router_governance_and_unavailable_skip_idempotency() -> None:
    """REQ-15 & REQ-16: dynamic READY codegraph catalog, DENIED mapping & non-cached unavailable."""
    sink = _StubAuditSink()
    idem = RedisToolIdempotencyStore()
    runner_calls: list[str] = []
    mode: dict[str, str] = {"next": "ok"}

    async def _runner(desc: Any, req: AssistantToolExecutionRequest) -> dict[str, Any]:
        runner_calls.append(f"{desc.tool_name}:{req.tool_call_id}")
        if mode["next"] == "perm":
            raise PermissionError("Repository alias 'other' is not attached to workspace")
        if mode["next"] == "val":
            raise ValueError("Invalid file_path for codegraph_read_span")
        if mode["next"] == "gitnexus_unavail":
            return {"status": "unavailable", "error": "sidecar down", "content": ""}
        if mode["next"] == "pg_ast_unavail":
            return {"ok": False, "status": "unavailable", "error": "PG18 engine not configured"}
        return {"repo_alias": "core-api", "symbols": [{"symbol_name": "login"}]}

    router = GovernedAssistantToolRouter(
        audit_ledger_sink=sink,
        idempotency_store=idem,
        codegraph_tool_runner_fn=_runner,
    )

    empty_cat = router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-cg",
            user_id="u-dev",
            user_role="CONTRIBUTOR",
            ready_codegraph_repo_aliases=(),
        )
    )
    assert not any(d.tool_name.startswith("codegraph_") for d in empty_cat)

    ready_cat = router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-cg",
            user_id="u-obs",
            user_role="OBSERVER",
            user_permissions=frozenset({"read"}),
            ready_codegraph_repo_aliases=("core-api", "core-api", "docs-cli"),
        )
    )
    cg_tools = [d for d in ready_cat if d.tool_name.startswith("codegraph_")]
    assert len(cg_tools) == 5
    assert all(d.read_only and d.required_permission == "read" for d in cg_tools)
    assert cg_tools[0].parameters_schema["properties"]["repo_alias"]["enum"] == [
        "core-api",
        "docs-cli",
    ]

    req_ok = AssistantToolExecutionRequest(
        turn_id="t-cg",
        iteration=0,
        tool_call_id="c-cg-1",
        tool_name="codegraph_locate_symbol",
        workspace_id="ws-cg",
        user_id="u-obs",
        user_role="OBSERVER",
        arguments={"repo_alias": "core-api", "query": "login"},
    )
    r_ok = await router.execute_tool_call(req_ok, catalog=ready_cat)
    assert r_ok.verdict == "EXECUTED" and r_ok.audit_event_type == "ASSISTANT_TOOL_INVOKED"
    assert "<untrusted_tool_output" in r_ok.delimited_output
    r_dedup = await router.execute_tool_call(req_ok, catalog=ready_cat)
    assert r_dedup.verdict == "DEDUPLICATED" and len(runner_calls) == 1

    # PermissionError -> DENIED (never cached)
    mode["next"] = "perm"
    req_perm = AssistantToolExecutionRequest(
        turn_id="t-cg",
        iteration=0,
        tool_call_id="c-cg-perm",
        tool_name="codegraph_locate_symbol",
        workspace_id="ws-cg",
        user_id="u-obs",
        user_role="OBSERVER",
        arguments={"repo_alias": "other", "query": "login"},
    )
    r_perm = await router.execute_tool_call(req_perm, catalog=ready_cat)
    assert r_perm.verdict == "DENIED" and r_perm.audit_event_type == "ASSISTANT_TOOL_DENIED"
    r_perm_2 = await router.execute_tool_call(req_perm, catalog=ready_cat)
    assert r_perm_2.verdict == "DENIED" and len(runner_calls) == 3

    # ValueError -> ERROR (never cached)
    mode["next"] = "val"
    req_val = AssistantToolExecutionRequest(
        turn_id="t-cg",
        iteration=0,
        tool_call_id="c-cg-val",
        tool_name="codegraph_read_span",
        workspace_id="ws-cg",
        user_id="u-obs",
        user_role="OBSERVER",
        arguments={"repo_alias": "core-api", "file_path": "../x", "start_line": 1, "end_line": 5},
    )
    r_val = await router.execute_tool_call(req_val, catalog=ready_cat)
    assert r_val.verdict == "ERROR" and r_val.audit_event_type == "ASSISTANT_TOOL_DENIED"

    # Both unavailable shapes skip idempotency cache so retries execute the runner again
    for idx, unavail_mode in enumerate(("gitnexus_unavail", "pg_ast_unavail"), start=1):
        mode["next"] = unavail_mode
        req_unavail = AssistantToolExecutionRequest(
            turn_id="t-cg",
            iteration=0,
            tool_call_id=f"c-cg-unavail-{idx}",
            tool_name="codegraph_locate_symbol",
            workspace_id="ws-cg",
            user_id="u-obs",
            user_role="OBSERVER",
            arguments={"repo_alias": "core-api", "query": "login"},
        )
        before_calls = len(runner_calls)
        r_u1 = await router.execute_tool_call(req_unavail, catalog=ready_cat)
        r_u2 = await router.execute_tool_call(req_unavail, catalog=ready_cat)
        assert r_u1.verdict == "ERROR" and r_u2.verdict == "ERROR"
        assert r_u1.deduplicated is False and r_u2.deduplicated is False
        assert len(runner_calls) == before_calls + 2

    # Unconfigured codegraph runner -> ERROR (unavailable) and non-cached
    bare_cg_router = GovernedAssistantToolRouter(idempotency_store=RedisToolIdempotencyStore())
    r_unconf = await bare_cg_router.execute_tool_call(req_ok, catalog=ready_cat)
    assert r_unconf.verdict == "ERROR" and "ERR_CODEGRAPH_UNAVAILABLE" in r_unconf.delimited_output
    assert r_unconf.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert r_unconf.cost_usd == 0.0 and r_unconf.latency_ms >= 0.0


@pytest.mark.asyncio
async def test_execution_helpers_boundaries_sandbox_and_permission_mapping() -> None:
    assert _coerce_int("bad", 7, minimum=1, maximum=10) == 7
    assert _coerce_int(-5, 7, minimum=1, maximum=10) == 1
    assert _coerce_int(99, 7, minimum=1, maximum=10) == 10
    assert _coerce_int("5", 7, minimum=1, maximum=10) == 5

    assert (
        _caller_has_read_source(
            AssistantToolExecutionRequest(
                turn_id="t",
                iteration=0,
                tool_call_id="c",
                tool_name="x",
                workspace_id="w",
                user_id="",
                user_role="CONTRIBUTOR",
                arguments={},
            )
        )
        is False
    )
    assert (
        _caller_has_read_source(
            AssistantToolExecutionRequest(
                turn_id="t",
                iteration=0,
                tool_call_id="c",
                tool_name="x",
                workspace_id="w",
                user_id="u-anonymous",
                user_role="CONTRIBUTOR",
                arguments={},
            )
        )
        is False
    )
    assert (
        _caller_has_read_source(
            AssistantToolExecutionRequest(
                turn_id="t",
                iteration=0,
                tool_call_id="c",
                tool_name="x",
                workspace_id="w",
                user_id="u-1",
                user_role="BU_DIRECTOR",
                arguments={},
            )
        )
        is False
    )
    assert (
        _caller_has_read_source(
            AssistantToolExecutionRequest(
                turn_id="t",
                iteration=0,
                tool_call_id="c",
                tool_name="x",
                workspace_id="w",
                user_id="u-1",
                user_role="CONTRIBUTOR",
                arguments={},
            )
        )
        is True
    )

    assert is_unavailable_codegraph_payload("plain") is False
    assert is_unavailable_codegraph_payload({"ok": True, "status": "ok"}) is False
    assert is_unavailable_codegraph_payload({"ok": False}) is True
    assert is_unavailable_codegraph_payload({"status": " UNAVAILABLE "}) is True

    explorer = _StubSurgicalExplorer()
    from orcia_core.ports.assistant_tool_executor_port import AuthorizedToolDescriptor

    surg_desc = AuthorizedToolDescriptor(
        tool_name="inspect_resource_lines",
        description="Inspect",
        parameters_schema={},
        category="surgical_read",
        read_only=True,
    )
    surg_req = AssistantToolExecutionRequest(
        turn_id="t",
        iteration=0,
        tool_call_id="c",
        tool_name="inspect_resource_lines",
        workspace_id="ws-x",
        user_id="u-x",
        user_role="OBSERVER",
        arguments={
            "resource_uri": "orcia://d",
            "query": "q",
            "start_line": 0,
            "end_line": 10,
            "max_results": 999,
        },
    )
    tag_s, payload_s, to_s = await execute_with_timeout(
        descriptor=surg_desc,
        request=surg_req,
        deps=ToolDispatchDependencies(surgical_explorer=explorer),
    )
    assert tag_s == "EXECUTED" and to_s is False and isinstance(payload_s, dict)
    assert explorer.call_kwargs[-1]["workspace_id"] == "ws-x"
    assert explorer.call_kwargs[-1]["actor_id"] == "u-x"
    assert explorer.call_kwargs[-1]["has_read_source"] is False
    assert explorer.call_kwargs[-1]["start_line"] == 1
    assert explorer.call_kwargs[-1]["max_results"] == 50

    # Sandbox tier_2 + str skill runner + SANDBOX_FAILED + empty callbacks
    sb_ok = _FakeSandbox(passed=True)
    skill_t2 = AuthorizedToolDescriptor(
        tool_name="skill_t2",
        description="T2",
        parameters_schema={},
        category="skill",
        sandbox_tier="TIER_2_CONTAINER",
        skill_id="sk-t2",
        timeout_s=100.0,
    )

    async def _str_runner(_d: Any, _a: dict[str, Any], _w: str) -> str:
        return "raw-skill-out"

    tag_k, payload_k, _ = await execute_with_timeout(
        descriptor=skill_t2,
        request=surg_req,
        deps=ToolDispatchDependencies(
            sandbox_port=sb_ok, skill_runner_fn=_str_runner, default_timeout_s=5.0
        ),
    )
    assert tag_k == "EXECUTED" and payload_k == "raw-skill-out"
    assert sb_ok.requests[-1].tier == "TIER_2_CONTAINER"
    assert sb_ok.requests[-1].max_memory_mb == 1024
    assert sb_ok.requests[-1].timeout_ms == 60000
    assert sb_ok.requests[-1].entrypoint == "skill_t2"
    assert sb_ok.requests[-1].payload["skill_id"] == "sk-t2"
    assert sb_ok.requests[-1].payload["workspace_id"] == "ws-x"
    assert sb_ok.requests[-1].payload["artifact"] == {
        "skill_id": "sk-t2",
        "arguments": surg_req.arguments,
        "workspace_id": "ws-x",
        "user_id": "u-x",
    }
    rule_ids = {
        p["rule_id"]: p["pattern"] for p in sb_ok.requests[-1].payload["forbidden_patterns"]
    }
    assert rule_ids == {
        "SANDBOX-EXEC-EVAL": "__import__('os').system",
        "SANDBOX-EXEC-SUBPROC": "subprocess.popen",
    }

    # Skill tool: TIER_1_WASM, min timeout clamp (100ms), dict merge, SANDBOX_FAILED, None sandbox
    skill_t1 = AuthorizedToolDescriptor(
        tool_name="skill_t1",
        description="T1",
        parameters_schema={},
        category="skill",
        sandbox_tier="TIER_1_WASM",
        skill_id="",
        timeout_s=0.01,
    )

    async def _dict_runner(_d: Any, _a: dict[str, Any], _w: str) -> dict[str, Any]:
        return {"answer": 42}

    merged = await _execute_skill_tool(
        skill_t1,
        surg_req,
        ToolDispatchDependencies(sandbox_port=sb_ok, skill_runner_fn=_dict_runner),
    )
    assert merged == {"answer": 42, "sandbox_tier": "TIER_1_WASM", "sandbox_duration_ms": 4}
    assert sb_ok.requests[-1].max_memory_mb == 256 and sb_ok.requests[-1].timeout_ms == 100

    sb_fail = _FakeSandbox(passed=False)
    failed_out = await _execute_skill_tool(
        skill_t1, surg_req, ToolDispatchDependencies(sandbox_port=sb_fail)
    )
    assert failed_out == {
        "status": "SANDBOX_FAILED",
        "exit_code": 1,
        "stderr": "sandbox error",
        "duration_ms": 4,
    }
    no_runner_out = await _execute_skill_tool(
        skill_t1, surg_req, ToolDispatchDependencies(sandbox_port=sb_ok, skill_runner_fn=None)
    )
    assert no_runner_out == {
        "status": "EXECUTED",
        "sandbox_tier": "TIER_1_WASM",
        "duration_ms": 4,
        "stdout": '{"ok": true}',
    }
    direct_out = await _execute_skill_tool(
        skill_t1,
        surg_req,
        ToolDispatchDependencies(sandbox_port=None, skill_runner_fn=_dict_runner),
    )
    assert direct_out == {"answer": 42}
    plain_out = await _execute_skill_tool(
        skill_t1, surg_req, ToolDispatchDependencies(sandbox_port=None, skill_runner_fn=None)
    )
    assert plain_out == {
        "status": "EXECUTED",
        "skill_id": "skill_t1",
        "arguments": surg_req.arguments,
    }

    # Surgical explorer=None exact payload + default args
    unavail_surg = await _execute_surgical_tool(surg_desc, surg_req, None)
    assert unavail_surg == {
        "status": "UNAVAILABLE",
        "tool": "inspect_resource_lines",
        "detail": "SurgicalContextExplorer is not configured.",
    }
    min_req = AssistantToolExecutionRequest(
        turn_id="t",
        iteration=0,
        tool_call_id="c",
        tool_name="inspect_resource_lines",
        workspace_id="ws-x",
        user_id="u-x",
        user_role="CONTRIBUTOR",
        arguments={},
    )
    await _execute_surgical_tool(surg_desc, min_req, explorer)
    assert explorer.call_kwargs[-1]["start_line"] == 1
    assert explorer.call_kwargs[-1]["end_line"] == 200
    assert explorer.call_kwargs[-1]["max_results"] == 20
    assert explorer.call_kwargs[-1]["resource_uri"] == ""
    assert explorer.call_kwargs[-1]["query"] == ""

    # kb_search, ontology_lookup, mcp_tool, codegraph_read dispatch exact forwarding
    kb_desc = AuthorizedToolDescriptor(
        tool_name="kb.search", description="KB", parameters_schema={}, category="kb_search"
    )
    onto_desc = AuthorizedToolDescriptor(
        tool_name="ontology.lookup",
        description="O",
        parameters_schema={},
        category="ontology_lookup",
    )
    kb_calls: list[tuple[str, str, int, Any]] = []
    onto_calls: list[tuple[str, str, str | None]] = []

    async def _rag_fn(ws: str, q: str, lim: int, uid: Any) -> list[dict[str, Any]]:
        kb_calls.append((ws, q, lim, uid))
        return [{"id": "h1"}]

    async def _onto_fn(ws: str, q: str, lvl: str | None) -> list[dict[str, Any]]:
        onto_calls.append((ws, q, lvl))
        return [{"c": "C1"}]

    tag_kb, p_kb, _ = await execute_with_timeout(
        descriptor=kb_desc, request=surg_req, deps=ToolDispatchDependencies()
    )
    assert tag_kb == "EXECUTED" and p_kb == {"tool": "kb.search", "query": "q", "hits": []}
    kb_req = AssistantToolExecutionRequest(
        turn_id="t",
        iteration=0,
        tool_call_id="c",
        tool_name="kb.search",
        workspace_id="ws-1",
        user_id="u-1",
        arguments={"query": "  hello  ", "limit": 99},
    )
    _, p_kb2, _ = await execute_with_timeout(
        descriptor=kb_desc, request=kb_req, deps=ToolDispatchDependencies(rag_search_fn=_rag_fn)
    )
    assert kb_calls[-1] == ("ws-1", "hello", 10, None) and p_kb2 == {
        "tool": "kb.search",
        "query": "hello",
        "hits": [{"id": "h1"}],
    }
    tag_on, p_on, _ = await execute_with_timeout(
        descriptor=onto_desc, request=surg_req, deps=ToolDispatchDependencies()
    )
    assert tag_on == "EXECUTED" and p_on == {
        "tool": "ontology.lookup",
        "query": "q",
        "concepts": [],
    }
    onto_req = AssistantToolExecutionRequest(
        turn_id="t",
        iteration=0,
        tool_call_id="c",
        tool_name="ontology.lookup",
        workspace_id="ws-1",
        user_id="u-1",
        arguments={"query": " ax ", "level": " L2 "},
    )
    _, p_on2, _ = await execute_with_timeout(
        descriptor=onto_desc,
        request=onto_req,
        deps=ToolDispatchDependencies(ontology_lookup_fn=_onto_fn),
    )
    assert onto_calls[-1] == ("ws-1", "ax", "L2") and p_on2 == {
        "tool": "ontology.lookup",
        "query": "ax",
        "concepts": [{"c": "C1"}],
    }
    mcp_desc = AuthorizedToolDescriptor(
        tool_name="mcp.t",
        description="M",
        parameters_schema={},
        category="mcp_tool",
        mcp_agent_slug="ag",
    )
    _, p_mcp_def, _ = await execute_with_timeout(
        descriptor=mcp_desc, request=min_req, deps=ToolDispatchDependencies()
    )
    assert p_mcp_def == {
        "status": "EXECUTED",
        "tool": "mcp.t",
        "mcp_agent_slug": "ag",
        "arguments": {},
    }

    # execute_with_timeout TimeoutError, Exception, PermissionError exact payloads
    import json

    async def _slow(_d: Any, _r: Any) -> dict[str, Any]:
        await asyncio.sleep(0.2)
        return {}

    async def _boom(_d: Any, _r: Any) -> dict[str, Any]:
        raise RuntimeError("boom-err")

    async def _raise_perm(_d: Any, _r: Any) -> dict[str, Any]:
        raise PermissionError("blocked")

    zero_to_desc = AuthorizedToolDescriptor(
        tool_name="mcp.t", description="M", parameters_schema={}, category="mcp_tool", timeout_s=0.0
    )
    tag_to, p_to, is_to = await execute_with_timeout(
        descriptor=zero_to_desc,
        request=surg_req,
        deps=ToolDispatchDependencies(mcp_tool_runner_fn=_slow, default_timeout_s=0.02),
    )
    assert tag_to == "TIMED_OUT" and is_to is True and isinstance(p_to, dict)
    assert p_to["status"] == "TIMED_OUT" and p_to["error_code"] == "ERR_TOOL_EXECUTION_TIMEOUT"
    assert p_to["tool_name"] == "mcp.t" and p_to["timeout_s"] == 0.02
    assert "exceeded 0.02s" in p_to["detail"]

    tag_ex, p_ex, is_ex = await execute_with_timeout(
        descriptor=mcp_desc,
        request=surg_req,
        deps=ToolDispatchDependencies(mcp_tool_runner_fn=_boom),
    )
    assert tag_ex == "ERROR" and is_ex is False and isinstance(p_ex, dict)
    assert p_ex == {
        "status": "ERROR",
        "error_code": "ERR_TOOL_EXECUTION_FAILED",
        "tool_name": "mcp.t",
        "error_type": "RuntimeError",
        "detail": json.dumps({"error": "boom-err"}, ensure_ascii=False),
    }

    tag_p_mcp, p_mcp, is_pm = await execute_with_timeout(
        descriptor=mcp_desc,
        request=surg_req,
        deps=ToolDispatchDependencies(mcp_tool_runner_fn=_raise_perm),
    )
    assert (
        tag_p_mcp == "DENIED"
        and is_pm is False
        and p_mcp
        == {
            "status": "DENIED",
            "error_code": "ERR_TOOL_ACCESS_DENIED",
            "tool_name": "mcp.t",
            "error_type": "PermissionError",
            "detail": "blocked",
        }
    )
    cg_desc = AuthorizedToolDescriptor(
        tool_name="codegraph_locate_symbol",
        description="C",
        parameters_schema={},
        category="codegraph_read",
    )
    tag_p_cg, p_cg, is_pc = await execute_with_timeout(
        descriptor=cg_desc,
        request=surg_req,
        deps=ToolDispatchDependencies(codegraph_tool_runner_fn=_raise_perm),
    )
    assert (
        tag_p_cg == "DENIED"
        and is_pc is False
        and p_cg
        == {
            "status": "DENIED",
            "error_code": "ERR_CODEGRAPH_ACCESS_DENIED",
            "tool_name": "codegraph_locate_symbol",
            "error_type": "PermissionError",
            "detail": "blocked",
        }
    )

    # Router unknown tool + EXECUTED/DEDUPLICATED SSE & audit/idempotency assertions
    sink = _StubAuditSink()
    idem = RedisToolIdempotencyStore()
    router = GovernedAssistantToolRouter(
        audit_ledger_sink=sink,
        idempotency_store=idem,
        codegraph_tool_runner_fn=lambda _d, _r: asyncio.sleep(
            0, result={"ok": True, "symbols": []}
        ),
    )
    r_unknown = await router.execute_tool_call(
        AssistantToolExecutionRequest(
            turn_id="t",
            iteration=0,
            tool_call_id="c-unk",
            tool_name="unknown_tool",
            workspace_id="w",
            user_id="u",
            arguments={},
        ),
        catalog=(),
    )
    assert r_unknown.verdict == "DENIED"
    assert r_unknown.audit_event_type == "ASSISTANT_TOOL_DENIED"
    assert r_unknown.deduplicated is False and r_unknown.cost_usd == 0.0
    assert r_unknown.audit_ledger_id == "aud-1"
    assert r_unknown.sse_events[0].event == "tool_call"
    assert r_unknown.sse_events[1].event == "tool_result"
    assert r_unknown.sse_events[1].data["verdict"] == "DENIED"
    assert r_unknown.sse_events[1].data["reason_code"] == "ERR_TOOL_NOT_IN_AUTHORIZED_CATALOG"
    assert r_unknown.sse_events[1].data["audit_event_id"] == "aud-1"
    assert "ERR_TOOL_NOT_IN_AUTHORIZED_CATALOG" in r_unknown.delimited_output

    cat_ok = router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-r",
            user_id="u-r",
            user_role="CONTRIBUTOR",
            ready_codegraph_repo_aliases=("repo-a",),
        )
    )
    exec_req = AssistantToolExecutionRequest(
        turn_id="t-r",
        iteration=1,
        tool_call_id="c-r1",
        tool_name="codegraph_locate_symbol",
        workspace_id="ws-r",
        user_id="u-r",
        user_role="CONTRIBUTOR",
        arguments={"repo_alias": "repo-a", "query": "foo"},
    )
    res_ex = await router.execute_tool_call(exec_req, catalog=cat_ok)
    assert res_ex.verdict == "EXECUTED" and res_ex.deduplicated is False
    assert res_ex.audit_ledger_id == "aud-2" and res_ex.outbox_event_id is None
    assert res_ex.sse_events[1].data["verdict"] == "EXECUTED"
    assert res_ex.sse_events[1].data["audit_event_id"] == "aud-2"

    res_dup = await router.execute_tool_call(exec_req, catalog=cat_ok)
    assert res_dup.verdict == "DEDUPLICATED" and res_dup.deduplicated is True
    assert res_dup.audit_ledger_id == "aud-2"
    assert res_dup.delimited_output == res_ex.delimited_output
    assert res_dup.raw_scrubbed_summary == res_ex.raw_scrubbed_summary
    assert res_dup.sse_events[1].data["deduplicated"] is True
    assert res_dup.sse_events[1].data["verdict"] == "DEDUPLICATED"

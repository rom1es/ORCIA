"""Composition Root `Depends` providers for Dual-Mode Runtime.

Wires `NonDeterministicReflexiveRuntime`, `SqlReflexiveSessionStore` (PostgreSQL 18),
`SqlWorkflowDefinitionsV2Store` (PostgreSQL 18 `workflow_definitions_v2`),
`ProcessExecutionDispatcher`, `BoundedWorkflowLauncherAdapter`, `ReflexiveEventStreamBroker`
(Redis 7.4 / `asyncio.Queue`), `GatewayReflexiveLlmAdapter`, `SurgicalContextExplorer`, and
`ConnectorReflexiveWriteGateAdapter` on `request.app.state`.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from orcia_api.dependencies._core_providers import should_auto_init_infra
from orcia_api.dependencies._llm_streaming_providers import (
    get_llm_streaming_port,
    is_cassette_llm_enabled,
)
from orcia_api.dependencies._process_llm_bridge import build_app_llm_endpoint_resolver
from orcia_api.dependencies.core_and_lifespan import (
    get_or_create_shared_db_engine,
    initialize_app_services,
)
from orcia_api.dependencies.workspace_and_packs import get_surgical_explorer_service
from orcia_connectors import ConnectorReflexiveWriteGateAdapter
from orcia_connectors.bounded_workflow_v2 import (
    BoundedWorkflowLauncherAdapter,
    apply_hitl_signal_to_run,
)
from orcia_core.agents import (
    GatewayReflexiveLlmAdapter,
    NonDeterministicReflexiveRuntime,
    ProcessExecutionDispatcher,
    ReflexiveEventStreamBroker,
    SqlReflexiveSessionStore,
)
from orcia_core.storage.claim_check import get_claim_check_storage
from orcia_core.workflows import (
    BoundedWorkflowRunState,
    HitlSignalPayload,
    SqlVsmDefinitionsV2Store,
    SqlWorkflowDefinitionsV2Store,
    SqlWorkflowV2RunsStore,
    WorkflowDefinitionV2,
)

HitlSignalApplier = Callable[
    [WorkflowDefinitionV2, BoundedWorkflowRunState, HitlSignalPayload],
    BoundedWorkflowRunState,
]


def _resolve_reflexive_session_maker(
    request: Request,
) -> async_sessionmaker[AsyncSession] | None:
    """Resolve `AsyncSession` maker from `app.state` or `DATABASE_URL` when PostgreSQL is active."""
    existing: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "session_maker", None
    )
    if existing is not None:
        return existing

    cached: async_sessionmaker[AsyncSession] | None = getattr(
        request.app.state, "reflexive_session_maker", None
    )
    if cached is not None:
        return cached

    has_pg_env = bool((os.environ.get("DATABASE_URL") or "").strip()) or (
        os.environ.get("ORCIA_ENABLE_PG_SESSION_MAKER") == "1"
    )
    if not has_pg_env:
        return None

    engine = get_or_create_shared_db_engine(request)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    request.app.state.reflexive_session_maker = maker
    return maker


def get_reflexive_event_stream_broker(request: Request) -> ReflexiveEventStreamBroker:
    """FastAPI `Depends` provider returning `ReflexiveEventStreamBroker`."""
    broker: ReflexiveEventStreamBroker | None = getattr(
        request.app.state, "reflexive_event_stream_broker", None
    )
    if broker is None:
        redis_url = (os.environ.get("REDIS_URL") or "").strip() or None
        broker = ReflexiveEventStreamBroker(redis_url=redis_url)
        request.app.state.reflexive_event_stream_broker = broker
    return broker


def get_reflexive_write_gate_service(request: Request) -> ConnectorReflexiveWriteGateAdapter:
    """FastAPI `Depends` provider returning `ConnectorReflexiveWriteGateAdapter`."""
    gate: ConnectorReflexiveWriteGateAdapter | None = getattr(
        request.app.state, "reflexive_write_gate_service", None
    )
    if gate is None:
        gate = ConnectorReflexiveWriteGateAdapter()
        request.app.state.reflexive_write_gate_service = gate
    return gate


def get_reflexive_runtime_service(request: Request) -> NonDeterministicReflexiveRuntime:
    """FastAPI `Depends` provider returning `NonDeterministicReflexiveRuntime`."""
    runtime: NonDeterministicReflexiveRuntime | None = getattr(
        request.app.state, "reflexive_runtime_service", None
    )
    if runtime is not None:
        return runtime

    if getattr(request.app.state, "llm_gateway", None) is None:
        initialize_app_services(request.app)

    session_maker = _resolve_reflexive_session_maker(request)
    strict_sql = (session_maker is not None) or should_auto_init_infra("DATABASE_URL")
    session_store = SqlReflexiveSessionStore(
        session_maker=session_maker,
        strict_sql=strict_sql,
    )
    llm_adapter = GatewayReflexiveLlmAdapter(
        llm_gateway=request.app.state.llm_gateway,
        streaming_port=None if is_cassette_llm_enabled() else get_llm_streaming_port(request),
        endpoint_resolver=(
            None if is_cassette_llm_enabled() else build_app_llm_endpoint_resolver(request.app)
        ),
    )
    runtime = NonDeterministicReflexiveRuntime(
        llm_port=llm_adapter,
        surgical_explorer=get_surgical_explorer_service(request),
        session_store=session_store,
        event_stream=get_reflexive_event_stream_broker(request),
        write_gate=get_reflexive_write_gate_service(request),
        claim_check_storage=get_claim_check_storage(),
    )
    request.app.state.reflexive_runtime_service = runtime
    return runtime


def get_assistant_reflexive_runtime_service(
    request: Request,
) -> NonDeterministicReflexiveRuntime:
    """FastAPI `Depends` provider for read-only `ASSISTANT` runtime (`write_gate=None`)."""
    runtime: NonDeterministicReflexiveRuntime | None = getattr(
        request.app.state, "assistant_reflexive_runtime_service", None
    )
    if runtime is not None:
        return runtime

    if getattr(request.app.state, "llm_gateway", None) is None:
        initialize_app_services(request.app)

    session_maker = _resolve_reflexive_session_maker(request)
    strict_sql = (session_maker is not None) or should_auto_init_infra("DATABASE_URL")
    session_store = SqlReflexiveSessionStore(
        session_maker=session_maker,
        strict_sql=strict_sql,
    )
    llm_adapter = GatewayReflexiveLlmAdapter(
        llm_gateway=request.app.state.llm_gateway,
        streaming_port=None if is_cassette_llm_enabled() else get_llm_streaming_port(request),
        endpoint_resolver=(
            None if is_cassette_llm_enabled() else build_app_llm_endpoint_resolver(request.app)
        ),
    )
    runtime = NonDeterministicReflexiveRuntime(
        llm_port=llm_adapter,
        surgical_explorer=get_surgical_explorer_service(request),
        session_store=session_store,
        event_stream=get_reflexive_event_stream_broker(request),
        write_gate=None,
        claim_check_storage=get_claim_check_storage(),
        execution_profile="ASSISTANT",
    )
    request.app.state.assistant_reflexive_runtime_service = runtime
    return runtime


def get_workflows_v2_sql_store(request: Request) -> SqlWorkflowDefinitionsV2Store:
    """FastAPI `Depends` provider returning `SqlWorkflowDefinitionsV2Store` (PostgreSQL 18)."""
    session_maker = _resolve_reflexive_session_maker(request)
    strict_sql = (session_maker is not None) or should_auto_init_infra("DATABASE_URL")
    store: SqlWorkflowDefinitionsV2Store | None = getattr(
        request.app.state, "workflows_v2_sql_store", None
    )
    if store is None:
        store = SqlWorkflowDefinitionsV2Store(
            session_maker=session_maker,
            strict_sql=strict_sql,
        )
        request.app.state.workflows_v2_sql_store = store
    elif getattr(store, "_session_maker", None) is None and session_maker is not None:
        store._session_maker = session_maker
        store._strict_sql = True
    return store


def get_vsm_v2_sql_store(request: Request) -> SqlVsmDefinitionsV2Store:
    """FastAPI `Depends` provider returning `SqlVsmDefinitionsV2Store` (PostgreSQL 18)."""
    session_maker = _resolve_reflexive_session_maker(request)
    strict_sql = (session_maker is not None) or should_auto_init_infra("DATABASE_URL")
    store: SqlVsmDefinitionsV2Store | None = getattr(request.app.state, "vsm_v2_sql_store", None)
    if store is None:
        store = SqlVsmDefinitionsV2Store(
            session_maker=session_maker,
            strict_sql=strict_sql,
        )
        request.app.state.vsm_v2_sql_store = store
    elif getattr(store, "_session_maker", None) is None and session_maker is not None:
        store._session_maker = session_maker
        store._strict_sql = True
    return store


def get_workflows_v2_runs_sql_store(request: Request) -> SqlWorkflowV2RunsStore:
    """FastAPI `Depends` provider returning `SqlWorkflowV2RunsStore` (PostgreSQL 18)."""
    session_maker = _resolve_reflexive_session_maker(request)
    strict_sql = (session_maker is not None) or should_auto_init_infra("DATABASE_URL")
    store: SqlWorkflowV2RunsStore | None = getattr(
        request.app.state, "workflows_v2_runs_sql_store", None
    )
    if store is None:
        store = SqlWorkflowV2RunsStore(
            session_maker=session_maker,
            strict_sql=strict_sql,
        )
        request.app.state.workflows_v2_runs_sql_store = store
    elif getattr(store, "_session_maker", None) is None and session_maker is not None:
        store._session_maker = session_maker
        store._strict_sql = True
    return store


class WorkflowV2RunsCache(dict[str, BoundedWorkflowRunState]):
    """In-memory run cache retaining each run's `workspace_id` across RAM hits."""

    def __init__(self) -> None:
        super().__init__()
        self.workspaces: dict[str, str | None] = {}

    def clear(self) -> None:
        super().clear()
        self.workspaces.clear()

    def __delitem__(self, key: str) -> None:
        super().__delitem__(key)
        self.workspaces.pop(key, None)

    def pop(self, key: str, *args: Any) -> Any:
        self.workspaces.pop(key, None)
        return super().pop(key, *args)


def get_workflow_v2_runs_store(request: Request) -> dict[str, BoundedWorkflowRunState]:
    """FastAPI `Depends` provider returning active `BoundedWorkflowRunState` inspection map."""
    store: dict[str, BoundedWorkflowRunState] | None = getattr(
        request.app.state, "workflow_v2_runs_store", None
    )
    if store is None:
        store = WorkflowV2RunsCache()
        request.app.state.workflow_v2_runs_store = store
    return store


def get_process_execution_dispatcher(request: Request) -> ProcessExecutionDispatcher:
    """FastAPI `Depends` provider returning `ProcessExecutionDispatcher`."""
    dispatcher: ProcessExecutionDispatcher | None = getattr(
        request.app.state, "process_execution_dispatcher", None
    )
    if dispatcher is None:
        claim_storage = get_claim_check_storage()
        dispatcher = ProcessExecutionDispatcher(
            reflexive_runtime=get_reflexive_runtime_service(request),
            bounded_launcher=BoundedWorkflowLauncherAdapter(storage=claim_storage),
            claim_check_storage=claim_storage,
        )
        request.app.state.process_execution_dispatcher = dispatcher
    return dispatcher


def get_hitl_signal_applier(_request: Request) -> HitlSignalApplier:
    """Composition Root provider for applying HITL signals without coupling routers to adapters."""
    return apply_hitl_signal_to_run

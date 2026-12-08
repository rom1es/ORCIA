"""Unit tests for AI Model delete guards (`_sql_ai_model_delete_guards.py`) and mutations."""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock

import pytest

from orcia_core.orchestration._internal._sql_ai_model_delete_guards import (
    ACTIVE_WORKFLOW_RUN_STATUSES,
    delete_or_drain_ai_model_mapping_pg18,
    evaluate_ai_model_delete_impact_pg18,
)
from orcia_core.orchestration._internal.sql_ai_model_mutations import (
    _parse_iso_to_dt,
    create_ai_model_mapping_pg18,
    update_ai_model_mapping_pg18,
)
from orcia_core.orchestration.ai_models_errors import LastTierModelInUseError
from orcia_core.orchestration.ai_models_records import AiModelMappingRecord
from orcia_core.orchestration.errors import (
    ObserverModeReadOnlyError,
    ResourcePinnedByActiveRunsError,
)
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.secret_hint import SecretInputSpec, SecretStatusView


def _sample_mapping(
    *,
    mapping_id: str = "0195f000-0000-7000-8000-000000000101",
    display_name: str = "Test Model",
    inference_tier: str = "medium",
    provider_slug: str = "anthropic",
    model_family: str = "Anthropic",
    model_name: str = "claude-3-7-sonnet",
    endpoint_uri: str = "https://api.anthropic.com/v1",
    usage: str = "chat",
    fallback_order: int = 1,
    draining: bool = False,
    is_active: bool = True,
    last_latency_ms: int = 42,
) -> AiModelMappingRecord:
    return AiModelMappingRecord(
        id=mapping_id,
        scope_level="GLOBAL",
        scope_id="0195f000-0000-7000-8000-000000000001",
        display_name=display_name,
        inference_tier=inference_tier,  # type: ignore[arg-type]
        effort="balanced",
        provider_slug=provider_slug,
        model_family=model_family,
        model_name=model_name,
        fallback_model_name=None,
        endpoint_uri=endpoint_uri,
        auth_mode="none_local",
        protocol_mode="openai_compatible",
        usage=usage,  # type: ignore[arg-type]
        env_var_name=None,
        encrypted_api_key=None,
        secret_status=SecretStatusView(
            configured=False,
            fingerprint=None,
            masked_hint=None,
            updated_at=cast(Any, None),
            updated_by=cast(Any, None),
        ),
        fallback_order=fallback_order,
        is_active=is_active,
        draining=draining,
        health_status="OPERATIONAL",
        last_latency_ms=last_latency_ms,
        last_tested_at=None,
        created_at="2026-11-20T00:00:00Z",
        updated_at="2026-11-20T00:00:00Z",
    )


@dataclass
class _FakeResult:
    scalar_value: Any = None
    rows: list[tuple[Any, ...]] | None = None
    first_row: tuple[Any, ...] | None = None

    def scalar_one_or_none(self) -> Any:
        return self.scalar_value

    def fetchall(self) -> list[tuple[Any, ...]]:
        return self.rows or []

    def first(self) -> tuple[Any, ...] | None:
        return self.first_row


def _make_fake_conn(
    *,
    other_active_count: int = 0,
    active_run_rows: list[tuple[Any, ...]] | None = None,
    runs_query_exc: Exception | None = None,
) -> tuple[MagicMock, list[str]]:
    executed_sql: list[str] = []

    @asynccontextmanager
    async def _begin_nested() -> Any:
        yield None

    async def _execute(stmt: Any, params: dict[str, Any] | None = None) -> _FakeResult:
        sql_text = str(stmt)
        executed_sql.append(sql_text)
        if "FROM workspace_llm_tier_mappings" in sql_text and "COUNT(*)" in sql_text:
            return _FakeResult(scalar_value=other_active_count)
        if "FROM workflow_runs wr" in sql_text:
            if runs_query_exc is not None:
                raise runs_query_exc
            return _FakeResult(rows=active_run_rows or [])
        return _FakeResult()

    conn = MagicMock()
    conn.begin_nested = _begin_nested
    conn.execute = AsyncMock(side_effect=_execute)
    return conn, executed_sql


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_delete_impact_ignores_static_workflow_definitions_and_allows_last_model_deletion(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Static workflow_definitions_v2 containing tier name ('medium') must never block deletion."""
    mapping = _sample_mapping(inference_tier="medium")
    monkeypatch.setattr(
        "orcia_core.orchestration._internal._sql_ai_model_delete_guards.get_ai_model_mapping_pg18",
        AsyncMock(return_value=mapping),
    )

    conn, executed_sql = _make_fake_conn(other_active_count=0, active_run_rows=[])

    impact = await evaluate_ai_model_delete_impact_pg18(conn, mapping.id)
    assert impact.is_last_active_for_tier is True
    assert impact.dependent_workflows_count == 0
    assert impact.pinned_active_runs_count == 0
    assert all("workflow_definitions_v2" not in sql for sql in executed_sql)
    assert all("ILIKE" not in sql.upper() for sql in executed_sql)

    deleted = await delete_or_drain_ai_model_mapping_pg18(
        conn, mapping.id, mode="reject", actor_role="PLATFORM_ADMIN"
    )
    assert deleted is None
    assert any("DELETE FROM workspace_llm_tier_mappings" in sql for sql in executed_sql)


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_delete_guard_blocks_with_409_only_when_active_or_paused_run_pins_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only active/paused workflow_runs joined with inference_attempts trigger 409 blocking."""
    mapping = _sample_mapping(inference_tier="medium")
    drained_mapping = _sample_mapping(inference_tier="medium", draining=True, is_active=False)
    get_mock = AsyncMock(
        side_effect=[mapping, mapping, mapping, mapping, drained_mapping, mapping, mapping]
    )
    monkeypatch.setattr(
        "orcia_core.orchestration._internal._sql_ai_model_delete_guards.get_ai_model_mapping_pg18",
        get_mock,
    )

    conn_last, executed_sql = _make_fake_conn(
        other_active_count=0,
        active_run_rows=[("run-active-1", "wf-def-1"), ("run-active-1", None)],
    )
    impact = await evaluate_ai_model_delete_impact_pg18(conn_last, mapping.id)
    assert impact.pinned_active_runs_count == 1
    assert impact.dependent_workflows_count == 1
    assert impact.pinned_run_ids == ("run-active-1",)
    assert impact.dependent_workflow_ids == ("wf-def-1",)
    assert any(
        all(status in sql for status in ("INITIALIZED", "RUNNING", "PAUSED"))
        for sql in executed_sql
        if "FROM workflow_runs wr" in sql
    )
    assert "PAUSED" in ACTIVE_WORKFLOW_RUN_STATUSES

    with pytest.raises(LastTierModelInUseError) as exc_last:
        await delete_or_drain_ai_model_mapping_pg18(conn_last, mapping.id, mode="reject")
    assert exc_last.value.http_status == 409

    conn_other, _ = _make_fake_conn(
        other_active_count=1,
        active_run_rows=[("run-active-2", "wf-def-2")],
    )
    with pytest.raises(ResourcePinnedByActiveRunsError) as exc_pinned:
        await delete_or_drain_ai_model_mapping_pg18(conn_other, mapping.id, mode="reject")
    assert exc_pinned.value.http_status == 409

    drained = await delete_or_drain_ai_model_mapping_pg18(conn_other, mapping.id, mode="drain")
    assert drained is not None
    assert drained.draining is True
    assert drained.is_active is False

    with pytest.raises(ObserverModeReadOnlyError):
        await delete_or_drain_ai_model_mapping_pg18(
            conn_other, mapping.id, mode="force", actor_role="OBSERVER"
        )

    forced = await delete_or_drain_ai_model_mapping_pg18(conn_other, mapping.id, mode="force")
    assert forced is None


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_delete_impact_handles_runs_query_failure_gracefully(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only missing-table (42P01 / UndefinedTableError) is tolerated; SQL errors propagate."""
    mapping = _sample_mapping(inference_tier="simple")
    monkeypatch.setattr(
        "orcia_core.orchestration._internal._sql_ai_model_delete_guards.get_ai_model_mapping_pg18",
        AsyncMock(return_value=mapping),
    )

    class UndefinedTableError(Exception):
        sqlstate = "42P01"

    conn_legacy, _ = _make_fake_conn(
        other_active_count=0,
        runs_query_exc=UndefinedTableError('relation "inference_attempts" does not exist'),
    )
    impact = await evaluate_ai_model_delete_impact_pg18(conn_legacy, mapping.id)
    assert impact.pinned_active_runs_count == 0
    assert impact.dependent_workflows_count == 0

    conn_real_err, _ = _make_fake_conn(
        other_active_count=0,
        runs_query_exc=RuntimeError("transient sql error"),
    )
    with pytest.raises(RuntimeError, match="transient sql error"):
        await evaluate_ai_model_delete_impact_pg18(conn_real_err, mapping.id)


@pytest.mark.story("25.4")
@pytest.mark.asyncio
async def test_sql_ai_model_mutations_embedding_and_parse_iso_branches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify _parse_iso_to_dt and create/update embedding model mapping SQL paths."""
    assert _parse_iso_to_dt(None) is None
    assert _parse_iso_to_dt("not-an-iso") is None
    assert _parse_iso_to_dt("2026-11-20T10:00:00Z") is not None

    emb_mapping = _sample_mapping(
        mapping_id="0195f000-0000-7000-8000-000000000202",
        display_name="OpenAI Embedding",
        inference_tier="simple",
        provider_slug="openai",
        model_family="OpenAI",
        model_name="text-embedding-3-small",
        endpoint_uri="https://api.openai.com/v1",
        usage="embedding",
        fallback_order=2,
        last_latency_ms=10,
    )
    monkeypatch.setattr(
        "orcia_core.orchestration._internal.sql_ai_model_mutations.get_ai_model_mapping_pg18",
        AsyncMock(return_value=emb_mapping),
    )

    executed_sql: list[str] = []

    async def _exec(stmt: Any, params: dict[str, Any] | None = None) -> MagicMock:
        executed_sql.append(str(stmt))
        res = MagicMock()
        res.scalar.return_value = 2
        return res

    conn = MagicMock()
    conn.execute = AsyncMock(side_effect=_exec)
    cipher = PassthroughVaultCipher(master_key=b"0" * 32)

    created = await create_ai_model_mapping_pg18(
        conn,
        cipher=cipher,
        scope_level="GLOBAL",
        scope_id="0195f000-0000-7000-8000-000000000001",
        display_name="OpenAI Embedding",
        inference_tier="simple",
        effort="balanced",
        provider_slug="openai",
        model_family="OpenAI",
        model_name="text-embedding-3-small",
        endpoint_uri="https://api.openai.com/v1",
        auth_mode="none_local",
        protocol_mode="openai_compatible",
        usage="embedding",
    )
    assert created.usage == "embedding"
    assert any(
        "UPDATE workspace_llm_tier_mappings SET is_active = FALSE" in s for s in executed_sql
    )

    updated = await update_ai_model_mapping_pg18(
        conn,
        emb_mapping.id,
        cipher=cipher,
        display_name="OpenAI Embedding Updated",
        usage="embedding",
        is_active=True,
        secret_input=SecretInputSpec(action="keep"),
    )
    assert updated.id == emb_mapping.id

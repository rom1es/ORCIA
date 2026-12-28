"""Unit tests for ClaimCheck storage, worker trigger daemon, FinOps/Trigger DI, and helpers."""

from __future__ import annotations

import asyncio
import hashlib
import signal
from dataclasses import dataclass
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from orcia_core.kernel._ports_models import CasStoredObject
from orcia_core.permissions import HierarchicalRbacService, PassthroughVaultCipher
from orcia_core.permissions.errors import ResourceNotFoundError, ScopeAccessDeniedError
from orcia_core.storage.claim_check import (
    CLAIM_CHECK_INLINE_THRESHOLD_BYTES,
    ClaimCheckPointer,
    ClaimCheckStorageService,
    ensure_claim_check_pointer,
    get_claim_check_storage,
)
from orcia_core.workflows.schemas_v2 import ValueStreamMapSpec


class _FakeObjectStorage:
    def __init__(self) -> None:
        self.objects: dict[str, CasStoredObject] = {}

    def put_bytes(
        self,
        *,
        cas_key: str,
        sha256: str,
        source_uri: str,
        content_bytes: bytes,
        content_type: str = "application/octet-stream",
    ) -> CasStoredObject:
        obj = CasStoredObject(
            cas_key=cas_key,
            sha256=sha256,
            source_uri=source_uri,
            content_bytes=content_bytes,
            content_type=content_type,
        )
        self.objects[cas_key] = obj
        return obj

    def get_bytes(self, cas_key: str) -> CasStoredObject | None:
        return self.objects.get(cas_key)


def test_claim_check_storage_inline_overflow_s3_fallback_and_integrity() -> None:
    storage = _FakeObjectStorage()
    svc = ClaimCheckStorageService(object_storage=storage)

    small_ptr = svc.store_artifact(
        run_id="run-1", step_id="s1", iteration=1, content="hello claim check"
    )
    small_sha = hashlib.sha256(b"hello claim check").hexdigest()
    assert small_ptr.s3_uri == f"s3://orcia-artifacts/run-1/s1/iter-1/{small_sha}"
    assert small_ptr.sha256 == small_sha
    assert small_ptr.mime_type == "text/markdown"
    assert small_ptr.byte_size == len(b"hello claim check")
    assert small_ptr.inline_preview == "hello claim check"
    stored_obj = storage.get_bytes(f"cas/{small_sha}")
    assert stored_obj is not None
    assert stored_obj.source_uri == small_ptr.s3_uri
    assert stored_obj.content_type == "text/markdown"
    assert stored_obj.content_bytes == b"hello claim check"
    assert svc._blobs_by_uri[f"cas/{small_sha}"] == b"hello claim check"
    assert svc.resolve_artifact_text(small_ptr) == "hello claim check"

    # Exact threshold boundary (<= 4096 stays inline; 4097 truncates to 512)
    boundary_payload = "b" * CLAIM_CHECK_INLINE_THRESHOLD_BYTES
    boundary_ptr = svc.store_artifact(
        run_id="run-1", step_id="sb", iteration=1, content=boundary_payload
    )
    assert boundary_ptr.inline_preview == boundary_payload

    big_payload = b"x" * (CLAIM_CHECK_INLINE_THRESHOLD_BYTES + 1)
    big_ptr = svc.store_artifact(
        run_id="run-1", step_id="s2", iteration=2, content=big_payload, mime_type="text/plain"
    )
    assert big_ptr.byte_size == len(big_payload)
    assert big_ptr.mime_type == "text/plain"
    assert big_ptr.inline_preview == "x" * 512

    cold_svc = ClaimCheckStorageService(object_storage=storage)
    assert cold_svc.resolve_artifact_text(big_ptr) == big_payload.decode("utf-8")

    # Non-UTF8 bytes use replacement character instead of raising UnicodeDecodeError
    raw_ptr = svc.store_artifact(run_id="run-1", step_id="bin", iteration=3, content=b"\xff\xfe")
    assert raw_ptr.inline_preview == "\ufffd\ufffd"
    assert cold_svc.resolve_artifact_text(raw_ptr) == "\ufffd\ufffd"

    # Missing from both in-memory cache and remote CAS falls back to inline_preview or ""
    empty_svc = ClaimCheckStorageService(object_storage=_FakeObjectStorage())
    assert empty_svc.resolve_artifact_text(small_ptr) == "hello claim check"
    no_preview_ptr = ClaimCheckPointer(
        s3_uri=small_ptr.s3_uri, sha256=small_ptr.sha256, byte_size=5, inline_preview=None
    )
    assert empty_svc.resolve_artifact_text(no_preview_ptr) == ""

    # Corrupted CAS blob triggers SHA-256 mismatch ValueError with URI and expected/actual hashes
    bad_sha = hashlib.sha256(b"tampered").hexdigest()
    storage.objects[f"cas/{small_ptr.sha256}"] = CasStoredObject(
        cas_key=f"cas/{small_ptr.sha256}",
        sha256=small_ptr.sha256,
        source_uri=small_ptr.s3_uri,
        content_bytes=b"tampered",
    )
    with pytest.raises(ValueError, match=small_ptr.sha256) as exc_info:
        cold_svc.resolve_artifact_text(small_ptr)
    assert small_ptr.s3_uri in str(exc_info.value) and bad_sha in str(exc_info.value)

    amended = svc.amend_diff_in_s3(
        run_id="run-9",
        step_id="s1",
        iteration=4,
        amended_markdown="# Amended",
        mime_type="text/x-diff",
    )
    assert amended.s3_uri.startswith("s3://orcia-artifacts/run-9/s1-amended/iter-4/")
    assert amended.mime_type == "text/x-diff"
    assert svc.resolve_artifact_text(amended) == "# Amended"


def test_claim_check_global_helpers_for_text_bytes_and_dict() -> None:
    store = get_claim_check_storage()
    assert isinstance(store, ClaimCheckStorageService)

    ptr_text = ensure_claim_check_pointer(run_id="r1", step_id="st", iteration=0, payload="abc")
    assert ptr_text.s3_uri.startswith("s3://orcia-artifacts/r1/st/iter-0/")
    assert ptr_text.mime_type == "text/markdown"
    assert store.resolve_artifact_text(ptr_text) == "abc"

    ptr_bytes = ensure_claim_check_pointer(run_id="r2", step_id="sb", iteration=1, payload=b"raw")
    assert ptr_bytes.s3_uri.startswith("s3://orcia-artifacts/r2/sb/iter-1/")
    assert ptr_bytes.mime_type == "text/markdown"
    assert ptr_bytes.sha256 == hashlib.sha256(b"raw").hexdigest()

    ptr_dict = ensure_claim_check_pointer(
        run_id="r3", step_id="sd", iteration=2, payload={"b": 2, "a": "café"}
    )
    assert ptr_dict.s3_uri.startswith("s3://orcia-artifacts/r3/sd/iter-2/")
    assert ptr_dict.mime_type == "application/json"
    assert store.resolve_artifact_text(ptr_dict) == '{"a": "café", "b": 2}'


@dataclass
class _Outcome:
    dispatched: bool


class _FakeDispatcher:
    def __init__(self) -> None:
        self._sse = SimpleNamespace(publish=lambda *_a, **_kw: None)
        self.published_events: list[Any] = []

    async def scan_log_sink_triggers(self, *, now_utc: datetime) -> list[_Outcome]:
        return [_Outcome(True), _Outcome(False)]

    async def evaluate_cron_triggers(self, *, now_utc: datetime) -> list[_Outcome]:
        return [_Outcome(False), _Outcome(True), _Outcome(True)]

    async def handle_workflow_published(self, evt: Any, *, help_service: Any) -> None:
        self.published_events.append((evt, help_service))


@pytest.mark.asyncio
async def test_run_trigger_dispatcher_cycle_with_and_without_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import orcia_core.orchestration as orch_mod
    from orcia_worker import trigger_dispatcher_daemon as daemon_mod

    dispatcher = _FakeDispatcher()
    summary_no_db = await daemon_mod.run_trigger_dispatcher_cycle(
        dispatcher,  # type: ignore[arg-type]
        now_utc=datetime.now(UTC),
    )
    assert summary_no_db.log_sink_dispatched == 1
    assert summary_no_db.cron_dispatched == 2
    assert summary_no_db.outbox_relayed == 0

    class _FakeUowFactory:
        @staticmethod
        async def create(_dsn: str, **_kw: Any) -> str:
            return "fake-uow"

    class _FakeRelay:
        def __init__(self, *, event_bus: Any, engine: Any) -> None:
            self.bus = event_bus
            self.engine = engine

        async def relay_sql_pending_batch(self, uow: Any, *, batch_size: int) -> int:
            assert uow == "fake-uow" and batch_size == 50
            await self.bus.on_workflow_published({"workflow_id": "wf-1"})
            return 3

    monkeypatch.setattr(daemon_mod, "DbosSqlAlchemyUnitOfWork", _FakeUowFactory)
    monkeypatch.setattr(daemon_mod, "SqlAuditLedgerService", lambda **_kw: SimpleNamespace())
    monkeypatch.setattr(
        orch_mod, "UnifiedNotificationAndClaimService", lambda **_kw: SimpleNamespace()
    )
    monkeypatch.setattr(daemon_mod, "DramatiqOutboxRelay", _FakeRelay)

    sentinel_engine = object()
    summary_db = await daemon_mod.run_trigger_dispatcher_cycle(
        dispatcher,  # type: ignore[arg-type]
        engine=sentinel_engine,  # type: ignore[arg-type]
    )
    assert summary_db.outbox_relayed == 3
    assert summary_db.polling_24h_probed == 0
    assert len(dispatcher.published_events) == 1

    # Connectable engine exercises POLLING_24H sweep success, opt-out, and fail-closed isolation
    from orcia_worker._git_polling_sweep import Polling24hSweepSummary

    class _ConnectableEngine:
        def connect(self) -> Any:
            raise AssertionError("not called when sweep monkeypatched")

    sweep_calls: list[Any] = []

    async def _ok_sweep(eng: Any, **kw: Any) -> Polling24hSweepSummary:
        sweep_calls.append((eng, kw))
        return Polling24hSweepSummary(scanned=2, probed=2, unchanged=1, enqueued=1)

    monkeypatch.setattr(daemon_mod, "run_polling_24h_git_sweep_async", _ok_sweep)
    conn_engine = _ConnectableEngine()
    cipher_sentinel = PassthroughVaultCipher("1" * 32)
    broker_sentinel = object()
    summary_sweep = await daemon_mod.run_trigger_dispatcher_cycle(
        dispatcher,  # type: ignore[arg-type]
        engine=conn_engine,  # type: ignore[arg-type]
        polling_vault_cipher=cipher_sentinel,
        polling_broker=broker_sentinel,
    )
    assert summary_sweep.polling_24h_probed == 2
    assert summary_sweep.polling_24h_enqueued == 1
    assert len(sweep_calls) == 1
    assert sweep_calls[0][1]["vault_cipher"] is cipher_sentinel
    assert sweep_calls[0][1]["broker"] is broker_sentinel

    summary_skip = await daemon_mod.run_trigger_dispatcher_cycle(
        dispatcher,  # type: ignore[arg-type]
        engine=conn_engine,  # type: ignore[arg-type]
        run_polling_24h_sweep=False,
    )
    assert summary_skip.polling_24h_probed == 0 and len(sweep_calls) == 1

    async def _boom_sweep(*_a: Any, **_kw: Any) -> Polling24hSweepSummary:
        raise RuntimeError("transient sweep error")

    monkeypatch.setattr(daemon_mod, "run_polling_24h_git_sweep_async", _boom_sweep)
    summary_err = await daemon_mod.run_trigger_dispatcher_cycle(
        dispatcher,  # type: ignore[arg-type]
        engine=conn_engine,  # type: ignore[arg-type]
    )
    assert summary_err.outbox_relayed == 3 and summary_err.polling_24h_probed == 0


@pytest.mark.asyncio
async def test_serve_trigger_dispatcher_daemon_once_and_db_redis_cleanup(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_worker import trigger_dispatcher_daemon as daemon_mod

    monkeypatch.setattr(daemon_mod, "resolve_database_url", lambda: "")
    rc_empty = await daemon_mod.serve_trigger_dispatcher_daemon(
        once=True, database_url="", redis_url=""
    )
    assert rc_empty == 0

    disposed: list[str] = []

    class _DisposableHandle:
        async def dispose(self) -> None:
            disposed.append("engine")

    class _FakeRedis:
        async def aclose(self) -> None:
            disposed.append("redis")

    class _FakePollingBroker:
        def close(self) -> None:
            disposed.append("broker")

    built_broker = _FakePollingBroker()
    captured_cycle_kwargs: list[dict[str, Any]] = []

    import redis.asyncio as aioredis

    monkeypatch.setenv("ORCIA_TRIGGER_DAEMON_USE_DB", "1")
    monkeypatch.setattr(daemon_mod, "create_async_engine", lambda *_a, **_kw: _DisposableHandle())
    monkeypatch.setattr(daemon_mod, "async_sessionmaker", lambda *_a, **_kw: "fake-sm")
    monkeypatch.setattr(aioredis, "from_url", lambda *_a, **_kw: _FakeRedis())
    monkeypatch.setattr(daemon_mod, "build_autonomous_trigger_executor", lambda **_kw: object())
    monkeypatch.setattr(
        daemon_mod, "build_trigger_dispatcher_dramatiq_broker", lambda **_kw: built_broker
    )

    async def _fake_cycle(*_a: Any, **kw: Any) -> daemon_mod.TriggerDispatcherCycleSummary:
        captured_cycle_kwargs.append(dict(kw))
        return daemon_mod.TriggerDispatcherCycleSummary(0, 0, 0)

    monkeypatch.setattr(daemon_mod, "run_trigger_dispatcher_cycle", _fake_cycle)
    rc_full = await daemon_mod.serve_trigger_dispatcher_daemon(
        once=True,
        database_url="postgresql+asyncpg://u:p@localhost/db",  # pragma: allowlist secret
        redis_url="redis://localhost:6379/0",
    )
    assert rc_full == 0
    assert disposed == ["broker", "redis", "engine"]
    assert captured_cycle_kwargs[0]["polling_broker"] is built_broker
    assert isinstance(captured_cycle_kwargs[0]["polling_vault_cipher"], PassthroughVaultCipher)


@pytest.mark.asyncio
async def test_serve_trigger_dispatcher_daemon_loop_and_deterministic_sigint(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_worker import trigger_dispatcher_daemon as daemon_mod

    monkeypatch.setattr(daemon_mod, "resolve_database_url", lambda: "")
    loop = asyncio.get_running_loop()
    captured: dict[int, Any] = {}
    orig_add = loop.add_signal_handler

    def _capture_sig(sig: int, callback: Any, *args: Any) -> None:
        captured[sig] = lambda: callback(*args)

    monkeypatch.setattr(loop, "add_signal_handler", _capture_sig)
    try:
        # Cycle #1 runs before handler registration; wait_for times out once (0.5s),
        # cycle #2 triggers captured SIGINT deterministically, then daemon exits.
        cycle_calls = 0

        async def _fake_cycle(*_a: Any, **_kw: Any) -> daemon_mod.TriggerDispatcherCycleSummary:
            nonlocal cycle_calls
            cycle_calls += 1
            if cycle_calls >= 2 and signal.SIGINT in captured:
                captured[signal.SIGINT]()
            return daemon_mod.TriggerDispatcherCycleSummary(1, 0, 0)

        monkeypatch.setattr(daemon_mod, "run_trigger_dispatcher_cycle", _fake_cycle)
        rc = await asyncio.wait_for(
            daemon_mod.serve_trigger_dispatcher_daemon(
                once=False, poll_interval_seconds=0.5, database_url="", redis_url=""
            ),
            timeout=10.0,
        )
        assert rc == 0
        assert cycle_calls == 2
        assert signal.SIGINT in captured and signal.SIGTERM in captured
    finally:
        monkeypatch.setattr(loop, "add_signal_handler", orig_add)


@pytest.mark.asyncio
async def test_serve_trigger_dispatcher_daemon_polling_tick_throttle(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_worker import trigger_dispatcher_daemon as daemon_mod

    monkeypatch.setattr(daemon_mod, "resolve_database_url", lambda: "")
    loop = asyncio.get_running_loop()
    captured: dict[int, Any] = {}
    orig_add = loop.add_signal_handler
    monkeypatch.setattr(
        loop, "add_signal_handler", lambda s, cb, *a: captured.setdefault(s, lambda: cb(*a))
    )

    async def _instant_wait_for(coro: Any, timeout: float) -> Any:
        coro.close()
        raise TimeoutError

    monkeypatch.setattr(asyncio, "wait_for", _instant_wait_for)
    mono_values = iter([100.0, 110.0, 170.0])
    monkeypatch.setattr(
        daemon_mod, "time", SimpleNamespace(monotonic=lambda: next(mono_values, 200.0))
    )
    monkeypatch.setattr(daemon_mod, "resolve_polling_24h_sweep_tick_seconds", lambda: 60.0)
    sweep_flags: list[bool | None] = []

    async def _fake_cycle(*_a: Any, **kw: Any) -> daemon_mod.TriggerDispatcherCycleSummary:
        sweep_flags.append(kw.get("run_polling_24h_sweep"))
        if len(sweep_flags) >= 3 and signal.SIGINT in captured:
            captured[signal.SIGINT]()
        return daemon_mod.TriggerDispatcherCycleSummary(0, 0, 0)

    monkeypatch.setattr(daemon_mod, "run_trigger_dispatcher_cycle", _fake_cycle)
    try:
        rc = await daemon_mod.serve_trigger_dispatcher_daemon(
            once=False, poll_interval_seconds=0.5, database_url="", redis_url=""
        )
        assert rc == 0
        assert sweep_flags == [None, False, True]
    finally:
        monkeypatch.setattr(loop, "add_signal_handler", orig_add)


@pytest.mark.asyncio
async def test_finops_and_triggers_di_providers_cache_backfill_and_resumer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.dependencies import finops_and_triggers as deps

    monkeypatch.setattr(deps, "initialize_app_services", lambda _app: None)
    engine_sentinel = object()
    state = SimpleNamespace(
        db_engine=engine_sentinel,
        auth_service=SimpleNamespace(
            vault_cipher=PassthroughVaultCipher("0" * 32)  # pragma: allowlist secret
        ),
        hierarchical_rbac_service=HierarchicalRbacService(),
        notification_service=SimpleNamespace(sse_broker=None),
        autonomous_supervision_service=SimpleNamespace(),
        help_generation_service=SimpleNamespace(),
    )
    req = SimpleNamespace(app=SimpleNamespace(state=state))

    # First pass with db_engine=None then second pass backfills _engine / _repo / executor
    state.db_engine = None
    audit1 = deps.get_audit_ledger_service(req)  # type: ignore[arg-type]
    assert deps.get_provenance_exporter_service(req) is not None  # type: ignore[arg-type]
    finops1 = deps.get_finops_accounting_service(req)  # type: ignore[arg-type]
    cog1 = deps.get_cognitive_impact_service(req)  # type: ignore[arg-type]
    san1 = deps.get_remote_usage_sanitizer(req)  # type: ignore[arg-type]
    quota1 = deps.get_connector_quota_guard_service(req)  # type: ignore[arg-type]
    sink1 = deps.get_log_sink_port(req)  # type: ignore[arg-type]
    contract1 = deps.get_autonomy_contract_service(req)  # type: ignore[arg-type]
    trig1 = deps.get_trigger_dispatcher_service(req)  # type: ignore[arg-type]

    assert deps.get_remote_usage_sanitizer(req) is san1  # type: ignore[arg-type]
    assert deps.get_log_sink_port(req) is sink1  # type: ignore[arg-type]

    # Trigger _engine / _repo / _autonomous_executor backfill branches
    state.db_engine = engine_sentinel
    trig1._autonomous_executor = None
    assert deps.get_audit_ledger_service(req)._engine is engine_sentinel  # type: ignore[arg-type]
    assert deps.get_finops_accounting_service(req)._engine is engine_sentinel  # type: ignore[arg-type]
    assert deps.get_cognitive_impact_service(req)._engine is engine_sentinel  # type: ignore[arg-type]
    assert deps.get_connector_quota_guard_service(req)._engine is engine_sentinel  # type: ignore[arg-type]
    assert deps.get_connector_quota_guard_service(req) is not None  # type: ignore[arg-type]
    assert deps.get_autonomy_contract_service(req)._repo is not None  # type: ignore[arg-type]
    trig2 = deps.get_trigger_dispatcher_service(req)  # type: ignore[arg-type]
    assert trig2 is trig1 and trig2._repo is not None and trig2._autonomous_executor is not None
    assert deps.get_trigger_dispatcher_service(req) is trig1  # type: ignore[arg-type]
    trig2._autonomous_executor = None
    assert deps.get_trigger_dispatcher_service(req)._autonomous_executor is not None  # type: ignore[arg-type]
    assert audit1 is deps.get_audit_ledger_service(req)  # type: ignore[arg-type]
    assert cog1 is deps.get_cognitive_impact_service(req)  # type: ignore[arg-type]
    assert quota1 is not None and contract1 is not None

    # Cover initialize_app_services populating audit_ledger / finops / log_sink on miss
    def _init_populates(app: Any) -> None:
        app.state.audit_ledger_service = SimpleNamespace(_engine=engine_sentinel)
        app.state.finops_accounting_service = SimpleNamespace(_engine=engine_sentinel)
        app.state.log_sink = SimpleNamespace()

    state2 = SimpleNamespace(db_engine=engine_sentinel)
    req2 = SimpleNamespace(app=SimpleNamespace(state=state2))
    monkeypatch.setattr(deps, "initialize_app_services", _init_populates)
    assert deps.get_audit_ledger_service(req2) is state2.audit_ledger_service  # type: ignore[arg-type]
    assert deps.get_finops_accounting_service(req2) is state2.finops_accounting_service  # type: ignore[arg-type]
    assert deps.get_log_sink_port(req2) is state2.log_sink  # type: ignore[arg-type]

    # Cover _resume_dbos_run idle & active branches
    sent: list[tuple[str, str, str]] = []
    import dbos

    async def _fake_send_async(run_id: str, msg: str, *, topic: str) -> None:
        sent.append((run_id, msg, topic))

    monkeypatch.setattr(dbos.DBOS, "send_async", _fake_send_async)
    monkeypatch.setattr(deps, "has_active_dbos_runtime_bindings", lambda: False)
    await finops1._run_resumer("run-idle")  # type: ignore[misc]
    assert sent == []
    monkeypatch.setattr(deps, "has_active_dbos_runtime_bindings", lambda: True)
    await finops1._run_resumer("run-live")  # type: ignore[misc]
    assert sent == [("run-live", "BUDGET_OVERRIDE_APPROVED", "orcia.budget.override")]


def _make_vsm(vsm_id: str = "vsm-1", slug: str = "vsm-slug") -> ValueStreamMapSpec:
    return ValueStreamMapSpec(
        id=vsm_id,
        slug=slug,
        title="Title",
        subtitle="Subtitle",
        source_note="Note",
        guiding_principle="Principle",
        pack_id="pack-1",
        phases=[{"id": "p1", "title": "P1"}],
        nodes=[],
    )


@pytest.mark.asyncio
async def test_pure_sql_pack_vsm_and_composer_scope_helpers() -> None:
    from orcia_core.bootstrap._internal.sql_declarative_packs import (
        _parse_json_dict,
        _row_to_record,
    )
    from orcia_core.packs._internal._sql_pack_composer_scope import (
        assert_standalone_wf_vsm_visible,
        is_ontology_level_visible,
        pick_first_visible,
    )
    from orcia_core.workflows._internal.sql_vsm_v2 import (
        SqlVsmDefinitionsV2Store,
        _extract_vsm_specs_from_bundles,
        upsert_vsm_definitions_v2_sql,
    )

    assert _parse_json_dict({"a": 1}) == {"a": 1}
    assert _parse_json_dict('{"b": 2}') == {"b": 2}
    assert _parse_json_dict("[1, 2]") == {}
    assert _parse_json_dict("{bad") == {}
    assert _parse_json_dict(123) == {}
    rec = _row_to_record(
        ("id1", "p1", "sl", "nm", "1.0", "ns", "a" * 64, "{}", datetime(2026, 1, 1, tzinfo=UTC))
    )
    assert rec.loaded_at_iso.endswith("Z")

    # VSM bundle extraction & in-memory / strict store branches
    vsm = _make_vsm()
    extracted = _extract_vsm_specs_from_bundles(
        {
            "a": vsm,
            "b": SimpleNamespace(vsm_specs=[vsm, vsm.model_dump()]),
            "c": SimpleNamespace(vsm_specs=[]),
        }
    )
    assert len(extracted) == 3
    assert await upsert_vsm_definitions_v2_sql(object(), []) == []  # type: ignore[arg-type]

    mem_store = SqlVsmDefinitionsV2Store(session_maker=None, strict_sql=False)
    assert await mem_store.upsert_many_vsm([]) == []
    assert (await mem_store.upsert_vsm(vsm)).id == "vsm-1"
    assert len(await mem_store.list_vsm()) == 1
    assert await mem_store.get_vsm("  ") is None
    assert (await mem_store.get_vsm("vsm-slug")) is not None
    assert await mem_store.get_vsm("missing") is None

    strict_store = SqlVsmDefinitionsV2Store(session_maker=None, strict_sql=True)
    for coro in (
        strict_store.upsert_many_vsm([vsm]),
        strict_store.list_vsm(),
        strict_store.get_vsm("vsm-1"),
    ):
        with pytest.raises(RuntimeError, match="strict_sql=True"):
            await coro

    # Composer scope pure helpers
    ancestors = frozenset({"org-1"})
    for lvl in ("1_ENTERPRISE", "GLOBAL", None):
        assert is_ontology_level_visible(
            level=lvl,
            scope_id=None,
            draft_scope_type="GLOBAL",
            draft_scope_id="g",
            ancestor_orgs=ancestors,
        )
    for lvl in ("2_DOMAIN", "2_BU", "2_ORG_UNIT", "TEAM", "3_TEAM"):
        assert not is_ontology_level_visible(
            level=lvl,
            scope_id="org-1",
            draft_scope_type="GLOBAL",
            draft_scope_id="g",
            ancestor_orgs=ancestors,
        )
        assert is_ontology_level_visible(
            level=lvl,
            scope_id="org-1",
            draft_scope_type="WORKSPACE",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
        )
    assert not is_ontology_level_visible(
        level="2_BU",
        scope_id="",
        draft_scope_type="WORKSPACE",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
    )
    assert not is_ontology_level_visible(
        level="2_BU",
        scope_id="org-other",
        draft_scope_type="WORKSPACE",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
    )
    assert is_ontology_level_visible(
        level="3_TEAM",
        scope_id="team-2",
        draft_scope_type="TEAM",
        draft_scope_id="team-2",
        ancestor_orgs=ancestors,
    )
    assert not is_ontology_level_visible(
        level="3_TEAM",
        scope_id="team-other",
        draft_scope_type="TEAM",
        draft_scope_id="team-2",
        ancestor_orgs=ancestors,
    )
    assert is_ontology_level_visible(
        level="CUSTOM",
        scope_id="ws-1",
        draft_scope_type="WORKSPACE",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
    )
    assert not is_ontology_level_visible(
        level="CUSTOM",
        scope_id="ws-1",
        draft_scope_type="BU",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
    )

    assert_standalone_wf_vsm_visible(
        pack_id="ws:ws-1:sub",
        spec={"workspace_id": "ws-1", "scope_type": "WORKSPACE", "scope_id": "ws-1"},
        draft_scope_type="WORKSPACE",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
        instance=None,
    )
    assert_standalone_wf_vsm_visible(
        pack_id="plain",
        spec={"scope_type": "TEAM", "scope_id": "org-1"},
        draft_scope_type="WORKSPACE",
        draft_scope_id="ws-1",
        ancestor_orgs=ancestors,
        instance=None,
    )

    with pytest.raises(ScopeAccessDeniedError, match="cross-workspace"):
        assert_standalone_wf_vsm_visible(
            pack_id="p",
            spec={"owner_workspace_id": "ws-2"},
            draft_scope_type="WORKSPACE",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
            instance=None,
        )
    with pytest.raises(ScopeAccessDeniedError, match="cross-workspace"):
        assert_standalone_wf_vsm_visible(
            pack_id="p",
            spec={"workspace_id": "ws-1"},
            draft_scope_type="BU",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
            instance=None,
        )
    with pytest.raises(ScopeAccessDeniedError, match="cross-workspace"):
        assert_standalone_wf_vsm_visible(
            pack_id="workspace:ws-2:sub",
            spec={},
            draft_scope_type="WORKSPACE",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
            instance=None,
        )
    with pytest.raises(ScopeAccessDeniedError, match="cross-workspace"):
        assert_standalone_wf_vsm_visible(
            pack_id="p",
            spec={"scope_type": "WORKSPACE", "scope_id": "ws-2"},
            draft_scope_type="WORKSPACE",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
            instance=None,
        )
    with pytest.raises(ScopeAccessDeniedError, match="cross-org"):
        assert_standalone_wf_vsm_visible(
            pack_id="p",
            spec={"scope_type": "BU", "scope_id": "org-x"},
            draft_scope_type="WORKSPACE",
            draft_scope_id="ws-1",
            ancestor_orgs=ancestors,
            instance=None,
        )
    with pytest.raises(ScopeAccessDeniedError, match="cross-org"):
        assert_standalone_wf_vsm_visible(
            pack_id="p",
            spec={"scope_type": "TEAM", "scope_id": "org-1"},
            draft_scope_type="GLOBAL",
            draft_scope_id="global",
            ancestor_orgs=ancestors,
            instance=None,
        )

    async def _val(item: str) -> None:
        if item == "deny":
            raise ScopeAccessDeniedError()

    assert await pick_first_visible(["deny", "ok"], _val) == "ok"
    with pytest.raises(ScopeAccessDeniedError):
        await pick_first_visible(["deny"], _val)
    with pytest.raises(ResourceNotFoundError):
        await pick_first_visible([], _val)

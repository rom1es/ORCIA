"""Hermetic L1a unit tests for Story 5 `POLLING_24H` Git remote change sweep."""

from __future__ import annotations

import ast
import logging
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import dramatiq
import pytest
from dramatiq.brokers.stub import StubBroker
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from orcia_connectors import git_probe as gp_mod
from orcia_connectors.git_probe import GitProbeResult
from orcia_core.bootstrap._internal import _sql_workspace_datasources_sync as sync_mod
from orcia_core.bootstrap._internal import sql_datasource_freshness as fresh_mod
from orcia_core.bootstrap._internal import sql_polling_sweep as sql_mod
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_worker import _git_polling_sweep as sweep_mod

WS_ID = "0192c4e0-0000-7000-8000-000000000010"
DS_1 = "0192c4e0-0000-7000-8000-000000000101"
DS_2 = "0192c4e0-0000-7000-8000-000000000102"
NOW = datetime(2026, 12, 14, 12, 0, 0, tzinfo=UTC)


def _cand(
    ds_id: str = DS_1,
    *,
    uri: str = "https://github.com/org/repo.git",
    connector_id: str | None = None,
    connector_base_url: str | None = None,
    connector_auth_mode: str | None = None,
    codegraph_auth_mode: str = "SERVICE_ACCOUNT",
    head_sha: str | None = "a" * 40,
    has_ds_ssh: bool = False,
) -> sql_mod.PollingSweepCandidate:
    return sql_mod.PollingSweepCandidate(
        datasource_id=ds_id,
        workspace_id=WS_ID,
        alias="repo",
        target_ref="main",
        uri=uri,
        connector_id=connector_id,
        connector_base_url=connector_base_url,
        connector_auth_mode=connector_auth_mode,
        freshness_status="SYNCED",
        codegraph_enabled=True,
        codegraph_auth_mode=codegraph_auth_mode,
        codegraph_status="READY",
        codegraph_head_sha=head_sha,
        last_probe_at=NOW - timedelta(hours=25),
        has_datasource_ssh_key=has_ds_ssh,
    )


class _QueryRes:
    def __init__(self, scalar_val: Any = None, rows: list[Any] | None = None) -> None:
        self._scalar = scalar_val
        self._rows = rows or []

    def scalar(self) -> Any:
        return self._scalar

    def fetchall(self) -> list[Any]:
        return list(self._rows)

    def fetchone(self) -> Any:
        return self._rows[0] if self._rows else None


@dataclass
class _ConnStub:
    acquire_lock: bool = True
    fail_release: bool = False
    tx_active: bool = False
    tx_history: list[str] = field(default_factory=list)
    sql_log: list[str] = field(default_factory=list)
    release_count: int = 0
    regclass_value: str | None = "workspace_datasources"
    select_rows: list[Any] = field(default_factory=list)
    lease_until: datetime = NOW + timedelta(seconds=60)

    def in_transaction(self) -> bool:
        return self.tx_active

    @asynccontextmanager
    async def begin(self) -> Any:
        self.tx_active = True
        self.tx_history.append("begin")
        try:
            yield self
            self.tx_history.append("commit_tx")
        finally:
            self.tx_active = False

    async def commit(self) -> None:
        self.tx_active = False
        self.tx_history.append("commit")

    async def rollback(self) -> None:
        self.tx_active = False
        self.tx_history.append("rollback")

    async def execute(self, stmt: Any, _params: dict[str, Any] | None = None) -> Any:
        sql = str(stmt)
        self.sql_log.append(sql)
        assert "pg_try_advisory_lock" not in sql
        assert "pg_advisory_unlock" not in sql
        if "SET probe_locked_until = NOW()" in sql:
            return _QueryRes(rows=[(self.lease_until,)] if self.acquire_lock else [])
        if "SET probe_locked_until = NULL" in sql:
            if self.fail_release:
                raise RuntimeError("release socket drop")
            self.release_count += 1
            return _QueryRes(rows=[(DS_1,)])
        if "to_regclass" in sql:
            return _QueryRes(scalar_val=self.regclass_value)
        return _QueryRes(rows=self.select_rows)


class _EngineStub:
    def __init__(self, conns: list[_ConnStub] | None = None) -> None:
        self._conns = conns or [_ConnStub()]
        self._idx = 0
        self.active_conns = 0

    @asynccontextmanager
    async def connect(self) -> Any:
        conn = self._conns[min(self._idx, len(self._conns) - 1)]
        self._idx += 1
        self.active_conns += 1
        try:
            yield conn
        finally:
            self.active_conns -= 1

    @asynccontextmanager
    async def begin(self) -> Any:
        async with self.connect() as conn, conn.begin():
            yield conn


class _CapturingBroker(StubBroker):
    def __init__(self, *, fail: bool = False, engine: _EngineStub | None = None) -> None:
        super().__init__()
        self.enqueued_messages: list[dramatiq.Message[Any]] = []
        self.fail = fail
        self.engine = engine

    def enqueue(self, message: dramatiq.Message[Any], *, delay: int | None = None) -> Any:
        if self.engine is not None:
            assert self.engine.active_conns == 0
        if self.fail:
            raise RuntimeError("redis connection refused")
        self.enqueued_messages.append(message)
        return message


@pytest.mark.asyncio
async def test_sql_polling_sweep_helpers_and_filters() -> None:
    assert (
        await sql_mod.get_polling_24h_candidate_on_conn(
            cast(AsyncConnection, _ConnStub()), datasource_id="not-a-uuid", due_before=NOW
        )
        is None
    )
    assert (
        await sql_mod.mark_polling_probe_unchanged_on_conn(
            cast(AsyncConnection, _ConnStub()), datasource_id="bad", now_utc=NOW
        )
        is False
    )

    missing_engine = _EngineStub([_ConnStub(regclass_value=None)])
    assert (
        await sql_mod.list_due_polling_24h_datasources_pg18(
            cast(AsyncEngine, missing_engine), due_before=NOW, batch_limit=10
        )
        == []
    )

    row = (
        DS_1,
        WS_ID,
        "repo",
        "main",
        "https://github.com/org/repo.git",
        None,
        None,
        None,
        "SYNCED",
        True,
        "SERVICE_ACCOUNT",
        "READY",
        "a" * 40,
        NOW,
        False,
    )
    list_conn = _ConnStub(select_rows=[row])
    cands = await sql_mod.list_due_polling_24h_datasources_pg18(
        cast(AsyncEngine, _EngineStub([list_conn])), due_before=NOW, batch_limit=999
    )
    assert len(cands) == 1 and cands[0].datasource_id == DS_1
    assert "ds.codegraph_enabled = TRUE" in list_conn.sql_log[1]
    assert "ds.sync_mode = 'POLLING_24H'" in list_conn.sql_log[1]

    conn_hit = _ConnStub(select_rows=[row])
    conn_hit_t = cast(AsyncConnection, conn_hit)
    got = await sql_mod.get_polling_24h_candidate_on_conn(
        conn_hit_t, datasource_id=DS_1, due_before=NOW
    )
    assert got is not None and got.codegraph_head_sha == "a" * 40
    assert await sql_mod.mark_polling_probe_unchanged_on_conn(
        conn_hit_t, datasource_id=DS_1, now_utc=NOW
    )
    assert await sql_mod.claim_polling_24h_reindex_on_conn(
        conn_hit_t, datasource_id=DS_1, now_utc=NOW
    )
    assert await sql_mod.mark_polling_probe_auth_paused_on_conn(
        conn_hit_t, datasource_id=DS_1, now_utc=NOW
    )
    assert await sql_mod.mark_polling_probe_error_on_conn(
        conn_hit_t, datasource_id=DS_1, now_utc=NOW, mark_sync_error=False
    )
    assert await sql_mod.mark_polling_probe_error_on_conn(
        conn_hit_t, datasource_id=DS_1, now_utc=NOW, mark_sync_error=True
    )
    assert "freshness_status = 'SYNC_ERROR'" in conn_hit.sql_log[-1]
    assert "last_probe_at = :now_utc" in conn_hit.sql_log[-2]

    # DB lease acquire/release SQL helpers (including expired lease predicate & fencing)
    assert (
        await sql_mod.acquire_polling_probe_lease_on_conn(
            conn_hit_t, datasource_id="bad", due_before=NOW
        )
        is None
    )
    assert (
        await sql_mod.release_polling_probe_lease_on_conn(conn_hit_t, datasource_id="bad") is False
    )
    lease_conn = _ConnStub()
    lease_conn_t = cast(AsyncConnection, lease_conn)
    acquired_until = await sql_mod.acquire_polling_probe_lease_on_conn(
        lease_conn_t, datasource_id=DS_1, due_before=NOW, lease_seconds=60.0
    )
    assert acquired_until == lease_conn.lease_until
    assert "ds.probe_locked_until <= NOW()" in lease_conn.sql_log[-1]
    assert await sql_mod.release_polling_probe_lease_on_conn(
        lease_conn_t, datasource_id=DS_1, lease_until=acquired_until
    )
    assert "ds.probe_locked_until = :lease_until" in lease_conn.sql_log[-1]
    assert await sql_mod.release_polling_probe_lease_on_conn(lease_conn_t, datasource_id=DS_1)
    assert "ds.probe_locked_until = :lease_until" not in lease_conn.sql_log[-1]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("stored_sha", "probe_sha", "expected_unchanged", "expected_enqueued"),
    [
        ("a" * 40, ("A" * 40), 1, 0),  # Case-insensitive unchanged SHA -> 0 clones, 0 msgs
        ("a" * 40, None, 1, 0),  # Empty remote repo -> last_probe_at only
        ("a" * 40, "b" * 40, 0, 1),  # Changed SHA -> claim + post-commit enqueue
        (None, "c" * 40, 0, 1),  # NULL stored SHA -> claim + post-commit enqueue
    ],
)
async def test_polling_24h_sweep_sha_matrix_and_no_open_txn(
    monkeypatch: pytest.MonkeyPatch,
    stored_sha: str | None,
    probe_sha: str | None,
    expected_unchanged: int,
    expected_enqueued: int,
) -> None:
    cand = _cand(head_sha=stored_sha)
    conn = _ConnStub()
    engine = _EngineStub([conn])
    broker = _CapturingBroker(engine=engine)
    actions: list[str] = []

    async def _list(_eng: Any, **_kw: Any) -> list[sql_mod.PollingSweepCandidate]:
        return [cand]

    async def _recheck(_c: Any, **_kw: Any) -> sql_mod.PollingSweepCandidate:
        return cand

    async def _unchanged(_c: Any, **_kw: Any) -> bool:
        actions.append("unchanged")
        return True

    async def _claim(_c: Any, **_kw: Any) -> bool:
        actions.append("claim")
        return True

    async def _probe(*_a: Any, **_kw: Any) -> GitProbeResult:
        assert engine.active_conns == 0
        assert conn.in_transaction() is False
        assert conn.release_count == 0
        actions.append("probe")
        return GitProbeResult(reachable=True, status_code="OK", head_sha=probe_sha, latency_ms=5)

    monkeypatch.setattr(sql_mod, "list_due_polling_24h_datasources_pg18", _list)
    monkeypatch.setattr(sql_mod, "get_polling_24h_candidate_on_conn", _recheck)
    monkeypatch.setattr(sql_mod, "mark_polling_probe_unchanged_on_conn", _unchanged)
    monkeypatch.setattr(sql_mod, "claim_polling_24h_reindex_on_conn", _claim)
    monkeypatch.setattr(gp_mod, "probe_git_remote", _probe)

    summary = await sweep_mod.run_polling_24h_git_sweep_async(
        cast(AsyncEngine, engine),
        broker=broker,
        now_utc=NOW,
        vault_cipher=PassthroughVaultCipher("0" * 32),
    )
    assert summary.scanned == 1
    assert summary.probed == 1
    assert summary.unchanged == expected_unchanged
    assert summary.enqueued == expected_enqueued
    assert conn.release_count == 1
    assert len(broker.enqueued_messages) == expected_enqueued
    if expected_enqueued:
        msg = broker.enqueued_messages[0]
        assert msg.queue_name == "indexing"
        assert msg.actor_name == "codegraph_indexer"
        assert msg.args[:2] == (WS_ID, DS_1)
        assert actions == ["probe", "claim"]
    else:
        assert actions == ["probe", "unchanged"]


@pytest.mark.asyncio
async def test_polling_24h_lock_skip_recheck_and_release_failure_safe(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    c1, c2 = _cand(DS_1), _cand(DS_2)
    conn_locked = _ConnStub(acquire_lock=False)
    conn_gone = _ConnStub(acquire_lock=True)
    probed: list[str] = []

    async def _list(_eng: Any, **_kw: Any) -> list[sql_mod.PollingSweepCandidate]:
        return [c1, c2]

    async def _recheck(_c: Any, *, datasource_id: str, due_before: datetime) -> Any:
        return c1 if datasource_id == DS_1 else None

    async def _probe(*_a: Any, **_kw: Any) -> GitProbeResult:
        probed.append("called")
        return GitProbeResult(reachable=True, status_code="OK", head_sha="a" * 40, latency_ms=1)

    monkeypatch.setattr(sql_mod, "list_due_polling_24h_datasources_pg18", _list)
    monkeypatch.setattr(sql_mod, "get_polling_24h_candidate_on_conn", _recheck)
    monkeypatch.setattr(gp_mod, "probe_git_remote", _probe)

    summary = await sweep_mod.run_polling_24h_git_sweep_async(
        cast(AsyncEngine, _EngineStub([conn_locked, conn_gone])),
        now_utc=NOW,
    )
    assert summary.skipped_locked == 1
    assert summary.skipped_ineligible == 1
    assert summary.probed == 0 and probed == []
    assert conn_locked.release_count == 0 and conn_gone.release_count == 1

    # Lease release failure logs warning cleanly even when probe raised
    conn_fail = _ConnStub(acquire_lock=True, fail_release=True)

    async def _recheck_ok(_c: Any, **_kw: Any) -> sql_mod.PollingSweepCandidate:
        return c1

    async def _probe_boom(*_a: Any, **_kw: Any) -> GitProbeResult:
        raise RuntimeError("boom")

    monkeypatch.setattr(
        sql_mod, "list_due_polling_24h_datasources_pg18", lambda *_a, **_k: _async_val([c1])
    )
    monkeypatch.setattr(sql_mod, "get_polling_24h_candidate_on_conn", _recheck_ok)
    monkeypatch.setattr(gp_mod, "probe_git_remote", _probe_boom)

    with caplog.at_level(logging.WARNING):
        err_summary = await sweep_mod.run_polling_24h_git_sweep_async(
            cast(AsyncEngine, _EngineStub([conn_fail])),
            now_utc=NOW,
        )
    assert err_summary.errors == 1
    assert "polling_24h_lease_release_failed" in caplog.text


async def _async_val(val: Any) -> Any:
    return val


@pytest.mark.asyncio
async def test_polling_24h_ssrf_auth_scrubbing_and_broker_compensation(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    canary_pat = "ghp_CanaryPatTokenSecret99999"  # pragma: allowlist secret
    canary_pem = "-----BEGIN " + "PRIVATE KEY-----\nCANARY_KEY_DATA\n-----END " + "PRIVATE KEY-----"
    ssrf_cand = _cand(DS_1, uri="http://169.254.169.254/latest.git")
    drift_cand = _cand(
        DS_2,
        uri="https://evil.example.com/org/repo.git",
        connector_id="0192c4e0-0000-7000-8000-000000000999",
        connector_base_url="https://github.com/org",
    )
    ssh_cand = _cand(
        "0192c4e0-0000-7000-8000-000000000103",
        uri="ssh://git@github.com/org/repo.git",
        has_ds_ssh=True,
    )
    pat_cand = _cand(
        "0192c4e0-0000-7000-8000-000000000104",
        uri="https://github.com/org/private.git",
        codegraph_auth_mode="WORKSPACE_LEAD_TOKEN",
    )
    no_auth_cand = _cand(
        "0192c4e0-0000-7000-8000-000000000105",
        uri="https://github.com/org/missing-auth.git",
        codegraph_auth_mode="WORKSPACE_LEAD_TOKEN",
    )
    transient_cand = _cand(
        "0192c4e0-0000-7000-8000-000000000106",
        uri="https://github.com/org/timeout.git",
    )
    broker_fail_cand = _cand(
        "0192c4e0-0000-7000-8000-000000000107",
        uri="https://github.com/org/broker-down.git",
    )
    all_cands = [
        ssrf_cand,
        drift_cand,
        ssh_cand,
        pat_cand,
        no_auth_cand,
        transient_cand,
        broker_fail_cand,
    ]
    by_id = {c.datasource_id: c for c in all_cands}
    mark_errors: list[tuple[str, bool]] = []
    auth_paused: list[str] = []
    compensated: list[str] = []

    monkeypatch.setattr(
        sql_mod,
        "list_due_polling_24h_datasources_pg18",
        lambda *_a, **_k: _async_val(all_cands),
    )
    monkeypatch.setattr(
        sql_mod,
        "get_polling_24h_candidate_on_conn",
        lambda _c, *, datasource_id, due_before: _async_val(by_id[datasource_id]),
    )

    async def _mark_err(
        _c: Any, *, datasource_id: str, now_utc: datetime, mark_sync_error: bool = False
    ) -> bool:
        mark_errors.append((datasource_id, mark_sync_error))
        return True

    async def _mark_auth(_c: Any, *, datasource_id: str, now_utc: datetime) -> bool:
        auth_paused.append(datasource_id)
        return True

    async def _claim(_c: Any, *, datasource_id: str, now_utc: datetime) -> bool:
        return True

    async def _compensate(
        _eng: Any, *, workspace_id: str, datasource_id: str, conn: Any = None
    ) -> None:
        assert conn is None
        compensated.append(datasource_id)

    async def _resolve_ssh(_eng: Any, *, datasource_id: str, vault_cipher: Any) -> str:
        return canary_pem

    async def _resolve_pat(
        _eng: Any, *, datasource_id: str, vault_cipher: Any
    ) -> tuple[str | None, str]:
        if datasource_id == pat_cand.datasource_id:
            return canary_pat, "WORKSPACE_LEAD_TOKEN"
        return None, "PAUSED_REFERENT_RENEWAL_REQUIRED"

    observed_creds: dict[str, tuple[str | None, str | None]] = {}

    async def _probe(uri: str, **kw: Any) -> GitProbeResult:
        observed_creds[uri] = (kw.get("pat_token"), kw.get("ssh_private_key_pem"))
        if "timeout" in uri:
            return GitProbeResult(
                reachable=False,
                status_code="TIMEOUT",
                head_sha=None,
                latency_ms=10,
                remediation="timed out",
            )
        if "broker-down" in uri:
            return GitProbeResult(reachable=True, status_code="OK", head_sha="d" * 40, latency_ms=5)
        return GitProbeResult(
            reachable=False,
            status_code="AUTH_FAILED",
            head_sha=None,
            latency_ms=5,
            remediation=f"Denied for {canary_pat} and {canary_pem}",
        )

    monkeypatch.setattr(sql_mod, "mark_polling_probe_error_on_conn", _mark_err)
    monkeypatch.setattr(sql_mod, "mark_polling_probe_auth_paused_on_conn", _mark_auth)
    monkeypatch.setattr(sql_mod, "claim_polling_24h_reindex_on_conn", _claim)
    monkeypatch.setattr(sync_mod, "mark_datasource_dispatch_failed_on_postgres18", _compensate)
    monkeypatch.setattr(fresh_mod, "resolve_codegraph_ssh_private_key", _resolve_ssh)
    monkeypatch.setattr(fresh_mod, "resolve_codegraph_indexer_token", _resolve_pat)
    monkeypatch.setattr(gp_mod, "probe_git_remote", _probe)

    conns = [_ConnStub() for _ in all_cands]
    with caplog.at_level(logging.WARNING):
        summary = await sweep_mod.run_polling_24h_git_sweep_async(
            cast(AsyncEngine, _EngineStub(conns)),
            broker=_CapturingBroker(fail=True),
            now_utc=NOW,
        )

    assert summary.scanned == len(all_cands)
    assert summary.auth_paused == 3
    assert summary.errors == 4
    assert summary.enqueued == 0
    assert (ssrf_cand.datasource_id, True) in mark_errors
    assert (drift_cand.datasource_id, True) in mark_errors
    assert (transient_cand.datasource_id, False) in mark_errors
    assert compensated == [broker_fail_cand.datasource_id]
    assert set(auth_paused) == {
        ssh_cand.datasource_id,
        pat_cand.datasource_id,
        no_auth_cand.datasource_id,
    }
    assert sum(c.release_count for c in conns) == len(conns)
    assert observed_creds[ssh_cand.uri] == (None, canary_pem)
    assert observed_creds[pat_cand.uri] == (canary_pat, None)
    assert canary_pat not in caplog.text
    assert "CANARY_KEY_DATA" not in caplog.text


def test_polling_24h_env_resolvers_broker_builder_and_actor_parity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ORCIA_POLLING_24H_CADENCE_SECONDS", raising=False)
    monkeypatch.delenv("ORCIA_POLLING_24H_SWEEP_TICK_SECONDS", raising=False)
    monkeypatch.delenv("ORCIA_POLLING_24H_BATCH_LIMIT", raising=False)
    monkeypatch.delenv("ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS", raising=False)
    assert sweep_mod.resolve_polling_24h_cadence_seconds() == 86400.0
    assert sweep_mod.resolve_polling_24h_sweep_tick_seconds() == 60.0
    assert sweep_mod.resolve_polling_24h_batch_limit() == 50
    assert sweep_mod.resolve_polling_24h_probe_timeout_seconds() == 10.0

    monkeypatch.setenv("ORCIA_POLLING_24H_CADENCE_SECONDS", "invalid")
    monkeypatch.setenv("ORCIA_POLLING_24H_SWEEP_TICK_SECONDS", "0")
    monkeypatch.setenv("ORCIA_POLLING_24H_BATCH_LIMIT", "9999")
    monkeypatch.setenv("ORCIA_POLLING_24H_PROBE_TIMEOUT_SECONDS", "120")
    assert sweep_mod.resolve_polling_24h_cadence_seconds() == 86400.0
    assert sweep_mod.resolve_polling_24h_sweep_tick_seconds() == 1.0
    assert sweep_mod.resolve_polling_24h_batch_limit() == 500
    assert sweep_mod.resolve_polling_24h_probe_timeout_seconds() == 60.0

    for bad_float in ("nan", "inf", "-inf"):
        monkeypatch.setenv("ORCIA_POLLING_24H_CADENCE_SECONDS", bad_float)
        monkeypatch.setenv("ORCIA_POLLING_24H_SWEEP_TICK_SECONDS", bad_float)
        assert sweep_mod.resolve_polling_24h_cadence_seconds() == 86400.0
        assert sweep_mod.resolve_polling_24h_sweep_tick_seconds() == 60.0
    monkeypatch.setenv("ORCIA_POLLING_24H_CADENCE_SECONDS", "1e20")
    assert sweep_mod.resolve_polling_24h_cadence_seconds() == 31_536_000.0

    monkeypatch.setenv("ORCIA_ENV", "test")
    monkeypatch.delenv("ORCIA_WORKER_STUB_BROKER", raising=False)
    monkeypatch.delenv("ORCIA_FORCE_REAL_RUNTIME", raising=False)
    stub = sweep_mod.build_trigger_dispatcher_dramatiq_broker()
    assert isinstance(stub, StubBroker) and "indexing" in stub.queues

    class _FakeRedisBroker:
        def __init__(self, *, url: str) -> None:
            self.url = url
            self.queues: dict[str, Any] = {}

        def declare_queue(self, q: str) -> None:
            self.queues[q] = True

    import orcia_worker._git_polling_config as cfg_mod

    monkeypatch.setattr(cfg_mod, "RedisBroker", _FakeRedisBroker)
    monkeypatch.setenv("ORCIA_WORKER_STUB_BROKER", "0")
    rb = sweep_mod.build_trigger_dispatcher_dramatiq_broker(redis_url="redis://example:6379/0")
    assert isinstance(rb, _FakeRedisBroker) and rb.url == "redis://example:6379/0"
    monkeypatch.delenv("ORCIA_WORKER_STUB_BROKER")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    rb2 = sweep_mod.build_trigger_dispatcher_dramatiq_broker(redis_url="redis://example:6379/1")
    assert isinstance(rb2, _FakeRedisBroker) and rb2.url == "redis://example:6379/1"

    iw_path = (
        Path(__file__).resolve().parents[2] / "apps/worker/src/orcia_worker/indexing_worker.py"
    )
    iw_tree = ast.parse(iw_path.read_text(encoding="utf-8"))
    iw_consts: dict[str, tuple[str, ...]] = {}
    for node in iw_tree.body:
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.value is not None
            and node.target.id in ("INDEXING_WORKER_ACTORS", "INDEXING_WORKER_QUEUES")
        ):
            iw_consts[node.target.id] = ast.literal_eval(node.value)
    assert sweep_mod.CODEGRAPH_INDEXER_ACTOR_NAME in iw_consts["INDEXING_WORKER_ACTORS"]
    assert sweep_mod.CODEGRAPH_INDEXER_QUEUE_NAME in iw_consts["INDEXING_WORKER_QUEUES"]

    empty_broker = StubBroker()
    empty_broker.queues.clear()
    sweep_mod.enqueue_codegraph_indexer_on_broker(
        workspace_id=WS_ID, datasource_id=DS_1, trace_id="t1", broker=empty_broker
    )
    assert "indexing" in empty_broker.queues

    import orcia_worker.trigger_dispatcher_daemon as daemon_mod

    assert not hasattr(daemon_mod, "docling_indexer_actor")
    assert not hasattr(daemon_mod, "codegraph_indexer_actor")


@pytest.mark.asyncio
async def test_polling_24h_empty_uri_and_claim_lost_branches(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    empty_uri_cand = _cand(DS_1, uri="")
    claim_lost_cand = _cand(DS_2, uri="https://github.com/org/race.git", head_sha="a" * 40)
    by_id = {DS_1: empty_uri_cand, DS_2: claim_lost_cand}
    err_marks: list[bool] = []

    monkeypatch.setattr(
        sql_mod,
        "list_due_polling_24h_datasources_pg18",
        lambda *_a, **_k: _async_val([empty_uri_cand, claim_lost_cand]),
    )
    monkeypatch.setattr(
        sql_mod,
        "get_polling_24h_candidate_on_conn",
        lambda _c, *, datasource_id, due_before: _async_val(by_id[datasource_id]),
    )

    async def _mark_err(
        _c: Any, *, datasource_id: str, now_utc: datetime, mark_sync_error: bool = False
    ) -> bool:
        err_marks.append(mark_sync_error)
        return True

    monkeypatch.setattr(sql_mod, "mark_polling_probe_error_on_conn", _mark_err)
    monkeypatch.setattr(
        gp_mod,
        "probe_git_remote",
        lambda *_a, **_k: _async_val(
            GitProbeResult(reachable=True, status_code="OK", head_sha="b" * 40, latency_ms=1)
        ),
    )
    monkeypatch.setattr(
        sql_mod, "claim_polling_24h_reindex_on_conn", lambda *_a, **_k: _async_val(False)
    )

    conns = [_ConnStub(), _ConnStub()]
    summary = await sweep_mod.run_polling_24h_git_sweep_async(
        cast(AsyncEngine, _EngineStub(conns)),
        now_utc=NOW,
    )
    assert summary.errors == 1
    assert summary.skipped_ineligible == 1
    assert summary.enqueued == 0
    assert err_marks == [True]
    assert sum(c.release_count for c in conns) == len(conns)

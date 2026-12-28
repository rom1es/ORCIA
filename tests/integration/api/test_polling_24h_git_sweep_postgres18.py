"""L2 PG18 + Redis integration tests for `POLLING_24H` Git remote sweep (`Story 5`)."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
import redis as sync_redis
import sqlalchemy as sa
from dramatiq.brokers.redis import RedisBroker
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import REPO_ROOT, SharedIntegrationTopology

from orcia_core.kernel.ids import new_uuid7_str
from orcia_worker._git_polling_sweep import run_polling_24h_git_sweep_async

REPO_URI = "https://github.com/org/orcia-polling-demo.git"


def _git_exec(cwd: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Orcia Test",
        "GIT_AUTHOR_EMAIL": "orcia@example.com",
        "GIT_COMMITTER_NAME": "Orcia Test",
        "GIT_COMMITTER_EMAIL": "orcia@example.com",
        "GIT_ALLOW_PROTOCOL": "file",
    }
    res = subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
    )
    return res.stdout.strip()


def _create_bare_git_repo(tmp_path: Path) -> tuple[Path, Path, str]:
    bare = tmp_path / "polling-bare.git"
    work = tmp_path / "polling-work"
    bare.mkdir(parents=True)
    _git_exec(bare, "init", "--bare", "-b", "main")
    _git_exec(tmp_path, "clone", str(bare), str(work))
    _git_exec(work, "checkout", "-b", "main")
    (work / "README.md").write_text("# Polling Demo\n", encoding="utf-8")
    _git_exec(work, "add", "-A")
    _git_exec(work, "commit", "-m", "v1 initial")
    _git_exec(work, "push", "-u", "origin", "main")
    sha_v1 = _git_exec(work, "rev-parse", "HEAD")
    return bare, work, sha_v1


def _make_bare_git_runner(bare_repo: Path, recorded_argvs: list[list[str]]) -> Any:
    async def _runner(argv: list[str], env: dict[str, str], timeout: float) -> tuple[int, str, str]:
        recorded_argvs.append(list(argv))
        rewritten = [str(bare_repo) if arg == REPO_URI else arg for arg in argv]
        merged_env = {**os.environ, **env, "GIT_ALLOW_PROTOCOL": "file"}
        proc = await asyncio.create_subprocess_exec(
            *rewritten,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=merged_env,
        )
        out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return (
            int(proc.returncode or 0),
            out_b.decode("utf-8", errors="replace"),
            err_b.decode("utf-8", errors="replace"),
        )

    return _runner


def _drain_redis_indexing_messages(redis_client: sync_redis.Redis) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    while True:
        raw_id = redis_client.lpop("dramatiq:indexing")
        if raw_id is None:
            break
        msg_id = raw_id.decode("utf-8") if isinstance(raw_id, bytes) else str(raw_id)
        payload = redis_client.hget("dramatiq:indexing.msgs", msg_id)
        if payload is not None:
            redis_client.hdel("dramatiq:indexing.msgs", msg_id)
            raw_json = payload.decode("utf-8") if isinstance(payload, bytes) else str(payload)
            messages.append(json.loads(raw_json))
    return messages


async def _seed_workspace(engine: Any) -> str:
    ws_id = new_uuid7_str()
    ou_id = new_uuid7_str()
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type) "
                "VALUES (:id, :slug, 'OU Polling', 'TEAM') ON CONFLICT DO NOTHING;"
            ),
            {"id": UUID(ou_id), "slug": f"ou-poll-{ws_id[:8]}"},
        )
        resolved_ou = (
            await conn.execute(sa.text("SELECT id FROM org_units LIMIT 1;"))
        ).scalar_one()
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                "VALUES (:wid, :slug, 'WS Polling', :ou_id, 'STANDARD');"
            ),
            {"wid": UUID(ws_id), "slug": f"ws-poll-{ws_id[:8]}", "ou_id": resolved_ou},
        )
    return ws_id


async def _insert_datasource(
    engine: Any,
    *,
    ws_id: str,
    alias: str,
    source_nature: str = "SOURCE_CODE",
    sync_mode: str = "POLLING_24H",
    freshness_status: str = "SYNCED",
    codegraph_enabled: bool = True,
    codegraph_status: str = "READY",
    codegraph_head_sha: str | None = None,
    last_probe_at: datetime | None = None,
) -> str:
    ds_id = new_uuid7_str()
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                """
                INSERT INTO workspace_datasources (
                    id, workspace_id, alias, scheme, uri, role, source_nature,
                    sync_mode, target_ref, freshness_status, codegraph_enabled,
                    codegraph_auth_mode, codegraph_status, codegraph_head_sha, last_probe_at
                ) VALUES (
                    :ds_id, :wid, :alias, 'git', :uri, 'DOCUMENT', :nature,
                    :sync_mode, 'main', :freshness, :cg_enabled,
                    'SERVICE_ACCOUNT', :cg_status, :head_sha, :last_probe_at
                );
                """
            ),
            {
                "ds_id": UUID(ds_id),
                "wid": UUID(ws_id),
                "alias": alias,
                "uri": REPO_URI,
                "nature": source_nature,
                "sync_mode": sync_mode,
                "freshness": freshness_status,
                "cg_enabled": codegraph_enabled,
                "cg_status": codegraph_status,
                "head_sha": codegraph_head_sha,
                "last_probe_at": last_probe_at,
            },
        )
    return ds_id


@pytest.mark.asyncio
async def test_polling_24h_unchanged_and_sha_change_dispatch_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    tmp_path: Path,
) -> None:
    bare, work, sha_v1 = _create_bare_git_repo(tmp_path)
    recorded_argvs: list[list[str]] = []
    runner = _make_bare_git_runner(bare, recorded_argvs)

    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    redis_client = sync_redis.Redis.from_url(isolated_worker_redis_env)
    broker = RedisBroker(url=isolated_worker_redis_env)  # type: ignore[no-untyped-call]
    broker.declare_queue("indexing")
    try:
        ws_id = await _seed_workspace(engine)
        ds_id = await _insert_datasource(
            engine, ws_id=ws_id, alias="demo-poll", codegraph_head_sha=sha_v1
        )
        t1 = datetime(2026, 12, 14, 10, 0, 0, tzinfo=UTC)
        summary_unchanged = await run_polling_24h_git_sweep_async(
            engine, broker=broker, now_utc=t1, git_runner=runner
        )
        assert summary_unchanged.scanned == 1
        assert summary_unchanged.probed == 1
        assert summary_unchanged.unchanged == 1
        assert summary_unchanged.enqueued == 0
        assert len(recorded_argvs) == 1
        assert "ls-remote" in recorded_argvs[0]
        assert not any(tok in recorded_argvs[0] for tok in ("clone", "fetch"))
        assert _drain_redis_indexing_messages(redis_client) == []

        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    sa.text(
                        "SELECT last_probe_at, freshness_status, codegraph_status "
                        "FROM workspace_datasources WHERE id = :ds_id"
                    ),
                    {"ds_id": UUID(ds_id)},
                )
            ).fetchone()
        assert row is not None
        assert row[0] == t1 and row[1] == "SYNCED" and row[2] == "READY"

        # Immediate re-sweep is not due yet
        summary_not_due = await run_polling_24h_git_sweep_async(
            engine, broker=broker, now_utc=t1 + timedelta(minutes=5), git_runner=runner
        )
        assert summary_not_due.scanned == 0 and summary_not_due.enqueued == 0

        # Push new commit -> next due sweep claims INDEXING and pushes 1 Dramatiq message
        (work / "README.md").write_text("# Polling Demo v2\n", encoding="utf-8")
        _git_exec(work, "add", "-A")
        _git_exec(work, "commit", "-m", "v2 update")
        _git_exec(work, "push", "origin", "main")

        t2 = t1 + timedelta(hours=25)
        summary_changed = await run_polling_24h_git_sweep_async(
            engine, broker=broker, now_utc=t2, git_runner=runner
        )
        assert summary_changed.scanned == 1
        assert summary_changed.probed == 1
        assert summary_changed.enqueued == 1

        async with engine.connect() as conn:
            row2 = (
                await conn.execute(
                    sa.text(
                        "SELECT last_probe_at, freshness_status, codegraph_status "
                        "FROM workspace_datasources WHERE id = :ds_id"
                    ),
                    {"ds_id": UUID(ds_id)},
                )
            ).fetchone()
        assert row2 is not None
        assert row2[0] == t2 and row2[1] == "STALE" and row2[2] == "INDEXING"

        msgs = _drain_redis_indexing_messages(redis_client)
        assert len(msgs) == 1
        assert msgs[0]["queue_name"] == "indexing"
        assert msgs[0]["actor_name"] == "codegraph_indexer"
        assert msgs[0]["args"][:2] == [ws_id, ds_id]

        # Immediate re-sweep produces zero duplicates while INDEXING
        summary_dupe = await run_polling_24h_git_sweep_async(
            engine, broker=broker, now_utc=t2 + timedelta(hours=25), git_runner=runner
        )
        assert summary_dupe.scanned == 0 and summary_dupe.enqueued == 0
        assert _drain_redis_indexing_messages(redis_client) == []
    finally:
        broker.close()
        redis_client.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_polling_24h_exclusions_lock_contention_and_broker_compensation_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    isolated_worker_redis_env: str,
    tmp_path: Path,
) -> None:
    bare, _work, sha_v1 = _create_bare_git_repo(tmp_path)
    recorded_argvs: list[list[str]] = []
    runner = _make_bare_git_runner(bare, recorded_argvs)

    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    redis_client = sync_redis.Redis.from_url(isolated_worker_redis_env)
    now = datetime(2026, 12, 14, 15, 0, 0, tzinfo=UTC)
    try:
        ws_id = await _seed_workspace(engine)
        # Seed ineligible rows that must be excluded by SQL filter
        await _insert_datasource(engine, ws_id=ws_id, alias="ex-webhook", sync_mode="WEBHOOK_PUSH")
        await _insert_datasource(
            engine,
            ws_id=ws_id,
            alias="ex-paused",
            codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED",
        )
        await _insert_datasource(
            engine, ws_id=ws_id, alias="ex-disabled-status", codegraph_status="DISABLED"
        )
        await _insert_datasource(
            engine,
            ws_id=ws_id,
            alias="ex-cg-false",
            codegraph_enabled=False,
            codegraph_status="READY",
        )
        await _insert_datasource(
            engine, ws_id=ws_id, alias="ex-indexing", codegraph_status="INDEXING"
        )
        await _insert_datasource(
            engine, ws_id=ws_id, alias="ex-doc-kb", source_nature="DOCUMENT_KB"
        )
        await _insert_datasource(
            engine,
            ws_id=ws_id,
            alias="ex-not-due",
            codegraph_head_sha=sha_v1,
            last_probe_at=now - timedelta(hours=1),
        )

        summary_excl = await run_polling_24h_git_sweep_async(engine, now_utc=now, git_runner=runner)
        assert summary_excl.scanned == 0 and summary_excl.probed == 0 and recorded_argvs == []

        # Seed one eligible due datasource (stale sha -> would enqueue)
        ds_id = await _insert_datasource(
            engine, ws_id=ws_id, alias="eligible-lock", codegraph_head_sha="0" * 40
        )

        # Active DB lease (`probe_locked_until > NOW()`) -> sweep must skip cleanly
        async with engine.begin() as lock_conn:
            await lock_conn.execute(
                sa.text(
                    "UPDATE workspace_datasources "
                    "SET probe_locked_until = NOW() + INTERVAL '5 minutes' "
                    "WHERE id = :ds_id"
                ),
                {"ds_id": UUID(ds_id)},
            )
        summary_locked = await run_polling_24h_git_sweep_async(
            engine, now_utc=now, git_runner=runner
        )
        assert summary_locked.scanned == 1
        assert summary_locked.skipped_locked == 1
        assert summary_locked.probed == 0
        assert recorded_argvs == []

        # Expired DB lease (`probe_locked_until <= NOW()`) is reclaimed atomically;
        # verify zero advisory locks and zero idle-in-TX sessions during slow Git probe.
        async with engine.begin() as lock_conn:
            await lock_conn.execute(
                sa.text(
                    "UPDATE workspace_datasources "
                    "SET probe_locked_until = NOW() - INTERVAL '5 minutes' "
                    "WHERE id = :ds_id"
                ),
                {"ds_id": UUID(ds_id)},
            )
        probe_observations: list[tuple[bool, int, int]] = []

        async def _timeout_runner(*_a: Any, **_kw: Any) -> tuple[int, str, str]:
            observer = create_async_engine(isolated_worker_pg18_env.async_database_url)
            try:
                async with observer.connect() as oconn:
                    lease_active = bool(
                        (
                            await oconn.execute(
                                sa.text(
                                    "SELECT probe_locked_until IS NOT NULL "
                                    "AND probe_locked_until > NOW() "
                                    "FROM workspace_datasources WHERE id = :ds_id"
                                ),
                                {"ds_id": UUID(ds_id)},
                            )
                        ).scalar_one()
                    )
                    adv_during = int(
                        (
                            await oconn.execute(
                                sa.text("SELECT COUNT(*) FROM pg_locks WHERE locktype = 'advisory'")
                            )
                        ).scalar_one()
                    )
                    idle_tx_during = int(
                        (
                            await oconn.execute(
                                sa.text(
                                    "SELECT COUNT(*) FROM pg_stat_activity "
                                    "WHERE datname = current_database() "
                                    "AND pid <> pg_backend_pid() "
                                    "AND state IN ('idle in transaction', "
                                    "'idle in transaction (aborted)')"
                                )
                            )
                        ).scalar_one()
                    )
                    probe_observations.append((lease_active, adv_during, idle_tx_during))
            finally:
                await observer.dispose()
            raise TimeoutError("simulated timeout")

        summary_timeout = await run_polling_24h_git_sweep_async(
            engine, now_utc=now, git_runner=_timeout_runner
        )
        assert summary_timeout.errors == 1 and summary_timeout.enqueued == 0
        assert probe_observations == [(True, 0, 0)]

        async with engine.connect() as check_conn:
            adv_count = (
                await check_conn.execute(
                    sa.text("SELECT COUNT(*) FROM pg_locks WHERE locktype = 'advisory'")
                )
            ).scalar_one()
            cleared_lease = (
                await check_conn.execute(
                    sa.text(
                        "SELECT probe_locked_until FROM workspace_datasources WHERE id = :ds_id"
                    ),
                    {"ds_id": UUID(ds_id)},
                )
            ).scalar_one()
        assert adv_count == 0
        assert cleared_lease is None

        # Broker failure compensates PG18 row to SYNC_ERROR / ERROR and releases lock
        class _BrokenBroker:
            queues = {"indexing": True}

            def declare_queue(self, _q: str) -> None:
                return None

            def enqueue(self, _m: Any) -> None:
                raise RuntimeError("redis broker unavailable")

        summary_broken = await run_polling_24h_git_sweep_async(
            engine,
            broker=_BrokenBroker(),  # type: ignore[arg-type]
            now_utc=now + timedelta(hours=25),
            git_runner=runner,
        )
        assert (
            summary_broken.errors == 1
            and summary_broken.unchanged == 1
            and summary_broken.enqueued == 0
        )
        async with engine.connect() as conn:
            row = (
                await conn.execute(
                    sa.text(
                        "SELECT freshness_status, codegraph_status "
                        "FROM workspace_datasources WHERE id = :ds_id"
                    ),
                    {"ds_id": UUID(ds_id)},
                )
            ).fetchone()
            adv_count_after = (
                await conn.execute(
                    sa.text("SELECT COUNT(*) FROM pg_locks WHERE locktype = 'advisory'")
                )
            ).scalar_one()
        assert row == ("SYNC_ERROR", "ERROR")
        assert adv_count_after == 0
        assert sha_v1 != "0" * 40

        # AUTH_FAILED probe pauses READY row (PAUSED_REFERENT_RENEWAL_REQUIRED + SYNC_ERROR)
        ds_auth = await _insert_datasource(
            engine, ws_id=ws_id, alias="eligible-auth-fail", codegraph_head_sha=sha_v1
        )
        t_auth = now + timedelta(hours=26)

        async def _auth_fail_runner(*_a: Any, **_kw: Any) -> tuple[int, str, str]:
            return (128, "", "fatal: Authentication failed for 'https://github.com/org/repo.git/'")

        summary_auth = await run_polling_24h_git_sweep_async(
            engine, now_utc=t_auth, git_runner=_auth_fail_runner
        )
        assert summary_auth.scanned == 1
        assert summary_auth.auth_paused == 1 and summary_auth.enqueued == 0
        async with engine.connect() as conn:
            auth_row = (
                await conn.execute(
                    sa.text(
                        "SELECT codegraph_status, freshness_status, last_probe_at "
                        "FROM workspace_datasources WHERE id = :ds_id"
                    ),
                    {"ds_id": UUID(ds_auth)},
                )
            ).fetchone()
        assert auth_row == ("PAUSED_REFERENT_RENEWAL_REQUIRED", "SYNC_ERROR", t_auth)
        summary_after_pause = await run_polling_24h_git_sweep_async(
            engine, now_utc=t_auth + timedelta(hours=1), git_runner=runner
        )
        assert summary_after_pause.scanned == 0 and summary_after_pause.enqueued == 0
        assert _drain_redis_indexing_messages(redis_client) == []
    finally:
        redis_client.close()
        await engine.dispose()


@pytest.mark.asyncio
async def test_alembic_402_probe_locked_until_roundtrip_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify Alembic `20261226_402` upgrade/downgrade/upgrade roundtrip on PG18."""
    alembic_bin = str(Path(sys.executable).parent / "alembic")
    ini = "infra/migrations/alembic.ini"
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": isolated_worker_pg18_env.sync_database_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }

    async def _col_exists() -> bool:
        eng = create_async_engine(isolated_worker_pg18_env.async_database_url)
        try:
            async with eng.connect() as conn:
                res = await conn.execute(
                    sa.text(
                        "SELECT data_type, is_nullable FROM information_schema.columns "
                        "WHERE table_name = 'workspace_datasources' "
                        "AND column_name = 'probe_locked_until'"
                    )
                )
                row = res.fetchone()
                if row is None:
                    return False
                assert row[0] == "timestamp with time zone"
                assert row[1] == "YES"
                return True
        finally:
            await eng.dispose()

    assert await _col_exists() is True
    subprocess.run(
        [alembic_bin, "-c", ini, "downgrade", "base"], cwd=REPO_ROOT, env=env, check=True
    )
    assert await _col_exists() is False
    subprocess.run([alembic_bin, "-c", ini, "upgrade", "head"], cwd=REPO_ROOT, env=env, check=True)
    assert await _col_exists() is True

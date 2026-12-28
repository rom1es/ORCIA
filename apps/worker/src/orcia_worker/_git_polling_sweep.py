"""SHA-gated `POLLING_24H` Git remote sweep for `trigger-dispatcher` (`REQ-17`, `REQ-18`)."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import dramatiq
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_connectors import git_probe as _gp
from orcia_core.bootstrap._internal import _sql_workspace_datasources_sync as _sync
from orcia_core.bootstrap._internal import sql_datasource_freshness as _fresh
from orcia_core.bootstrap._internal import sql_polling_sweep as _sql
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.observability.logging import get_logger
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError as _UnsafeUrl,
)
from orcia_core.permissions.errors import (
    ValidationDomainError as _ValErr,
)
from orcia_worker import _git_repo_runtime as _rt
from orcia_worker._git_polling_config import (
    CODEGRAPH_INDEXER_ACTOR_NAME,
    CODEGRAPH_INDEXER_QUEUE_NAME,
    Polling24hSweepSummary,
    build_trigger_dispatcher_dramatiq_broker,
    enqueue_codegraph_indexer_on_broker,
    resolve_polling_24h_batch_limit,
    resolve_polling_24h_cadence_seconds,
    resolve_polling_24h_probe_timeout_seconds,
    resolve_polling_24h_sweep_tick_seconds,
)

logger = get_logger("orcia.worker.git_polling_sweep")
_URI_ERRORS = (_UnsafeUrl, _ValErr, ValueError)


@dataclass(frozen=True, slots=True)
class _Cfg:
    due_before: datetime
    now: datetime
    cipher: Any
    broker: dramatiq.Broker | None
    timeout: float
    lease_seconds: float
    git_runner: _gp.GitCommandRunner | None


async def _tx(engine: AsyncEngine, fn: Any, ds_id: str, now: datetime, **kw: Any) -> Any:
    async with engine.begin() as conn:
        return await fn(conn, datasource_id=ds_id, now_utc=now, **kw)


async def _creds(
    engine: AsyncEngine, c: _sql.PollingSweepCandidate, scheme: str | None, cfg: _Cfg
) -> tuple[str | None, str | None, bool]:
    ssh = scheme == "ssh" or c.connector_auth_mode == "SSH_DEPLOY_KEY"
    if ssh or (c.connector_id is None and c.has_datasource_ssh_key):
        key = await _fresh.resolve_codegraph_ssh_private_key(
            engine, datasource_id=c.datasource_id, vault_cipher=cfg.cipher
        )
        return (None, key, key is not None)
    if (
        c.connector_id is None
        and scheme in ("http", "https")
        and c.codegraph_auth_mode != "WORKSPACE_LEAD_TOKEN"
    ):
        return (None, None, True)
    tok, _ = await _fresh.resolve_codegraph_indexer_token(
        engine, datasource_id=c.datasource_id, vault_cipher=cfg.cipher
    )
    return (tok, None, tok is not None)


async def _acquire_candidate(
    engine: AsyncEngine, ds_id: str, cfg: _Cfg
) -> tuple[str, datetime | None, _sql.PollingSweepCandidate | None]:
    async with engine.begin() as conn:
        lease_until = await _sql.acquire_polling_probe_lease_on_conn(
            conn,
            datasource_id=ds_id,
            due_before=cfg.due_before,
            lease_seconds=cfg.lease_seconds,
        )
        fresh = await _sql.get_polling_24h_candidate_on_conn(
            conn, datasource_id=ds_id, due_before=cfg.due_before
        )
        if lease_until is None:
            return ("skipped_locked" if fresh is not None else "skipped_ineligible", None, None)
        if fresh is None:
            return ("skipped_ineligible", lease_until, None)
        return ("acquired", lease_until, fresh)


async def _release_lease(engine: AsyncEngine, lease_until: datetime | None, ds_id: str) -> None:
    if lease_until is None:
        return
    try:
        async with engine.begin() as conn:
            await _sql.release_polling_probe_lease_on_conn(
                conn, datasource_id=ds_id, lease_until=lease_until
            )
    except BaseException as exc:
        if isinstance(exc, Exception):
            logger.warning(
                "polling_24h_lease_release_failed", ds_id=ds_id, error=type(exc).__name__
            )
        if not isinstance(exc, Exception):
            raise


async def _apply(
    engine: AsyncEngine,
    fresh: _sql.PollingSweepCandidate,
    probe: _gp.GitProbeResult,
    secrets: list[str],
    cfg: _Cfg,
) -> str:
    ds_id, now = fresh.datasource_id, cfg.now
    if not probe.reachable:
        err = _gp._scrub_secrets(probe.remediation or "", secrets)
        if probe.status_code == "AUTH_FAILED":
            await _tx(engine, _sql.mark_polling_probe_auth_paused_on_conn, ds_id, now)
            logger.warning("polling_24h_auth_failed", ds_id=ds_id, err=err)
            return "auth_paused"
        await _tx(engine, _sql.mark_polling_probe_error_on_conn, ds_id, now)
        logger.warning("polling_24h_probe_failed", ds_id=ds_id, code=probe.status_code, err=err)
        return "probed_error"
    r_sha = (probe.head_sha or "").strip().lower() or None
    s_sha = (fresh.codegraph_head_sha or "").strip().lower() or None
    if r_sha is None or (s_sha is not None and r_sha == s_sha):
        ok = await _tx(engine, _sql.mark_polling_probe_unchanged_on_conn, ds_id, now)
        return "unchanged" if ok else "skipped_ineligible"
    if not await _tx(engine, _sql.claim_polling_24h_reindex_on_conn, ds_id, now):
        return "skipped_ineligible"
    try:
        tid = new_uuid7_str().replace("-", "")[:32]
        enqueue_codegraph_indexer_on_broker(
            workspace_id=fresh.workspace_id, datasource_id=ds_id, trace_id=tid, broker=cfg.broker
        )
        return "enqueued"
    except Exception as exc:
        err = _gp._scrub_secrets(str(exc), secrets)
        logger.error(
            "polling_24h_broker_failed", reason="BROKER_DISPATCH_FAILED", ds_id=ds_id, err=err
        )
        await _sync.mark_datasource_dispatch_failed_on_postgres18(
            engine, workspace_id=fresh.workspace_id, datasource_id=ds_id
        )
        return "probed_error"


async def _sweep_one(engine: AsyncEngine, cand: _sql.PollingSweepCandidate, cfg: _Cfg) -> str:
    ds_id = cand.datasource_id
    secrets: list[str] = []
    lease_until: datetime | None = None
    try:
        status, lease_until, fresh = await _acquire_candidate(engine, ds_id, cfg)
        if fresh is None:
            return status
        uri = (fresh.uri or "").strip() or (fresh.connector_base_url or "").strip()
        try:
            if not uri:
                raise ValueError("Missing repository URI for POLLING_24H datasource.")
            ctx = cast(_fresh.DatasourceWebhookContext, fresh)
            parsed = _rt.validate_and_normalize_repo_uri(ctx, uri)
        except _URI_ERRORS as exc:
            m_err = _sql.mark_polling_probe_error_on_conn
            await _tx(engine, m_err, ds_id, cfg.now, mark_sync_error=True)
            err = _gp._scrub_secrets(str(exc), secrets)
            logger.warning("polling_24h_uri_failed", ds_id=ds_id, err=err)
            return "error"
        tok, key, auth_ok = await _creds(engine, fresh, parsed.scheme if parsed else None, cfg)
        secrets = [v for s in (tok, key) if s for v in (s, s.strip()) if v]
        if not auth_ok:
            await _tx(engine, _sql.mark_polling_probe_auth_paused_on_conn, ds_id, cfg.now)
            logger.warning("polling_24h_auth_missing", ds_id=ds_id)
            return "auth_paused"
        probe = await _gp.probe_git_remote(
            uri,
            pat_token=tok,
            ssh_private_key_pem=key,
            target_ref=fresh.target_ref,
            timeout_seconds=cfg.timeout,
            runner=cfg.git_runner,
        )
        return await _apply(engine, fresh, probe, secrets, cfg)
    except Exception as exc:
        err = _gp._scrub_secrets(str(exc), secrets)
        logger.warning("polling_24h_unexpected_error", ds_id=ds_id, err=err)
        return "error"
    finally:
        await _release_lease(engine, lease_until, ds_id)


async def run_polling_24h_git_sweep_async(
    engine: AsyncEngine,
    *,
    vault_cipher: Any | None = None,
    broker: dramatiq.Broker | None = None,
    now_utc: datetime | None = None,
    cadence_seconds: float | None = None,
    batch_limit: int | None = None,
    probe_timeout_seconds: float | None = None,
    git_runner: _gp.GitCommandRunner | None = None,
) -> Polling24hSweepSummary:
    """Run one bounded SHA-gated `POLLING_24H` remote `HEAD` sweep across due datasources."""
    now = now_utc or datetime.now(UTC)
    if cadence_seconds is None or not math.isfinite(cadence_seconds):
        cadence_seconds = resolve_polling_24h_cadence_seconds()
    if batch_limit is None:
        batch_limit = resolve_polling_24h_batch_limit()
    if probe_timeout_seconds is None or not math.isfinite(probe_timeout_seconds):
        probe_timeout_seconds = resolve_polling_24h_probe_timeout_seconds()
    bounded_cadence = max(1.0, min(31_536_000.0, cadence_seconds))
    bounded_timeout = max(1.0, min(60.0, probe_timeout_seconds))
    cfg = _Cfg(
        due_before=now - timedelta(seconds=bounded_cadence),
        now=now,
        cipher=_rt.resolve_worker_vault_cipher(vault_cipher),
        broker=broker,
        timeout=bounded_timeout,
        lease_seconds=max(60.0, bounded_timeout + 30.0),
        git_runner=git_runner,
    )
    cands = await _sql.list_due_polling_24h_datasources_pg18(
        engine, due_before=cfg.due_before, batch_limit=max(1, min(int(batch_limit), 500))
    )
    counts: Counter[str] = Counter()
    for c in cands:
        counts[await _sweep_one(engine, c, cfg)] += 1
    probed = (
        counts["unchanged"] + counts["enqueued"] + counts["auth_paused"] + counts["probed_error"]
    )
    return Polling24hSweepSummary(
        scanned=len(cands),
        probed=probed,
        unchanged=counts["unchanged"],
        enqueued=counts["enqueued"],
        skipped_locked=counts["skipped_locked"],
        skipped_ineligible=counts["skipped_ineligible"],
        auth_paused=counts["auth_paused"],
        errors=counts["probed_error"] + counts["error"],
    )


__all__ = [
    "CODEGRAPH_INDEXER_ACTOR_NAME",
    "CODEGRAPH_INDEXER_QUEUE_NAME",
    "Polling24hSweepSummary",
    "build_trigger_dispatcher_dramatiq_broker",
    "enqueue_codegraph_indexer_on_broker",
    "resolve_polling_24h_batch_limit",
    "resolve_polling_24h_cadence_seconds",
    "resolve_polling_24h_probe_timeout_seconds",
    "resolve_polling_24h_sweep_tick_seconds",
    "run_polling_24h_git_sweep_async",
]

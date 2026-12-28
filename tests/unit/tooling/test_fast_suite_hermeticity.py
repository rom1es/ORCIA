"""Deterministic tests for the fast-suite socket guard and PG18 leak prevention."""

from __future__ import annotations

import asyncio
import hashlib
import os
import socket
import uuid
from pathlib import Path
from typing import Any

import dotenv
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests._fast_suite_socket_guard import (
    EXEMPT_MARKERS,
    FAST_SUITE_NEUTRALIZED_ENV_FILE,
    FAST_SUITE_NEUTRALIZED_INFRA_ENV_VARS,
    FastSuiteNetworkBlockedError,
    fast_suite_infra_env_guard,
    fast_suite_socket_guard,
    is_fast_suite_guarded,
    is_live_eval_socket_opt_in,
)

from orcia_api.dependencies._core_providers import should_auto_init_infra
from orcia_core.bootstrap._internal.sql_datasource_freshness import (
    get_datasource_webhook_context_from_postgres18,
    record_webhook_delivery_and_outbox,
    update_datasource_freshness_state,
)
from orcia_core.config import load_orcia_env
from orcia_core.permissions import OrgUnitNode, UserIdentity, WorkspaceEntity


def test_fast_suite_blocks_pg18_and_outbound_tcp_sockets() -> None:
    """Attempting TCP connect or connect_ex to PG18 or external hosts must fail fast."""
    with pytest.raises(FastSuiteNetworkBlockedError, match=r"127\.0\.0\.1:5433"):
        socket.create_connection(("127.0.0.1", 5433), timeout=0.1)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        with pytest.raises(FastSuiteNetworkBlockedError, match=r"127\.0\.0\.1:5433"):
            sock.connect_ex(("127.0.0.1", 5433))
    finally:
        sock.close()

    with pytest.raises(FastSuiteNetworkBlockedError, match=r"93\.184\.216\.34:443"):
        socket.create_connection(("93.184.216.34", 443), timeout=0.1)


def test_fast_suite_allows_socketpair_asyncio_and_fastapi_testclient() -> None:
    """socket.socketpair(), asyncio loops, and in-process FastAPI TestClient must work."""
    left, right = socket.socketpair()
    try:
        left.sendall(b"ping")
        assert right.recv(4) == b"ping"
    finally:
        left.close()
        right.close()

    async def _echo() -> str:
        await asyncio.sleep(0)
        return "ok"

    assert asyncio.run(_echo()) == "ok"

    mini_app = FastAPI()

    @mini_app.get("/healthz")
    def _health() -> dict[str, str]:
        return {"status": "ok"}

    with TestClient(mini_app) as client:
        resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("node_path", "markers", "expected"),
    [
        ("tests/unit/test_example.py", set(), True),
        ("tests/security/test_routes_scope_and_observer_hardening.py", set(), True),
        ("tests/integration/api/test_routes_scope_hardening_postgres18.py", set(), False),
        ("tests/unit/test_example.py", {"integration"}, False),
        ("tests/unit/test_example.py", {"pg18"}, False),
        ("tests/unit/test_example.py", {"e2e"}, False),
        ("tests/unit/test_example.py", {"perf"}, False),
        ("tests/contract/test_openapi.py", {"contract_fuzz"}, True),
    ],
)
def test_is_fast_suite_guarded_respects_paths_and_markers(
    node_path: str,
    markers: set[str],
    expected: bool,
) -> None:
    """Guard must cover fast suites while excluding integration paths and non-fast markers."""
    assert "contract_fuzz" not in EXEMPT_MARKERS
    assert is_fast_suite_guarded(node_path, markers) is expected


def test_allow_local_socket_still_blocks_infra_ports_and_external_hosts() -> None:
    """Even with allow_local_socket=True, PG18/Redis/S3 ports and external hosts stay blocked."""
    for port in (5432, 5433, 6379, 6380, 9000):
        with pytest.raises(FastSuiteNetworkBlockedError, match=f"127\\.0\\.0\\.1:{port}"):
            socket.create_connection(("127.0.0.1", port), timeout=0.1)
    with fast_suite_socket_guard(nodeid="unit::local", allow_local_socket=True):
        for port in (5432, 5433, 6379, 6380, 9000):
            with pytest.raises(FastSuiteNetworkBlockedError, match=f"127\\.0\\.0\\.1:{port}"):
                socket.create_connection(("127.0.0.1", port), timeout=0.1)
        with pytest.raises(FastSuiteNetworkBlockedError, match=r"93\.184\.216\.34:443"):
            socket.create_connection(("93.184.216.34", 443), timeout=0.1)


@pytest.mark.asyncio
async def test_sql_datasource_freshness_helpers_fail_closed_when_engine_is_none() -> None:
    """Null engine must fail closed cleanly without attempting a DB connection."""
    ds_id = str(uuid.uuid4())
    assert await get_datasource_webhook_context_from_postgres18(None, datasource_id=ds_id) is None
    assert (
        await record_webhook_delivery_and_outbox(
            None,
            delivery_id=str(uuid.uuid4()),
            workspace_id=str(uuid.uuid4()),
            datasource_id=ds_id,
            delivery_key="deliv-1",
            provider_event="push",
            remote_fingerprint_sha256="a" * 64,
            reconcile_outcome="DELTA_SYNC_REQUIRED",
            outbox_event=None,
        )
        is False
    )
    await update_datasource_freshness_state(
        None,
        datasource_id=ds_id,
        freshness_status="SYNCED",
    )


def test_datasource_webhooks_do_not_initialize_db_engine_without_pg_config(
    seeded_test_app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Datasource webhook & staleness routes must not poison app.state.db_engine in fast runs."""
    monkeypatch.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "hermetic-test-jwt-secret-0001")

    app = seeded_test_app
    assert getattr(app.state, "db_engine", None) is None
    auth = app.state.auth_service
    ou_id = "0192c4e0-0000-7000-8000-000000000101"
    ws_id = "0192c4e0-0000-7000-8000-000000000201"
    auth.evaluator.replace_org_units(
        (OrgUnitNode(id=ou_id, slug="global", name="Global", unit_type="ENTERPRISE"),)
    )
    auth.evaluator.upsert_workspace(
        WorkspaceEntity(id=ws_id, slug="ws-hermetic", name="WS Hermetic", owner_org_unit_id=ou_id)
    )
    admin = UserIdentity(
        id="0195f321-0000-7000-8000-000000000901",
        email="adm-hermetic@sec.test",
        display_name="PLATFORM_ADMIN",
        auth_mode="LOCAL",
        human_profile_archetype="PLATFORM_ADMIN",
        platform_role="PLATFORM_ADMIN",
        primary_org_unit_id=ou_id,
        roles=("PLATFORM_ADMIN",),
    )
    auth.register_user(admin)
    try:
        token = auth.jwt_manager.issue_token_pair(
            user_id=admin.id,
            email=admin.email,
            role=admin.platform_role,
            org_unit_id=admin.primary_org_unit_id,
            archetype=admin.human_profile_archetype,
            auth_mode=admin.auth_mode,
        ).access_token

        sig = hashlib.sha256(b"{}").hexdigest()
        client = TestClient(app)
        webhook_resp = client.post(
            f"/api/v1/webhooks/datasources/{uuid.uuid4()}",
            headers={"X-Orcia-Webhook-Signature": f"sha256={sig}"},
            json={"delivery_key": "k-1", "remote_fingerprint_sha256": "b" * 64},
        )
        assert webhook_resp.status_code == 401

        reconcile_resp = client.post(
            f"/api/v1/workspaces/{ws_id}/datasources/reconcile-staleness",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert reconcile_resp.status_code == 200
        payload: dict[str, Any] = reconcile_resp.json()
        assert payload["evaluated_count"] == 0
        assert payload["results"] == []

        assert getattr(app.state, "db_engine", None) is None
    finally:
        auth._users_by_id.pop(admin.id, None)
        auth._users_by_email.pop(admin.email.lower(), None)


def test_fast_suite_neutralizes_dotenv_infra_vars_and_preserves_monkeypatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Fast-suite neutralizes `.env` infra vars while keeping `monkeypatch.setenv` working."""
    for var in FAST_SUITE_NEUTRALIZED_INFRA_ENV_VARS:
        assert os.environ.get(var) == ""

    dot_env = tmp_path / ".env"
    dot_env.write_text(
        "REDIS_HOST=127.0.0.1\n"
        "REDIS_PORT=6380\n"
        "REDIS_DB=0\n"
        "REDIS_URL=redis://127.0.0.1:6380/0\n"
        "POSTGRES_HOST=127.0.0.1\n"
        "POSTGRES_PORT=5433\n"
        "POSTGRES_USER=orcia\n"
        "POSTGRES_PASSWORD=orcia_dev_secret\n"  # pragma: allowlist secret
        "POSTGRES_DB=orcia\n"
        "ORCIA_DB_HOST=127.0.0.1\n"
        "ORCIA_DB_PORT=5433\n"
        "ORCIA_DB_USER=orcia\n"
        "ORCIA_DB_PASSWORD=orcia_dev_secret\n"  # pragma: allowlist secret
        "ORCIA_DB_NAME=orcia\n"
        "ORCIA_ENABLE_PG_SESSION_MAKER=1\n"
        "DATABASE_URL=postgresql+asyncpg://orcia:orcia_dev_secret"  # pragma: allowlist secret
        "@127.0.0.1:5433/orcia\n"
        "SEAWEEDFS_ENDPOINT_URL=http://127.0.0.1:8333\n"
        "MINIO_ENDPOINT_URL=http://127.0.0.1:9000\n",
        encoding="utf-8",
    )
    dotenv.load_dotenv(dotenv_path=dot_env, override=False)
    load_orcia_env(env_file=dot_env, override=False)

    for var in (
        "REDIS_URL",
        "REDIS_HOST",
        "REDIS_PORT",
        "REDIS_DB",
        "DATABASE_URL",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "ORCIA_DB_HOST",
        "ORCIA_DB_PORT",
        "ORCIA_DB_USER",
        "ORCIA_DB_PASSWORD",
        "ORCIA_DB_NAME",
        "ORCIA_ENABLE_PG_SESSION_MAKER",
        "SEAWEEDFS_ENDPOINT_URL",
        "MINIO_ENDPOINT_URL",
    ):
        assert os.environ.get(var) == ""
    assert should_auto_init_infra("REDIS_URL") is False
    assert should_auto_init_infra("DATABASE_URL") is False

    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:49322/0")
    assert os.environ.get("REDIS_URL") == "redis://127.0.0.1:49322/0"
    assert should_auto_init_infra("REDIS_URL") is True

    sim_env = {
        "REDIS_URL": "redis://127.0.0.1:6380/0",
        "REDIS_HOST": "127.0.0.1",
        "REDIS_PORT": "6380",
    }
    with fast_suite_infra_env_guard(sim_env):
        assert sim_env["ORCIA_ENV_FILE"] == FAST_SUITE_NEUTRALIZED_ENV_FILE
        for var in FAST_SUITE_NEUTRALIZED_INFRA_ENV_VARS:
            assert sim_env[var] == ""
    assert sim_env == {
        "REDIS_URL": "redis://127.0.0.1:6380/0",
        "REDIS_HOST": "127.0.0.1",
        "REDIS_PORT": "6380",
    }


@pytest.mark.story("AD17-06")
def test_eval_live_socket_opt_in_and_runtime_guard_when_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`eval_live` tests remain socket-guarded unless `ORCIA_L4B_LIVE_ENABLED` opts in."""
    for raw in ("1", "yes", " TRUE "):
        assert is_live_eval_socket_opt_in({"ORCIA_L4B_LIVE_ENABLED": raw}) is True
    for raw in ("false", ""):
        assert is_live_eval_socket_opt_in({"ORCIA_L4B_LIVE_ENABLED": raw}) is False
    assert is_live_eval_socket_opt_in({}) is False

    for val in (None, "false"):
        if val is None:
            monkeypatch.delenv("ORCIA_L4B_LIVE_ENABLED", raising=False)
        else:
            monkeypatch.setenv("ORCIA_L4B_LIVE_ENABLED", val)
        assert is_fast_suite_guarded("tests/evals/test_live_model_evals_drift.py", {"eval_live"})
        with (
            fast_suite_socket_guard(nodeid="tests/evals/test_live.py::test_live_probe"),
            pytest.raises(FastSuiteNetworkBlockedError, match=r"93\.184\.216\.34:443"),
        ):
            socket.create_connection(("93.184.216.34", 443), timeout=0.1)


def test_readonly_app_hermeticity_middleware_neutralizes_env_and_blocks_sockets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`_ReadonlyAppHermeticityMiddleware` blocks sockets and neutralizes leaky `.env`/env vars."""
    from tests.conftest import _ReadonlyAppHermeticityMiddleware

    dot_env = tmp_path / ".env"
    dot_env.write_text(
        "POSTGRES_HOST=127.0.0.1\n"
        "POSTGRES_PORT=5433\n"
        "DATABASE_URL=postgresql+asyncpg://orcia:orcia_dev_secret"  # pragma: allowlist secret
        "@127.0.0.1:5433/orcia\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("ORCIA_ENV_FILE", str(dot_env))
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+asyncpg://orcia:orcia_dev_secret"  # pragma: allowlist secret
        "@127.0.0.1:5433/orcia",
    )
    monkeypatch.setenv("POSTGRES_PORT", "5433")

    mini_app = FastAPI()

    @mini_app.get("/probe")
    def _probe() -> dict[str, Any]:
        blocked = False
        try:
            socket.create_connection(("127.0.0.1", 5433), timeout=0.1)
        except FastSuiteNetworkBlockedError:
            blocked = True
        return {
            "database_url": os.environ.get("DATABASE_URL"),
            "postgres_port": os.environ.get("POSTGRES_PORT"),
            "env_file": os.environ.get("ORCIA_ENV_FILE"),
            "blocked_5433": blocked,
        }

    mini_app.add_middleware(_ReadonlyAppHermeticityMiddleware)
    with TestClient(mini_app) as client:
        resp = client.get("/probe")
    assert resp.status_code == 200
    assert resp.json() == {
        "database_url": "",
        "postgres_port": "",
        "env_file": FAST_SUITE_NEUTRALIZED_ENV_FILE,
        "blocked_5433": True,
    }

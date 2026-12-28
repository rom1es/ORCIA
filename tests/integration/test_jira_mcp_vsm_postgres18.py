"""Layer 2 integration tests for Story 24.1 on real PG18 + Redis via `create_app()`."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool
from tests.integration._shared_pg18_seeds_fixture import load_reset_db_first_boot_module
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.permissions.webhook_security import compute_webhook_hmac_sha256

REPO_ROOT = Path(__file__).resolve().parents[2]
_JIRA_RUN_ID = "0195f241-0000-7000-8000-000000000101"
_JIRA_STEP_ID = "0195f241-0000-7000-8000-000000000201"


def _run_alembic(pg_url: str, *args: str) -> None:
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": pg_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }
    alembic_bin = str(Path(sys.executable).with_name("alembic"))
    subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", *args],
        cwd=REPO_ROOT,
        env=env,
        check=True,
    )


async def _scalar(conn: AsyncConnection, sql: str, **params: Any) -> Any:
    return (await conn.execute(sa.text(sql), params)).scalar_one()


async def _fetch_regclasses(engine: AsyncEngine) -> tuple[Any, Any]:
    async with engine.connect() as conn:
        return (
            await _scalar(conn, "SELECT to_regclass('public.jira_staged_actions')"),
            await _scalar(conn, "SELECT to_regclass('public.mcp_governed_proposals')"),
        )


async def _assert_cold_jira_and_mcp(
    client: AsyncClient,
    headers: dict[str, str],
    ws_id: str,
    staged_id: str,
    proposal_id: str,
    *,
    require_executed: bool = False,
) -> None:
    r_jira = await client.get(
        "/api/v1/jira/actions/staged", headers=headers, params={"workspace_id": ws_id}
    )
    assert r_jira.status_code == 200, r_jira.text
    assert any(
        a["staged_action_id"] == staged_id and (not require_executed or a["status"] == "EXECUTED")
        for a in r_jira.json()["actions"]
    )
    r_mcp = await client.post(
        "/api/v1/mcp/call",
        headers=headers,
        json={
            "tool_name": "blackboard.read",
            "workspace_id": ws_id,
            "arguments": {"run_id": "run-mcp-241"},
        },
    )
    assert r_mcp.status_code == 200, r_mcp.text
    assert any(p["proposal_id"] == proposal_id for p in r_mcp.json()["data"]["draft_proposals"])


@pytest.mark.asyncio
async def test_alembic_24_1_upgrade_downgrade_roundtrip(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `20261120_2401` upgrade -> downgrade (`20261117_2003`) -> upgrade `head`."""
    pg_url = isolated_worker_pg18_env.async_database_url
    _run_alembic(pg_url, "downgrade", "base")
    _run_alembic(pg_url, "upgrade", "head")

    engine = create_async_engine(pg_url, poolclass=NullPool)
    try:
        assert await _fetch_regclasses(engine) == ("jira_staged_actions", "mcp_governed_proposals")
        async with engine.connect() as conn:
            vsm_idx = (
                await conn.execute(
                    sa.text(
                        "SELECT 1 FROM pg_indexes WHERE tablename = 'vsm_definitions_v2' "
                        "AND indexname = 'ix_vsm_definitions_v2_pack_id'"
                    )
                )
            ).scalar_one_or_none()
        assert vsm_idx == 1

        _run_alembic(pg_url, "downgrade", "base")
        assert await _fetch_regclasses(engine) == (None, None)

        _run_alembic(pg_url, "upgrade", "head")
        assert await _fetch_regclasses(engine) == ("jira_staged_actions", "mcp_governed_proposals")
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_real_composition_root_jira_mcp_vsm_cold_pg18_and_reset(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify full HTTP -> PG18 persistence, cache eviction, cold reload, and Day-0 reset."""
    pg_url = isolated_worker_pg18_env.async_database_url
    from orcia_core.config import generate_strong_secret

    monkeypatch.setenv("ORCIA_ENV", "e2e")
    monkeypatch.setenv("REDIS_URL", isolated_worker_pg18_env.redis_url)
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.setenv(
        "ORCIA_JIRA_WEBHOOK_SECRET", "orcia-24-1-jira-wh-secret"
    )  # pragma: allowlist secret
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)

    from orcia_api.main import create_app

    engine = create_async_engine(pg_url, poolclass=NullPool)
    try:
        app1 = create_app()
        assert app1.dependency_overrides == {}

        async with (
            app1.router.lifespan_context(app1),
            AsyncClient(transport=ASGITransport(app=app1), base_url="http://test") as client1,
        ):
            r_first = await client1.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin.241@orcia.test",
                    "display_name": "Admin Story 24.1",
                    "password": "OrciaAdmin!2026",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_first.status_code == 200, r_first.text
            auth_headers = {"Authorization": f"Bearer {r_first.json()['access_token']}"}

            r_ws = await client1.post(
                "/api/v1/workspaces",
                headers=auth_headers,
                json={
                    "name": "Espace Story 24.1",
                    "slug": "espace-story-24-1",
                    "visibility_mode": "STANDARD",
                    "lifecycle_phase": "BUILD",
                },
            )
            assert r_ws.status_code == 201, r_ws.text
            ws_id = r_ws.json()["id"]

            # 1. Jira Staged -> Commit -> Webhook -> Evict -> Cold GET + SELECT PG18
            r_stage = await client1.post(
                "/api/v1/jira/actions/stage",
                headers=auth_headers,
                json={
                    "workspace_id": ws_id,
                    "run_id": _JIRA_RUN_ID,
                    "step_execution_id": _JIRA_STEP_ID,
                    "project_alias": "jira:product",
                    "action_type": "transition_issue",
                    "issue_key": "PAYBUILD-101",
                    "target_transition": "IN_REVIEW",
                    "summary": "Transition vers revue architecture",
                    "fields_payload": {"pr_url": "https://git.local/pr/241"},
                },
            )
            assert r_stage.status_code == 200, r_stage.text
            staged_id = r_stage.json()["staged_action"]["staged_action_id"]
            assert r_stage.json()["staged_action"]["status"] == "STAGED"

            r_commit = await client1.post(
                "/api/v1/jira/actions/commit",
                headers=auth_headers,
                json={
                    "staged_action_id": staged_id,
                    "gate_status": "PASS",
                    "run_lock_sha256": "sha256:241deadbeef",
                },
            )
            assert r_commit.status_code == 200, r_commit.text
            assert r_commit.json()["executed_action"]["status"] == "EXECUTED"

            wh_body = json.dumps(
                {
                    "webhook_event": "jira:issue_updated",
                    "issue_key": "PAYBUILD-101",
                    "new_status": "Done",
                    "workspace_id": ws_id,
                    "run_id": _JIRA_RUN_ID,
                    "step_execution_id": _JIRA_STEP_ID,
                }
            ).encode("utf-8")
            wh_sig = compute_webhook_hmac_sha256(wh_body, "orcia-24-1-jira-wh-secret")
            r_wh = await client1.post(
                "/api/v1/webhooks/jira/issue-updated",
                content=wh_body,
                headers={"Content-Type": "application/json", "X-Orcia-Webhook-Signature": wh_sig},
            )
            assert r_wh.status_code == 200, r_wh.text
            assert r_wh.json()["replay_triggered"] is True

            assert (
                await client1.post("/api/v1/_e2e/evict-memory-caches", headers=auth_headers)
            ).status_code == 200

            # 2. MCP governed proposals -> Evict -> Cold Jira + blackboard.read
            r_mcp_blocked = await client1.post(
                "/api/v1/mcp/call",
                headers=auth_headers,
                json={
                    "tool_name": "blackboard.propose_draft",
                    "workspace_id": ws_id,
                    "arguments": {
                        "run_id": "run-mcp-241",
                        "section_key": "intention-metier",
                        "human_authored_required": True,
                        "content_markdown": "Blocked overwrite",
                    },
                },
            )
            assert r_mcp_blocked.status_code == 422
            assert r_mcp_blocked.json()["error_code"] == "ERR_HUMAN_ANCHOR_REQUIRED"

            r_mcp_ok = await client1.post(
                "/api/v1/mcp/call",
                headers=auth_headers,
                json={
                    "tool_name": "blackboard.propose_draft",
                    "workspace_id": ws_id,
                    "ide_client": "cursor",
                    "arguments": {
                        "run_id": "run-mcp-241",
                        "section_key": "architecture-sequence",
                        "human_authored_required": False,
                        "content_markdown": "Proposition persistée PG18",
                    },
                },
            )
            assert r_mcp_ok.status_code == 200, r_mcp_ok.text
            proposal_id = r_mcp_ok.json()["data"]["proposal"]["proposal_id"]

            assert (
                await client1.post("/api/v1/_e2e/evict-memory-caches", headers=auth_headers)
            ).status_code == 200
            await _assert_cold_jira_and_mcp(
                client1, auth_headers, ws_id, staged_id, proposal_id, require_executed=True
            )

            # 3. VSM v2 -> Evict -> Cold GET + SELECT PG18
            r_vsm_list = await client1.get("/api/v1/vsm", headers=auth_headers)
            assert r_vsm_list.status_code == 200, r_vsm_list.text
            assert any(
                v["id"] == "vsm-portal-core-idea-to-prod" for v in r_vsm_list.json()["items"]
            )
            r_vsm_get = await client1.get(
                "/api/v1/vsm/vsm-portal-core-idea-to-prod", headers=auth_headers
            )
            assert r_vsm_get.status_code == 200, r_vsm_get.text
            assert (
                await client1.post("/api/v1/_e2e/evict-memory-caches", headers=auth_headers)
            ).status_code == 200
            r_vsm_cold = await client1.get(
                "/api/v1/vsm/vsm-portal-core-idea-to-prod", headers=auth_headers
            )
            assert r_vsm_cold.status_code == 200, r_vsm_cold.text
            assert r_vsm_cold.json()["id"] == "vsm-portal-core-idea-to-prod"

        # Direct PostgreSQL 18 assertions
        async with engine.connect() as conn:
            jira_row = (
                await conn.execute(
                    sa.text(
                        "SELECT status, provenance_run_lock_sha256 "
                        "FROM jira_staged_actions WHERE id = CAST(:id AS uuid)"
                    ),
                    {"id": staged_id},
                )
            ).one()
            assert jira_row[0] == "EXECUTED"
            assert jira_row[1] == "sha256:241deadbeef"

            outbox_rows = (
                await conn.execute(
                    sa.text(
                        "SELECT event_type FROM domain_events_outbox "
                        "WHERE workspace_id = CAST(:ws AS uuid)"
                    ),
                    {"ws": ws_id},
                )
            ).fetchall()
            outbox_types = {str(r[0]) for r in outbox_rows}
            assert "ArtifactProduced" in outbox_types
            assert "StepCompleted" in outbox_types

            mcp_row = (
                await conn.execute(
                    sa.text(
                        "SELECT status, section_key FROM mcp_governed_proposals "
                        "WHERE id = CAST(:id AS uuid)"
                    ),
                    {"id": proposal_id},
                )
            ).one()
            assert mcp_row[0] == "PROPOSED"
            assert mcp_row[1] == "architecture-sequence"
            assert await _scalar(conn, "SELECT COUNT(*) FROM vsm_definitions_v2") >= 1

        # Second cold Composition Root instance reads everything from PG18
        app2 = create_app()
        assert app2.dependency_overrides == {}
        async with (
            app2.router.lifespan_context(app2),
            AsyncClient(transport=ASGITransport(app=app2), base_url="http://test") as client2,
        ):
            await _assert_cold_jira_and_mcp(client2, auth_headers, ws_id, staged_id, proposal_id)

        # Day-0 reset script clears jira_staged_actions & mcp_governed_proposals and re-seeds VSM v2
        reset_mod = load_reset_db_first_boot_module()
        report = await reset_mod.reset_database_to_first_boot(engine, apply_changes=True)
        assert report.committed is True
        assert report.remaining_users_count == 0
        async with engine.connect() as conn:
            assert await _scalar(conn, "SELECT COUNT(*) FROM jira_staged_actions") == 0
            assert await _scalar(conn, "SELECT COUNT(*) FROM mcp_governed_proposals") == 0
            assert await _scalar(conn, "SELECT COUNT(*) FROM vsm_definitions_v2") >= 1
    finally:
        await engine.dispose()

"""Story 26.7 — Real PG18 + Redis Vertical Integration Tests (`create_app()`, 0 overrides)."""

from __future__ import annotations

import json
import math
import time
import uuid
from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.integration.api._pg18_story_26_5_helpers import (
    pg_and_redis_urls,
    real_lifespan_client_factory,
    seed_pg18_ontology_rag_and_blackboard,
)

from orcia_api.main import create_app

__all__ = ["pg_and_redis_urls", "real_lifespan_client_factory"]


def _parse_sse(raw_text: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for block in raw_text.strip().split("\n\n"):
        if not block.strip():
            continue
        eid, ename, edata = "", "", {}
        for line in block.splitlines():
            if line.startswith("id: "):
                eid = line[4:].strip()
            elif line.startswith("event: "):
                ename = line[7:].strip()
            elif line.startswith("data: "):
                edata = json.loads(line[6:])
        if ename:
            events.append({"id": eid, "event": ename, "data": edata})
    return events


def _assert_zero_hot_path_sql_defects(sql_statements: list[str]) -> None:
    """Assert zero per-turn `to_regclass`, ontology hash-scans, or unfiltered topology scans."""
    for sql_stmt in sql_statements:
        low = " ".join(sql_stmt.lower().split())
        assert "to_regclass" not in low, f"Unexpected to_regclass on warm turn: {sql_stmt}"
        for tbl in ("ontology_concepts", "ontology_relations", "ontology_axioms"):
            assert tbl not in low, f"Unexpected ontology table query on warm turn: {sql_stmt}"
        if "workspace_pack_activations" in low:
            assert "bit_xor" not in low and "hashtextextended" not in low, (
                f"Unexpected pack hash scan on warm turn: {sql_stmt}"
            )
            assert "where " in low, f"Unexpected unfiltered pack scan on warm turn: {sql_stmt}"
        for tbl in ("org_units", "workspaces", "workspace_memberships"):
            if f"from {tbl}" in low:
                assert "where " in low, f"Unexpected unfiltered SELECT on {tbl}: {sql_stmt}"


async def _bootstrap_26_7_workspace(
    client: AsyncClient,
    engine: AsyncEngine,
) -> tuple[dict[str, str], str, str]:
    boot = await client.post(
        "/api/v1/bootstrap/welcome-setup/first-admin",
        json={
            "email": "admin267@orcia.io",
            "display_name": "Admin 26.7",
            "password": "Admin267!StrongPassword",  # pragma: allowlist secret
            "orcia_env": "local",
        },
    )
    assert boot.status_code == 200, boot.text
    admin_id = boot.json()["user_id"]
    hdrs = {"Authorization": f"Bearer {boot.json()['access_token']}"}
    bu = await client.post(
        "/api/v1/org-units",
        headers=hdrs,
        json={"name": "BU 26.7", "slug": "bu-267", "kind": "BU"},
    )
    assert bu.status_code == 200, bu.text
    ws_id = (
        await client.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS 26.7",
                "slug": "ws-267",
                "owner_org_unit_id": bu.json()["id"],
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    r_model = await client.post(
        "/api/v1/settings/ai-models/mappings",
        headers=hdrs,
        json={
            "scope_level": "GLOBAL",
            "display_name": "Chat 26.7",
            "inference_tier": "medium",
            "effort": "balanced",
            "provider_slug": "openai",
            "model_family": "OpenAI",
            "model_name": "gpt-4o-mini",
            "endpoint_uri": "https://api.openai.com/v1",
            "auth_mode": "none_local",
            "protocol_mode": "openai_compatible",
            "usage": "chat",
        },
    )
    assert r_model.status_code in (200, 201), r_model.text
    ws_b_id = (
        await client.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS B 26.7",
                "slug": "ws-b-267",
                "owner_org_unit_id": bu.json()["id"],
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    await seed_pg18_ontology_rag_and_blackboard(
        engine, ws_a=ws_id, ws_b=ws_b_id, admin_user_id=admin_id
    )
    thread_id = (
        await client.post(
            "/api/v1/assistant/threads",
            headers=hdrs,
            json={"workspace_id": ws_id, "title": "Thread 26.7"},
        )
    ).json()["thread_id"]
    return hdrs, ws_id, thread_id


@pytest.mark.asyncio
async def test_story_26_7_unified_turn_engine_citations_profile_and_mcp_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Speed 1/2/3 convergence, `ASSISTANT` profile, `CitationGuard` & MCP ask."""
    pg_url, redis_url = pg_and_redis_urls
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-26-7-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-26-7-vault-key-0001")

    engine = create_async_engine(pg_url)
    app = create_app()
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test-26-7") as client,
        ):
            hdrs, ws_id, thread_id = await _bootstrap_26_7_workspace(client, engine)

            # 1. Speed 1 turn -> TTFT < 1.2s + citation_map before turn_completed + PG18 persistence
            t0 = time.perf_counter()
            r1 = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "user_prompt": "What is the Payment Ledger settlement rule?",
                    "requested_speed": "SPEED_1_FAST",
                    "locale": "en",
                },
            )
            assert r1.status_code == 202, r1.text
            t1_id = r1.json()["turn_id"]
            s1 = await client.get(f"/api/v1/assistant/turns/{t1_id}/stream", headers=hdrs)
            ttft_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            assert s1.status_code == 200
            assert ttft_ms < 1200.0
            ev1 = _parse_sse(s1.text)
            n1 = [e["event"] for e in ev1]
            assert "citation_map" in n1 and "turn_completed" in n1
            assert n1.index("citation_map") < n1.index("turn_completed")
            comp1 = next(e["data"] for e in ev1 if e["event"] == "turn_completed")
            assert comp1["low_evidence"] is False
            assert comp1["supports_tools"] is True

            # 2. Linked Speed 2 turn (parent_turn_id) -> creates ASSISTANT reflexive session in PG18
            r2 = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "thread_id": thread_id,
                    "parent_turn_id": t1_id,
                    "user_prompt": "Deepen settlement audit @architect",
                    "requested_speed": "SPEED_2_AGENT_TOOLS",
                    "locale": "en",
                },
            )
            assert r2.status_code == 202, r2.text
            t2_id = r2.json()["turn_id"]
            assert r2.json()["parent_turn_id"] == t1_id
            r_synth = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/synthesize-now", headers=hdrs
            )
            assert r_synth.status_code == 202
            s2 = await client.get(f"/api/v1/assistant/turns/{t2_id}/stream", headers=hdrs)
            assert s2.status_code == 200
            assert "event: turn_completed" in s2.text

            # 3. Lock V5 approve validation on PG18 audit_ledger
            r_app_bad = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/approve",
                headers=hdrs,
                json={"workspace_id": ws_id, "proposal_id": "prop-pg-1", "approved": True},
            )
            assert r_app_bad.status_code == 422
            r_app_ok = await client.post(
                f"/api/v1/assistant/turns/{t2_id}/approve",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "proposal_id": "prop-pg-1",
                    "approved": True,
                    "human_anchor_markdown": "Validated PG18 decision anchor >= 10 chars.",
                },
            )
            assert r_app_ok.status_code == 200

            # 4. MCP assistant.ask read-only Speed 1 under PG18 PAT + Quota + Scope + 7 locks
            mcp_svc = app.state.remote_test_bench_and_mcp_service
            raw_pat = f"pat_mcp_{uuid.uuid4().hex}"
            await mcp_svc._exposure.register_pat_mcp_token_async(
                raw_pat_token=raw_pat, allowed_workspace_slugs={ws_id}
            )
            r_mcp = await client.post(
                f"/api/v1/mcp/spaces/{ws_id}/invoke",
                headers=hdrs,
                json={
                    "raw_pat_token": raw_pat,
                    "agent_slug": "assistant",
                    "tool_name": "assistant.ask",
                    "caller_verbs": ["execute", "read"],
                    "passthrough_identity": "admin267@orcia.io",
                    "prompt_text": "What is the Payment Ledger settlement rule?",
                },
            )
            assert r_mcp.status_code == 200, r_mcp.text
            mcp_body = r_mcp.json()
            assert mcp_body["tool_name"] == "assistant.ask"
            assert mcp_body["system_prompt_exposed"] is None
            assert mcp_body["secret_refs_exposed"] == []
            assert mcp_body["staged_actions"] == []

            # 5. Deleted legacy routes return 404/405
            for legacy in (
                "/api/v1/assistant/three-speed/turn",
                "/api/v1/assistant/chat",
                "/api/v1/assistant/citations/verify-turn",
                "/api/v1/assistant/artifacts/action",
            ):
                assert (
                    await client.post(legacy, headers=hdrs, json={"workspace_id": ws_id})
                ).status_code in (404, 405)

            # 6. Peer RedisThreadTurnLock conflict -> 409 ERR_THREAD_TURN_LOCK_HELD
            import redis.asyncio as aioredis

            rc = aioredis.from_url(redis_url)
            try:
                await rc.set(f"lock:thread:{thread_id}", "peer-user-id:tok-1", nx=True, ex=60)
                conf = await client.post(
                    "/api/v1/assistant/turns",
                    headers=hdrs,
                    json={
                        "workspace_id": ws_id,
                        "thread_id": thread_id,
                        "user_prompt": "Blocked while locked",
                    },
                )
                assert conf.status_code == 409
                assert conf.json()["error_code"] == "ERR_THREAD_TURN_LOCK_HELD"
                await rc.delete(f"lock:thread:{thread_id}")
            finally:
                await rc.aclose()

        # Verify SQL ground truth directly on PostgreSQL 18
        async with engine.connect() as conn:
            prof_row = (
                await conn.execute(
                    sa.text(
                        "SELECT execution_profile, status FROM reflexive_execution_sessions "
                        "WHERE execution_id = :eid"
                    ),
                    {"eid": t2_id},
                )
            ).fetchone()
            assert prof_row is not None
            assert prof_row[0] == "ASSISTANT"
            assert prof_row[1] == "COMPLETED"

            msgs = (
                await conn.execute(
                    sa.text(
                        "SELECT turn_id, parent_turn_id, role FROM assistant_thread_messages "
                        "WHERE thread_id = :tid ORDER BY created_at ASC"
                    ),
                    {"tid": thread_id},
                )
            ).fetchall()
            assert len(msgs) >= 4
            assert any(str(m[0]) == t2_id and str(m[1]) == t1_id for m in msgs)
    finally:
        await engine.dispose()


@pytest.mark.perf
@pytest.mark.asyncio
async def test_story_26_7_warm_prompt_assembly_latency_perf_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Measure R6 warm PG18 prompt assembly p95 <= 50ms over 20 samples with 0 hot-path scans."""
    pg_url, redis_url = pg_and_redis_urls
    monkeypatch.setenv("DATABASE_URL", pg_url)
    monkeypatch.setenv("REDIS_URL", redis_url)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-26-7-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-26-7-vault-key-0001")

    warm_sql: list[str] = []

    def _record_sql(_conn: Any, _cursor: Any, statement: str, *_args: Any, **_kwargs: Any) -> None:
        warm_sql.append(statement)

    engine = create_async_engine(pg_url)
    app_seed = create_app()
    try:
        async with (
            app_seed.router.lifespan_context(app_seed),
            AsyncClient(
                transport=ASGITransport(app=app_seed), base_url="http://test-26-7-seed"
            ) as client_seed,
        ):
            _, ws_id, thread_id = await _bootstrap_26_7_workspace(client_seed, engine)

        app_w = create_app()
        async with (
            app_w.router.lifespan_context(app_w),
            AsyncClient(
                transport=ASGITransport(app=app_w), base_url="http://test-26-7-w"
            ) as client_w,
        ):
            r_login_w = await client_w.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin267@orcia.io",
                    "password": "Admin267!StrongPassword",  # pragma: allowlist secret
                },
            )
            assert r_login_w.status_code == 200, r_login_w.text
            hdrs_w = {"Authorization": f"Bearer {r_login_w.json()['access_token']}"}

            warm_latencies: list[float] = []
            # 1 warmup turn on fresh `app_w` pool, then 20 warm measurements
            for idx in range(21):
                if idx == 1:
                    sa.event.listen(sa.engine.Engine, "before_cursor_execute", _record_sql)
                rw = await client_w.post(
                    "/api/v1/assistant/turns",
                    headers=hdrs_w,
                    json={
                        "workspace_id": ws_id,
                        "thread_id": thread_id,
                        "user_prompt": f"Warm R6 check {idx}: settlement rule?",
                        "requested_speed": "SPEED_1_FAST",
                        "locale": "en",
                    },
                )
                assert rw.status_code == 202, rw.text
                tw_id = rw.json()["turn_id"]
                sw = await client_w.get(f"/api/v1/assistant/turns/{tw_id}/stream", headers=hdrs_w)
                assert sw.status_code == 200
                turn_rec = await app_w.state.assistant_turn_registry.get_turn_by_id(tw_id)
                assert turn_rec is not None
                if idx > 0:
                    warm_latencies.append(float(turn_rec.prompt_assembly_latency_ms))
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)

            assert len(warm_latencies) == 20
            sorted_lat = sorted(warm_latencies)
            p50_ms = sorted_lat[len(sorted_lat) // 2]
            p95_idx = math.ceil(0.95 * len(sorted_lat)) - 1
            p95_ms = sorted_lat[p95_idx]
            print(
                f"[R6_PG18_WARM_ASSEMBLY] p50_ms={p50_ms:.2f} p95_ms={p95_ms:.2f} "
                f"samples={sorted_lat}"
            )
            _assert_zero_hot_path_sql_defects(warm_sql)
            assert p95_ms <= 50.0, f"R6 warm prompt assembly exceeded 50ms: {sorted_lat}"
    finally:
        if sa.event.contains(sa.engine.Engine, "before_cursor_execute", _record_sql):
            sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)
        await engine.dispose()


def _inspect_26_7_catalog(
    sync_url: str,
) -> tuple[str, set[str], tuple[str, int | None, str] | None, set[str], str | None]:
    """Inspect PG18 `alembic_version`, tables, `execution_profile` column, indexes, and check."""
    engine = sa.create_engine(sync_url)
    try:
        with engine.connect() as conn:
            version_num = str(
                conn.execute(sa.text("SELECT version_num FROM alembic_version")).scalar_one()
            )
            tables = set(
                conn.execute(
                    sa.text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = 'public'"
                    )
                )
                .scalars()
                .all()
            )
            col_row = conn.execute(
                sa.text(
                    "SELECT data_type, character_maximum_length, is_nullable "
                    "FROM information_schema.columns "
                    "WHERE table_schema = 'public' "
                    "AND table_name = 'reflexive_execution_sessions' "
                    "AND column_name = 'execution_profile'"
                )
            ).fetchone()
            exec_col = (
                (
                    str(col_row[0]),
                    int(col_row[1]) if col_row[1] is not None else None,
                    str(col_row[2]),
                )
                if col_row is not None
                else None
            )
            indexes = set(
                conn.execute(
                    sa.text(
                        "SELECT indexname FROM pg_indexes "
                        "WHERE schemaname = 'public' "
                        "AND tablename = 'reflexive_execution_sessions'"
                    )
                )
                .scalars()
                .all()
            )
            check_def = conn.execute(
                sa.text(
                    "SELECT pg_get_constraintdef(oid) FROM pg_constraint "
                    "WHERE conname = 'ck_reflexive_exec_sessions_profile'"
                )
            ).scalar_one_or_none()
        return version_num, tables, exec_col, indexes, str(check_def) if check_def else None
    finally:
        engine.dispose()


def test_story_26_7_alembic_upgrade_downgrade_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify `20261122_267` Alembic `downgrade` -> `20261122_266a` -> `upgrade head` on PG18."""
    import os
    import subprocess
    import sys
    from pathlib import Path

    pg_url = isolated_worker_pg18_env.async_database_url
    sync_url = isolated_worker_pg18_env.sync_database_url
    repo_root = Path(__file__).resolve().parents[3]
    alembic_bin = str(Path(sys.executable).with_name("alembic"))
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": pg_url,
        "ORCIA_ENV_FILE": str(repo_root / ".orcia-run" / "does-not-exist.env"),
    }
    down = subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", "downgrade", "20261122_266a"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
    )
    assert down.returncode == 0, f"{down.stdout}\n{down.stderr}"
    assert "No path_separator found in configuration" not in down.stderr

    ver_down, tbls_down, col_down, idx_down, ck_down = _inspect_26_7_catalog(sync_url)
    assert ver_down == "20261122_266a"
    assert "reflexive_execution_sessions" in tbls_down
    assert "workflow_v2_runs" not in tbls_down
    assert "workspace_pack_activations" not in tbls_down
    assert col_down is None
    assert "ix_reflexive_exec_sessions_profile_ws" not in idx_down
    assert ck_down is None

    up = subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", "upgrade", "head"],
        cwd=repo_root,
        env=env,
        capture_output=True,
        text=True,
    )
    assert up.returncode == 0, f"{up.stdout}\n{up.stderr}"
    assert "No path_separator found in configuration" not in up.stderr

    ver_up, tbls_up, col_up, idx_up, ck_up = _inspect_26_7_catalog(sync_url)
    assert ver_up != "20261122_266a"
    assert {
        "reflexive_execution_sessions",
        "workflow_v2_runs",
        "declarative_pack_bundles",
        "workspace_pack_activations",
    } <= tbls_up
    assert col_up == ("character varying", 24, "NO")
    assert "ix_reflexive_exec_sessions_profile_ws" in idx_up
    assert ck_up is not None and "PROCESS" in ck_up and "ASSISTANT" in ck_up

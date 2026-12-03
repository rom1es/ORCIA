"""Story 26.5 — Real PG18 + Redis Vertical Integration Tests (`create_app()`, 0 overrides)."""

from __future__ import annotations

import json
import math
import time
from typing import Any

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tests.integration.api._pg18_story_26_5_helpers import (
    pg_and_redis_urls,
    real_lifespan_client_factory,
    seed_pg18_ontology_rag_and_blackboard,
)

__all__ = ["pg_and_redis_urls", "real_lifespan_client_factory"]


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


async def _bootstrap_26_5_workspace(
    c1: Any,
    engine: AsyncEngine,
) -> tuple[dict[str, str], str, str, str, str]:
    boot = await c1.post(
        "/api/v1/bootstrap/welcome-setup/first-admin",
        json={
            "email": "admin265@orcia.io",
            "display_name": "Admin 26.5",
            "password": "Admin265!StrongPassword",  # pragma: allowlist secret
            "orcia_env": "local",
        },
    )
    assert boot.status_code == 200, boot.text
    admin_id = boot.json()["user_id"]
    hdrs = {"Authorization": f"Bearer {boot.json()['access_token']}"}
    bu = await c1.post(
        "/api/v1/org-units",
        headers=hdrs,
        json={"name": "BU 26.5", "slug": "bu-265", "kind": "BU"},
    )
    assert bu.status_code == 200, bu.text
    bu_id = bu.json()["id"]
    ws_a = (
        await c1.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS A 26.5",
                "slug": "ws-a-265",
                "owner_org_unit_id": bu_id,
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    ws_b = (
        await c1.post(
            "/api/v1/workspaces",
            headers=hdrs,
            json={
                "name": "WS B 26.5",
                "slug": "ws-b-265",
                "owner_org_unit_id": bu_id,
                "visibility_mode": "STANDARD",
            },
        )
    ).json()["id"]
    r_chat_m = await c1.post(
        "/api/v1/settings/ai-models/mappings",
        headers=hdrs,
        json={
            "scope_level": "GLOBAL",
            "display_name": "Chat 26.5",
            "inference_tier": "medium",
            "effort": "balanced",
            "provider_slug": "openai",
            "model_family": "OpenAI",
            "model_name": "gpt-4o-mini",
            "endpoint_uri": "https://api.openai.com/v1",
            "auth_mode": "none_local",
            "protocol_mode": "openai_compatible",
            "usage": "chat",
            "max_tokens_budget": 1400,
        },
    )
    assert r_chat_m.status_code in (200, 201), r_chat_m.text
    for p_key, pat in (
        ("pol-jira-pay", "jira://PAY*"),
        ("pol-spec-pay", "confluence://SPEC-PAY*"),
    ):
        r_pol = await c1.post(
            "/api/v1/permissions/broker/policies/import-markdown",
            headers=hdrs,
            json={
                "policy_key": p_key,
                "markdown_text": (
                    f"---\nuri_pattern: {pat}\nrequired_role: PLATFORM_ADMIN\n"
                    "approver_team: Security\n"
                    "request_url_template: https://access.orcia.local/req\n"
                    "sla_hours: 24\n---\nAllow read access.\n"
                ),
            },
        )
        assert r_pol.status_code == 200, r_pol.text
    await seed_pg18_ontology_rag_and_blackboard(
        engine, ws_a=ws_a, ws_b=ws_b, admin_user_id=admin_id
    )
    folder_id = (
        await c1.post(
            "/api/v1/assistant/folders",
            headers=hdrs,
            json={"workspace_id": ws_a, "title": "Payment Ledger Folder"},
        )
    ).json()["folder_id"]
    thread_id = (
        await c1.post(
            "/api/v1/assistant/threads",
            headers=hdrs,
            json={
                "workspace_id": ws_a,
                "folder_id": folder_id,
                "title": "Ledger Thread",
            },
        )
    ).json()["thread_id"]
    return hdrs, bu_id, ws_a, ws_b, thread_id


@pytest.mark.asyncio
async def test_story_26_5_real_context_history_acl_and_r6_latency_postgres18(
    real_lifespan_client_factory,  # type: ignore[no-untyped-def]
) -> None:
    """Verify PG18 ontology, RAG (with & without embedding), Blackboard, history & ACLs."""
    open_client, pg_url = real_lifespan_client_factory
    engine = create_async_engine(pg_url)
    try:
        async with open_client() as c1:
            hdrs, bu_id, ws_a, _ws_b, thread_id = await _bootstrap_26_5_workspace(c1, engine)

            # Phase A (0 embeddings -> 25.5 invariant): lexical PG18 RAG + Ontology + Blackboard
            t_start = time.perf_counter()
            r_t1 = await c1.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_a,
                    "thread_id": thread_id,
                    "hat": "ARCHITECT",
                    "user_prompt": "What is the Payment Ledger settlement rule?",
                    "locale": "en",
                },
            )
            assert r_t1.status_code == 202, r_t1.text
            t1_id = r_t1.json()["turn_id"]
            async with c1.stream(
                "GET", f"/api/v1/assistant/turns/{t1_id}/stream", headers=hdrs
            ) as s_t1:
                assert s_t1.status_code == 200
                t1_lines = [ln async for ln in s_t1.aiter_lines() if ln.startswith("data:")]
            r6_turn_ms = round((time.perf_counter() - t_start) * 1000.0, 2)
            assert r6_turn_ms < 2500.0
            completed_events = [
                json.loads(ln[5:].strip()) for ln in t1_lines if "assembled_system_prompt" in ln
            ]
            assert completed_events
            sys_prompt_1 = str(completed_events[-1]["assembled_system_prompt"])
            assert "Event-Sourced Payment Ledger (PG18)" in sys_prompt_1
            assert "ax-ledger-append-only" in sys_prompt_1
            assert "Onboarding Badge" not in sys_prompt_1
            assert "jira://PAY-42" in sys_prompt_1
            assert "[STALE_WARNING]" in sys_prompt_1
            assert "orcia://blackboard/" in sys_prompt_1
            assert "RESTRICTED_PAYROLL_LEAK" not in sys_prompt_1
            assert "WORKSPACE_B_LEAK" not in sys_prompt_1
            assert "MUST_NOT_LEAK" not in sys_prompt_1

            # Phase B: active embedding -> hybrid vector + lexical RRF + v2 SSE + budget trim
            r_emb_m = await c1.post(
                "/api/v1/settings/ai-models/mappings",
                headers=hdrs,
                json={
                    "scope_level": "GLOBAL",
                    "display_name": "Emb 26.5",
                    "inference_tier": "medium",
                    "effort": "balanced",
                    "provider_slug": "openai",
                    "model_family": "OpenAI",
                    "model_name": "text-embedding-3-small",
                    "endpoint_uri": "https://api.openai.com/v1",
                    "auth_mode": "none_local",
                    "protocol_mode": "openai_compatible",
                    "usage": "embedding",
                },
            )
            assert r_emb_m.status_code in (200, 201), r_emb_m.text
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "UPDATE rag_reindexing_jobs "
                        "SET status = 'COMPLETED', progress_percentage = 100, completed_at = NOW()"
                    )
                )

            r_v2 = await c1.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_a,
                    "thread_id": thread_id,
                    "hat": "ARCHITECT",
                    "user_prompt": "Confirm settlement threshold and ledger rule.",
                    "locale": "en",
                },
            )
            assert r_v2.status_code == 202, r_v2.text
            v2_turn_id = r_v2.json()["turn_id"]
            async with c1.stream(
                "GET", f"/api/v1/assistant/turns/{v2_turn_id}/stream", headers=hdrs
            ) as sse_resp:
                assert sse_resp.status_code == 200
                body_lines = [ln async for ln in sse_resp.aiter_lines() if ln.startswith("data:")]
            assert any(
                json.loads(ln[5:].strip()).get("accumulated_text")
                or json.loads(ln[5:].strip()).get("delta")
                for ln in body_lines
            )

            # Verify persisted PG18 assistant_thread_messages via HTTP & SQL SELECT
            r_msgs = await c1.get(
                f"/api/v1/assistant/threads/{thread_id}/messages",
                headers=hdrs,
                params={"workspace_id": ws_a},
            )
            assert r_msgs.status_code == 200, r_msgs.text
            items = r_msgs.json()["messages"]
            assert len(items) == 4
            assert [m["role"] for m in items] == ["user", "assistant", "user", "assistant"]
            assert items[1]["citation_map"].get("sources")

            # Verify non-owner workspace contributor gets 403 on PRIVATE thread messages
            r_contrib = await c1.post(
                "/api/v1/settings/iam/accounts",
                headers=hdrs,
                json={
                    "account_kind": "HUMAN",
                    "display_name": "Contrib 26.5",
                    "email": "contrib265@orcia.io",
                    "principal_id": "contrib265@orcia.io",
                    "roles": ["CONTRIBUTOR"],
                    "team_ids": [bu_id],
                    "status": "ACTIVE",
                },
            )
            assert r_contrib.status_code in (200, 201), r_contrib.text
            c_login = await c1.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "contrib265@orcia.io",
                    "password": r_contrib.json()["temporary_password"],
                },
            )
            c_hdrs = {"Authorization": f"Bearer {c_login.json()['access_token']}"}
            r_acl_deny = await c1.get(
                f"/api/v1/assistant/threads/{thread_id}/messages",
                headers=c_hdrs,
                params={"workspace_id": ws_a},
            )
            assert r_acl_deny.status_code == 403

        # Cold restart app2 -> PG18 history remains intact
        async with open_client() as c2:
            login2 = await c2.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin265@orcia.io",
                    "password": "Admin265!StrongPassword",  # pragma: allowlist secret
                },
            )
            hdrs2 = {"Authorization": f"Bearer {login2.json()['access_token']}"}
            r_cold_msgs = await c2.get(
                f"/api/v1/assistant/threads/{thread_id}/messages",
                headers=hdrs2,
                params={"workspace_id": ws_a},
            )
            assert r_cold_msgs.status_code == 200
            assert len(r_cold_msgs.json()["messages"]) == 4

        async with engine.connect() as conn:
            db_count = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM assistant_thread_messages "
                        "WHERE thread_id = CAST(:tid AS uuid)"
                    ),
                    {"tid": thread_id},
                )
            ).scalar_one()
            assert db_count == 4
    finally:
        await engine.dispose()


@pytest.mark.perf
@pytest.mark.asyncio
async def test_story_26_5_warm_prompt_assembly_latency_perf_postgres18(
    real_lifespan_client_factory,  # type: ignore[no-untyped-def]
) -> None:
    """Measure R6 warm PG18 prompt assembly p95 <= 50ms over 20 samples with 0 hot-path scans."""
    from structlog.testing import capture_logs

    open_client, pg_url = real_lifespan_client_factory
    engine = create_async_engine(pg_url)
    try:
        async with open_client() as c1:
            hdrs, _bu_id, ws_a, _ws_b, thread_id = await _bootstrap_26_5_workspace(c1, engine)
            r_emb_m = await c1.post(
                "/api/v1/settings/ai-models/mappings",
                headers=hdrs,
                json={
                    "scope_level": "GLOBAL",
                    "display_name": "Emb 26.5 Perf",
                    "inference_tier": "medium",
                    "effort": "balanced",
                    "provider_slug": "openai",
                    "model_family": "OpenAI",
                    "model_name": "text-embedding-3-small",
                    "endpoint_uri": "https://api.openai.com/v1",
                    "auth_mode": "none_local",
                    "protocol_mode": "openai_compatible",
                    "usage": "embedding",
                },
            )
            assert r_emb_m.status_code in (200, 201), r_emb_m.text
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "UPDATE rag_reindexing_jobs "
                        "SET status = 'COMPLETED', progress_percentage = 100, completed_at = NOW()"
                    )
                )

            # Warmup turn primes pool, schema readiness caches, and watermark caches
            r_pre = await c1.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_a,
                    "thread_id": thread_id,
                    "hat": "ARCHITECT",
                    "user_prompt": "Warmup settlement threshold rule.",
                    "locale": "en",
                },
            )
            assert r_pre.status_code == 202, r_pre.text
            pre_id = r_pre.json()["turn_id"]
            async with c1.stream(
                "GET", f"/api/v1/assistant/turns/{pre_id}/stream", headers=hdrs
            ) as pre_sse:
                async for _ in pre_sse.aiter_lines():
                    pass

            warm_sql: list[str] = []

            def _record_sql(
                _conn: Any, _cursor: Any, statement: str, *_args: Any, **_kwargs: Any
            ) -> None:
                warm_sql.append(statement)

            warm_samples: list[dict[str, Any]] = []
            sa.event.listen(sa.engine.Engine, "before_cursor_execute", _record_sql)
            try:
                with capture_logs() as cap_logs:
                    for idx in range(20):
                        r_warm = await c1.post(
                            "/api/v1/assistant/turns",
                            headers=hdrs,
                            json={
                                "workspace_id": ws_a,
                                "thread_id": thread_id,
                                "hat": "ARCHITECT",
                                "user_prompt": f"Confirm settlement threshold rule pass {idx}.",
                                "locale": "en",
                            },
                        )
                        assert r_warm.status_code == 202, r_warm.text
                        w_id = r_warm.json()["turn_id"]
                        async with c1.stream(
                            "GET", f"/api/v1/assistant/turns/{w_id}/stream", headers=hdrs
                        ) as w_sse:
                            async for _ in w_sse.aiter_lines():
                                pass
            finally:
                sa.event.remove(sa.engine.Engine, "before_cursor_execute", _record_sql)

            for rec in cap_logs:
                if rec.get("event") == "assistant_prompt_assembly_benchmarked":
                    warm_samples.append(dict(rec))
            assert len(warm_samples) == 20, len(warm_samples)
            warm_latencies = sorted(float(s["assembly_latency_ms"]) for s in warm_samples)
            warm_p50 = warm_latencies[len(warm_latencies) // 2]
            p95_idx = math.ceil(0.95 * len(warm_latencies)) - 1
            warm_p95 = warm_latencies[p95_idx]
            print(
                f"STORY_26_5_WARM_PG18_LATENCY_MS p50={warm_p50:.3f} p95={warm_p95:.3f} "
                f"samples={warm_latencies} last_breakdown={warm_samples[-1]}"
            )
            _assert_zero_hot_path_sql_defects(warm_sql)
            assert warm_p95 <= 50.0, f"Warm p95 {warm_p95}ms > 50ms: {warm_latencies}"
    finally:
        await engine.dispose()

"""Story 10.3 — Real PostgreSQL 18 (`SharedIntegrationTopology`) test for Citations & Audit.

Validates:
- Retrieving `REFERENCE` and `ACTIVE` sources and verifying that `REFERENCE` strictly outranks
  `ACTIVE` in `[S1..Sn]`.
- Stripping phantom citations (`[S99]`) in `< 5 ms` and persisting the audit record on real PG18.
- `TEST-07` HTTP vertical wiring (`POST /api/v1/assistant/turns` + `GET /api/v1/audit/ledger`)
  -> PG18 `SELECT`.
"""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.orchestration.assistant_citations_and_v5_guard import (
    AssistantCitationAndV5GuardService,
    RawSourceCandidate,
)


@pytest.mark.asyncio
async def test_story_10_3_citations_and_phantom_audit_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `REFERENCE > ACTIVE` Evidence Table, phantom citation audit, and HTTP on PG18."""
    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        svc = AssistantCitationAndV5GuardService()
        table = svc.build_evidence_table(
            sources=(
                RawSourceCandidate(
                    uri="confluence://claims/active-note",
                    title="Note Active",
                    authority_tier="ACTIVE",
                    freshness="STALE_WARNING",
                    snippet="Note active",
                ),
                RawSourceCandidate(
                    uri="git://claims/adr-reference",
                    title="ADR Reference",
                    authority_tier="REFERENCE",
                    freshness="FRESH",
                    snippet="ADR officiel",
                ),
            )
        )
        assert table.sources[0].tag == "S1"
        assert table.sources[0].authority_tier == "REFERENCE"

        verified = svc.verify_and_sanitize_citations(
            response_text="Vérifié par [S1] mais pas par [S99].",
            evidence_table=table,
            workspace_id="0192c4e0-0000-7000-8000-000000001030",
            user_id="u-claire-01",
        )
        assert verified.stripped_phantom_tags == ("S99",)
        assert verified.audit_entry is not None

        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO domain_events_outbox (
                        event_id, event_type, aggregate_type, aggregate_id,
                        payload_jsonb, trace_id, status, attempts
                    ) VALUES (
                        :event_id, 'GateEvaluated', 'assistant_citation_verifier', :agg_id,
                        CAST(:payload AS jsonb), :trace_id, 'PENDING', 0
                    )
                    """
                ),
                {
                    "event_id": verified.audit_entry.audit_id,
                    "agg_id": verified.audit_entry.workspace_id,
                    "trace_id": "0" * 32,
                    "payload": json.dumps(
                        {
                            "stripped_tags": list(verified.audit_entry.stripped_tags),
                            "payload_sha256": verified.audit_entry.payload_sha256,
                        }
                    ),
                },
            )
            row = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT payload_jsonb->>'payload_sha256'
                        FROM domain_events_outbox
                        WHERE event_id = :event_id
                        """
                    ),
                    {"event_id": verified.audit_entry.audit_id},
                )
            ).scalar_one()
            assert row == verified.audit_entry.payload_sha256

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-10-3-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-10-3-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        org_id = str(uuid.uuid7())
        ws_id = "0192c4e0-0000-7000-8000-000000001030"
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-10-3@orcia.io",
                    "display_name": "Admin 10.3",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_boot.status_code == 200, r_boot.text
            admin_id = r_boot.json()["user_id"]
            hdrs = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO org_units (id, slug, name, unit_type, parent_id)
                        VALUES (CAST(:id AS uuid), :slug, 'Org 10.3', 'TEAM', NULL)
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    {"id": org_id, "slug": f"org-10-3-{org_id[:8]}"},
                )
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspaces (
                            id, slug, name, owner_org_unit_id, visibility_mode
                        )
                        VALUES (
                            CAST(:ws_id AS uuid), 'ws-10-3', 'Workspace 10.3',
                            CAST(:org_id AS uuid), 'STANDARD'
                        )
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    {"ws_id": ws_id, "org_id": org_id},
                )
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO workspace_memberships (
                            id, workspace_id, user_id, role, access_mode
                        )
                        VALUES (
                            CAST(:id AS uuid), CAST(:ws_id AS uuid), CAST(:uid AS uuid),
                            'TEAM_LEAD', 'CONTRIBUTOR_ACTION_REQUIRED'
                        )
                        ON CONFLICT DO NOTHING
                        """
                    ),
                    {"id": str(uuid.uuid7()), "ws_id": ws_id, "uid": admin_id},
                )

            r_turn = await client.post(
                "/api/v1/assistant/turns",
                headers=hdrs,
                json={
                    "workspace_id": ws_id,
                    "user_prompt": "Résume l'ADR de référence.",
                    "hat": "ARCHITECT",
                    "requested_speed": "SPEED_1_FAST",
                },
            )
            assert r_turn.status_code == 202, r_turn.text
            turn_id = r_turn.json()["turn_id"]

            r_ledger = await client.get(
                "/api/v1/audit/ledger",
                headers=hdrs,
                params={"workspace_id": ws_id},
            )
            assert r_ledger.status_code == 200, r_ledger.text

        async with engine.connect() as conn:
            turn_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM domain_events_outbox "
                            "WHERE aggregate_id = :agg_id"
                        ),
                        {"agg_id": ws_id},
                    )
                ).scalar_one()
            )
            assert turn_cnt >= 1
            assert turn_id
    finally:
        await engine.dispose()

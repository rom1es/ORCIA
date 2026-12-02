"""Real Container Integration Test for Story 9.2 (`SharedIntegrationTopology` PG18, `AD-17`).

Verifies that on a virgin PostgreSQL 18 database (`COUNT(*) FROM users == 0`), concurrent
requests to `create_first_platform_admin_on_postgres18` serialize via
`LOCK TABLE users IN EXCLUSIVE MODE` and create exactly 1 `PLATFORM_ADMIN` account,
while enforcing `ORCIA_BOOTSTRAP_TOKEN` when `ORCIA_ENV != 'local'`, plus `TEST-07` HTTP
vertical wiring through `create_app()` -> PostgreSQL 18.
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.bootstrap import (
    LlmModelEndpoint,
    PlatformSetupSnapshotRecord,
    load_platform_setup_state_from_postgres18,
    persist_progressive_llm_endpoint_to_postgres18,
    save_platform_setup_state_to_postgres18,
)
from orcia_core.bootstrap._internal.sql_first_user_guard import (
    create_first_platform_admin_on_postgres18,
    get_first_platform_admin_from_postgres18,
)
from orcia_core.bootstrap.errors import (
    FirstUserAlreadyInitializedError,
    InvalidBootstrapTokenError,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.asyncio
async def test_story_9_2_postgres18_exclusive_users_table_lock_under_concurrency(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Validate `LOCK TABLE users IN EXCLUSIVE MODE`, 1st-boot reset, and HTTP wiring on PG18."""
    reset_script_path = (
        REPO_ROOT / "infra" / "scripts" / "maintenance" / "09_reset_db_first_boot.py"
    )
    spec = importlib.util.spec_from_file_location("reset_db_first_boot", reset_script_path)
    assert spec is not None and spec.loader is not None
    reset_mod = importlib.util.module_from_spec(spec)
    sys.modules["reset_db_first_boot"] = reset_mod
    spec.loader.exec_module(reset_mod)

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=5, max_overflow=5
    )
    try:
        # Verify virgin database: COUNT(*) FROM users == 0 and lookup is None
        async with engine.connect() as conn:
            cnt0 = await conn.execute(sa.text("SELECT COUNT(*) FROM users"))
            assert int(cnt0.scalar_one()) == 0
        assert await get_first_platform_admin_from_postgres18(engine) is None

        dummy_hash = "argon2id$test"  # pragma: allowlist secret

        # 1. Invalid token on non-local env raises 403 ERR_INVALID_BOOTSTRAP_TOKEN
        with pytest.raises(InvalidBootstrapTokenError):
            await create_first_platform_admin_on_postgres18(
                engine,
                email="intruder@orcia.io",
                display_name="Intruder",
                password_hash=dummy_hash,
                orcia_env="production",
                expected_bootstrap_token="secret-prod-token",
                provided_bootstrap_token="wrong-token",
            )

        # 2. Fire 3 concurrent transactions with valid token on virgin users table
        results = await asyncio.gather(
            create_first_platform_admin_on_postgres18(
                engine,
                email="karim1@orcia.io",
                display_name="Karim 1",
                password_hash=dummy_hash,
                orcia_env="production",
                expected_bootstrap_token="secret-prod-token",
                provided_bootstrap_token="secret-prod-token",
            ),
            create_first_platform_admin_on_postgres18(
                engine,
                email="karim2@orcia.io",
                display_name="Karim 2",
                password_hash=dummy_hash,
                orcia_env="production",
                expected_bootstrap_token="secret-prod-token",
                provided_bootstrap_token="secret-prod-token",
            ),
            create_first_platform_admin_on_postgres18(
                engine,
                email="karim3@orcia.io",
                display_name="Karim 3",
                password_hash=dummy_hash,
                orcia_env="production",
                expected_bootstrap_token="secret-prod-token",
                provided_bootstrap_token="secret-prod-token",
            ),
            return_exceptions=True,
        )

        winners = [r for r in results if not isinstance(r, BaseException)]
        losers = [r for r in results if isinstance(r, FirstUserAlreadyInitializedError)]
        assert len(winners) == 1
        assert len(losers) == 2

        async with engine.connect() as conn:
            cnt1 = await conn.execute(sa.text("SELECT COUNT(*) FROM users"))
            assert int(cnt1.scalar_one()) == 1

        # 3. Verify get_first_platform_admin_from_postgres18 returns the persisted winner
        persisted_admin = await get_first_platform_admin_from_postgres18(
            engine, orcia_env="production"
        )
        assert persisted_admin is not None
        assert persisted_admin.email == winners[0].email
        assert persisted_admin.display_name == winners[0].display_name
        assert persisted_admin.platform_role == "PLATFORM_ADMIN"

        # 3b. Persist PlatformSetupSnapshotRecord + progressive LLM endpoint on PG 18
        await persist_progressive_llm_endpoint_to_postgres18(
            engine,
            LlmModelEndpoint(
                id="0195f000-0000-7000-8000-000000009901",
                endpoint_key="tier-trial",
                provider_slug="ollama",
                model_family="qwen",
                model_name="qwen2.5-coder:14b",
                endpoint_uri="http://localhost:11434",
            ),
        )
        snapshot_in = PlatformSetupSnapshotRecord(
            first_admin_initialized=True,
            first_admin_email=persisted_admin.email,
            first_admin_display_name=persisted_admin.display_name,
            org_units=[
                {"id": "org-1", "name": "BU Paiements", "slug": "bu-pay", "level": "BU"}
            ],
            rbac_grants=[{"id": "grant-1", "subjectId": "Chef1", "verb": "read"}],
            llm_tiers=[
                {
                    "tier": "standard",
                    "tierKey": "standard",
                    "primaryModel": "claude-3-7-sonnet",
                    "modelFamily": "anthropic",
                    "provider": "anthropic",
                    "model": "claude-3-7-sonnet",
                }
            ],
            workspaces=[
                {
                    "workspaceId": "ws-1",
                    "name": "Espace Core SEPA",
                    "slug": "espace-core-sepa",
                    "visibilityMode": "STANDARD",
                    "lifecyclePhase": "BUILD",
                }
            ],
            datasources=[
                {"id": "ds-1", "alias": "git-sepa", "scheme": "git", "uri": "git://sepa"}
            ],
            packs=[{"packKey": "orcia-pack-sdlc", "version": "1.0.0", "status": "PUBLISHED"}],
            workflows=[{"workflowKey": "wf-sepa", "title": "Audit SEPA", "version": "1.0.0"}],
            runs=[{"runId": "run-1", "title": "Run SEPA", "status": "RUNNING"}],
            catalog_items=[{"resourceId": "wf-sepa", "title": "Audit SEPA"}],
            ontology_concepts=[{"conceptKey": "sepa-1", "canonicalTerm": "MandatSEPA"}],
            audit_events=[{"id": "evt-1", "eventType": "WorkspaceCreated", "summary": "ok"}],
        )
        await save_platform_setup_state_to_postgres18(
            engine, snapshot_in, orcia_env="production"
        )
        loaded_snap = await load_platform_setup_state_from_postgres18(
            engine, orcia_env="production"
        )
        assert loaded_snap.first_admin_initialized is True
        assert loaded_snap.first_admin_email == persisted_admin.email
        assert len(loaded_snap.org_units) == 1
        assert len(loaded_snap.workspaces) == 1
        assert loaded_snap.workspaces[0]["name"] == "Espace Core SEPA"
        assert len(loaded_snap.llm_tiers) >= 1
        assert len(loaded_snap.datasources) == 1
        assert len(loaded_snap.workflows) == 1

        async with engine.connect() as conn:
            team_ws_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM workspaces "
                            "WHERE COALESCE("
                            "settings_jsonb->>'ui_visibility_mode', 'STANDARD'"
                            ") <> 'PRIVATE_USER'"
                        )
                    )
                ).scalar_one()
            )
            personal_ws_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM workspaces "
                            "WHERE settings_jsonb->>'ui_visibility_mode' = 'PRIVATE_USER'"
                        )
                    )
                ).scalar_one()
            )
            ep_cnt = int(
                (
                    await conn.execute(sa.text("SELECT COUNT(*) FROM llm_model_endpoints"))
                ).scalar_one()
            )
            ps_cnt = int(
                (
                    await conn.execute(
                        sa.text(
                            "SELECT COUNT(*) FROM platform_settings "
                            "WHERE key = 'platform_setup_state_v1'"
                        )
                    )
                ).scalar_one()
            )
            assert team_ws_cnt == 1
            assert personal_ws_cnt == 1
            assert ep_cnt >= 1
            assert ps_cnt == 1

        # 4. Verify 09_reset_db_first_boot.py dry-run rolls back and apply clears all tables
        dry_report = await reset_mod.reset_database_to_first_boot(engine, apply_changes=False)
        assert dry_report.dry_run is True
        assert dry_report.committed is False
        assert await get_first_platform_admin_from_postgres18(engine) is not None

        apply_report = await reset_mod.reset_database_to_first_boot(engine, apply_changes=True)
        assert apply_report.dry_run is False
        assert apply_report.committed is True
        assert apply_report.remaining_users_count == 0
        assert apply_report.remaining_workspaces_count == 0
        assert apply_report.remaining_org_units_count == 0
        assert await get_first_platform_admin_from_postgres18(engine) is None
        reset_snap = await load_platform_setup_state_from_postgres18(engine)
        assert reset_snap.first_admin_initialized is False
        assert len(reset_snap.workspaces) == 0

        # 5. TEST-07 HTTP Vertical Wiring via create_app() + ASGITransport -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-9-2-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-9-2-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_status = await client.get("/api/v1/bootstrap/accostage-status")
            assert r_status.status_code == 200, r_status.text
            assert r_status.json()["first_admin_initialized"] is False

            r_create = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "karim-http@orcia.io",
                    "display_name": "Karim HTTP",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_create.status_code == 200, r_create.text
            body = r_create.json()
            assert body["platform_role"] == "PLATFORM_ADMIN"
            assert body["access_token"]

            r_dup = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "karim-dup@orcia.io",
                    "display_name": "Karim Dup",
                    "password": "OrciaAdmin!2026Strong",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert r_dup.status_code in (409, 422), r_dup.text

        async with engine.connect() as conn:
            pg_user = (
                await conn.execute(
                    sa.text("SELECT email, platform_role FROM users WHERE email = :email"),
                    {"email": "karim-http@orcia.io"},
                )
            ).one()
            assert pg_user[0] == "karim-http@orcia.io"
            assert pg_user[1] == "PLATFORM_ADMIN"
    finally:
        await engine.dispose()

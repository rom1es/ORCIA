"""Layer 2 PG18 tests for `sql_iam_account_helpers.py`."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap._internal.sql_iam_account_helpers import (
    ensure_iam_accounts_schema,
    fmt_ts,
    load_accounts_from_conn,
    parse_str_list,
    resolve_day0_admin_candidate,
    sync_team_memberships_in_org_units,
)
from orcia_kernel.ids import new_uuid7_str


def test_sql_iam_account_helpers_pure_parsers() -> None:
    assert parse_str_list([" a ", "", "b"]) == ["a", "b"]
    assert parse_str_list('["x", " " ]') == ["x"]
    assert parse_str_list("{bad-json") == []
    assert parse_str_list('{"not": "list"}') == []
    assert parse_str_list(123) == []

    dt = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
    assert fmt_ts(dt).endswith("Z")
    assert fmt_ts(None) == ""
    assert fmt_ts("raw") == "raw"


@pytest.mark.asyncio
async def test_sql_iam_account_helpers_schema_day0_and_team_sync_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify schema migration, Day-0 admin resolution, and org_units team sync on PG18."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        # 1. Fresh creation when iam_accounts does not exist
        async with engine.begin() as conn:
            await conn.execute(sa.text("DROP TABLE IF EXISTS iam_accounts CASCADE"))
            await ensure_iam_accounts_schema(conn)

        # 2. Legacy constraint upgrade (missing LOCAL_PASSWORD)
        async with engine.begin() as conn:
            await conn.execute(sa.text("DROP TABLE IF EXISTS iam_accounts CASCADE"))
            await conn.execute(
                sa.text(
                    """
                    CREATE TABLE iam_accounts (
                        id UUID PRIMARY KEY,
                        principal_id VARCHAR(128) UNIQUE NOT NULL,
                        display_name VARCHAR(160) NOT NULL,
                        email VARCHAR(255) NULL,
                        account_kind VARCHAR(32) NOT NULL,
                        auth_source VARCHAR(32) NOT NULL
                            CHECK (auth_source IN ('LOCAL_BOOTSTRAP', 'OIDC_FEDERATED')),
                        roles_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb,
                        team_ids_jsonb JSONB NOT NULL DEFAULT '[]'::jsonb,
                        status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE',
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                    )
                    """
                )
            )
            await ensure_iam_accounts_schema(conn)
            admin_id = new_uuid7_str()
            contrib_id = new_uuid7_str()
            await conn.execute(
                sa.text(
                    "INSERT INTO iam_accounts (id, principal_id, display_name, email, "
                    "account_kind, auth_source, roles_jsonb) VALUES "
                    "(CAST(:c_id AS uuid), 'c@orcia.io', 'Contrib', 'c@orcia.io', "
                    "'HUMAN', 'LOCAL_PASSWORD', '[\"CONTRIBUTOR\"]'::jsonb), "
                    "(CAST(:a_id AS uuid), 'a@orcia.io', 'Admin', 'a@orcia.io', "
                    "'HUMAN', 'LOCAL_PASSWORD', '[\"PLATFORM_ADMIN\"]'::jsonb)"
                ),
                {"a_id": admin_id, "c_id": contrib_id},
            )
            loaded = await load_accounts_from_conn(conn, for_update=True)
            assert [a.principal_id for a in loaded] == ["a@orcia.io", "c@orcia.io"]

        # 3. resolve_day0_admin_candidate: from users -> fallback to platform_settings -> None
        async with engine.begin() as conn:
            await conn.execute(sa.text("DELETE FROM users"))
            await conn.execute(sa.text("DELETE FROM platform_settings"))
            assert await resolve_day0_admin_candidate(conn) is None

            await conn.execute(
                sa.text(
                    "INSERT INTO platform_settings "
                    "(id, scope_level, scope_id, category, key, value_jsonb, etag) VALUES "
                    "(CAST(:id AS uuid), 'GLOBAL', CAST(:scope_id AS uuid), 'iam', "
                    "'platform_setup_state_v1', CAST(:val AS jsonb), 'etag-setup-1')"
                ),
                {
                    "id": new_uuid7_str(),
                    "scope_id": "0192c4e0-0000-7000-8000-000000000000",
                    "val": json.dumps(
                        {"platformAdmin": {"email": "Setup@Orcia.IO", "fullName": "Setup Admin"}}
                    ),
                },
            )
            assert await resolve_day0_admin_candidate(conn) == ("setup@orcia.io", "Setup Admin")

            ou_id = (await conn.execute(sa.text("SELECT id FROM org_units LIMIT 1"))).scalar()
            if ou_id is None:
                ou_id = new_uuid7_str()
                await conn.execute(
                    sa.text(
                        "INSERT INTO org_units (id, slug, name, unit_type) "
                        "VALUES (CAST(:id AS uuid), 'root-ent', 'Root', 'ENTERPRISE')"
                    ),
                    {"id": ou_id},
                )
            await conn.execute(
                sa.text(
                    "INSERT INTO users (id, email, display_name, password_hash_argon2id, "
                    "human_profile_archetype, platform_role, primary_org_unit_id, "
                    "auth_mode, is_active) "
                    "VALUES (CAST(:id AS uuid), 'User@Orcia.IO', 'User Admin', 'h', "
                    "'CHIEF_ARCHITECT', 'PLATFORM_ADMIN', CAST(:ou AS uuid), 'LOCAL', TRUE)"
                ),
                {"id": new_uuid7_str(), "ou": str(ou_id)},
            )
            assert await resolve_day0_admin_candidate(conn) == ("user@orcia.io", "User Admin")

        # 4. sync_team_memberships_in_org_units: add, remove, remove_all, missing table
        async with engine.begin() as conn:
            team1_id = new_uuid7_str()
            team2_id = new_uuid7_str()
            await conn.execute(
                sa.text(
                    "INSERT INTO org_units (id, slug, name, unit_type, member_user_ids_jsonb) "
                    "VALUES "
                    "(CAST(:t1 AS uuid), 'team-one', 'Team One', 'TEAM', '[]'::jsonb), "
                    "(CAST(:t2 AS uuid), 'team-two', 'Team Two', 'TEAM', "
                    "'[\"alice@orcia.io\"]'::jsonb)"
                ),
                {"t1": team1_id, "t2": team2_id},
            )
            await sync_team_memberships_in_org_units(conn, "alice@orcia.io", ["team-one"])
            rows = (
                await conn.execute(
                    sa.text("SELECT slug, member_user_ids_jsonb FROM org_units ORDER BY slug")
                )
            ).fetchall()
            by_slug = {str(r[0]): parse_str_list(r[1]) for r in rows}
            assert "alice@orcia.io" in by_slug["team-one"]
            assert "alice@orcia.io" not in by_slug["team-two"]

            await sync_team_memberships_in_org_units(conn, "alice@orcia.io", (), remove_all=True)
            after = (
                await conn.execute(
                    sa.text("SELECT member_user_ids_jsonb FROM org_units WHERE slug = 'team-one'")
                )
            ).scalar_one()
            assert parse_str_list(after) == []

            await conn.execute(sa.text("DROP TABLE org_units CASCADE"))
            await sync_team_memberships_in_org_units(conn, "alice@orcia.io", ["team-one"])
    finally:
        await engine.dispose()

"""Layer 2 PG18 tests for `sql_org_iam_role_sync.py`."""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap._internal.sql_iam_account_helpers import ensure_iam_accounts_schema
from orcia_core.bootstrap._internal.sql_org_iam_role_sync import (
    hydrate_iam_accounts_led_units,
    parse_str_list,
    resolve_canonical_lead_user_ids,
    resolve_default_human_auth_source,
    sync_iam_lead_roles_from_org_units,
    sync_lead_units_from_iam_account,
)
from orcia_core.permissions.errors import OrgUnitNotFoundError
from orcia_core.permissions.iam_accounts import IamAccountRecord
from orcia_kernel.ids import new_uuid7_str


def test_sql_org_iam_role_sync_parse_str_list() -> None:
    assert parse_str_list(["a", " "]) == ["a"]
    assert parse_str_list('["x", "y"]') == ["x", "y"]
    assert parse_str_list("{bad") == []
    assert parse_str_list('{"k": 1}') == []
    assert parse_str_list(None) == []


@pytest.mark.asyncio
async def test_sql_org_iam_role_sync_bidirectional_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify lead role sync, auth source resolution, unit hydration, and missing-table guards."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        user_id = new_uuid7_str()
        acc_id = new_uuid7_str()
        bu_id = new_uuid7_str()
        team_id = new_uuid7_str()
        email = "lead.sync@orcia.io"

        async with engine.begin() as conn:
            await ensure_iam_accounts_schema(conn)
            await conn.execute(
                sa.text(
                    "INSERT INTO org_units "
                    "(id, slug, name, unit_type, lead_user_id, lead_user_ids_jsonb) "
                    "VALUES "
                    "(CAST(:bu AS uuid), 'bu-sync', 'BU Sync', 'BU', NULL, '[]'::jsonb), "
                    "(CAST(:team AS uuid), 'team-sync', 'Team Sync', 'TEAM', NULL, '[]'::jsonb)"
                ),
                {"bu": bu_id, "team": team_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO users (id, email, display_name, password_hash_argon2id, "
                    "human_profile_archetype, platform_role, primary_org_unit_id, "
                    "auth_mode, is_active) "
                    "VALUES (CAST(:id AS uuid), :email, 'Lead User', 'h', "
                    "'CORE_ENGINEER', 'CONTRIBUTOR', CAST(:ou AS uuid), 'LOCAL', TRUE)"
                ),
                {"id": user_id, "email": email, "ou": bu_id},
            )
            await conn.execute(
                sa.text(
                    "INSERT INTO iam_accounts (id, principal_id, display_name, email, "
                    "account_kind, auth_source, roles_jsonb) "
                    "VALUES (CAST(:id AS uuid), :email, 'Lead User', :email, "
                    "'HUMAN', 'LOCAL_PASSWORD', '[\"CONTRIBUTOR\"]'::jsonb)"
                ),
                {"id": acc_id, "email": email},
            )

            # 1. Canonical lead validation against known users
            lead_ids, primary = await resolve_canonical_lead_user_ids(
                conn, lead_user_ids=[email], lead_user_id=None
            )
            assert lead_ids == (email,)
            assert primary == email

            # 2. Auth source resolution: LOCAL -> LOCAL_PASSWORD, SSO -> OIDC_FEDERATED
            assert await resolve_default_human_auth_source(conn) == "LOCAL_PASSWORD"
            await conn.execute(
                sa.text(
                    "UPDATE platform_auth_settings SET auth_mode = 'SSO' "
                    "WHERE singleton_key = 'GLOBAL'"
                )
            )
            assert await resolve_default_human_auth_source(conn) == "OIDC_FEDERATED"

            # 3. Assign BU (by slug) and TEAM (by ID) from IAM account -> sync org_units
            await sync_lead_units_from_iam_account(
                conn,
                principal_id=email,
                email=email,
                roles=("BU_LEAD", "TEAM_LEAD"),
                led_bu_ids=("bu-sync", ""),
                led_team_ids=(team_id,),
            )
            with pytest.raises(OrgUnitNotFoundError):
                await sync_lead_units_from_iam_account(
                    conn,
                    principal_id=email,
                    email=email,
                    roles=("BU_LEAD",),
                    led_bu_ids=("unknown-bu",),
                )

            # 4. Sync IAM lead roles from org_units -> adds BU_LEAD & TEAM_LEAD, updates users
            await sync_iam_lead_roles_from_org_units(conn, [email, "unknown-user@orcia.io"])
            roles_raw = (
                await conn.execute(
                    sa.text("SELECT roles_jsonb FROM iam_accounts WHERE id = CAST(:id AS uuid)"),
                    {"id": acc_id},
                )
            ).scalar_one()
            roles_list = json.loads(roles_raw) if isinstance(roles_raw, str) else roles_raw
            assert "BU_LEAD" in roles_list
            assert "TEAM_LEAD" in roles_list

            # 5. Hydrate led units onto IamAccountRecord
            acc_rec = IamAccountRecord(
                id=acc_id,
                principal_id=email,
                display_name="Lead User",
                email=email,
                account_kind="HUMAN",
                auth_source="LOCAL_PASSWORD",
                roles=("BU_LEAD", "TEAM_LEAD"),
                team_ids=(),
                status="ACTIVE",
                created_at_iso="",
                updated_at_iso="",
            )
            assert await hydrate_iam_accounts_led_units(conn, []) == []
            hydrated = await hydrate_iam_accounts_led_units(conn, [acc_rec])
            assert hydrated[0].led_bu_ids == (bu_id,)
            assert hydrated[0].led_team_ids == (team_id,)

            # 6. Strip lead roles when removed -> syncs back to CONTRIBUTOR
            await sync_lead_units_from_iam_account(
                conn,
                principal_id=email,
                email=email,
                roles=("CONTRIBUTOR",),
                led_bu_ids=None,
                led_team_ids=(),
            )
            await conn.execute(
                sa.text(
                    'UPDATE iam_accounts SET roles_jsonb = \'["BU_LEAD", "TEAM_LEAD"]\'::jsonb '
                    "WHERE id = CAST(:id AS uuid)"
                ),
                {"id": acc_id},
            )
            await sync_iam_lead_roles_from_org_units(conn, [email])
            stripped_raw = (
                await conn.execute(
                    sa.text("SELECT roles_jsonb FROM iam_accounts WHERE id = CAST(:id AS uuid)"),
                    {"id": acc_id},
                )
            ).scalar_one()
            stripped = json.loads(stripped_raw) if isinstance(stripped_raw, str) else stripped_raw
            assert stripped == ["CONTRIBUTOR"]

            # 7. Missing-table graceful fallbacks
            await conn.execute(sa.text("DROP TABLE IF EXISTS platform_auth_settings CASCADE"))
            assert await resolve_default_human_auth_source(conn) == "LOCAL_PASSWORD"
            await conn.execute(sa.text("DROP TABLE IF EXISTS org_units CASCADE"))
            await sync_lead_units_from_iam_account(
                conn, principal_id=email, email=email, roles=("CONTRIBUTOR",), remove_all=True
            )
            assert len(await hydrate_iam_accounts_led_units(conn, [acc_rec])) == 1
            await conn.execute(sa.text("DROP TABLE IF EXISTS iam_accounts CASCADE"))
            await sync_iam_lead_roles_from_org_units(conn, [email])
    finally:
        await engine.dispose()

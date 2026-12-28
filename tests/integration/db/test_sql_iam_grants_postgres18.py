"""Layer 2 PG18 tests for `sql_iam_grants.py`."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap._internal.sql_iam_grants import (
    _ensure_iam_grants_schema,
    _fmt_ts,
    _parse_conditions,
    create_iam_grants_on_postgres18,
    delete_iam_grant_on_postgres18,
    list_iam_grants_from_postgres18,
)
from orcia_core.permissions.errors import ResourceNotFoundError
from orcia_core.permissions.role_matrix import RolePermissionGrant
from orcia_kernel.ids import new_uuid7_str


def test_sql_iam_grants_pure_parsers() -> None:
    dt = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)
    assert _fmt_ts(dt).endswith("Z")
    assert _fmt_ts(None) == ""
    assert _parse_conditions({"env": "prod"}) == {"env": "prod"}
    assert _parse_conditions('{"env": "prod"}') == {"env": "prod"}
    assert _parse_conditions("{bad-json") == {}
    assert _parse_conditions("[1, 2]") == {}
    assert _parse_conditions(42) == {}


@pytest.mark.asyncio
async def test_sql_iam_grants_schema_upsert_list_and_delete_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify schema migration, upsert/conflict update, grantor FK guard, and delete on PG18."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        # 1. Fresh creation when role_permission_grants does not exist
        async with engine.begin() as conn:
            await conn.execute(sa.text("DROP TABLE IF EXISTS role_permission_grants CASCADE"))
            await _ensure_iam_grants_schema(conn)

        # 2. Legacy schema upgrade (missing resource_kind column)
        async with engine.begin() as conn:
            await conn.execute(sa.text("DROP TABLE IF EXISTS role_permission_grants CASCADE"))
            await conn.execute(
                sa.text(
                    """
                    CREATE TABLE role_permission_grants (
                        id UUID PRIMARY KEY,
                        subject_type VARCHAR(32) NOT NULL,
                        subject_id VARCHAR(128) NOT NULL,
                        scope_path VARCHAR(512) NOT NULL,
                        verb VARCHAR(32) NOT NULL,
                        effect VARCHAR(16) NOT NULL DEFAULT 'ALLOW',
                        inheritance_block BOOLEAN NOT NULL DEFAULT FALSE,
                        conditions_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb,
                        hidden_when_unauthorized BOOLEAN NOT NULL DEFAULT FALSE,
                        granted_by_user_id UUID NULL,
                        created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                        UNIQUE (subject_type, subject_id, scope_path, verb)
                    )
                    """
                )
            )
            await _ensure_iam_grants_schema(conn)

        # 3. Empty grant sequence returns []
        assert await create_iam_grants_on_postgres18(engine, []) == []

        # 4. Seed one real user for grantor UUID check + insert/upsert grants
        grantor_id = new_uuid7_str()
        async with engine.begin() as conn:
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
                    "VALUES (CAST(:id AS uuid), 'secops@orcia.io', 'SecOps', 'h', "
                    "'SECOPS', 'PLATFORM_ADMIN', CAST(:ou AS uuid), 'LOCAL', TRUE)"
                ),
                {"id": grantor_id, "ou": str(ou_id)},
            )

        g1 = RolePermissionGrant(
            id=new_uuid7_str(),
            subject_type="USER",
            subject_id="alice@orcia.io",
            scope_path="bu/core/team/alpha",
            verb="execute",
            effect="ALLOW",
            resource_kind="WORKFLOW",
            conditions={"ticket": "INC-1"},
            hidden_when_unauthorized=False,
            granted_by_user_id=grantor_id,
        )
        g2 = RolePermissionGrant(
            id=new_uuid7_str(),
            subject_type="ROLE",
            subject_id="CONTRIBUTOR",
            scope_path="bu/core",
            verb="delete",
            effect="INHERITANCE_BLOCK",
            resource_kind="DATASOURCE",
            granted_by_user_id="not-a-uuid",
        )
        g3 = RolePermissionGrant(
            id=new_uuid7_str(),
            subject_type="SERVICE_PRINCIPAL",
            subject_id="svc-ci",
            scope_path="bu/core",
            verb="read",
            effect="DENY",
            resource_kind="AGENT",
            granted_by_user_id=new_uuid7_str(),
        )
        created = await create_iam_grants_on_postgres18(engine, [g1, g2, g3])
        assert len(created) == 3
        assert created[0].granted_by_user_id == grantor_id
        assert created[1].inheritance_block is True
        assert created[1].granted_by_user_id is None
        assert created[2].granted_by_user_id is None

        # ON CONFLICT upsert updates conditions & hidden_when_unauthorized
        g1_upsert = RolePermissionGrant(
            id=new_uuid7_str(),
            subject_type="USER",
            subject_id="alice@orcia.io",
            scope_path="bu/core/team/alpha",
            verb="execute",
            effect="ALLOW",
            resource_kind="WORKFLOW",
            conditions={"ticket": "INC-2"},
            hidden_when_unauthorized=True,
        )
        await create_iam_grants_on_postgres18(engine, [g1_upsert])
        listed = await list_iam_grants_from_postgres18(engine)
        assert len(listed) == 3
        matched = next(g for g in listed if g.subject_id == "alice@orcia.io")
        assert matched.conditions == {"ticket": "INC-2"}
        assert matched.hidden_when_unauthorized is True

        # Delete branches: invalid UUID, missing UUID, valid UUID
        with pytest.raises(ResourceNotFoundError):
            await delete_iam_grant_on_postgres18(engine, "invalid-uuid")
        with pytest.raises(ResourceNotFoundError):
            await delete_iam_grant_on_postgres18(engine, new_uuid7_str())

        deleted_id = await delete_iam_grant_on_postgres18(engine, g1.id)
        assert deleted_id == g1.id
        assert len(await list_iam_grants_from_postgres18(engine)) == 2
    finally:
        await engine.dispose()

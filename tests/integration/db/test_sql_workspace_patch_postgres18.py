"""Layer 2 PG18 tests for `sql_workspace_patch.py` (`Story 29.2`)."""

from __future__ import annotations

import json

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_pg18_seeds_fixture import seed_org_workspace_admin
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.bootstrap._internal.sql_platform_setup_store import (
    GLOBAL_SETUP_SCOPE_ID,
    PLATFORM_SETUP_SETTING_KEY,
)
from orcia_core.bootstrap._internal.sql_workspace_patch import (
    _decode_jsonb,
    patch_workspace_on_postgres18,
)
from orcia_core.permissions.errors import (
    PrivateWorkspaceVisibilityLockedError,
    ResourceNotFoundError,
    ValidationDomainError,
)
from orcia_kernel.ids import new_uuid7_str


def test_decode_jsonb_handles_dicts_json_strings_and_invalid_inputs() -> None:
    """Verify `_decode_jsonb` safely normalizes dict, JSON string, and malformed payloads."""
    raw_dict = {"ui_visibility_mode": "STANDARD"}
    decoded = _decode_jsonb(raw_dict)
    assert decoded == raw_dict
    assert decoded is not raw_dict

    assert _decode_jsonb('{"lifecycle_phase": "RUN"}') == {"lifecycle_phase": "RUN"}
    assert _decode_jsonb("[1, 2, 3]") == {}
    assert _decode_jsonb("{not-json") == {}
    assert _decode_jsonb(None) == {}
    assert _decode_jsonb(42) == {}


@pytest.mark.asyncio
async def test_sql_workspace_patch_guards_membership_and_settings_sync_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify PG18 workspace patch validation, locks, membership, and `platform_settings` sync."""
    pg_url = isolated_worker_pg18_env.async_database_url
    seeded = await seed_org_workspace_admin(
        pg_url,
        org_slug="org-patch-292",
        workspace_slug="ws-patch-292",
        admin_email="admin-patch-292@orcia.test",
    )
    engine = create_async_engine(pg_url)
    try:
        # 1. Invalid and missing workspace IDs fail with ResourceNotFoundError
        with pytest.raises(ResourceNotFoundError):
            await patch_workspace_on_postgres18(
                engine,
                workspace_id="not-a-uuid",
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                name="Nope",
            )
        with pytest.raises(ResourceNotFoundError):
            await patch_workspace_on_postgres18(
                engine,
                workspace_id=new_uuid7_str(),
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                name="Missing",
            )

        # 2. Seed invalid cur_phase + platform_settings snapshot without matching workspace first
        other_ws_id = new_uuid7_str()
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE workspaces SET settings_jsonb = CAST(:settings AS jsonb) "
                    "WHERE id = CAST(:ws_id AS uuid)"
                ),
                {
                    "ws_id": seeded.workspace_id,
                    "settings": json.dumps({"lifecycle_phase": "UNKNOWN_LEGACY"}),
                },
            )
            await conn.execute(sa.text("DELETE FROM platform_settings"))
            # No platform_settings row yet -> no-op sync
        no_ps = await patch_workspace_on_postgres18(
            engine,
            workspace_id=seeded.workspace_id,
            actor_user_id=seeded.admin_user_id,
            actor_role="PLATFORM_ADMIN",
        )
        assert no_ps.lifecycle_phase == "BUILD"
        assert no_ps.visibility_mode == "STANDARD"

        # Validation failures: empty name, invalid phase, non-personal -> PRIVATE_USER
        with pytest.raises(ValidationDomainError) as empty_exc:
            await patch_workspace_on_postgres18(
                engine,
                workspace_id=seeded.workspace_id,
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                name="   ",
            )
        assert empty_exc.value.detail_code == "ERR_WORKSPACE_EMPTY_NAME"

        with pytest.raises(ValidationDomainError) as phase_exc:
            await patch_workspace_on_postgres18(
                engine,
                workspace_id=seeded.workspace_id,
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                lifecycle_phase="ARCHIVE",
            )
        assert phase_exc.value.detail_code == "ERR_VALIDATION_FAILED"

        with pytest.raises(PrivateWorkspaceVisibilityLockedError):
            await patch_workspace_on_postgres18(
                engine,
                workspace_id=seeded.workspace_id,
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                visibility_mode="PRIVATE_USER",
            )

        # 3. Seed platform_settings without target ws -> changed=False keeps version=1
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO platform_settings "
                    "(id, scope_level, scope_id, category, key, value_jsonb, etag, version) "
                    "VALUES (CAST(:id AS uuid), 'GLOBAL', CAST(:scope_id AS uuid), 'iam', "
                    ":key, CAST(:val AS jsonb), 'etag-ws-patch-1', 1)"
                ),
                {
                    "id": new_uuid7_str(),
                    "scope_id": GLOBAL_SETUP_SCOPE_ID,
                    "key": PLATFORM_SETUP_SETTING_KEY,
                    "val": json.dumps(
                        {
                            "workspaces": [
                                "ignored-non-dict",
                                {"workspaceId": other_ws_id, "slug": "other-ws", "name": "Other"},
                            ]
                        }
                    ),
                },
            )
        await patch_workspace_on_postgres18(
            engine,
            workspace_id=seeded.workspace_id,
            actor_user_id=seeded.admin_user_id,
            actor_role="PLATFORM_ADMIN",
            name="Keep Version One",
        )
        async with engine.connect() as conn:
            v1 = (
                await conn.execute(
                    sa.text(
                        "SELECT version FROM platform_settings WHERE key = :key AND scope_id = :sid"
                    ),
                    {"key": PLATFORM_SETUP_SETTING_KEY, "sid": GLOBAL_SETUP_SCOPE_ID},
                )
            ).scalar_one()
        assert int(v1) == 1

        # 4. Add target ws by id and patch to CONFIDENTIAL_RESTRICTED + RUN -> membership + sync
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE platform_settings SET value_jsonb = CAST(:val AS jsonb) "
                    "WHERE key = :key AND scope_id = :sid"
                ),
                {
                    "key": PLATFORM_SETUP_SETTING_KEY,
                    "sid": GLOBAL_SETUP_SCOPE_ID,
                    "val": json.dumps(
                        {
                            "workspaces": [
                                "ignored-non-dict",
                                {"workspaceId": other_ws_id, "slug": "other-ws", "name": "Other"},
                                {
                                    "workspaceId": seeded.workspace_id,
                                    "slug": seeded.workspace_slug,
                                    "name": "Before",
                                    "visibilityMode": "STANDARD",
                                    "lifecyclePhase": "BUILD",
                                },
                            ]
                        }
                    ),
                },
            )

        res = await patch_workspace_on_postgres18(
            engine,
            workspace_id=seeded.workspace_id,
            actor_user_id=seeded.admin_user_id,
            actor_role="PLATFORM_ADMIN",
            name="  Confidential Workspace  ",
            visibility_mode="CONFIDENTIAL_RESTRICTED",
            lifecycle_phase="RUN",
        )
        assert res.name == "Confidential Workspace"
        assert res.visibility_mode == "CONFIDENTIAL_RESTRICTED"
        assert res.ui_visibility_mode == "CONFIDENTIAL_RESTRICTED"
        assert res.lifecycle_phase == "RUN"
        assert res.owner_org_unit_name == "Org org-patch-292"

        async with engine.connect() as conn:
            mem_cnt = (
                await conn.execute(
                    sa.text(
                        "SELECT COUNT(*) FROM workspace_memberships "
                        "WHERE workspace_id = CAST(:ws AS uuid) AND user_id = CAST(:uid AS uuid)"
                    ),
                    {"ws": seeded.workspace_id, "uid": seeded.admin_user_id},
                )
            ).scalar_one()
            ps_row = (
                await conn.execute(
                    sa.text(
                        "SELECT version, value_jsonb FROM platform_settings "
                        "WHERE key = :key AND scope_id = :sid"
                    ),
                    {"key": PLATFORM_SETUP_SETTING_KEY, "sid": GLOBAL_SETUP_SCOPE_ID},
                )
            ).first()
        assert int(mem_cnt) == 1
        assert ps_row is not None and int(ps_row[0]) == 2
        ps_ws = _decode_jsonb(ps_row[1])["workspaces"]
        assert ps_ws[0] == "ignored-non-dict"
        assert ps_ws[1]["name"] == "Other"
        assert ps_ws[2]["name"] == "Confidential Workspace"
        assert ps_ws[2]["visibilityMode"] == "CONFIDENTIAL_RESTRICTED"
        assert ps_ws[2]["lifecyclePhase"] == "RUN"

        # 5. Personal workspace lock: PRIVATE_USER cannot be unlocked, keeping PRIVATE_USER works
        priv_ws_id = new_uuid7_str()
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces "
                    "(id, slug, name, owner_org_unit_id, visibility_mode, settings_jsonb) "
                    "VALUES (CAST(:id AS uuid), 'personal-patch-user', 'Personal Patch', "
                    "CAST(:ou AS uuid), 'CONFIDENTIAL_RESTRICTED', CAST(:settings AS jsonb))"
                ),
                {
                    "id": priv_ws_id,
                    "ou": seeded.org_unit_id,
                    "settings": json.dumps(
                        {
                            "ui_visibility_mode": "PRIVATE_USER",
                            "personal_owner_user_id": seeded.admin_user_id,
                            "lifecycle_phase": "RUN",
                        }
                    ),
                },
            )

        with pytest.raises(PrivateWorkspaceVisibilityLockedError):
            await patch_workspace_on_postgres18(
                engine,
                workspace_id=priv_ws_id,
                actor_user_id=seeded.admin_user_id,
                actor_role="PLATFORM_ADMIN",
                visibility_mode="STANDARD",
            )

        priv_res = await patch_workspace_on_postgres18(
            engine,
            workspace_id=priv_ws_id,
            actor_user_id=seeded.admin_user_id,
            actor_role="PLATFORM_ADMIN",
            name="Personal Renamed",
            visibility_mode="PRIVATE_USER",
            lifecycle_phase=None,
        )
        assert priv_res.visibility_mode == "CONFIDENTIAL_RESTRICTED"
        assert priv_res.ui_visibility_mode == "PRIVATE_USER"
        assert priv_res.lifecycle_phase == "RUN"
        assert priv_res.personal_owner_user_id == seeded.admin_user_id

        priv_keep = await patch_workspace_on_postgres18(
            engine,
            workspace_id=priv_ws_id,
            actor_user_id=seeded.admin_user_id,
            actor_role="PLATFORM_ADMIN",
            lifecycle_phase="MIGRATION",
        )
        assert priv_keep.ui_visibility_mode == "PRIVATE_USER"
        assert priv_keep.lifecycle_phase == "MIGRATION"
    finally:
        await engine.dispose()

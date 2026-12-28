"""S3 (BL-06 / PREOSS-S2-003) — PG18 same-workspace PRIVATE folder IDOR enforcement tests."""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration.api._pg18_4b_helpers import (
    bootstrap_admin_and_workspace,
    configure_pg18_test_env,
    pg18_db_url,
)

from orcia_api.main import create_app
from orcia_core.orchestration._assistant_folders_models import AssistantFolderRecord
from orcia_core.orchestration._internal._sql_assistant_folders_sql import SQL_UPSERT_FOLDER
from orcia_core.orchestration._internal.sql_assistant_folders import SqlAssistantFoldersRepository
from orcia_core.orchestration.errors import ScopeAccessDeniedError
from orcia_core.permissions.models import UserIdentity
from orcia_kernel.ids import new_uuid7_str

__all__ = ["pg18_db_url"]
pytestmark = [pytest.mark.integration, pytest.mark.story("S3")]


@pytest.mark.asyncio
async def test_pg18_same_workspace_folder_idor_and_sql_upsert_guard(
    pg18_db_url: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-06a/b/c: Block same-workspace PRIVATE/READ_ONLY overwrite in API, repo & raw SQL."""
    configure_pg18_test_env(monkeypatch, pg18_db_url)
    engine = create_async_engine(pg18_db_url)
    pw = "Admin264b!StrongPassword"  # pragma: allowlist secret
    try:
        app = create_app()
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://app") as client,
        ):
            owner_hdrs, ws_id = await bootstrap_admin_and_workspace(
                client, email="owner-idor@orcia.io", slug_suffix="idor-s3"
            )
            peer_id, viewer_id = new_uuid7_str(), new_uuid7_str()
            async with engine.begin() as conn:
                owner_row = (
                    await conn.execute(
                        sa.text(
                            "SELECT id::text, primary_org_unit_id::text, password_hash_argon2id "
                            "FROM users WHERE email = 'owner-idor@orcia.io'"
                        )
                    )
                ).one()
                owner_id, org_id, pw_hash = str(owner_row[0]), str(owner_row[1]), str(owner_row[2])
                for uid, mail, name in (
                    (peer_id, "peer-idor@orcia.io", "Peer IDOR"),
                    (viewer_id, "viewer-idor@orcia.io", "Viewer IDOR"),
                ):
                    await conn.execute(
                        sa.text(
                            "INSERT INTO users (id, email, display_name, auth_mode, "
                            "password_hash_argon2id, human_profile_archetype, platform_role, "
                            "primary_org_unit_id) VALUES (CAST(:uid AS uuid), :e, :n, 'LOCAL', "
                            ":pw, 'ENGINEERING', 'CONTRIBUTOR', CAST(:org AS uuid))"
                        ),
                        {"uid": uid, "e": mail, "n": name, "pw": pw_hash, "org": org_id},
                    )
                    await conn.execute(
                        sa.text(
                            "INSERT INTO workspace_memberships "
                            "(id, workspace_id, user_id, role, access_mode) "
                            "VALUES (CAST(:mid AS uuid), CAST(:ws AS uuid), CAST(:uid AS uuid), "
                            "'CONTRIBUTOR', 'CONTRIBUTOR_ACTION_REQUIRED')"
                        ),
                        {"mid": new_uuid7_str(), "ws": ws_id, "uid": uid},
                    )

            peer_tok = (
                await client.post(
                    "/api/v1/auth/login/local", json={"email": "peer-idor@orcia.io", "password": pw}
                )
            ).json()["access_token"]
            viewer_tok = (
                await client.post(
                    "/api/v1/auth/login/local",
                    json={"email": "viewer-idor@orcia.io", "password": pw},
                )
            ).json()["access_token"]
            peer_hdrs = {"Authorization": f"Bearer {peer_tok}"}
            viewer_hdrs = {"Authorization": f"Bearer {viewer_tok}"}

            r_create = await client.post(
                "/api/v1/assistant/folders",
                headers=owner_hdrs,
                json={
                    "workspace_id": ws_id,
                    "title": "Owner Private",
                    "pinned_notes_markdown": "CONFIDENTIAL",
                },
            )
            assert r_create.status_code == 200, r_create.text
            fid = r_create.json()["folder_id"]

            # REQ-06a: Same-workspace non-owner API overwrite on PRIVATE folder -> 403
            r_idor = await client.post(
                "/api/v1/assistant/folders",
                headers=peer_hdrs,
                json={
                    "workspace_id": ws_id,
                    "folder_id": fid,
                    "title": "Tampered Title",
                    "pinned_notes_markdown": "OVERWRITTEN",
                },
            )
            assert r_idor.status_code == 403, r_idor.text

            # REQ-06b: Direct SQL_UPSERT_FOLDER (even spoofing owner_user_id) blocks overwrite
            async with engine.begin() as conn:
                spoof = (
                    await conn.execute(
                        SQL_UPSERT_FOLDER,
                        {
                            "folder_id": fid,
                            "workspace_id": ws_id,
                            "owner_user_id": owner_id,
                            "actor_user_id": peer_id,
                            "title": "SQL Spoof",
                            "pinned_notes_markdown": "SQL OVERWRITE",
                            "visibility_mode": "PRIVATE",
                            "consolidated_summary": "",
                            "has_restricted_sources": False,
                            "working_attachments_uris": "[]",
                            "evidence_tags": ["S1"],
                        },
                    )
                ).first()
                assert spoof is None
                stored = (
                    await conn.execute(
                        sa.text(
                            "SELECT title, pinned_notes_markdown, owner_user_id::text, "
                            "visibility_mode FROM assistant_folders "
                            "WHERE folder_id = CAST(:fid AS uuid)"
                        ),
                        {"fid": fid},
                    )
                ).one()
                assert (stored[0], stored[1], stored[2], stored[3]) == (
                    "Owner Private",
                    "CONFIDENTIAL",
                    owner_id,
                    "PRIVATE",
                )

            # Repository TOCTOU and unresolvable-actor guards raise ScopeAccessDeniedError (403)
            repo = SqlAssistantFoldersRepository(engine)
            peer_obj = UserIdentity(
                peer_id, "peer-idor@orcia.io", "Peer", "LOCAL", "ENG", "CONTRIBUTOR", org_id
            )
            unknown_obj = UserIdentity(
                "not-a-uuid",
                "ghost@nowhere.invalid",
                "Ghost",
                "LOCAL",
                "ENG",
                "CONTRIBUTOR",
                org_id,
            )
            for actor in (peer_obj, unknown_obj):
                with pytest.raises(ScopeAccessDeniedError):
                    await repo.upsert_folder(
                        folder=AssistantFolderRecord(
                            fid, ws_id, owner_id, "Hack", "H", (), "", ("S1",), False, "PRIVATE"
                        ),
                        user=actor,
                    )

            # REQ-06c: Share with peer=CO_CONTRIBUTOR, viewer=READ_ONLY
            app.state.assistant_folders_and_sharing_service.register_workspace_members(
                ws_id, [peer_id, viewer_id]
            )
            r_share = await client.post(
                f"/api/v1/assistant/folders/{fid}/share",
                headers=owner_hdrs,
                json={
                    "workspace_id": ws_id,
                    "visibility_mode": "SHARED_SELECTED",
                    "shares": [
                        {"grantee_user_id": peer_id, "access_role": "CO_CONTRIBUTOR"},
                        {"grantee_user_id": viewer_id, "access_role": "READ_ONLY"},
                    ],
                },
            )
            assert r_share.status_code == 200, r_share.text
            r_ro = await client.post(
                "/api/v1/assistant/folders",
                headers=viewer_hdrs,
                json={"workspace_id": ws_id, "folder_id": fid, "title": "RO Tamper"},
            )
            assert r_ro.status_code == 403, r_ro.text

            async with engine.begin() as conn:
                ro_sql = (
                    await conn.execute(
                        SQL_UPSERT_FOLDER,
                        {
                            "folder_id": fid,
                            "workspace_id": ws_id,
                            "owner_user_id": owner_id,
                            "actor_user_id": viewer_id,
                            "title": "RO SQL Spoof",
                            "pinned_notes_markdown": "SQL OVERWRITE",
                            "visibility_mode": "SHARED_SELECTED",
                            "consolidated_summary": "",
                            "has_restricted_sources": False,
                            "working_attachments_uris": "[]",
                            "evidence_tags": ["S1"],
                        },
                    )
                ).first()
                assert ro_sql is None

            r_edit = await client.post(
                "/api/v1/assistant/folders",
                headers=peer_hdrs,
                json={
                    "workspace_id": ws_id,
                    "folder_id": fid,
                    "title": "Shared Updated",
                    "pinned_notes_markdown": "Collab note",
                },
            )
            assert r_edit.status_code == 200, r_edit.text
            assert r_edit.json()["owner_user_id"] == owner_id
            assert r_edit.json()["visibility_mode"] == "SHARED_SELECTED"
            assert r_edit.json()["title"] == "Shared Updated"

            r_owner_edit = await client.post(
                "/api/v1/assistant/folders",
                headers=owner_hdrs,
                json={
                    "workspace_id": ws_id,
                    "folder_id": fid,
                    "title": "Owner Final",
                    "pinned_notes_markdown": "Final note",
                },
            )
            assert r_owner_edit.status_code == 200, r_owner_edit.text
            assert r_owner_edit.json()["owner_user_id"] == owner_id
    finally:
        await engine.dispose()

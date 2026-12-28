"""TEST-07 -- Vertical HTTP -> FastAPI -> PostgreSQL 18 integration (AD-17 Layer 2, guard #2).

Each test exercises the FastAPI route (`AsyncClient` + `ASGITransport`) **and** verifies via a
`SELECT` against real PostgreSQL 18 (`SharedIntegrationTopology`) that state is persisted.
Includes Day-0 first-admin bootstrap, local IAM auth, temporary passwords, and logout lifecycle.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

ADMIN_EMAIL = "http.vertical.admin@orcia.test"
ADMIN_PASSWORD = "Http-Vertical-Passw0rd!"  # pragma: allowlist secret


@pytest.fixture
def app_client_factory(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> Callable[[], AsyncClient]:
    """Configure isolated PG18 env and build `AsyncClient` over real `create_app()`."""
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-http-vertical-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-http-vertical-vault-key-0001")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)
    from orcia_api.dependencies.core_and_lifespan import initialize_app_services
    from orcia_api.main import create_app

    def _build_client() -> AsyncClient:
        app = create_app()
        initialize_app_services(app)
        return AsyncClient(transport=ASGITransport(app=app), base_url="http://test")

    return _build_client


async def _fetch_user_row(engine: Any, email: str) -> Any:
    async with engine.connect() as conn:
        return (
            (
                await conn.execute(
                    sa.text(
                        "SELECT email, must_change_password, auth_mode, password_changed_at "
                        "FROM users WHERE email = :e"
                    ),
                    {"e": email},
                )
            )
            .mappings()
            .first()
        )


@pytest.mark.asyncio
async def test_first_admin_http_persists_hashed_account_and_is_single_use(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    """Verify first-admin bootstrap persists argon2id hash, issues tokens/cookie, and locks."""
    payload = {
        "email": ADMIN_EMAIL,
        "display_name": "Admin HTTP Vertical",
        "password": ADMIN_PASSWORD,
        "orcia_env": "local",
    }
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with app_client_factory() as client:
            first = await client.post("/api/v1/bootstrap/welcome-setup/first-admin", json=payload)
            assert first.status_code == 200, first.text
            first_data = first.json()
            assert first_data["email"] == ADMIN_EMAIL
            assert first_data["platform_role"] == "PLATFORM_ADMIN"
            assert first_data["access_token"] is not None
            assert "orcia_refresh_token" in first.cookies

            second = await client.post("/api/v1/bootstrap/welcome-setup/first-admin", json=payload)
            assert second.status_code == 409, second.text
            assert second.json()["error_code"]

        async with engine.connect() as conn:
            rows = (
                await conn.execute(
                    sa.text(
                        "SELECT platform_role, password_hash_argon2id, is_active, "
                        "must_change_password, auth_mode FROM users WHERE email = :e"
                    ),
                    {"e": ADMIN_EMAIL},
                )
            ).all()
        assert len(rows) == 1, "exactement un premier administrateur en base"
        role, password_hash, is_active, must_change, auth_mode = rows[0]
        assert role == "PLATFORM_ADMIN" and is_active is True
        assert must_change is False
        assert auth_mode == "LOCAL"
        assert password_hash.startswith("$argon2id$"), "mot de passe jamais stocké en clair"
        assert ADMIN_PASSWORD not in password_hash
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_human_iam_account_creation_temp_password_and_login_lifecycle_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    """Verify IAM HUMAN account temp password, change-password rules, RAM/PG sync, and logout."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    headers = {"X-Orcia-Persona": "karim"}
    try:
        async with app_client_factory() as client:
            # 1. Create a HUMAN account via IAM endpoint
            create_res = await client.post(
                "/api/v1/settings/iam/accounts",
                headers=headers,
                json={
                    "account_kind": "HUMAN",
                    "display_name": "Claire Martin",
                    "email": "claire.martin@orcia.test",
                    "principal_id": "claire.martin@orcia.test",
                    "roles": ["CONTRIBUTOR"],
                    "team_ids": [],
                    "status": "ACTIVE",
                },
            )
            assert create_res.status_code == 200, create_res.text
            create_data = create_res.json()
            temp_password = create_data["temporary_password"]  # pragma: allowlist secret
            assert temp_password is not None
            assert len(temp_password) == 12
            assert re.match(r"^[a-zA-Z0-9]{12}$", temp_password) is not None
            account_id = create_data["id"]

            # 2. Direct SQL verify in PostgreSQL 18: user created with must_change_password = True
            user_row = await _fetch_user_row(engine, "claire.martin@orcia.test")
            assert user_row is not None
            assert user_row["must_change_password"] is True

            # 3. Login with generated temporary password
            login_res = await client.post(
                "/api/v1/auth/login/local",
                json={"email": "claire.martin@orcia.test", "password": temp_password},
            )
            assert login_res.status_code == 200, login_res.text
            login_data = login_res.json()
            assert login_data["must_change_password"] is True
            token = login_data["access_token"]
            assert "orcia_refresh_token" in login_res.cookies

            # 4a. Wrong current password rejected with ERR_AUTH_CURRENT_PASSWORD_INVALID (422)
            auth_headers = {"Authorization": f"Bearer {token}"}
            wrong_curr_res = await client.post(
                "/api/v1/auth/change-password",
                headers=auth_headers,
                json={
                    "current_password": "WrongCurrentPassword123",  # pragma: allowlist secret
                    "new_password": "NewValidPassword2026",  # pragma: allowlist secret
                },
            )
            assert wrong_curr_res.status_code == 422
            wrong_body = wrong_curr_res.json()
            assert wrong_body["error_code"] == "ERR_AUTH_CURRENT_PASSWORD_INVALID"
            assert "OIDC" not in wrong_body.get("detail", "")
            assert "e-mail" not in wrong_body.get("detail", "").lower()

            # 4b. Same password rejected
            unchanged_res = await client.post(
                "/api/v1/auth/change-password",
                headers=auth_headers,
                json={"current_password": temp_password, "new_password": temp_password},
            )
            assert unchanged_res.status_code == 422
            assert unchanged_res.json()["error_code"] == "ERR_AUTH_PASSWORD_UNCHANGED"

            # 5. Weak password rejected
            weak_res = await client.post(
                "/api/v1/auth/change-password",
                headers=auth_headers,
                json={
                    "current_password": temp_password,
                    "new_password": "weak",  # pragma: allowlist secret
                },
            )
            assert weak_res.status_code == 422
            assert weak_res.json()["error_code"] == "ERR_AUTH_WEAK_PASSWORD"

            # 6. Valid new strong password succeeds
            new_pwd = "ClaireSecurePass2026"  # pragma: allowlist secret
            change_res = await client.post(
                "/api/v1/auth/change-password",
                headers=auth_headers,
                json={"current_password": temp_password, "new_password": new_pwd},
            )
            assert change_res.status_code == 200, change_res.text
            assert change_res.json()["must_change_password"] is False

            updated_row = await _fetch_user_row(engine, "claire.martin@orcia.test")
            assert updated_row is not None
            assert updated_row["must_change_password"] is False
            assert updated_row["password_changed_at"] is not None

            # 7. Regenerate temporary password via IAM admin endpoint
            regen_res = await client.post(
                f"/api/v1/settings/iam/accounts/{account_id}/temporary-password",
                headers=headers,
            )
            assert regen_res.status_code == 200, regen_res.text
            regen_data = regen_res.json()
            assert len(regen_data["temporary_password"]) == 12
            assert regen_data["must_change_password"] is True
            new_temp_pwd = regen_data["temporary_password"]

            # 8. Test RAM/PG desync: hydrate_user_identity_from_pg pulls fresh hash from PG18
            desync_change_res = await client.post(
                "/api/v1/auth/change-password",
                headers=auth_headers,
                json={
                    "current_password": new_temp_pwd,
                    "new_password": "ClaireFinalSecurePass2026",  # pragma: allowlist secret
                },
            )
            assert desync_change_res.status_code == 200, desync_change_res.text
            assert desync_change_res.json()["must_change_password"] is False

            final_row = await _fetch_user_row(engine, "claire.martin@orcia.test")
            assert final_row is not None
            assert final_row["must_change_password"] is False

            # 9. Logout revokes token and clears cookie
            logout_res = await client.post("/api/v1/auth/logout", headers=auth_headers)
            assert logout_res.status_code == 200
            assert "orcia_refresh_token" in logout_res.headers.get("set-cookie", "")
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_platform_setup_state_http_put_persists_settings_org_workspaces_and_llm_in_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    """Verify `PUT /api/v1/bootstrap/platform-setup-state` writes to 4 PG18 tables and reloads."""
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with app_client_factory() as client:
            put_res = await client.put(
                "/api/v1/bootstrap/platform-setup-state",
                params={"persona_key": "karim"},
                json={
                    "org_units": [
                        {
                            "id": "bu-vertical-claims",
                            "name": "BU Sinistres Vertical",
                            "slug": "bu-vertical-claims",
                            "level": "BU",
                            "parentId": "scope-global",
                        },
                        {
                            "id": "team-vertical-rts",
                            "name": "Équipe RTS Vertical",
                            "slug": "team-vertical-rts",
                            "level": "TEAM",
                            "parentId": "bu-vertical-claims",
                        },
                    ],
                    "rbac_grants": [{"id": "g-vert-1", "role": "TEAM_LEAD", "scope": "GLOBAL"}],
                    "llm_tiers": [
                        {
                            "tier": "medium",
                            "primaryModel": "openai/gpt-4o-vertical",
                            "modelFamily": "openai",
                        }
                    ],
                    "workspaces": [
                        {
                            "workspaceId": "ws-vertical-alpha",
                            "name": "Espace Sinistres Vertical",
                            "slug": "ws-vertical-alpha",
                            "visibilityMode": "STANDARD",
                            "lifecyclePhase": "RUN",
                            "ownerOrgUnitId": "team-vertical-rts",
                        }
                    ],
                    "datasources": [{"id": "ds-v1", "uri": "git://claims/vertical"}],
                    "packs": [{"packKey": "orcia-pack-sdlc"}],
                    "workflows": [],
                    "runs": [],
                    "catalog_items": [],
                    "ontology_concepts": [],
                    "audit_events": [],
                },
            )
            assert put_res.status_code == 200, put_res.text
            assert len(put_res.json()["workspaces"]) == 1

            get_res = await client.get(
                "/api/v1/bootstrap/platform-setup-state",
                params={"persona_key": "karim"},
            )
            assert get_res.status_code == 200, get_res.text
            assert get_res.json()["org_units"][0]["slug"] == "bu-vertical-claims"
            assert get_res.json()["org_units"][1]["slug"] == "team-vertical-rts"
            assert get_res.json()["workspaces"][0]["ownerOrgUnitName"] == "Équipe RTS Vertical"

        async with engine.connect() as conn:
            settings_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM platform_settings "
                        "WHERE key = 'platform_setup_state_v1'"
                    )
                )
            ).scalar_one()
            org_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM org_units "
                        "WHERE slug IN ('bu-vertical-claims', 'team-vertical-rts')"
                    )
                )
            ).scalar_one()
            ws_count = (
                await conn.execute(
                    sa.text("SELECT count(*) FROM workspaces WHERE slug = 'ws-vertical-alpha'")
                )
            ).scalar_one()
            llm_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM llm_model_endpoints "
                        "WHERE model_name = 'openai/gpt-4o-vertical'"
                    )
                )
            ).scalar_one()
        assert settings_count == 1
        assert org_count == 2
        assert ws_count == 1
        assert llm_count == 1

        # Verify symmetric reconciliation when JSONB org_units/workspaces are empty
        async with engine.begin() as conn:
            await conn.execute(
                sa.text("DELETE FROM platform_settings WHERE key = 'platform_setup_state_v1'")
            )
        async with app_client_factory() as client:
            reconciled_res = await client.get(
                "/api/v1/bootstrap/platform-setup-state",
                params={"persona_key": "karim"},
            )
            assert reconciled_res.status_code == 200
            reconciled_body = reconciled_res.json()
            reconciled_slugs = [u["slug"] for u in reconciled_body["org_units"]]
            assert "bu-vertical-claims" in reconciled_slugs
            assert "team-vertical-rts" in reconciled_slugs
            assert len(reconciled_body["workspaces"]) == 1
            assert reconciled_body["workspaces"][0]["ownerOrgUnitName"] == "Équipe RTS Vertical"

            # Verify relational purge on deletion (no ghost workspace or org_unit)
            purge_res = await client.put(
                "/api/v1/bootstrap/platform-setup-state",
                params={"persona_key": "karim"},
                json={
                    "org_units": [
                        {
                            "id": "bu-vertical-claims",
                            "name": "BU Sinistres Vertical",
                            "slug": "bu-vertical-claims",
                            "level": "BU",
                        }
                    ],
                    "rbac_grants": [],
                    "llm_tiers": [],
                    "workspaces": [],
                    "datasources": [],
                    "packs": [],
                    "workflows": [],
                    "runs": [],
                    "catalog_items": [],
                    "ontology_concepts": [],
                    "audit_events": [],
                },
            )
            assert purge_res.status_code == 200
            after_purge_get = await client.get(
                "/api/v1/bootstrap/platform-setup-state",
                params={"persona_key": "karim"},
            )
            assert after_purge_get.status_code == 200
            assert len(after_purge_get.json()["org_units"]) == 1
            assert after_purge_get.json()["workspaces"] == []
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_skill_creation_and_progressive_llm_http_persist_in_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    """Verify `POST /api/v1/agents-and-skills/skills` & `progressive-llm` persist in PG18."""
    skill_name = "Skill Vertical HTTP PG18"
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with app_client_factory() as client:
            skill_res = await client.post(
                "/api/v1/agents-and-skills/skills?persona_key=marc",
                json={
                    "name": skill_name,
                    "objective": "Outil de vérification SQL verticale.",
                    "instructions": "Exécuter la requête de vérification et synthétiser.",
                    "input_parameters": ["ticket_id"],
                },
            )
            assert skill_res.status_code == 200, skill_res.text

            llm_res = await client.post(
                "/api/v1/bootstrap/welcome-setup/progressive-llm?persona_key=karim",
                json={
                    "endpoint_key": "tier-vertical-fast",
                    "provider_slug": "anthropic",
                    "model_family": "anthropic",
                    "model_name": "claude-3-7-sonnet-vertical",
                    "endpoint_uri": "https://llm.vertical.internal/v1",
                },
            )
            assert llm_res.status_code == 200, llm_res.text

        async with engine.connect() as conn:
            skill_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM catalog_items WHERE catalog_items::text ILIKE :n"
                    ),
                    {"n": f"%{skill_name}%"},
                )
            ).scalar_one()
            ep_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM llm_model_endpoints "
                        "WHERE endpoint_key = 'tier-vertical-fast'"
                    )
                )
            ).scalar_one()
        assert skill_count >= 1
        assert ep_count == 1
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_pack_builder_and_help_hot_attach_http_persist_in_pg18_catalog_and_outbox(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    app_client_factory: Callable[[], AsyncClient],
) -> None:
    """Verify Epics 11.4 & 11.5 HTTP routes persist `BUSINESS_PACK` and `HELP_ARTICLE` in PG18."""
    starlark_rule = (
        "def evaluate(ctx):\n"
        '    data = orcia_sys.input("CheckPayload")\n'
        "    orcia_sys.assert_rule(\n"
        '        rule_id="NORM-VERT-01",\n'
        '        condition=(data.get("ok", False) == True),\n'
        '        message="Champ ok requis.",\n'
        '        evidence_ref="ok"\n'
        "    )\n"
    )
    engine = create_async_engine(isolated_worker_pg18_env.async_database_url)
    try:
        async with app_client_factory() as client:
            # Exercise Epics 9, 10 & 11 HTTP routes first (creates root org_unit `orcia-root`)
            pref_res = await client.patch(
                "/api/v1/users/me/preferences?persona_key=marc",
                json={"theme": "dark", "locale": "fr"},
            )
            assert pref_res.status_code == 200

            ws_res = await client.post(
                "/api/v1/workspaces?persona_key=marc",
                json={
                    "name": "Espace Vertical Folders",
                    "slug": "ws-vertical-alpha",
                    "visibility_mode": "STANDARD",
                    "lifecycle_phase": "BUILD",
                },
            )
            assert ws_res.status_code == 201, ws_res.text
            ws_alpha_id = ws_res.json()["id"]

            gov_res = await client.put(
                "/api/v1/assistant/governance/mode-a/user?persona_key=marc",
                json={
                    "workspace_id": ws_alpha_id,
                    "response_tone": "SYNTHETIC",
                    "favorite_format": "BULLETS_SUMMARY",
                    "default_hat": "TECH_LEAD",
                    "personal_instructions": "Toujours citer les preuves.",
                },
            )
            assert gov_res.status_code == 200, gov_res.text

            folder_res = await client.post(
                "/api/v1/assistant/folders?persona_key=marc",
                json={
                    "workspace_id": ws_alpha_id,
                    "title": "Dossier Vertical HTTP",
                    "pinned_notes_markdown": "# Notes verticales",
                    "working_attachments_uris": [],
                    "consolidated_summary": "Résumé initial",
                    "evidence_tags": ["S1"],
                    "has_restricted_sources": False,
                },
            )
            assert folder_res.status_code == 200

            pack_res = await client.post(
                "/api/v1/pack-builder/processes/create-pack",
                json={
                    "pack_slug": "vertical-qa",
                    "title": "Pack QA Vertical PG18",
                    "version": "1.0.0",
                    "domain_name": "QA_VERTICAL",
                    "human_anchor_intent": (
                        "Vérifier de bout en bout la persistance PostgreSQL 18 depuis FastAPI."
                    ),
                    "dna_seeds": [
                        {
                            "directive_code": "DIR-VERT-01",
                            "directive_title": "Directive Qualité Verticale",
                            "norm_code": "NORM-VERT-01",
                            "norm_title": "Norme de contrôle obligatoire",
                            "mechanism_code": "MECH-VERT-01",
                            "rule_id": "NORM-VERT-01",
                            "starlark_source": starlark_rule,
                            "passing_test_payload": {"ok": True},
                            "failing_test_payload": {"ok": False},
                        }
                    ],
                    "human_profiles": ["QA Lead"],
                    "agents": ["@Agent-QA"],
                    "workflows": ["qa/verify-vertical"],
                    "actor_role": "ARCHITECT",
                    "actor_id": "karim-qa",
                },
            )
            assert pack_res.status_code == 201, pack_res.text

            help_res = await client.post(
                "/api/v1/pack-builder/processes/generate-and-attach-help",
                json={
                    "article_id": "help.vertical.cockpit",
                    "article_slug": "vertical-cockpit",
                    "version": "1.0.0",
                    "pack_slug": "vertical-qa",
                    "title_fr": "Aide Verticale Cockpit",
                    "title_en": "Vertical Cockpit Help",
                    "bound_routes": ["/cockpit"],
                    "roles_allowed": ["CONTRIBUTOR", "ARCHITECT"],
                    "glossary_terms": ["RunLock"],
                    "related_workflows": ["qa/verify-vertical"],
                    "purpose_fr": "Valider l'attachement à chaud dans PostgreSQL 18.",
                    "purpose_en": "Validate hot attachment in PostgreSQL 18.",
                    "steps_fr": ["Ouvrir le Cockpit", "Vérifier la fiche"],
                    "steps_en": ["Open Cockpit", "Verify card"],
                    "faq_fr": ["Est-ce persisté en base ?"],
                    "faq_en": ["Is it persisted in DB?"],
                    "ui_component_name": "StreamlinedCockpitView",
                    "trigger_regime": "STAGED_HUMAN_REVIEW",
                    "known_glossary_terms": ["RunLock"],
                    "actor_role": "ARCHITECT",
                },
            )
            assert help_res.status_code == 201, help_res.text

        async with engine.connect() as conn:
            pack_row = (
                await conn.execute(
                    sa.text(
                        "SELECT item_type, version FROM catalog_items "
                        "WHERE resource_id = 'pack-vertical-qa'"
                    )
                )
            ).first()
            help_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM catalog_items "
                        "WHERE resource_id IN ("
                        "'help.vertical.cockpit-fr', 'help.vertical.cockpit-en'"
                        ") AND item_type = 'HELP_ARTICLE'"
                    )
                )
            ).scalar_one()
            outbox_count = (
                await conn.execute(
                    sa.text(
                        "SELECT count(*) FROM domain_events_outbox "
                        "WHERE aggregate_id = 'orcia://packs/orcia-pack-vertical-qa'"
                    )
                )
            ).scalar_one()
        assert pack_row is not None
        assert pack_row[0] == "BUSINESS_PACK"
        assert pack_row[1] == "1.0.0"
        assert help_count == 2
        assert outbox_count >= 1
    finally:
        await engine.dispose()

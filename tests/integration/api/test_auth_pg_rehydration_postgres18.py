"""Integration test for PostgreSQL 18 auth rehydration after RAM miss (`uvicorn --reload`).

Proves that:
1. When `AuthAndOrganizationService` RAM cache is wiped (simulating a server restart),
   valid sessions are seamlessly rehydrated from PostgreSQL 18.
2. `GET /api/v1/auth/session` (with refresh cookie) recovers active session (HTTP 200).
3. `GET /api/v1/org-units` and `GET /api/v1/settings/authentication` succeed with HTTP 200.
4. Deactivated users in PostgreSQL are rejected upon reload attempt.
"""

from __future__ import annotations

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_core.permissions import AuthAndOrganizationService

JWT_SECRET = "orcia-test-jwt-secret-rehydration-2026"  # pragma: allowlist secret
VAULT_KEY = "orcia-test-vault-secret-rehydration-2026"  # pragma: allowlist secret


def _build_app(database_url: str, monkeypatch: pytest.MonkeyPatch) -> FastAPI:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", JWT_SECRET)
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", VAULT_KEY)
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.delenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", raising=False)
    monkeypatch.delenv("ORCIA_SEED_TEST_PERSONAS", raising=False)
    monkeypatch.delenv("ORCIA_E2E_SEED_FIXTURES", raising=False)
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)

    from orcia_api.dependencies.core_and_lifespan import initialize_app_services
    from orcia_api.main import create_app

    app = create_app()
    initialize_app_services(app)
    return app


@pytest.mark.asyncio
async def test_auth_rehydration_after_uvicorn_reload_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = isolated_worker_pg18_env.async_database_url
    app = _build_app(database_url, monkeypatch)

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://testserver",
        cookies={},
    ) as client:
        # 1. Initialize First Admin
        admin_email = "karim.admin@orcia.io"
        admin_pw = "OrciaAdmin!2026"  # pragma: allowlist secret
        init_res = await client.post(
            "/api/v1/bootstrap/welcome-setup/first-admin",
            json={
                "email": admin_email,
                "password": admin_pw,
                "display_name": "Karim Tech Lead",
            },
        )
        assert init_res.status_code == 200
        admin_id = init_res.json()["user_id"]
        assert admin_id

        # 2. Login to acquire Bearer JWT and Refresh Cookie
        login_res = await client.post(
            "/api/v1/auth/login/local",
            json={"email": admin_email, "password": admin_pw},
        )
        assert login_res.status_code == 200
        tokens = login_res.json()
        access_token = tokens["access_token"]
        bearer_header = {"Authorization": f"Bearer {access_token}"}
        refresh_cookie = client.cookies.get("orcia_refresh_token")
        assert refresh_cookie is not None

        # 3. Verify user is in memory
        auth_svc = app.state.auth_service
        assert isinstance(auth_svc, AuthAndOrganizationService)
        assert auth_svc.has_user_in_memory(admin_id) is True

        # =====================================================================
        # SIMULATE uvicorn --reload: Fresh Composition Root app (empty RAM)
        # =====================================================================
        app2 = _build_app(database_url, monkeypatch)
        assert app2.state.auth_service.has_user_in_memory(admin_id) is False

        async with AsyncClient(
            transport=ASGITransport(app=app2),
            base_url="http://testserver",
            cookies=client.cookies,
        ) as client2:
            # 4. GET /api/v1/auth/session with refresh cookie -> must rehydrate and return HTTP 200
            session_res = await client2.get("/api/v1/auth/session")
            assert session_res.status_code == 200
            session_body = session_res.json()
            assert session_body["authenticated"] is True
            assert session_body["session"] is not None
            assert session_body["session"]["email"] == admin_email
            assert session_body["session"]["platform_role"] == "PLATFORM_ADMIN"
            assert app2.state.auth_service.has_user_in_memory(admin_id) is True

        # =====================================================================
        # SIMULATE uvicorn --reload AGAIN before Bearer requests
        # =====================================================================
        app3 = _build_app(database_url, monkeypatch)
        assert app3.state.auth_service.has_user_in_memory(admin_id) is False

        async with AsyncClient(
            transport=ASGITransport(app=app3),
            base_url="http://testserver",
            cookies=client.cookies,
        ) as client3:
            # 5. GET /api/v1/org-units with Bearer token -> middleware must rehydrate from PG (200)
            orgs_res = await client3.get("/api/v1/org-units", headers=bearer_header)
            assert orgs_res.status_code == 200
            assert app3.state.auth_service.has_user_in_memory(admin_id) is True

        # =====================================================================
        # SIMULATE uvicorn --reload AGAIN before settings request
        # =====================================================================
        app4 = _build_app(database_url, monkeypatch)
        assert app4.state.auth_service.has_user_in_memory(admin_id) is False

        async with AsyncClient(
            transport=ASGITransport(app=app4),
            base_url="http://testserver",
            cookies=client.cookies,
        ) as client4:
            # 6. GET /api/v1/settings/authentication with Bearer token -> HTTP 200
            settings_res = await client4.get(
                "/api/v1/settings/authentication",
                headers=bearer_header,
            )
            assert settings_res.status_code == 200
            settings_body = settings_res.json()
            assert settings_body["auth_mode"] == "LOCAL"
            assert settings_body["boot_epoch"]
            assert app4.state.auth_service.has_user_in_memory(admin_id) is True

            # 7. GET /api/v1/auth/me with PG hydration -> HTTP 200
            me_res = await client4.get("/api/v1/auth/me", headers=bearer_header)
            assert me_res.status_code == 200
            assert me_res.json()["email"] == admin_email

        # =====================================================================
        # SIMULATE uvicorn --reload AGAIN before POST /refresh & /change-password
        # =====================================================================
        app_refresh = _build_app(database_url, monkeypatch)
        assert app_refresh.state.auth_service.has_user_in_memory(admin_id) is False
        async with AsyncClient(
            transport=ASGITransport(app=app_refresh),
            base_url="http://testserver",
            cookies=client.cookies,
        ) as client_ref:
            ref_res = await client_ref.post("/api/v1/auth/refresh")
            assert ref_res.status_code == 200
            ref_body = ref_res.json()
            assert ref_body["email"] == admin_email
            assert app_refresh.state.auth_service.has_user_in_memory(admin_id) is True

            new_pw = "OrciaAdmin!2026Rotated"  # pragma: allowlist secret
            cp_res = await client_ref.post(
                "/api/v1/auth/change-password",
                headers={"Authorization": f"Bearer {ref_body['access_token']}"},
                json={"current_password": admin_pw, "new_password": new_pw},
            )
            assert cp_res.status_code == 200
            assert cp_res.json()["must_change_password"] is False

            # Exercise IAM account creation & temp password reset against PG18
            ref_hdr = {"Authorization": f"Bearer {ref_body['access_token']}"}
            iam_create = await client_ref.post(
                "/api/v1/settings/iam/accounts",
                headers=ref_hdr,
                json={
                    "principal_id": "pg.reset.user@orcia.io",
                    "display_name": "PG Reset User",
                    "email": "pg.reset.user@orcia.io",
                    "account_kind": "HUMAN",
                    "roles": ["CONTRIBUTOR"],
                },
            )
            assert iam_create.status_code == 200
            created_id = iam_create.json()["id"]
            iam_reset = await client_ref.post(
                f"/api/v1/settings/iam/accounts/{created_id}/temporary-password",
                headers=ref_hdr,
            )
            assert iam_reset.status_code == 200
            assert len(iam_reset.json()["temporary_password"]) == 12

        # =====================================================================
        # DEACTIVATED USER TEST: user is marked inactive in PG
        # =====================================================================
        engine = create_async_engine(database_url)
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text("UPDATE users SET is_active = FALSE WHERE id = :uid"),
                    {"uid": admin_id},
                )
        finally:
            await engine.dispose()

        # Fresh Composition Root app (empty RAM)
        app5 = _build_app(database_url, monkeypatch)
        assert app5.state.auth_service.has_user_in_memory(admin_id) is False

        async with AsyncClient(
            transport=ASGITransport(app=app5),
            base_url="http://testserver",
            cookies=client.cookies,
        ) as client5:
            # Session bootstrap must fail gracefully (authenticated: False, clears cookie)
            deact_session = await client5.get("/api/v1/auth/session")
            assert deact_session.status_code == 200
            assert deact_session.json()["authenticated"] is False
            assert deact_session.json()["session"] is None
            assert "Max-Age=0" in deact_session.headers.get("set-cookie", "")

        # Fresh Composition Root app again for Bearer check
        app6 = _build_app(database_url, monkeypatch)
        async with AsyncClient(
            transport=ASGITransport(app=app6),
            base_url="http://testserver",
        ) as client6:
            deact_orgs = await client6.get("/api/v1/org-units", headers=bearer_header)
            assert deact_orgs.status_code in (401, 403, 404)

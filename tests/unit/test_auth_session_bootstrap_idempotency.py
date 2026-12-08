"""Unit tests for idempotent `GET /api/v1/auth/session` bootstrap vs strict `POST /refresh`."""

from __future__ import annotations

import asyncio

import httpx
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from orcia_core.permissions import DEFAULT_TOTP_SECRET_KARIM, TotpManager


def _login_karim(client: TestClient) -> str:
    totp_code = TotpManager.generate_code(DEFAULT_TOTP_SECRET_KARIM)
    login = client.post(
        "/api/v1/auth/login/local",
        json={
            "email": "karim.admin@orcia.io",
            "password": "OrciaAdmin!2026",  # pragma: allowlist secret
            "totp_code": totp_code,
        },
    )
    assert login.status_code == 200
    refresh_cookie = login.cookies.get("orcia_refresh_token")
    assert refresh_cookie is not None
    return str(refresh_cookie)


@pytest.mark.asyncio
async def test_concurrent_session_bootstrap_calls_preserve_refresh_cookie(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Concurrent `GET /api/v1/auth/session` requests must never revoke each other."""
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    app = seeded_test_app
    totp_code = TotpManager.generate_code(DEFAULT_TOTP_SECRET_KARIM)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as async_client:
        login = await async_client.post(
            "/api/v1/auth/login/local",
            json={
                "email": "karim.admin@orcia.io",
                "password": "OrciaAdmin!2026",  # pragma: allowlist secret
                "totp_code": totp_code,
            },
        )
        assert login.status_code == 200
        raw_refresh = login.cookies.get("orcia_refresh_token")
        assert raw_refresh is not None

        res1, res2 = await asyncio.gather(
            async_client.get("/api/v1/auth/session", headers={"X-Refresh-Token": raw_refresh}),
            async_client.get("/api/v1/auth/session", headers={"X-Refresh-Token": raw_refresh}),
        )

    assert res1.status_code == 200
    assert res2.status_code == 200
    body1 = res1.json()
    body2 = res2.json()
    assert body1["authenticated"] is True
    assert body2["authenticated"] is True
    assert body1["session"]["access_token"]
    assert body2["session"]["access_token"]
    assert "Max-Age=0" not in res1.headers.get("set-cookie", "")
    assert "Max-Age=0" not in res2.headers.get("set-cookie", "")


def test_session_bootstrap_rejects_revoked_refresh_after_refresh_rotation_or_logout(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Strict `POST /refresh` rotation and `POST /logout` revoke the token for `GET /session`."""
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    app = seeded_test_app
    client = TestClient(app)
    first_refresh = _login_karim(client)

    rotated = client.post("/api/v1/auth/refresh", headers={"X-Refresh-Token": first_refresh})
    assert rotated.status_code == 200
    second_refresh = rotated.cookies.get("orcia_refresh_token")
    assert second_refresh is not None
    assert second_refresh != first_refresh

    stale_session = client.get("/api/v1/auth/session", headers={"X-Refresh-Token": first_refresh})
    assert stale_session.status_code == 200
    assert stale_session.json()["authenticated"] is False
    assert stale_session.json()["session"] is None
    assert "Max-Age=0" in stale_session.headers.get("set-cookie", "")

    valid_session = client.get("/api/v1/auth/session", headers={"X-Refresh-Token": second_refresh})
    assert valid_session.status_code == 200
    assert valid_session.json()["authenticated"] is True

    logout_res = client.post("/api/v1/auth/logout", headers={"X-Refresh-Token": second_refresh})
    assert logout_res.status_code == 200

    post_logout_session = client.get(
        "/api/v1/auth/session", headers={"X-Refresh-Token": second_refresh}
    )
    assert post_logout_session.status_code == 200
    assert post_logout_session.json()["authenticated"] is False
    assert "Max-Age=0" in post_logout_session.headers.get("set-cookie", "")


def test_session_routes_anonymous_and_invalid_token_branches(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Cover anonymous `/session`, invalid tokens, `/me`, and `/change-password`."""
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    client = TestClient(seeded_test_app)

    # 1. Anonymous GET /session -> authenticated=False
    anon = client.get("/api/v1/auth/session")
    assert anon.status_code == 200
    assert anon.json()["authenticated"] is False
    assert anon.json()["session"] is None

    # 2. Missing refresh token on POST /refresh -> 401
    no_ref = client.post("/api/v1/auth/refresh")
    assert no_ref.status_code == 401

    # 3. Missing tokens on POST /logout -> 401
    no_tok_logout = client.post("/api/v1/auth/logout")
    assert no_tok_logout.status_code == 401

    # 4. Both refresh and bearer tokens invalid on POST /logout -> 401
    bad_logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": "Bearer bad.access.jwt", "X-Refresh-Token": "bad.refresh.jwt"},
    )
    assert bad_logout.status_code == 401

    # 5. Valid refresh + invalid bearer -> revokes refresh and returns 200
    ref1 = _login_karim(client)
    partial_logout = client.post(
        "/api/v1/auth/logout",
        headers={"Authorization": "Bearer bad.access.jwt", "X-Refresh-Token": ref1},
    )
    assert partial_logout.status_code == 200
    assert partial_logout.json()["revoked"] is True

    # 6. GET /me & POST /change-password in RAM mode
    ref2 = _login_karim(client)
    sess = client.get("/api/v1/auth/session", headers={"X-Refresh-Token": ref2}).json()
    access_tok = sess["session"]["access_token"]
    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_tok}"})
    assert me_res.status_code == 200
    assert me_res.json()["email"] == "karim.admin@orcia.io"

    pw_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_tok}"},
        json={
            "current_password": "OrciaAdmin!2026",  # pragma: allowlist secret
            "new_password": "OrciaAdmin!2026Updated",  # pragma: allowlist secret
        },
    )
    assert pw_res.status_code == 200
    assert pw_res.json()["must_change_password"] is False

    restore_res = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {access_tok}"},
        json={
            "current_password": "OrciaAdmin!2026Updated",  # pragma: allowlist secret
            "new_password": "OrciaAdmin!2026",  # pragma: allowlist secret
        },
    )
    assert restore_res.status_code == 200


@pytest.mark.asyncio
async def test_session_routes_pg_fallback_and_not_found_branches(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> None:
    """Cover `_pg_enabled()` exception fallback and `ResourceNotFoundError` propagation."""
    from orcia_core.permissions.errors import ResourceNotFoundError

    client = TestClient(seeded_test_app)
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    ref = _login_karim(client)

    monkeypatch.setattr("orcia_api.routers._auth_session_routes._pg_enabled", lambda: True)
    monkeypatch.setattr(
        "orcia_api.routers._auth_session_routes.get_or_create_shared_db_engine",
        lambda _req: (_ for _ in ()).throw(RuntimeError("pg unavailable")),
    )
    # _bootstrap_session_and_hydrate & _rotate_refresh_and_hydrate & /me degrade gracefully
    sess = client.get("/api/v1/auth/session", headers={"X-Refresh-Token": ref})
    assert sess.status_code == 200
    assert sess.json()["authenticated"] is True
    access_tok = sess.json()["session"]["access_token"]

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {access_tok}"})
    assert me_res.status_code == 200

    # Force RAM miss on a separate ephemeral user to hit pre-hydration exception branches
    auth_svc = seeded_test_app.state.auth_service
    ephemeral_pair = auth_svc.jwt_manager.issue_token_pair(
        user_id="0192c4e0-0000-7000-8000-000000009999",
        email="ephemeral@orcia.io",
        role="CONTRIBUTOR",
        org_unit_id="0192c4e0-0000-7000-8000-000000000101",
        archetype="CORE_ENGINEER",
        auth_mode="LOCAL",
    )
    sess_miss = client.get(
        "/api/v1/auth/session", headers={"X-Refresh-Token": ephemeral_pair.refresh_token}
    )
    assert sess_miss.status_code == 200
    assert sess_miss.json()["authenticated"] is False

    rot_miss = client.post(
        "/api/v1/auth/refresh", headers={"X-Refresh-Token": ephemeral_pair.refresh_token}
    )
    assert rot_miss.status_code == 404

    # Test ResourceNotFoundError propagation from hydrate_user_identity_from_pg
    ref3 = _login_karim(client)
    monkeypatch.setattr(
        "orcia_api.routers._auth_session_routes.get_or_create_shared_db_engine",
        lambda _req: object(),
    )

    async def _raise_not_found(*_a: object, **_kw: object) -> object:
        raise ResourceNotFoundError(instance="/api/v1/auth/session")

    monkeypatch.setattr(
        "orcia_api.routers._auth_session_routes.hydrate_user_identity_from_pg",
        _raise_not_found,
    )
    sess_404 = client.get("/api/v1/auth/session", headers={"X-Refresh-Token": ref3})
    assert sess_404.status_code == 200
    assert sess_404.json()["authenticated"] is False
    rot_404 = client.post("/api/v1/auth/refresh", headers={"X-Refresh-Token": ref3})
    assert rot_404.status_code == 404

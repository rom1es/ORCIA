"""Vertical HTTP -> PostgreSQL 18 tests for Exclusive Auth Policy, 2FA, & Isolation."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import httpx
import jwt
import pytest
import sqlalchemy as sa
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI, Request
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.routers._auth_pg_helpers import (
    authenticate_via_postgres18,
    hydrate_user_identity_from_pg,
    rehydrate_user_from_pg_by_id,
    sync_auth_service_user_by_email_from_pg,
)
from orcia_api.routers._iam_accounts_pg_cleanup import (
    cleanup_or_disable_linked_user_on_postgres18,
)
from orcia_core.bootstrap import load_auth_candidate_by_oidc_from_postgres18
from orcia_core.bootstrap._internal.smtp_otp_delivery import InMemoryOtpEmailSink
from orcia_core.permissions import TotpManager
from orcia_core.permissions.errors import InvalidCredentialsError, ResourceNotFoundError
from orcia_kernel.ids import new_uuid7_str

REPO_ROOT = Path(__file__).resolve().parents[3]


def _build_real_runtime_app(
    database_url: str,
    monkeypatch: pytest.MonkeyPatch,
    *,
    sink: InMemoryOtpEmailSink | None = None,
) -> FastAPI:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-test-jwt-secret-key-1234")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-test-vault-secret-key-1234")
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
    if sink is not None:
        app.state.otp_email_sink = sink
    return app


@pytest.mark.asyncio
async def test_exclusive_auth_modes_2fa_and_runtime_isolation_postgres18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    database_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(database_url)
    try:
        async with engine.begin() as conn:
            await conn.execute(sa.text("DELETE FROM auth_login_challenges"))
            await conn.execute(sa.text("DELETE FROM role_permission_grants"))
            await conn.execute(sa.text("DELETE FROM iam_accounts"))
            await conn.execute(sa.text("DELETE FROM enterprise_connectors"))
            await conn.execute(sa.text("DELETE FROM users"))

        sink = InMemoryOtpEmailSink()
        app = _build_real_runtime_app(database_url, monkeypatch, sink=sink)
        # Zero mock personas (e.g. marc) loaded outside pytest demo seed
        assert app.state.auth_service.list_personas() == ()

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Create Day-0 Platform Admin in PG18 and verify default public-config (LOCAL / NONE)
            first_res = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "display_name": "Claire Admin",
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert first_res.status_code == 200, first_res.text
            bearer = {"Authorization": f"Bearer {first_res.json()['access_token']}"}

            pub_res = await client.get("/api/v1/auth/public-config")
            assert pub_res.status_code == 200
            pub = pub_res.json()
            assert pub["auth_mode"] == "LOCAL"
            assert pub["two_factor_mode"] == "NONE"
            initial_epoch = pub["boot_epoch"]

            # Hardcoded Marc persona login does not exist in real runtime
            marc_res = await client.post(
                "/api/v1/auth/login/oidc",
                json={"oidc_subject": "oidc|marc-lead"},
            )
            assert marc_res.status_code in (401, 403, 404)

            # 1b. Direct PG18 LOCAL + NONE login + invalid credential guards + PG helpers
            bad_pw = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "WrongPassword!123",  # pragma: allowlist secret
                },
            )
            assert bad_pw.status_code == 401
            unknown_pw = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "nobody@orcia.local",
                    "password": "WrongPassword!123",  # pragma: allowlist secret
                },
            )
            assert unknown_pw.status_code == 401
            none_login = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert none_login.status_code == 200
            assert len(none_login.json()["access_token"]) > 10

            pg_user, pg_tokens = await authenticate_via_postgres18(
                engine, "admin@orcia.local", "PasswordAdmin123!", app.state.auth_service
            )
            assert len(pg_tokens.access_token) > 10
            with pytest.raises(InvalidCredentialsError):
                await authenticate_via_postgres18(
                    engine, "admin@orcia.local", "BadPw!", app.state.auth_service
                )
            with pytest.raises(InvalidCredentialsError):
                await authenticate_via_postgres18(
                    engine, "missing@orcia.local", "BadPw!", app.state.auth_service
                )
            rehydrated = await rehydrate_user_from_pg_by_id(
                engine, app.state.auth_service, pg_user.id
            )
            assert rehydrated is not None and rehydrated.email == "admin@orcia.local"
            assert (
                await rehydrate_user_from_pg_by_id(engine, app.state.auth_service, new_uuid7_str())
                is None
            )
            fake_req = Request(
                {"type": "http", "method": "GET", "path": "/", "headers": [], "app": app}
            )
            await sync_auth_service_user_by_email_from_pg(
                fake_req, app.state.auth_service, "admin@orcia.local"
            )
            hydrated = await hydrate_user_identity_from_pg(engine, pg_user, app.state.auth_service)
            assert hydrated.email == "admin@orcia.local"

            # 2. Enabling EMAIL_OTP without active SMTP_MAIL connector is rejected (422)
            no_smtp_res = await client.put(
                "/api/v1/settings/authentication",
                headers=bearer,
                json={"auth_mode": "LOCAL", "two_factor_mode": "EMAIL_OTP"},
            )
            assert no_smtp_res.status_code == 422
            assert no_smtp_res.json()["error_code"] == "ERR_AUTH_SMTP_CONNECTOR_REQUIRED"

            # 3. Register active SMTP_MAIL connector then persist LOCAL + EMAIL_OTP in PG18
            smtp_res = await client.post(
                "/api/v1/settings/connectors",
                headers=bearer,
                json={
                    "connector_kind": "SMTP_MAIL",
                    "name": "SMTP Corporate",
                    "base_url": "smtp://mail.internal:587",
                    "auth_mode": "SERVICE_SECRET",
                    "admin_secret_value": (  # pragma: allowlist secret
                        "mailer@orcia.local:smtp-secret"  # pragma: allowlist secret
                    ),
                    "enabled": True,
                },
            )
            assert smtp_res.status_code == 201, smtp_res.text

            otp_cfg_res = await client.put(
                "/api/v1/settings/authentication",
                headers=bearer,
                json={"auth_mode": "LOCAL", "two_factor_mode": "EMAIL_OTP"},
            )
            assert otp_cfg_res.status_code == 200, otp_cfg_res.text
            assert otp_cfg_res.json()["two_factor_mode"] == "EMAIL_OTP"
            assert otp_cfg_res.json()["smtp_connector_configured"] is True

            async with engine.connect() as conn:
                row = (
                    (
                        await conn.execute(
                            sa.text(
                                "SELECT auth_mode, two_factor_mode FROM platform_auth_settings "
                                "WHERE singleton_key = 'GLOBAL'"
                            )
                        )
                    )
                    .mappings()
                    .first()
                )
                assert row is not None and dict(row) == {
                    "auth_mode": "LOCAL",
                    "two_factor_mode": "EMAIL_OTP",
                }

            # 4. 2-step EMAIL_OTP login + resend + replay protection in PG18
            step1_email = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert step1_email.status_code == 200, step1_email.text
            s1 = step1_email.json()
            assert s1["requires_two_factor"] is True
            assert s1["challenge_kind"] == "EMAIL_OTP"
            assert s1["access_token"] == ""
            chal_token = s1["challenge_token"]
            assert len(sink.messages) >= 1

            # Resend EMAIL_OTP in English & verify wrong attempt increments count before success
            resend_res = await client.post(
                "/api/v1/auth/login/resend-2fa",
                headers={"Accept-Language": "en"},
                json={"challenge_token": chal_token},
            )
            assert resend_res.status_code == 200, resend_res.text
            assert resend_res.json()["sent"] is True
            otp_code = sink.messages[-1].otp_code
            assert len(otp_code) == 6

            bad_otp = await client.post(
                "/api/v1/auth/login/verify-2fa",
                json={"challenge_token": chal_token, "code": "000000"},
            )
            assert bad_otp.status_code == 401
            assert bad_otp.json()["error_code"] == "ERR_AUTH_MFA_INVALID"

            verify_res = await client.post(
                "/api/v1/auth/login/verify-2fa",
                json={"challenge_token": chal_token, "code": otp_code},
            )
            assert verify_res.status_code == 200, verify_res.text
            assert verify_res.json()["requires_two_factor"] is False
            assert len(verify_res.json()["access_token"]) > 10

            # Replay & resend on consumed challenge rejected + consumed_at stamped in PG18
            replay_res = await client.post(
                "/api/v1/auth/login/verify-2fa",
                json={"challenge_token": chal_token, "code": otp_code},
            )
            assert replay_res.status_code == 401
            assert replay_res.json()["error_code"] == "ERR_AUTH_CHALLENGE_INVALID"
            consumed_resend = await client.post(
                "/api/v1/auth/login/resend-2fa",
                json={"challenge_token": chal_token},
            )
            assert consumed_resend.status_code == 401

            async with engine.connect() as conn:
                consumed = await conn.scalar(
                    sa.text(
                        "SELECT consumed_at FROM auth_login_challenges "
                        "WHERE challenge_kind = 'EMAIL_OTP' ORDER BY created_at DESC LIMIT 1"
                    )
                )
                assert consumed is not None

            # Max-attempts lockout on EMAIL_OTP challenge
            lock_step1 = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            lock_tok = lock_step1.json()["challenge_token"]
            for attempt_idx in range(5):
                wrong = await client.post(
                    "/api/v1/auth/login/verify-2fa",
                    json={"challenge_token": lock_tok, "code": "999999"},
                )
                assert wrong.status_code == 401
                expected_code = (
                    "ERR_AUTH_CHALLENGE_INVALID" if attempt_idx == 4 else "ERR_AUTH_MFA_INVALID"
                )
                assert wrong.json()["error_code"] == expected_code

            # 5. Switch to LOCAL + TOTP -> first login triggers TOTP_ENROLL, second triggers TOTP
            totp_cfg_res = await client.put(
                "/api/v1/settings/authentication",
                headers=bearer,
                json={"auth_mode": "LOCAL", "two_factor_mode": "TOTP"},
            )
            assert totp_cfg_res.status_code == 200, totp_cfg_res.text

            enroll_step1 = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert enroll_step1.status_code == 200
            enroll_data = enroll_step1.json()
            assert enroll_data["challenge_kind"] == "TOTP_ENROLL"
            assert enroll_data["totp_manual_key"] is not None
            prov_uri = enroll_data["totp_provisioning_uri"]
            secret_b32 = parse_qs(urlparse(prov_uri).query)["secret"][0]
            totp_code = TotpManager.generate_code(secret_b32)

            enroll_verify = await client.post(
                "/api/v1/auth/login/verify-2fa",
                json={"challenge_token": enroll_data["challenge_token"], "code": totp_code},
            )
            assert enroll_verify.status_code == 200, enroll_verify.text
            assert len(enroll_verify.json()["access_token"]) > 10

            async with engine.connect() as conn:
                totp_enabled = await conn.scalar(
                    sa.text("SELECT totp_enabled FROM users WHERE email = 'admin@orcia.local'")
                )
                assert totp_enabled is True

            second_totp = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert second_totp.status_code == 200
            assert second_totp.json()["challenge_kind"] == "TOTP"
            assert second_totp.json()["totp_provisioning_uri"] is None
            totp_chal = second_totp.json()["challenge_token"]

            # Step-2 TOTP verification (invalid then valid) + inline TOTP login (invalid then valid)
            assert (
                await client.post(
                    "/api/v1/auth/login/verify-2fa",
                    json={"challenge_token": totp_chal, "code": "000000"},
                )
            ).status_code == 401
            totp_ok = await client.post(
                "/api/v1/auth/login/verify-2fa",
                json={
                    "challenge_token": totp_chal,
                    "code": TotpManager.generate_code(secret_b32),
                },
            )
            assert totp_ok.status_code == 200, totp_ok.text

            inline_bad = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                    "totp_code": "000000",
                },
            )
            assert inline_bad.status_code == 401
            inline_ok = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                    "totp_code": TotpManager.generate_code(secret_b32),
                },
            )
            assert inline_ok.status_code == 200
            assert inline_ok.json()["requires_two_factor"] is False

            # 6. Switch to exclusive SSO -> secret hidden in HTTP & encrypted in PG18, local 403
            oidc_canary = "CANARY_OIDC_CLIENT_SECRET_987654"  # pragma: allowlist secret
            sso_cfg = await client.put(
                "/api/v1/settings/authentication",
                headers=bearer,
                json={
                    "auth_mode": "SSO",
                    "two_factor_mode": "NONE",
                    "oidc_issuer_url": "https://idp.example.com/realms/orcia",
                    "oidc_client_id": "orcia-prod",
                    "oidc_client_secret": oidc_canary,
                    "oidc_redirect_uri": "https://orcia.local/login",
                    "sso_button_label": "SSO Corporate",
                },
            )
            assert sso_cfg.status_code == 200, sso_cfg.text
            assert oidc_canary not in sso_cfg.text
            assert sso_cfg.json()["oidc_client_secret_configured"] is True

            async with engine.connect() as conn:
                pg_row = (
                    (
                        await conn.execute(
                            sa.text(
                                "SELECT auth_mode, oidc_client_secret_encrypted "
                                "FROM platform_auth_settings WHERE singleton_key = 'GLOBAL'"
                            )
                        )
                    )
                    .mappings()
                    .first()
                )
                assert pg_row is not None
                assert pg_row["auth_mode"] == "SSO"
                assert pg_row["oidc_client_secret_encrypted"] is not None
                assert oidc_canary not in pg_row["oidc_client_secret_encrypted"]

            blocked_local = await client.post(
                "/api/v1/auth/login/local",
                json={
                    "email": "admin@orcia.local",
                    "password": "PasswordAdmin123!",  # pragma: allowlist secret
                },
            )
            assert blocked_local.status_code == 403
            assert blocked_local.json()["error_code"] == "ERR_LOCAL_AUTH_DISABLED"

            # 6b. Real OIDC authorize + callback (RS256 JWKS verification + negative PG18 matrix)
            rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            other_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            rsa_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rsa_priv.public_key()))
            rsa_jwk.update({"kid": "pg18-rs256-1", "use": "sig", "alg": "RS256"})

            # Direct DB guard: unverified email MUST NOT match or bind oidc_subject
            async with engine.begin() as conn:
                unverified_cand = await load_auth_candidate_by_oidc_from_postgres18(
                    conn,
                    oidc_subject="oidc|unverified-attacker",
                    email="admin@orcia.local",
                    email_verified=False,
                )
                assert unverified_cand is None
                bound_after_unverified = await conn.scalar(
                    sa.text(
                        "SELECT oidc_subject FROM users WHERE LOWER(email) = 'admin@orcia.local'"
                    )
                )
                assert bound_after_unverified is None

            idp_state: dict[str, object] = {
                "userinfo_fail": False,
                "override_tok": None,
                "nonce": "",
            }

            def _sign_pg_tok(
                priv_key: object,
                *,
                aud: str = "orcia-prod",
                exp_delta: int = 600,
                nonce: str | None = None,
                ev: bool = True,
            ) -> str:
                now = int(time.time())
                claims: dict[str, object] = {
                    "iss": "https://idp.example.com/realms/orcia",
                    "aud": aud,
                    "sub": "oidc|claire-sso",
                    "email": "admin@orcia.local",
                    "email_verified": ev,
                    "iat": now,
                    "exp": now + exp_delta,
                }
                if nonce is not None:
                    claims["nonce"] = nonce
                return jwt.encode(
                    claims,
                    priv_key,  # type: ignore[arg-type]
                    algorithm="RS256",
                    headers={"kid": "pg18-rs256-1"},
                )

            def _idp_handler(req: httpx.Request) -> httpx.Response:
                if req.url.path.endswith("openid-configuration"):
                    return httpx.Response(
                        200,
                        json={
                            "authorization_endpoint": "https://idp.example.com/auth",
                            "token_endpoint": "https://idp.example.com/token",
                            "userinfo_endpoint": "https://idp.example.com/userinfo",
                            "jwks_uri": "https://idp.example.com/jwks",
                        },
                    )
                if req.url.path.endswith("/jwks"):
                    return httpx.Response(200, json={"keys": [rsa_jwk]})
                if req.url.path.endswith("/token"):
                    tok = idp_state["override_tok"] or _sign_pg_tok(
                        rsa_priv, nonce=str(idp_state["nonce"])
                    )
                    return httpx.Response(
                        200,
                        json={"access_token": "oidc-acc-1", "id_token": tok},
                    )
                if idp_state["userinfo_fail"]:
                    return httpx.Response(500, text="userinfo down")
                return httpx.Response(
                    200, json={"sub": "oidc|claire-sso", "email": "admin@orcia.local"}
                )

            orig_client = app.state.http_client
            app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_idp_handler))
            try:
                # Negative matrix: forged, wrong aud, expired, missing nonce, unverified email
                for label in ("forged", "wrong_aud", "expired", "missing_nonce", "unverified"):
                    neg_authz = await client.get("/api/v1/auth/oidc/authorize")
                    assert neg_authz.status_code == 200, neg_authz.text
                    neg_nonce = parse_qs(urlparse(neg_authz.json()["authorize_url"]).query)[
                        "nonce"
                    ][0]
                    if label == "forged":
                        idp_state["override_tok"] = _sign_pg_tok(other_priv, nonce=neg_nonce)
                    elif label == "wrong_aud":
                        idp_state["override_tok"] = _sign_pg_tok(
                            rsa_priv, aud="wrong-client", nonce=neg_nonce
                        )
                    elif label == "expired":
                        idp_state["override_tok"] = _sign_pg_tok(
                            rsa_priv, exp_delta=-120, nonce=neg_nonce
                        )
                    elif label == "missing_nonce":
                        idp_state["override_tok"] = _sign_pg_tok(rsa_priv, nonce=None)
                    else:
                        idp_state["override_tok"] = _sign_pg_tok(
                            rsa_priv, nonce=neg_nonce, ev=False
                        )
                    neg_cb = await client.post(
                        "/api/v1/auth/oidc/callback",
                        json={"code": f"bad-{label}", "state": neg_authz.json()["state"]},
                    )
                    assert neg_cb.status_code == 401, (label, neg_cb.text)
                    async with engine.begin() as conn:
                        still_null = await conn.scalar(
                            sa.text(
                                "SELECT oidc_subject FROM users "
                                "WHERE LOWER(email) = 'admin@orcia.local'"
                            )
                        )
                        assert still_null is None, label

                idp_state["override_tok"] = None
                authz_res = await client.get("/api/v1/auth/oidc/authorize")
                assert authz_res.status_code == 200, authz_res.text
                idp_state["nonce"] = parse_qs(urlparse(authz_res.json()["authorize_url"]).query)[
                    "nonce"
                ][0]
                cb_res = await client.post(
                    "/api/v1/auth/oidc/callback",
                    json={"code": "code-1", "state": authz_res.json()["state"]},
                )
                assert cb_res.status_code == 200, cb_res.text
                assert len(cb_res.json()["access_token"]) > 10

                # Hijack guard: bound oidc_subject cannot be overwritten via verified email
                async with engine.begin() as conn:
                    hijack_cand = await load_auth_candidate_by_oidc_from_postgres18(
                        conn,
                        oidc_subject="oidc|attacker-other-sub",
                        email="admin@orcia.local",
                        email_verified=True,
                    )
                    assert hijack_cand is None

                idp_state["userinfo_fail"] = True
                authz_res2 = await client.get("/api/v1/auth/oidc/authorize")
                idp_state["nonce"] = parse_qs(urlparse(authz_res2.json()["authorize_url"]).query)[
                    "nonce"
                ][0]
                cb_res2 = await client.post(
                    "/api/v1/auth/oidc/callback",
                    json={"code": "code-2", "state": authz_res2.json()["state"]},
                )
                assert cb_res2.status_code == 200, cb_res2.text
            finally:
                await app.state.http_client.aclose()
                app.state.http_client = orig_client

            oidc_pg = await client.post(
                "/api/v1/auth/login/oidc",
                json={"oidc_subject": "oidc|claire-sso", "email": "admin@orcia.local"},
            )
            assert oidc_pg.status_code == 401
            assert "orcia_refresh_token" not in oidc_pg.cookies
            assert "access_token" not in oidc_pg.text
            oidc_missing = await client.post(
                "/api/v1/auth/login/oidc",
                json={"oidc_subject": "oidc|unknown-user"},
                headers={"Authorization": f"Bearer {cb_res2.json()['access_token']}"},
            )
            assert oidc_missing.status_code == 404
            assert "orcia_refresh_token" not in oidc_missing.cookies
            assert "access_token" not in oidc_missing.text

        # 6c. PG18 disabled-user helpers + IAM cleanup (hard delete & FK-blocked deactivation)
        await cleanup_or_disable_linked_user_on_postgres18(engine, principal_id=None, email="  ")
        await cleanup_or_disable_linked_user_on_postgres18(engine, email="absent@orcia.local")

        u_hard = new_uuid7_str()
        u_fk = new_uuid7_str()
        async with engine.begin() as conn:
            root_org = await conn.scalar(
                sa.text(
                    "SELECT id FROM org_units WHERE unit_type = 'ENTERPRISE' "
                    "ORDER BY created_at ASC LIMIT 1"
                )
            )
            for uid, em in ((u_hard, "cleanup-hard@orcia.local"), (u_fk, "cleanup-fk@orcia.local")):
                await conn.execute(
                    sa.text(
                        "INSERT INTO users (id, email, display_name, auth_mode, "
                        "human_profile_archetype, platform_role, primary_org_unit_id, is_active) "
                        "VALUES (:id, :email, :name, 'LOCAL', 'CONTRIBUTOR', "
                        "'CONTRIBUTOR', :org, TRUE)"
                    ),
                    {"id": uid, "email": em, "name": em, "org": root_org},
                )
            await conn.execute(
                sa.text(
                    "CREATE TABLE IF NOT EXISTS _test_user_fk_lock "
                    "(uid UUID PRIMARY KEY REFERENCES users(id) ON DELETE RESTRICT)"
                )
            )
            await conn.execute(
                sa.text("INSERT INTO _test_user_fk_lock (uid) VALUES (:uid)"),
                {"uid": u_fk},
            )
        try:
            await cleanup_or_disable_linked_user_on_postgres18(
                engine, principal_id=u_hard, email="cleanup-hard@orcia.local"
            )
            await cleanup_or_disable_linked_user_on_postgres18(
                engine, email="cleanup-fk@orcia.local"
            )
            async with engine.connect() as conn:
                assert (
                    await conn.scalar(
                        sa.text("SELECT COUNT(*) FROM users WHERE id = :uid"), {"uid": u_hard}
                    )
                    == 0
                )
                assert (
                    await conn.scalar(
                        sa.text("SELECT is_active FROM users WHERE id = :uid"), {"uid": u_fk}
                    )
                    is False
                )

            assert await rehydrate_user_from_pg_by_id(engine, app.state.auth_service, u_fk) is None
            await sync_auth_service_user_by_email_from_pg(
                fake_req, app.state.auth_service, "cleanup-fk@orcia.local"
            )
            disabled_identity = pg_user.__class__(
                id=u_fk,
                email="cleanup-fk@orcia.local",
                display_name="FK User",
                auth_mode="LOCAL",
                human_profile_archetype="CONTRIBUTOR",
                platform_role="CONTRIBUTOR",
                primary_org_unit_id=str(root_org),
            )
            with pytest.raises(ResourceNotFoundError):
                await hydrate_user_identity_from_pg(
                    engine, disabled_identity, app.state.auth_service
                )
            with pytest.raises(ResourceNotFoundError):
                await hydrate_user_identity_from_pg(
                    engine,
                    pg_user.__class__(
                        id=new_uuid7_str(),
                        email="gone@orcia.local",
                        display_name="Gone",
                        auth_mode="LOCAL",
                        human_profile_archetype="CONTRIBUTOR",
                        platform_role="CONTRIBUTOR",
                        primary_org_unit_id=str(root_org),
                    ),
                    app.state.auth_service,
                )
            with pytest.raises(InvalidCredentialsError):
                await authenticate_via_postgres18(
                    engine, "cleanup-fk@orcia.local", "pw", app.state.auth_service
                )
        finally:
            async with engine.begin() as conn:
                await conn.execute(sa.text("DROP TABLE IF EXISTS _test_user_fk_lock"))

        # 7. CLI break-glass `10_reset_auth_mode_local.py` & Day-0 `09_reset_db_first_boot.py`
        cli_env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
            "DATABASE_URL": database_url,
        }
        subprocess.run(
            [
                sys.executable,
                "infra/scripts/maintenance/10_reset_auth_mode_local.py",
                "--database-url",
                database_url,
                "--apply",
            ],
            cwd=REPO_ROOT,
            env=cli_env,
            check=True,
        )
        async with engine.connect() as conn:
            recovered = (
                (
                    await conn.execute(
                        sa.text(
                            "SELECT auth_mode, two_factor_mode FROM platform_auth_settings "
                            "WHERE singleton_key = 'GLOBAL'"
                        )
                    )
                )
                .mappings()
                .first()
            )
            assert recovered is not None and dict(recovered) == {
                "auth_mode": "LOCAL",
                "two_factor_mode": "NONE",
            }

        subprocess.run(
            [
                sys.executable,
                "infra/scripts/maintenance/09_reset_db_first_boot.py",
                "--database-url",
                database_url,
                "--apply",
            ],
            cwd=REPO_ROOT,
            env=cli_env,
            check=True,
        )
        async with engine.connect() as conn:
            users_left = await conn.scalar(sa.text("SELECT COUNT(*) FROM users"))
            next_epoch = await conn.scalar(
                sa.text(
                    "SELECT boot_epoch::text FROM platform_auth_settings "
                    "WHERE singleton_key = 'GLOBAL'"
                )
            )
            assert users_left == 0
            assert next_epoch is not None and next_epoch != initial_epoch
    finally:
        await engine.dispose()

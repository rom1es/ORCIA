"""Unit & contract matrix for OIDC helpers, Auth Policy runtime, 2FA & PG auth helpers."""

from __future__ import annotations

import base64
import json
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi import FastAPI, Request, Response
from fastapi.testclient import TestClient

from orcia_api.dependencies.core_and_lifespan import initialize_app_services
from orcia_api.middleware.trace_and_error import register_exception_handlers
from orcia_api.routers._auth_2fa_helpers import (
    _decrypt_or_raw_totp_secret,
    authenticate_pg_local_with_policy,
    execute_resend_login_2fa,
    execute_verify_login_2fa,
)
from orcia_api.routers._auth_oidc_helpers import (
    OIDC_STATE_COOKIE_NAME,
    OIDC_STATE_TTL_SECONDS,
    _decode_jwt_claims_unverified,
    _issue_signed_oidc_state,
    _verify_and_consume_oidc_state,
    execute_oidc_authorize,
    execute_oidc_callback,
)
from orcia_api.routers._auth_pg_helpers import (
    authenticate_via_postgres18,
    hydrate_user_identity_from_pg,
    rehydrate_user_from_pg_by_id,
    resolve_app_db_engine,
    set_auth_refresh_cookie,
    sync_auth_service_user_by_email_from_pg,
    user_identity_from_candidate,
)
from orcia_api.routers._auth_policy_runtime import (
    discover_oidc_endpoints,
    enforce_platform_admin_only,
    resolve_auth_policy_runtime,
    serialize_admin_auth_settings,
    serialize_public_auth_config,
    trace_id_for,
)
from orcia_api.routers._iam_accounts_pg_cleanup import (
    cleanup_or_disable_linked_user_on_postgres18,
)
from orcia_api.routers.auth import _pg_enabled
from orcia_api.routers.auth import router as auth_router
from orcia_api.schemas.auth_policy import OidcCallbackExchangeRequest
from orcia_core.bootstrap import LocalAuthCandidate
from orcia_core.bootstrap._internal.smtp_otp_delivery import InMemoryOtpEmailSink
from orcia_core.permissions import (
    EMAIL_OTP_TTL_SECONDS,
    PlatformAuthPolicyState,
    TotpManager,
    UserIdentity,
    build_default_auth_and_org_service,
    hash_otp_code,
    pack_totp_secret_for_user,
)
from orcia_core.permissions.errors import (
    InvalidCredentialsError,
    InvalidMfaCodeError,
    InvalidOrExpiredLoginChallengeError,
    ObserverModeReadOnlyError,
    ResourceNotFoundError,
    ScopeAccessDeniedError,
    SsoAuthDisabledByPolicyError,
    SsoConfigurationIncompleteError,
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)


def _make_request(
    app: FastAPI | None = None,
    *,
    path: str = "/api/v1/auth/test",
    scheme: str = "http",
    headers: list[tuple[bytes, bytes]] | None = None,
    cookies: dict[str, str] | None = None,
) -> Request:
    scope_headers = list(headers or [])
    if cookies:
        cookie_hdr = "; ".join(f"{k}={v}" for k, v in cookies.items()).encode("latin-1")
        scope_headers.append((b"cookie", cookie_hdr))
    return Request(
        {
            "type": "http",
            "method": "GET",
            "scheme": scheme,
            "server": ("orcia.local", 443 if scheme == "https" else 80),
            "path": path,
            "headers": scope_headers,
            "app": app,
        }
    )


def _sso_policy(**overrides: object) -> PlatformAuthPolicyState:
    base: dict[str, object] = {
        "auth_mode": "SSO",
        "two_factor_mode": "NONE",
        "oidc_issuer_url": "https://idp.example.com/realms/orcia",
        "oidc_client_id": "orcia-spa",
        "oidc_client_secret_configured": True,
        "oidc_client_secret_fingerprint": "sha256:abcd",  # pragma: allowlist secret
        "oidc_scopes": "openid email",
        "oidc_redirect_uri": "https://orcia.local/callback",
        "sso_button_label": "SSO",
        "smtp_connector_configured": True,
        "smtp_connector_name": "Corp SMTP",
        "boot_epoch": "0195f000-0000-7000-8000-000000000001",
        "updated_by": "admin@orcia.fr",
        "updated_at_iso": "2026-12-01T00:00:00Z",
    }
    base.update(overrides)
    return PlatformAuthPolicyState(**base)  # type: ignore[arg-type]


def _candidate(**overrides: object) -> LocalAuthCandidate:
    base: dict[str, object] = {
        "user_id": "u-1",
        "email": "u1@orcia.fr",
        "display_name": "U1",
        "password_hash_argon2id": None,
        "is_active": True,
        "must_change_password": False,
        "platform_role": "CONTRIBUTOR",
        "roles": ("CONTRIBUTOR",),
        "iam_status": "ACTIVE",
        "primary_org_unit_id": "org-1",
    }
    base.update(overrides)
    return LocalAuthCandidate(**base)  # type: ignore[arg-type]


@asynccontextmanager
async def _noop_ctx():
    yield SimpleNamespace()


def _ctx_provider() -> SimpleNamespace:
    return SimpleNamespace(connect=lambda: _noop_ctx(), begin=lambda: _noop_ctx())


async def _async_val(val):
    return val


def test_oidc_state_and_jwt_claim_decoding_edge_cases(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    assert _verify_and_consume_oidc_state(svc, "malformed-without-dot") is False

    issued_at = 1_700_000_000.0
    monkeypatch.setattr(time, "time", lambda: issued_at)
    state_ok = _issue_signed_oidc_state(svc)
    state_exp = _issue_signed_oidc_state(svc)
    assert state_ok != state_exp and "." in state_ok

    monkeypatch.setattr(time, "time", lambda: issued_at + OIDC_STATE_TTL_SECONDS)
    assert _verify_and_consume_oidc_state(svc, f"  {state_ok}  ") is True
    assert _verify_and_consume_oidc_state(svc, state_ok) is False

    monkeypatch.setattr(time, "time", lambda: issued_at + OIDC_STATE_TTL_SECONDS + 1)
    assert _verify_and_consume_oidc_state(svc, state_exp) is False

    assert _decode_jwt_claims_unverified("only.two") == {}
    assert _decode_jwt_claims_unverified("hdr.!!!.sig") == {}
    list_b64 = base64.urlsafe_b64encode(b'["not-a-dict"]').decode("ascii").rstrip("=")
    assert _decode_jwt_claims_unverified(f"hdr.{list_b64}.sig") == {}
    claims_raw = json.dumps({"sub": "oidc|alice", "email": "alice@orcia.fr"}).encode("utf-8")
    unpadded = base64.urlsafe_b64encode(claims_raw).decode("ascii").rstrip("=")
    assert _decode_jwt_claims_unverified(f"hdr.{unpadded}.sig") == {
        "sub": "oidc|alice",
        "email": "alice@orcia.fr",
    }


@pytest.mark.asyncio
async def test_oidc_discovery_and_authorize_branches() -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)

    def _raise_connect(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=req)

    error_handlers = [
        (
            "http://169.254.169.254",
            lambda r: httpx.Response(200, json={}),
            UnsafeConnectorEndpointUrlError,
            None,
        ),
        ("https://idp.example.com", _raise_connect, ValidationDomainError, "ConnectError"),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(503, text="err"),
            ValidationDomainError,
            "HTTP 503",
        ),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(200, content=b"bad"),
            ValidationDomainError,
            "not valid JSON",
        ),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(200, json=["arr"]),
            ValidationDomainError,
            "Invalid OIDC discovery JSON object",
        ),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(
                200, json={"authorization_endpoint": "https://idp.example.com/a"}
            ),
            ValidationDomainError,
            "missing authorization_endpoint or token_endpoint",
        ),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(
                200,
                json={
                    "authorization_endpoint": "http://169.254.169.254/auth",
                    "token_endpoint": "https://idp.example.com/token",
                },
            ),
            UnsafeConnectorEndpointUrlError,
            None,
        ),
        (
            "https://idp.example.com",
            lambda r: httpx.Response(
                200,
                json={
                    "authorization_endpoint": "https://idp.example.com/auth",
                    "token_endpoint": "https://idp.example.com/token",
                    "userinfo_endpoint": "ftp://idp.example.com/userinfo",
                },
            ),
            UnsafeConnectorEndpointUrlError,
            None,
        ),
    ]
    for issuer, handler, expected_err, msg_part in error_handlers:
        app = FastAPI()
        app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        try:
            with pytest.raises(expected_err) as exc_info:
                await discover_oidc_endpoints(_make_request(app), issuer_url=issuer)
            assert exc_info.value.instance == "/api/v1/auth/test"
            if msg_part:
                assert msg_part in str(exc_info.value)
        finally:
            await app.state.http_client.aclose()

    for auth_ep, scopes, expected_sep, expected_scope in (
        ("https://idp.example.com/auth?prompt=login", "", "&", "openid profile email"),
        ("https://idp.example.com/auth", "openid email", "?", "openid email"),
    ):
        seen_urls: list[str] = []

        def _ok_handler(
            r: httpx.Request, ep: str = auth_ep, urls: list[str] = seen_urls
        ) -> httpx.Response:
            urls.append(str(r.url))
            return httpx.Response(
                200,
                json={
                    "authorization_endpoint": ep,
                    "token_endpoint": "https://idp.example.com/token",
                    "userinfo_endpoint": "https://idp.example.com/userinfo",
                },
            )

        app = FastAPI()
        app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_ok_handler))
        try:
            req = _make_request(app)
            doc, elapsed_ms = await discover_oidc_endpoints(
                req, issuer_url="https://idp.example.com"
            )
            assert seen_urls[0] == "https://idp.example.com/.well-known/openid-configuration"
            assert doc["token_endpoint"] == "https://idp.example.com/token" and elapsed_ms >= 0.0
            with pytest.raises(SsoAuthDisabledByPolicyError) as dis_err:
                await execute_oidc_authorize(
                    request=req,
                    response=Response(),
                    svc=svc,
                    policy=_sso_policy(auth_mode="LOCAL"),
                    trace_id="a" * 32,
                )
            assert dis_err.value.instance == "/api/v1/auth/test"
            for bad_pol in (
                _sso_policy(oidc_issuer_url=""),
                _sso_policy(oidc_client_id=""),
                _sso_policy(oidc_redirect_uri=""),
            ):
                with pytest.raises(SsoConfigurationIncompleteError) as cfg_err:
                    await execute_oidc_authorize(
                        request=req,
                        response=Response(),
                        svc=svc,
                        policy=bad_pol,
                        trace_id="a" * 32,
                    )
                assert cfg_err.value.instance == "/api/v1/auth/test"
            resp = Response()
            res = await execute_oidc_authorize(
                request=req,
                response=resp,
                svc=svc,
                policy=_sso_policy(oidc_scopes=scopes),
                trace_id="a" * 32,
            )
            assert f"{auth_ep}{expected_sep}" in res.authorize_url
            qs = parse_qs(urlparse(res.authorize_url).query)
            assert qs["response_type"] == ["code"]
            assert qs["client_id"] == ["orcia-spa"]
            assert qs["redirect_uri"] == ["https://orcia.local/callback"]
            assert qs["scope"] == [expected_scope]
            assert qs["state"] == [res.state]
            assert res.trace_id == "a" * 32
            cookie_hdr = resp.headers["set-cookie"]
            assert OIDC_STATE_COOKIE_NAME in cookie_hdr
            assert "Path=/api/v1/auth" in cookie_hdr
            assert "HttpOnly" in cookie_hdr and "SameSite=lax" in cookie_hdr
            assert f"Max-Age={OIDC_STATE_TTL_SECONDS}" in cookie_hdr
        finally:
            await app.state.http_client.aclose()


@pytest.mark.asyncio
async def test_oidc_callback_branches_and_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()

    def _make_p(state: str, redirect_uri: str | None = "https://orcia.local/callback"):
        return OidcCallbackExchangeRequest(
            code="auth-code-123", state=state, redirect_uri=redirect_uri
        )

    with pytest.raises(SsoConfigurationIncompleteError):
        await execute_oidc_callback(
            engine=None,
            request=_make_request(app),
            response=Response(),
            svc=svc,
            payload=_make_p("state-min-length-16"),
            trace_id="a" * 32,
        )

    engine = _ctx_provider()
    for bad_pol, err in (
        (_sso_policy(auth_mode="LOCAL"), SsoAuthDisabledByPolicyError),
        (_sso_policy(oidc_issuer_url=""), SsoConfigurationIncompleteError),
        (_sso_policy(oidc_client_id=""), SsoConfigurationIncompleteError),
        (_sso_policy(oidc_redirect_uri=""), SsoConfigurationIncompleteError),
    ):
        monkeypatch.setattr(
            "orcia_api.routers._auth_oidc_helpers.load_decrypted_oidc_client_secret",
            lambda _eng, cipher=None, p=bad_pol: (
                _async_val((p, "sec")) if cipher is svc.vault_cipher else _async_val((p, "bad"))
            ),
        )
        with pytest.raises(err) as exc_e:
            await execute_oidc_callback(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                response=Response(),
                svc=svc,
                payload=_make_p("state-min-length-16"),
                trace_id="a" * 32,
            )
        assert exc_e.value.instance == "/api/v1/auth/test"

    valid_state = _issue_signed_oidc_state(svc)
    monkeypatch.setattr(
        "orcia_api.routers._auth_oidc_helpers.load_decrypted_oidc_client_secret",
        lambda _eng, cipher=None: (
            _async_val((_sso_policy(), "sec-xyz"))
            if cipher is svc.vault_cipher
            else _async_val((_sso_policy(), ""))
        ),
    )
    for req_arg, payload_tok in (
        (_make_request(app, cookies={OIDC_STATE_COOKIE_NAME: "wrong-cookie"}), valid_state),
        (_make_request(app), "tampered.state.value.16"),
    ):
        with pytest.raises(InvalidCredentialsError) as cred_e:
            await execute_oidc_callback(
                engine=engine,  # type: ignore[arg-type]
                request=req_arg,
                response=Response(),
                svc=svc,
                payload=_make_p(payload_tok),
                trace_id="a" * 32,
            )
        assert cred_e.value.instance == "/api/v1/auth/test"

    captured: list[dict[str, str]] = []
    scenarios = (
        ("connect_error", ValidationDomainError, _candidate(), "sec-xyz", "https://orcia.local/cb"),
        ("token_401", InvalidCredentialsError, _candidate(), "sec-xyz", None),
        ("userinfo_error_no_sub", InvalidCredentialsError, _candidate(), "sec-xyz", None),
        ("missing_user", InvalidCredentialsError, None, "sec-xyz", None),
        ("inactive_user", InvalidCredentialsError, _candidate(is_active=False), "sec-xyz", None),
        ("disabled_iam", InvalidCredentialsError, _candidate(iam_status="DISABLED"), "", None),
        ("ok_userinfo", None, _candidate(), "sec-xyz", None),
        ("ok_id_token", None, _candidate(), "", "https://orcia.local/override"),
    )
    for mode, expected_exc, cand, secret_val, redir_override in scenarios:
        state_tok = _issue_signed_oidc_state(svc)

        async def _load_oidc_cfg(_eng, *, cipher=None, sv=secret_val):
            assert _eng is engine and cipher is svc.vault_cipher
            return _sso_policy(), sv

        async def _load_oidc_user(_conn, *, oidc_subject: str, email: str | None = None, c=cand):
            assert oidc_subject == "oidc|u1" and email == "u1@orcia.fr"
            return c

        async def _ensure_ws(_eng, u, *, evaluator=None):
            assert _eng is engine and u.id == "u-1" and evaluator is svc.evaluator

        monkeypatch.setattr(
            "orcia_api.routers._auth_oidc_helpers.load_decrypted_oidc_client_secret",
            _load_oidc_cfg,
        )
        monkeypatch.setattr(
            "orcia_api.routers._auth_oidc_helpers.load_auth_candidate_by_oidc_from_postgres18",
            _load_oidc_user,
        )
        monkeypatch.setattr(
            "orcia_api.routers._auth_oidc_helpers.ensure_user_personal_workspace_from_pg",
            _ensure_ws,
        )

        def _handler(request: httpx.Request, m: str = mode) -> httpx.Response:
            if request.url.path.endswith("openid-configuration"):
                return httpx.Response(
                    200,
                    json={
                        "authorization_endpoint": "https://idp.example.com/auth",
                        "token_endpoint": "https://idp.example.com/token",
                        "userinfo_endpoint": "https://idp.example.com/userinfo",
                    },
                )
            if request.url.path.endswith("/token"):
                captured.append({"form": request.content.decode("utf-8"), "mode": m})
                if m == "connect_error":
                    raise httpx.ConnectError("timeout", request=request)
                if m == "token_401":
                    return httpx.Response(401, json={"error": "invalid_grant"})
                claims = (
                    {}
                    if m == "userinfo_error_no_sub"
                    else {"sub": "oidc|u1", "email": "u1@orcia.fr"}
                )
                tok_b64 = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
                return httpx.Response(
                    200, json={"access_token": "acc-1", "id_token": f"h.{tok_b64}.s"}
                )
            captured.append({"authz": request.headers.get("authorization", ""), "mode": m})
            if m == "ok_userinfo":
                return httpx.Response(200, json={"sub": "oidc|u1", "email": "u1@orcia.fr"})
            raise httpx.ReadTimeout("userinfo timeout", request=request)

        app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_handler))
        try:
            resp = Response()
            cb_req = _make_request(app, cookies={OIDC_STATE_COOKIE_NAME: state_tok})
            payload = _make_p(state_tok, redirect_uri=redir_override)
            if expected_exc is not None:
                with pytest.raises(expected_exc):
                    await execute_oidc_callback(
                        engine=engine,  # type: ignore[arg-type]
                        request=cb_req,
                        response=resp,
                        svc=svc,
                        payload=payload,
                        trace_id="a" * 32,
                    )
            else:
                out = await execute_oidc_callback(
                    engine=engine,  # type: ignore[arg-type]
                    request=cb_req,
                    response=resp,
                    svc=svc,
                    payload=payload,
                    trace_id="a" * 32,
                )
                assert out.email == "u1@orcia.fr" and out.user_id == "u-1"
                assert out.trace_id == "a" * 32 and len(out.access_token) > 10
                set_cookies = resp.headers.getlist("set-cookie")
                assert any(
                    OIDC_STATE_COOKIE_NAME in c and "Path=/api/v1/auth" in c for c in set_cookies
                )
        finally:
            await app.state.http_client.aclose()

    ui_forms = [c["form"] for c in captured if c.get("mode") == "ok_userinfo" and "form" in c]
    assert "grant_type=authorization_code" in ui_forms[0]
    assert "code=auth-code-123" in ui_forms[0]
    assert "client_id=orcia-spa" in ui_forms[0]
    assert "client_secret=sec-xyz" in ui_forms[0]
    assert "redirect_uri=https%3A%2F%2Forcia.local%2Fcallback" in ui_forms[0]
    id_forms = [c["form"] for c in captured if c.get("mode") == "ok_id_token" and "form" in c]
    assert "client_secret" not in id_forms[0]
    assert "redirect_uri=https%3A%2F%2Forcia.local%2Foverride" in id_forms[0]
    assert any(c.get("authz") == "Bearer acc-1" for c in captured)


def test_auth_router_policy_guards_and_in_memory_oidc_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(auth_router)
    initialize_app_services(app)
    assert isinstance(_pg_enabled(), bool)

    async def _disco_handler(_req: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "authorization_endpoint": "https://idp.example.com/auth",
                "token_endpoint": "https://idp.example.com/token",
            },
        )

    app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(_disco_handler))
    client = TestClient(app)
    assert (
        client.post(
            "/api/v1/auth/login/verify-2fa",
            json={"challenge_token": "tok-1234567890abcdef", "code": "123456"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/login/resend-2fa",
            json={"challenge_token": "tok-1234567890abcdef"},
        ).status_code
        == 401
    )
    oidc_mem = client.post("/api/v1/auth/login/oidc", json={"oidc_subject": "oidc|marc-lead"})
    assert oidc_mem.status_code == 200 and oidc_mem.json()["email"] == "marc.lead@orcia.io"

    app.state.auth_policy_explicitly_set = True
    assert (
        client.post("/api/v1/auth/login/oidc", json={"oidc_subject": "oidc|marc-lead"}).status_code
        == 403
    )

    app.state.auth_policy_store.update_policy(
        auth_mode="SSO",
        two_factor_mode="NONE",
        oidc_issuer_url="https://idp.example.com/realms/orcia",
        oidc_client_id="orcia-spa",
        oidc_redirect_uri="https://orcia.local/callback",
        updated_by="admin@orcia.io",
    )
    assert (
        client.post(
            "/api/v1/auth/login/verify-2fa",
            json={"challenge_token": "tok-1234567890abcdef", "code": "123456"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/auth/login/resend-2fa",
            json={"challenge_token": "tok-1234567890abcdef"},
        ).status_code
        == 403
    )

    authz = client.get("/api/v1/auth/oidc/authorize")
    assert authz.status_code == 200 and "state=" in authz.json()["authorize_url"]
    assert (
        client.post(
            "/api/v1/auth/oidc/callback", json={"code": "abc", "state": authz.json()["state"]}
        ).status_code
        == 422
    )


@pytest.mark.asyncio
async def test_auth_policy_runtime_guards_and_serializers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    app = FastAPI()
    initialize_app_services(app)
    obs_user = UserIdentity(
        id="obs-1",
        email="observer@orcia.io",
        display_name="Observer",
        auth_mode="LOCAL",
        human_profile_archetype="CONTRIBUTOR",
        platform_role="OBSERVER",
        primary_org_unit_id="org-root",
    )
    role_admin = UserIdentity(
        id="role-adm",
        email="roleadm@orcia.io",
        display_name="RoleAdmin",
        auth_mode="LOCAL",
        human_profile_archetype="CONTRIBUTOR",
        platform_role="CONTRIBUTOR",
        roles=("PLATFORM_ADMIN",),
        primary_org_unit_id="org-root",
    )
    app.state.auth_service.register_user(obs_user)
    app.state.auth_service.register_user(role_admin)
    obs_pair = app.state.auth_service.jwt_manager.issue_token_pair(
        user_id=obs_user.id,
        email=obs_user.email,
        role="OBSERVER",
        org_unit_id="org-root",
        archetype="CONTRIBUTOR",
        auth_mode="LOCAL",
    )
    role_adm_pair = app.state.auth_service.jwt_manager.issue_token_pair(
        user_id=role_admin.id,
        email=role_admin.email,
        role="CONTRIBUTOR",
        org_unit_id="org-root",
        archetype="CONTRIBUTOR",
        auth_mode="LOCAL",
    )

    for headers, persona, expected_err in (
        ([(b"x-orcia-access-mode", b" read_only_observer ")], None, ObserverModeReadOnlyError),
        ([(b"x-orcia-observer-mode", b" 1 ")], None, ObserverModeReadOnlyError),
        ([(b"x-orcia-observer-mode", b" YES ")], None, ObserverModeReadOnlyError),
        ([(b"x-orcia-active-hat", b" observer ")], None, ObserverModeReadOnlyError),
        (
            [(b"authorization", f"Bearer {obs_pair.access_token}".encode("latin-1"))],
            None,
            ObserverModeReadOnlyError,
        ),
        ([], "marc", ScopeAccessDeniedError),
        ([(b"x-orcia-active-hat", b"PROJECT_MANAGER")], "karim", ScopeAccessDeniedError),
    ):
        with pytest.raises(expected_err) as err:
            enforce_platform_admin_only(_make_request(app, headers=headers), persona_key=persona)
        assert err.value.instance == "/api/v1/auth/test"

    admin = enforce_platform_admin_only(
        _make_request(
            app,
            headers=[
                (b"x-orcia-active-hat", b" platform_admin "),
                (b"x-orcia-persona", b" karim "),
            ],
        )
    )
    assert admin.platform_role == "PLATFORM_ADMIN"
    by_role = enforce_platform_admin_only(
        _make_request(
            app,
            headers=[(b"authorization", f"Bearer {role_adm_pair.access_token}".encode("latin-1"))],
        )
    )
    assert by_role.id == "role-adm"

    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    _, strict_env, _ = await resolve_auth_policy_runtime(_make_request(app))
    assert strict_env is True
    monkeypatch.delenv("ORCIA_FORCE_REAL_RUNTIME", raising=False)

    monkeypatch.setattr("orcia_api.routers._auth_policy_runtime.pg_auth_enabled", lambda: True)
    monkeypatch.setattr(
        "orcia_api.routers._auth_policy_runtime.get_or_create_shared_db_engine",
        lambda _req: (_ for _ in ()).throw(RuntimeError("pg down")),
    )
    state, strict, engine = await resolve_auth_policy_runtime(_make_request(app))
    assert state.auth_mode == "LOCAL" and strict is False and engine is None

    fake_engine = _ctx_provider()
    monkeypatch.setattr(
        "orcia_api.routers._auth_policy_runtime.get_or_create_shared_db_engine",
        lambda _req: fake_engine,
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_policy_runtime.load_platform_auth_policy_from_postgres18",
        lambda _eng: _async_val(_sso_policy()),
    )
    pg_state, pg_strict, pg_eng = await resolve_auth_policy_runtime(_make_request(app))
    assert pg_state.auth_mode == "SSO" and pg_strict is True and pg_eng is fake_engine

    pub = serialize_public_auth_config(_sso_policy(), trace_id="a" * 32)
    assert pub.model_dump() == {
        "auth_mode": "SSO",
        "two_factor_mode": "NONE",
        "oidc_enabled": True,
        "sso_button_label": "SSO",
        "boot_epoch": "0195f000-0000-7000-8000-000000000001",
        "trace_id": "a" * 32,
    }
    adm = serialize_admin_auth_settings(_sso_policy(), trace_id="b" * 32)
    assert adm.model_dump() == {
        "auth_mode": "SSO",
        "two_factor_mode": "NONE",
        "oidc_issuer_url": "https://idp.example.com/realms/orcia",
        "oidc_client_id": "orcia-spa",
        "oidc_client_secret_configured": True,
        "oidc_client_secret_fingerprint": "sha256:abcd",  # pragma: allowlist secret
        "oidc_scopes": "openid email",
        "oidc_redirect_uri": "https://orcia.local/callback",
        "sso_button_label": "SSO",
        "smtp_connector_configured": True,
        "smtp_connector_name": "Corp SMTP",
        "boot_epoch": "0195f000-0000-7000-8000-000000000001",
        "updated_by": "admin@orcia.fr",
        "updated_at_iso": "2026-12-01T00:00:00Z",
        "trace_id": "b" * 32,
    }

    req_tr = _make_request(app)
    assert len(trace_id_for(req_tr)) >= 1
    req_tr.state.trace_id = "explicit-trace"
    assert trace_id_for(req_tr) == "explicit-trace"


@pytest.mark.asyncio
async def test_auth_pg_helpers_and_cleanup_guards(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()
    await cleanup_or_disable_linked_user_on_postgres18(
        _ctx_provider(),
        principal_id=None,
        email="  ",  # type: ignore[arg-type]
    )

    for scheme, env_val, want_secure in (
        ("http", "dev", False),
        ("https", "dev", True),
        ("http", "production", True),
    ):
        monkeypatch.setenv("ORCIA_ENV", env_val)
        resp = Response()
        set_auth_refresh_cookie(resp, "ref-tok", _make_request(app, scheme=scheme))
        hdr = resp.headers["set-cookie"]
        assert "orcia_refresh_token=ref-tok" in hdr
        assert "Max-Age=604800" in hdr and "Path=/api/v1/auth" in hdr
        assert "HttpOnly" in hdr and "SameSite=lax" in hdr
        assert ("Secure" in hdr) is want_secure

    user_default = user_identity_from_candidate(_candidate(is_active=False))
    assert user_default.auth_mode == "LOCAL" and user_default.is_active is False

    cand = _candidate(
        password_hash_argon2id="h1",  # pragma: allowlist secret
        must_change_password=True,
        totp_enabled=True,
        totp_secret_encrypted="enc",  # pragma: allowlist secret
    )
    user = user_identity_from_candidate(cand, auth_mode="OIDC")
    assert (
        user.id,
        user.email,
        user.display_name,
        user.auth_mode,
        user.human_profile_archetype,
        user.platform_role,
        user.primary_org_unit_id,
        user.password_hash_argon2id,
        user.is_active,
        user.must_change_password,
        user.roles,
        user.totp_enabled,
        user.totp_secret,
    ) == (
        "u-1",
        "u1@orcia.fr",
        "U1",
        "OIDC",
        "CONTRIBUTOR",
        "CONTRIBUTOR",
        "org-1",
        "h1",
        True,
        True,
        ("CONTRIBUTOR",),
        True,
        "enc",
    )
    assert await rehydrate_user_from_pg_by_id(None, svc, "u-1") is None
    assert await hydrate_user_identity_from_pg(None, user, svc) is user
    await sync_auth_service_user_by_email_from_pg(_make_request(app), svc, "   ")

    # Active/disabled/missing PG helper outcomes with clean ctx provider
    provider = _ctx_provider()
    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.resolve_app_db_engine", lambda _r: provider
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_auth_candidate_by_id_from_postgres18",
        lambda conn, *, user_id: (
            _async_val(cand) if conn is not None and user_id == "u-1" else _async_val(None)
        ),
    )
    rehyd_oidc = await rehydrate_user_from_pg_by_id(provider, svc, "u-1", auth_mode="OIDC")  # type: ignore[arg-type]
    assert rehyd_oidc is not None and rehyd_oidc.auth_mode == "OIDC"
    rehyd = await rehydrate_user_from_pg_by_id(provider, svc, "u-1")  # type: ignore[arg-type]
    assert rehyd is not None and rehyd.auth_mode == "LOCAL"
    tok_pair = svc.jwt_manager.issue_token_pair(
        user_id="u-1",
        email="u1@orcia.fr",
        role="CONTRIBUTOR",
        org_unit_id="org-1",
        archetype="CONTRIBUTOR",
        auth_mode="LOCAL",
    )
    assert svc.resolve_user(bearer_token=f"Bearer {tok_pair.access_token}").id == "u-1"

    for bad_c in (_candidate(is_active=False), _candidate(iam_status="DISABLED"), None):
        if bad_c is not None:
            svc.register_user(user)
        monkeypatch.setattr(
            "orcia_api.routers._auth_pg_helpers.load_auth_candidate_by_id_from_postgres18",
            lambda _c, *, user_id, bc=bad_c: _async_val(bc),
        )
        assert await rehydrate_user_from_pg_by_id(provider, svc, "u-1") is None  # type: ignore[arg-type]
        if bad_c is not None:
            with pytest.raises(ResourceNotFoundError):
                svc.resolve_user(bearer_token=f"Bearer {tok_pair.access_token}")

    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
        lambda conn, *, email: (
            _async_val(cand) if conn is not None and email == "u1@orcia.fr" else _async_val(None)
        ),
    )
    await sync_auth_service_user_by_email_from_pg(_make_request(app), svc, "  u1@orcia.fr  ")
    assert svc.resolve_user(bearer_token=f"Bearer {tok_pair.access_token}").email == "u1@orcia.fr"
    await sync_auth_service_user_by_email_from_pg(_make_request(app), svc, "other@orcia.fr")
    assert svc.resolve_user(bearer_token=f"Bearer {tok_pair.access_token}").email == "u1@orcia.fr"
    hyd = await hydrate_user_identity_from_pg(provider, user, svc)  # type: ignore[arg-type]
    assert (
        hyd.must_change_password is True
        and hyd.roles == ("CONTRIBUTOR",)
        and hyd.platform_role == "CONTRIBUTOR"
        and hyd.is_active is True
        and hyd.password_hash_argon2id == "h1"  # pragma: allowlist secret
    )

    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
        lambda conn, *, email: (
            _async_val(_candidate(iam_status="DISABLED"))
            if email == "u1@orcia.fr"
            else _async_val(None)
        ),
    )
    await sync_auth_service_user_by_email_from_pg(_make_request(app), svc, "u1@orcia.fr")
    with pytest.raises(ResourceNotFoundError):
        await hydrate_user_identity_from_pg(provider, user, svc)  # type: ignore[arg-type]
    with pytest.raises(InvalidCredentialsError):
        await authenticate_via_postgres18(provider, "u1@orcia.fr", "pw", svc)  # type: ignore[arg-type]

    monkeypatch.setattr(
        "orcia_api.dependencies._core_providers.get_configured_db_engine",
        lambda _req: provider,
    )
    assert resolve_app_db_engine(_make_request(app)) is provider
    monkeypatch.setattr(
        "orcia_api.dependencies._core_providers.get_configured_db_engine",
        lambda _req: (_ for _ in ()).throw(RuntimeError("no engine")),
    )
    assert resolve_app_db_engine(_make_request(app)) is None

    import inspect

    created_coros: list[object] = []

    async def _unawaited():
        return None

    def _coro_connect():
        c = _unawaited()
        created_coros.append(c)
        return c

    coro_provider = SimpleNamespace(connect=_coro_connect)
    assert await rehydrate_user_from_pg_by_id(coro_provider, svc, "u-1") is None  # type: ignore[arg-type]
    assert inspect.getcoroutinestate(created_coros[-1]) == inspect.CORO_CLOSED  # type: ignore[arg-type]
    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.resolve_app_db_engine", lambda _r: coro_provider
    )
    await sync_auth_service_user_by_email_from_pg(_make_request(app), svc, "u1@orcia.fr")
    assert inspect.getcoroutinestate(created_coros[-1]) == inspect.CORO_CLOSED  # type: ignore[arg-type]

    def _boom():
        raise RuntimeError("db error")

    failing = SimpleNamespace(connect=_boom, begin=_boom)
    assert await rehydrate_user_from_pg_by_id(failing, svc, "u-1") is None  # type: ignore[arg-type]
    assert await hydrate_user_identity_from_pg(failing, user, svc) is user  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_auth_pg_authenticate_and_hydrate_unit_matrix(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from orcia_api.routers._auth_pg_helpers import execute_change_password

    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()
    provider = _ctx_provider()
    pw_hash = svc.hasher.hash_password("ValidPass!123")
    cand = _candidate(password_hash_argon2id=pw_hash)
    user = user_identity_from_candidate(cand, auth_mode="LOCAL")

    async def _ensure_ws(_eng, u, *, evaluator=None):
        assert _eng is provider and u.id == "u-1" and evaluator is svc.evaluator

    monkeypatch.setattr(
        "orcia_api.routers._personal_workspace_sync.ensure_user_personal_workspace_from_pg",
        _ensure_ws,
    )
    for bad_cand, pw in (
        (None, "ValidPass!123"),
        (_candidate(is_active=False, password_hash_argon2id=pw_hash), "ValidPass!123"),
        (_candidate(iam_status="DISABLED", password_hash_argon2id=pw_hash), "ValidPass!123"),
        (_candidate(password_hash_argon2id=None), "ValidPass!123"),
        (cand, "WrongPass!"),
    ):
        monkeypatch.setattr(
            "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
            lambda _c, *, email, bc=bad_cand: (
                _async_val(bc) if email == "u1@orcia.fr" else _async_val(None)
            ),
        )
        with pytest.raises(InvalidCredentialsError):
            await authenticate_via_postgres18(provider, "u1@orcia.fr", pw, svc)  # type: ignore[arg-type]

    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
        lambda _c, *, email: _async_val(cand) if email == "u1@orcia.fr" else _async_val(None),
    )
    auth_u, tokens = await authenticate_via_postgres18(
        provider,
        "u1@orcia.fr",
        "ValidPass!123",
        svc,  # type: ignore[arg-type]
    )
    assert auth_u.id == "u-1" and len(tokens.access_token) > 10
    claims = _decode_jwt_claims_unverified(tokens.access_token)
    assert (
        claims["sub"] == "u-1"
        and claims["email"] == "u1@orcia.fr"
        and claims["role"] == "CONTRIBUTOR"
        and claims["org_unit_id"] == "org-1"
        and claims["archetype"] == "CONTRIBUTOR"
        and claims["auth_mode"] == "LOCAL"
    )
    assert svc.resolve_user(bearer_token=f"Bearer {tokens.access_token}").id == "u-1"

    # hydrate_user_identity_from_pg with svc=None and missing candidate
    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
        lambda *_a, **_kw: _async_val(_candidate(password_hash_argon2id=None)),
    )
    hyd_no_svc = await hydrate_user_identity_from_pg(provider, user, None)  # type: ignore[arg-type]
    assert hyd_no_svc.password_hash_argon2id == pw_hash

    monkeypatch.setattr(
        "orcia_api.routers._auth_pg_helpers.load_local_auth_candidate_from_postgres18",
        lambda *_a, **_kw: _async_val(None),
    )
    with pytest.raises(ResourceNotFoundError):
        await hydrate_user_identity_from_pg(provider, user, svc)  # type: ignore[arg-type]

    monkeypatch.setattr(
        "orcia_api.routers._auth_password_helpers.execute_change_password",
        lambda **kw: _async_val(kw),
    )
    req_cp = _make_request(app)
    fwd = await execute_change_password(
        req_cp,
        "old",
        "new",
        "a" * 32,
        svc,
        provider,  # type: ignore[arg-type]
    )
    assert (
        fwd["request"] is req_cp
        and fwd["current_password"] == "old"  # pragma: allowlist secret
        and fwd["new_password"] == "new"  # pragma: allowlist secret
        and fwd["trace_id"] == "a" * 32
        and fwd["svc"] is svc
        and fwd["engine"] is provider
    )


@pytest.mark.asyncio
async def test_auth_2fa_local_login_matrix(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()
    sink = InMemoryOtpEmailSink()
    app.state.otp_email_sink = sink
    engine = _ctx_provider()
    pw_hash = svc.hasher.hash_password("ValidPass!123")
    totp_secret = TotpManager.generate_secret()
    packed_totp = pack_totp_secret_for_user(svc.vault_cipher, user_id="u-1", secret_b32=totp_secret)

    assert _decrypt_or_raw_totp_secret(svc, "u-1", "JBSWY3DPEHPK3PXP") == "JBSWY3DPEHPK3PXP"
    assert _decrypt_or_raw_totp_secret(svc, "u-1", packed_totp) == totp_secret

    async def _ensure_2fa_ws(_eng, u, *, evaluator=None):
        assert _eng is engine and u.id == "u-1" and evaluator is svc.evaluator

    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.ensure_user_personal_workspace_from_pg",
        _ensure_2fa_ws,
    )
    sent_calls: list[dict[str, object]] = []

    async def _cap_send(
        _eng,
        *,
        cipher=None,
        recipient_email="",
        otp_code="",
        locale="",
        otp_email_sink=None,
        instance="",
    ):
        sent_calls.append(
            {
                "cipher": cipher,
                "recipient_email": recipient_email,
                "otp_code": otp_code,
                "locale": locale,
                "sink": otp_email_sink,
                "instance": instance,
            }
        )

    async def _cap_create(_eng, **kw):
        sent_calls.append({"create": kw})
        return ("c-1", "raw-tok-1234567890")

    monkeypatch.setattr("orcia_api.routers._auth_2fa_helpers.send_login_email_otp", _cap_send)
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.create_login_second_factor_challenge_on_postgres18",
        _cap_create,
    )

    # Rejection cases: missing, inactive, disabled IAM, missing pw hash, wrong pw, bad inline TOTP
    for bad_cand, pw, code, err in (
        (None, "ValidPass!123", None, InvalidCredentialsError),
        (
            _candidate(password_hash_argon2id=pw_hash, is_active=False),
            "ValidPass!123",
            None,
            InvalidCredentialsError,
        ),
        (
            _candidate(password_hash_argon2id=pw_hash, iam_status="DISABLED"),
            "ValidPass!123",
            None,
            InvalidCredentialsError,
        ),
        (_candidate(password_hash_argon2id=None), "ValidPass!123", None, InvalidCredentialsError),
        (_candidate(password_hash_argon2id=pw_hash), "WrongPass!", None, InvalidCredentialsError),
        (
            _candidate(
                password_hash_argon2id=pw_hash, totp_enabled=True, totp_secret_encrypted=packed_totp
            ),
            "ValidPass!123",
            "000000",
            InvalidMfaCodeError,
        ),
    ):
        monkeypatch.setattr(
            "orcia_api.routers._auth_2fa_helpers.load_local_auth_candidate_from_postgres18",
            lambda _c, *, email, bc=bad_cand: (
                _async_val(bc) if email == "u1@orcia.fr" else _async_val(None)
            ),
        )
        with pytest.raises(err) as exc_e:
            await authenticate_pg_local_with_policy(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                response=Response(),
                svc=svc,
                policy=_sso_policy(auth_mode="LOCAL", two_factor_mode="TOTP"),
                email="u1@orcia.fr",
                password=pw,
                totp_code=code,
                trace_id="a" * 32,
            )
        assert exc_e.value.instance == "/api/v1/auth/test"

    for two_fa, cand, code, hdrs, expected_kind in (
        ("NONE", _candidate(password_hash_argon2id=pw_hash), None, [], None),
        (
            "EMAIL_OTP",
            _candidate(password_hash_argon2id=pw_hash),
            None,
            [(b"accept-language", b"  EN-us ")],
            "EMAIL_OTP",
        ),
        (
            "TOTP",
            _candidate(
                password_hash_argon2id=pw_hash, totp_enabled=True, totp_secret_encrypted=packed_totp
            ),
            f" {TotpManager.generate_code(totp_secret)} ",
            [],
            None,
        ),
        (
            "TOTP",
            _candidate(
                password_hash_argon2id=pw_hash, totp_enabled=True, totp_secret_encrypted=packed_totp
            ),
            None,
            [],
            "TOTP",
        ),
        ("TOTP", _candidate(password_hash_argon2id=pw_hash), None, [], "TOTP_ENROLL"),
    ):
        monkeypatch.setattr(
            "orcia_api.routers._auth_2fa_helpers.load_local_auth_candidate_from_postgres18",
            lambda _c, *, email, c=cand: (
                _async_val(c) if email == "u1@orcia.fr" else _async_val(None)
            ),
        )
        res = await authenticate_pg_local_with_policy(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app, headers=hdrs),
            response=Response(),
            svc=svc,
            policy=_sso_policy(auth_mode="LOCAL", two_factor_mode=two_fa),
            email="u1@orcia.fr",
            password="ValidPass!123",  # pragma: allowlist secret
            totp_code=code,
            trace_id="a" * 32,
        )
        assert res.challenge_kind == expected_kind
        assert res.user_id == "u-1" and res.email == "u1@orcia.fr" and res.trace_id == "a" * 32
        if expected_kind is not None:
            assert (
                res.display_name == "U1"
                and res.platform_role == "CONTRIBUTOR"
                and res.human_profile_archetype == "CONTRIBUTOR"
                and res.primary_org_unit_id == "org-1"
                and res.roles == ["CONTRIBUTOR"]
                and res.must_change_password is False
                and res.requires_two_factor is True
                and res.access_token == ""
                and res.challenge_token == "raw-tok-1234567890"
            )
        if expected_kind == "EMAIL_OTP":
            assert (
                res.masked_destination == "u***@orcia.fr"
                and res.expires_in_seconds == EMAIL_OTP_TTL_SECONDS
            )
        if expected_kind == "TOTP_ENROLL":
            assert res.totp_provisioning_uri and res.totp_manual_key
            assert res.expires_in_seconds == 300
    assert any(
        c.get("locale") == "en"
        and c.get("recipient_email") == "u1@orcia.fr"
        and len(str(c.get("otp_code", ""))) == 6
        and c.get("instance") == "/api/v1/auth/test"
        and c.get("cipher") is svc.vault_cipher
        and c.get("sink") is sink
        for c in sent_calls
    )
    created_calls = [c["create"] for c in sent_calls if "create" in c]
    assert any(
        cr.get("challenge_kind") == "EMAIL_OTP" and cr.get("ttl_seconds") == EMAIL_OTP_TTL_SECONDS
        for cr in created_calls
    )
    assert any(
        cr.get("challenge_kind") == "TOTP_ENROLL" and cr.get("pending_totp_secret_encrypted")
        for cr in created_calls
    )


@pytest.mark.asyncio
async def test_auth_2fa_verify_and_resend_matrix(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()
    engine = _ctx_provider()
    totp_secret = TotpManager.generate_secret()
    packed_totp = pack_totp_secret_for_user(svc.vault_cipher, user_id="u-1", secret_b32=totp_secret)
    now = datetime.now(UTC)
    valid_otp = "654321"
    otp_hash = hash_otp_code(challenge_id="c-1", otp_code=valid_otp)
    active_cand = _candidate(totp_enabled=True, totp_secret_encrypted=packed_totp)
    chal_base = {
        "id": "c-1",
        "user_id": "u-1",
        "challenge_kind": "EMAIL_OTP",
        "otp_code_hash": otp_hash,
        "pending_totp_secret_encrypted": packed_totp,
        "masked_destination": "u***1@orcia.fr",
        "attempts_count": 0,
        "max_attempts": 5,
        "expires_at": now + timedelta(minutes=5),
        "consumed_at": None,
    }

    recorded: list[dict[str, object]] = []

    async def _cap_ws(_eng, u, *, evaluator=None):
        recorded.append({"ws_uid": u.id, "evaluator": evaluator})

    async def _cap_send_2(_eng, **kw):
        recorded.append({"send": kw})

    async def _cap_upd(_eng, **kw):
        recorded.append({"upd": kw})

    async def _cap_act(_eng, **kw):
        recorded.append({"act": kw})

    async def _cap_cand(_conn, *, user_id):
        recorded.append({"cand_uid": user_id})
        return active_cand

    async def _cap_cons(_eng, *, challenge_id):
        recorded.append({"cons_cid": challenge_id})
        return True

    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.ensure_user_personal_workspace_from_pg", _cap_ws
    )
    monkeypatch.setattr("orcia_api.routers._auth_2fa_helpers.send_login_email_otp", _cap_send_2)
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.update_login_challenge_email_otp_on_postgres18",
        _cap_upd,
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.activate_user_totp_secret_on_postgres18", _cap_act
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.load_auth_candidate_by_id_from_postgres18", _cap_cand
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.consume_login_challenge_on_postgres18", _cap_cons
    )

    # Happy path for EMAIL_OTP, TOTP, TOTP_ENROLL
    for kind, code in (
        ("EMAIL_OTP", f" {valid_otp} "),
        ("TOTP", TotpManager.generate_code(totp_secret)),
        ("TOTP_ENROLL", TotpManager.generate_code(totp_secret)),
    ):
        monkeypatch.setattr(
            "orcia_api.routers._auth_2fa_helpers.load_login_challenge_by_token_from_postgres18",
            lambda _eng, *, challenge_token, k=kind: (
                _async_val(SimpleNamespace(**{**chal_base, "challenge_kind": k}))
                if challenge_token == "tok-1234567890abcdef"
                else _async_val(None)
            ),
        )
        out = await execute_verify_login_2fa(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app),
            response=Response(),
            svc=svc,
            challenge_token="tok-1234567890abcdef",
            code=code,
            trace_id="a" * 32,
        )
        assert out.requires_two_factor is False and len(out.access_token) > 10
        assert out.trace_id == "a" * 32

    assert any(
        r.get("act") == {"user_id": "u-1", "encrypted_totp_secret": packed_totp} for r in recorded
    )
    assert any(r.get("cons_cid") == "c-1" for r in recorded)
    assert any(r.get("cand_uid") == "u-1" for r in recorded)
    assert any(r.get("ws_uid") == "u-1" and r.get("evaluator") is svc.evaluator for r in recorded)

    # Resend happy path (with masked_destination=None fallback)
    app.state.otp_email_sink = InMemoryOtpEmailSink()
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.load_login_challenge_by_token_from_postgres18",
        lambda _eng, *, challenge_token: (
            _async_val(SimpleNamespace(**{**chal_base, "masked_destination": None}))
            if challenge_token == "tok-1234567890abcdef"
            else _async_val(None)
        ),
    )
    resend_ok = await execute_resend_login_2fa(
        engine=engine,  # type: ignore[arg-type]
        request=_make_request(app, headers=[(b"accept-language", b"fr")]),
        svc=svc,
        challenge_token="tok-1234567890abcdef",
        trace_id="b" * 32,
    )
    assert (
        resend_ok.sent is True
        and resend_ok.masked_destination == "u***@orcia.fr"
        and resend_ok.expires_in_seconds == EMAIL_OTP_TTL_SECONDS
        and resend_ok.trace_id == "b" * 32
    )
    upd_rec = [r["upd"] for r in recorded if "upd" in r][0]
    assert (
        upd_rec["challenge_id"] == "c-1"
        and len(str(upd_rec["new_otp_code"])) == 6
        and upd_rec["ttl_seconds"] == EMAIL_OTP_TTL_SECONDS
    )
    send_rec = [r["send"] for r in recorded if "send" in r][0]
    assert (
        send_rec["cipher"] is svc.vault_cipher
        and send_rec["recipient_email"] == "u1@orcia.fr"
        and send_rec["otp_code"] == upd_rec["new_otp_code"]
        and send_rec["locale"] == "fr"
        and send_rec["otp_email_sink"] is app.state.otp_email_sink
        and send_rec["instance"] == "/api/v1/auth/test"
    )

    # Error paths: invalid / expired / maxed / consume race / disabled user
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.increment_challenge_attempts_on_postgres18",
        lambda *_a, **_kw: _async_val(5),
    )
    with pytest.raises(InvalidOrExpiredLoginChallengeError):
        await execute_verify_login_2fa(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app),
            response=Response(),
            svc=svc,
            challenge_token="tok-1234567890abcdef",
            code="000000",
            trace_id="a" * 32,
        )
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.consume_login_challenge_on_postgres18",
        lambda *_a, **_kw: _async_val(False),
    )
    with pytest.raises(InvalidOrExpiredLoginChallengeError) as race_e:
        await execute_verify_login_2fa(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app),
            response=Response(),
            svc=svc,
            challenge_token="tok-1234567890abcdef",
            code=valid_otp,
            trace_id="a" * 32,
        )
    assert race_e.value.instance == "/api/v1/auth/test"


@pytest.mark.asyncio
async def test_auth_2fa_challenge_rejection_matrix(monkeypatch: pytest.MonkeyPatch) -> None:
    svc = build_default_auth_and_org_service(seed_reference_personas=False)
    app = FastAPI()
    engine = _ctx_provider()
    now = datetime.now(UTC)
    base_chal = {
        "id": "c-1",
        "user_id": "u-1",
        "challenge_kind": "EMAIL_OTP",
        "otp_code_hash": hash_otp_code(challenge_id="c-1", otp_code="111111"),
        "pending_totp_secret_encrypted": None,
        "masked_destination": None,
        "attempts_count": 0,
        "max_attempts": 5,
        "expires_at": now + timedelta(minutes=5),
        "consumed_at": None,
    }
    bad_chals = (
        None,
        SimpleNamespace(**{**base_chal, "consumed_at": now}),
        SimpleNamespace(**{**base_chal, "expires_at": now - timedelta(seconds=1)}),
        SimpleNamespace(**{**base_chal, "attempts_count": 5}),
    )
    for bad_c in bad_chals:
        monkeypatch.setattr(
            "orcia_api.routers._auth_2fa_helpers.load_login_challenge_by_token_from_postgres18",
            lambda _eng, *, challenge_token, bc=bad_c: (
                _async_val(bc) if challenge_token == "tok-1234567890abcdef" else _async_val(None)
            ),
        )
        with pytest.raises(InvalidOrExpiredLoginChallengeError) as ve:
            await execute_verify_login_2fa(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                response=Response(),
                svc=svc,
                challenge_token="tok-1234567890abcdef",
                code="111111",
                trace_id="a" * 32,
            )
        assert ve.value.instance == "/api/v1/auth/test"
        with pytest.raises(InvalidOrExpiredLoginChallengeError) as re_e:
            await execute_resend_login_2fa(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                svc=svc,
                challenge_token="tok-1234567890abcdef",
                trace_id="a" * 32,
            )
        assert re_e.value.instance == "/api/v1/auth/test"

    # Non-EMAIL_OTP resend + disabled/missing user on verify & resend + non-lockout bad code
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.load_login_challenge_by_token_from_postgres18",
        lambda *_a, **_kw: _async_val(SimpleNamespace(**{**base_chal, "challenge_kind": "TOTP"})),
    )
    with pytest.raises(InvalidOrExpiredLoginChallengeError):
        await execute_resend_login_2fa(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app),
            svc=svc,
            challenge_token="tok-1234567890abcdef",
            trace_id="a" * 32,
        )

    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.load_login_challenge_by_token_from_postgres18",
        lambda *_a, **_kw: _async_val(SimpleNamespace(**base_chal)),
    )
    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.increment_challenge_attempts_on_postgres18",
        lambda *_a, **_kw: _async_val(2),
    )
    for bad_cand in (None, _candidate(is_active=False), _candidate(iam_status="DISABLED")):
        monkeypatch.setattr(
            "orcia_api.routers._auth_2fa_helpers.load_auth_candidate_by_id_from_postgres18",
            lambda *_a, bc=bad_cand, **_kw: _async_val(bc),
        )
        with pytest.raises(InvalidOrExpiredLoginChallengeError):
            await execute_verify_login_2fa(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                response=Response(),
                svc=svc,
                challenge_token="tok-1234567890abcdef",
                code="111111",
                trace_id="a" * 32,
            )
        with pytest.raises(InvalidOrExpiredLoginChallengeError):
            await execute_resend_login_2fa(
                engine=engine,  # type: ignore[arg-type]
                request=_make_request(app),
                svc=svc,
                challenge_token="tok-1234567890abcdef",
                trace_id="a" * 32,
            )

    monkeypatch.setattr(
        "orcia_api.routers._auth_2fa_helpers.load_auth_candidate_by_id_from_postgres18",
        lambda *_a, **_kw: _async_val(_candidate()),
    )
    with pytest.raises(InvalidMfaCodeError) as mfa_e:
        await execute_verify_login_2fa(
            engine=engine,  # type: ignore[arg-type]
            request=_make_request(app),
            response=Response(),
            svc=svc,
            challenge_token="tok-1234567890abcdef",
            code="000000",
            trace_id="a" * 32,
        )
    assert mfa_e.value.instance == "/api/v1/auth/test"

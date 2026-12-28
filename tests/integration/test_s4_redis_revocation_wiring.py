"""L2 real-Redis integration tests for S4 revocation wiring (`REQ-08a`, `REQ-08b`)."""

from __future__ import annotations

import pytest
from fastapi import FastAPI

from orcia_api.dependencies._lifespan_infra import shutdown_app_resources
from orcia_api.dependencies.core_and_lifespan import initialize_app_services
from orcia_core.config import generate_strong_secret
from orcia_core.permissions import KeyValueRevocationStore, build_default_auth_and_org_service
from orcia_core.permissions.errors import RevokedTokenError
from orcia_core.permissions.revocation import RevocationStoreUnavailableError


@pytest.mark.integration
@pytest.mark.asyncio
async def test_initialize_app_services_persists_revocation_across_instances_in_redis(
    isolated_worker_redis_env: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`REQ-08a`: Revoked JWTs persist in Redis and are rejected across separate app instances."""
    jwt_secret = generate_strong_secret(32)
    vault_key = generate_strong_secret(32)
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", jwt_secret)
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", vault_key)
    monkeypatch.setenv("REDIS_URL", isolated_worker_redis_env)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    app_a = FastAPI()
    app_b = FastAPI()
    try:
        initialize_app_services(app_a)
        initialize_app_services(app_b)

        rev_a = app_a.state.auth_service.revocation_store
        rev_b = app_b.state.auth_service.revocation_store
        assert isinstance(rev_a, KeyValueRevocationStore)
        assert isinstance(rev_b, KeyValueRevocationStore)

        # Issue and revoke token via instance A; verify instance B sees revocation via Redis.
        seeded_a = build_default_auth_and_org_service(revocation_store=rev_a)
        seeded_b = build_default_auth_and_org_service(revocation_store=rev_b)
        _user, tokens = seeded_a.login_local("marc.lead@orcia.io", "OrciaLead!2026")
        assert seeded_b.authenticate_access_token(tokens.access_token).email == "marc.lead@orcia.io"

        seeded_a.revoke_token(tokens.access_token, expected_type="access")
        with pytest.raises(RevokedTokenError):
            seeded_b.authenticate_access_token(tokens.access_token)
    finally:
        await shutdown_app_resources(app_a, None)
        await shutdown_app_resources(app_b, None)


@pytest.mark.integration
def test_initialize_app_services_fails_closed_on_unreachable_redis_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """`REQ-08b`: Unreachable Redis fails startup closed when `ORCIA_ENV=production`."""
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:1/0")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    app = FastAPI()
    with pytest.raises(RevocationStoreUnavailableError):
        initialize_app_services(app)

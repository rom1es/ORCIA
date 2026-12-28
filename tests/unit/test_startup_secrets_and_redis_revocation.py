"""L1a unit tests for S4: fail-closed startup secrets and Redis revocation wiring (BL-07/BL-08)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI

from orcia_api.dependencies.core_and_lifespan import initialize_app_services
from orcia_core.config import (
    MIN_PRODUCTION_SECRET_BYTES,
    ROTATABLE_SECRET_KEYS,
    WEAK_PLACEHOLDER_SECRETS,
    generate_strong_secret,
    is_strict_runtime_env,
    resolve_runtime_secret,
    validate_required_secret,
    validate_startup_secrets,
)
from orcia_core.permissions import (
    InMemoryRevocationStore,
    KeyValueRevocationStore,
    build_default_auth_and_org_service,
)
from orcia_core.permissions.revocation import RevocationStoreUnavailableError
from orcia_worker import _git_repo_runtime, rag_reindexer, trigger_dispatcher_daemon


class _FakeSyncRedis:
    def __init__(self, *, ping_error: Exception | None = None) -> None:
        self.store: dict[str, str] = {}
        self.closed = False
        self.ping_calls = 0
        self._ping_error = ping_error

    def ping(self) -> bool:
        self.ping_calls += 1
        if self._ping_error is not None:
            raise self._ping_error
        return True

    def set(self, name: str, value: str, *, ex: int | None = None) -> bool:
        _ = ex
        self.store[name] = value
        return True

    def exists(self, *names: str) -> int:
        return sum(1 for n in names if n in self.store)

    def close(self) -> None:
        self.closed = True


def _clear_secret_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ROTATABLE_SECRET_KEYS:
        monkeypatch.delenv(key, raising=False)
        monkeypatch.delenv(f"{key}_FILE", raising=False)


@pytest.mark.parametrize(
    ("env_val", "expected_strict"),
    [
        ("", False),
        ("local", False),
        ("LOCAL", False),
        ("test", False),
        ("staging", True),
        ("production", True),
        ("e2e", True),
    ],
)
def test_is_strict_runtime_env_matrix(
    monkeypatch: pytest.MonkeyPatch, env_val: str, expected_strict: bool
) -> None:
    monkeypatch.setenv("ORCIA_ENV", env_val)
    assert is_strict_runtime_env() is expected_strict


def test_is_strict_runtime_env_ignores_orcia_env_file_secret_indirection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_DB=orcia\n", encoding="utf-8")
    monkeypatch.setenv("ORCIA_ENV_FILE", str(env_file))
    monkeypatch.setenv("ORCIA_ENV", "test")
    assert is_strict_runtime_env() is False


@pytest.mark.parametrize(
    "bad_secret",
    [
        "",
        "   ",
        "short-key-123",
        "0" * 32,
        "a" * 40,
        "abababababababababababababababab",
        *sorted(s for s in WEAK_PLACEHOLDER_SECRETS if s),
    ],
)
def test_validate_required_secret_rejects_weak_short_and_missing_outside_local_test(
    monkeypatch: pytest.MonkeyPatch, bad_secret: str
) -> None:
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", bad_secret)
    with pytest.raises(ValueError, match="ORCIA_JWT_SIGNING_SECRET") as exc_info:
        validate_required_secret("ORCIA_JWT_SIGNING_SECRET")
    if bad_secret.strip():
        assert bad_secret.strip() not in str(exc_info.value)


def test_validate_required_secret_accepts_strong_env_and_file_secret(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("ORCIA_ENV", "production")
    strong_jwt = generate_strong_secret(MIN_PRODUCTION_SECRET_BYTES)
    strong_vault = generate_strong_secret(MIN_PRODUCTION_SECRET_BYTES)
    secret_file = tmp_path / "vault.key"
    secret_file.write_text(f"{strong_vault}\n", encoding="utf-8")

    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", strong_jwt)
    monkeypatch.delenv("ORCIA_PASSTHROUGH_MASTER_KEY", raising=False)
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY_FILE", str(secret_file))

    resolved = validate_startup_secrets()
    assert resolved == {
        "ORCIA_JWT_SIGNING_SECRET": strong_jwt,
        "ORCIA_PASSTHROUGH_MASTER_KEY": strong_vault,
    }


def test_resolve_runtime_secret_uses_ephemeral_non_literal_in_local_and_test(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_secret_env(monkeypatch)
    monkeypatch.setenv("ORCIA_ENV", "test")
    jwt_a = resolve_runtime_secret("ORCIA_JWT_SIGNING_SECRET")
    jwt_b = resolve_runtime_secret("ORCIA_JWT_SIGNING_SECRET")
    vault = resolve_runtime_secret("ORCIA_PASSTHROUGH_MASTER_KEY")

    assert jwt_a == jwt_b
    assert len(jwt_a.encode("utf-8")) >= MIN_PRODUCTION_SECRET_BYTES
    assert len(vault.encode("utf-8")) >= MIN_PRODUCTION_SECRET_BYTES
    assert jwt_a not in WEAK_PLACEHOLDER_SECRETS
    assert vault not in WEAK_PLACEHOLDER_SECRETS
    assert jwt_a != vault


def test_auth_service_fails_closed_without_secrets_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_secret_env(monkeypatch)
    monkeypatch.setenv("ORCIA_ENV", "production")
    with pytest.raises(ValueError, match="ORCIA_JWT_SIGNING_SECRET"):
        build_default_auth_and_org_service(seed_reference_personas=False)


def test_initialize_app_services_fails_closed_on_weak_secrets_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "change-me-jwt-signing-secret")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    app = FastAPI()
    with pytest.raises(ValueError, match="ORCIA_JWT_SIGNING_SECRET"):
        initialize_app_services(app)


def test_initialize_app_services_fails_closed_without_redis_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    app = FastAPI()
    with pytest.raises(RevocationStoreUnavailableError):
        initialize_app_services(app)


def test_initialize_app_services_fails_closed_when_redis_ping_fails_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import redis

    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6399/0")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    bad_redis = _FakeSyncRedis(ping_error=ConnectionError("redis down"))
    monkeypatch.setattr(redis.Redis, "from_url", lambda *_a, **_kw: bad_redis)

    app = FastAPI()
    with pytest.raises(RevocationStoreUnavailableError):
        initialize_app_services(app)
    assert bad_redis.closed is True


def test_initialize_app_services_wires_kv_revocation_store_and_allows_local_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import redis

    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6399/0")
    monkeypatch.delenv("DATABASE_URL", raising=False)

    fake_sync = _FakeSyncRedis()
    monkeypatch.setattr(redis.Redis, "from_url", lambda *_a, **_kw: fake_sync)
    app_prod = FastAPI()
    app_prod.state.redis_client = object()  # avoid opening real async redis socket
    initialize_app_services(app_prod)
    assert isinstance(app_prod.state.auth_service.revocation_store, KeyValueRevocationStore)
    assert fake_sync.ping_calls == 1

    # Local/test falls back to InMemoryRevocationStore when Redis is unavailable.
    monkeypatch.setenv("ORCIA_ENV", "test")
    monkeypatch.delenv("REDIS_URL", raising=False)
    app_test = FastAPI()
    initialize_app_services(app_test)
    assert isinstance(app_test.state.auth_service.revocation_store, InMemoryRevocationStore)


def test_initialize_app_services_rejects_preexisting_in_memory_revocation_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ORCIA_ENV", "production")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", generate_strong_secret(32))
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    app = FastAPI()
    app.state.auth_service = build_default_auth_and_org_service(seed_reference_personas=False)
    with pytest.raises(RevocationStoreUnavailableError):
        initialize_app_services(app)


@pytest.mark.asyncio
async def test_worker_startups_fail_closed_on_missing_or_weak_secrets_in_production(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_secret_env(monkeypatch)
    monkeypatch.setenv("ORCIA_ENV", "production")

    with pytest.raises(ValueError, match="ORCIA_JWT_SIGNING_SECRET"):
        await trigger_dispatcher_daemon.serve_trigger_dispatcher_daemon(
            once=True, database_url="", redis_url=""
        )

    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", generate_strong_secret(32))
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "0" * 32)
    with pytest.raises(ValueError, match="ORCIA_PASSTHROUGH_MASTER_KEY"):
        await trigger_dispatcher_daemon.serve_trigger_dispatcher_daemon(
            once=True, database_url="", redis_url=""
        )

    with pytest.raises(ValueError, match="ORCIA_PASSTHROUGH_MASTER_KEY"):
        _git_repo_runtime.resolve_worker_vault_cipher()

    monkeypatch.setattr(rag_reindexer, "create_async_engine", lambda *_a, **_kw: _noop_engine())
    with pytest.raises(ValueError, match="ORCIA_PASSTHROUGH_MASTER_KEY"):
        await rag_reindexer.execute_rag_reindex_worker_job_async(
            job_id="job-1",
            target_model_id="mdl-1",
            trace_id="a" * 32,
            database_url="postgresql+asyncpg://u:p@localhost/db",  # pragma: allowlist secret
        )


def _noop_engine() -> Any:
    class _E:
        async def dispose(self) -> None:
            return None

    return _E()

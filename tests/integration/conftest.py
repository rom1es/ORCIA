"""Session-scoped PG18 + lazy Redis + SeaweedFS fixtures with xdist worker isolation."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
import redis
from tests.integration._shared_topology_fixture import (
    PG_CREDS,
    SharedIntegrationTopology,
    clone_worker_database_from_template,
    open_shared_integration_topology,
)

_REPO_ROOT = Path(__file__).resolve().parents[2]
_S3_ENV_VARS = (
    "S3_ENDPOINT_URL",
    "SEAWEEDFS_ENDPOINT_URL",
    "ORCIA_SEAWEEDFS_ENDPOINT_URL",
    "SEAWEEDFS_S3_ENDPOINT",
    "S3_BUCKET_NAME",
    "ORCIA_S3_BUCKET",
)


def _flush_worker_redis(redis_url: str) -> None:
    client = redis.Redis.from_url(redis_url)
    try:
        client.flushdb()
    finally:
        client.close()


def _apply_s3_env(
    monkeypatch: pytest.MonkeyPatch, *, endpoint_url: str, bucket_prefix: str
) -> None:
    bucket_name = f"{bucket_prefix}-cas"
    monkeypatch.setenv("S3_ENDPOINT_URL", endpoint_url)
    monkeypatch.setenv("SEAWEEDFS_ENDPOINT_URL", endpoint_url)
    monkeypatch.setenv("ORCIA_SEAWEEDFS_ENDPOINT_URL", endpoint_url)
    monkeypatch.setenv("SEAWEEDFS_S3_ENDPOINT", endpoint_url)
    monkeypatch.setenv("S3_BUCKET_NAME", bucket_name)
    monkeypatch.setenv("ORCIA_S3_BUCKET", bucket_name)


@pytest.fixture(scope="session")
def shared_pg18_topology() -> Iterator[SharedIntegrationTopology]:
    """Boot session-scoped PG18 isolated per xdist worker with lazy Redis and SeaweedFS."""
    with open_shared_integration_topology(start_redis=False, start_seaweedfs=False) as topo:
        yield topo


@pytest.fixture(scope="session")
def shared_integration_topology(
    shared_pg18_topology: SharedIntegrationTopology,
) -> SharedIntegrationTopology:
    """Backward-compatible session alias returning `shared_pg18_topology`."""
    return shared_pg18_topology


@pytest.fixture(scope="session")
def shared_redis_service(shared_pg18_topology: SharedIntegrationTopology) -> str:
    """Lazily boot session-scoped Redis 7.4 for this xdist worker and return its URL."""
    return shared_pg18_topology.redis_url


@pytest.fixture(scope="session")
def shared_seaweedfs_service(shared_pg18_topology: SharedIntegrationTopology) -> str:
    """Lazily boot session-scoped SeaweedFS S3 for this xdist worker and return its URL."""
    return shared_pg18_topology.s3_endpoint_url


@pytest.fixture
def isolated_worker_redis_env(
    shared_redis_service: str,
    monkeypatch: pytest.MonkeyPatch,
) -> Iterator[str]:
    """Flush worker Redis before and after test and configure `REDIS_URL`."""
    _flush_worker_redis(shared_redis_service)
    monkeypatch.setenv("REDIS_URL", shared_redis_service)
    try:
        yield shared_redis_service
    finally:
        _flush_worker_redis(shared_redis_service)


@pytest.fixture
def isolated_worker_s3_env(
    shared_pg18_topology: SharedIntegrationTopology,
    shared_seaweedfs_service: str,
    monkeypatch: pytest.MonkeyPatch,
) -> str:
    """Configure SeaweedFS S3 endpoint and bucket env vars for the active xdist worker."""
    _apply_s3_env(
        monkeypatch,
        endpoint_url=shared_seaweedfs_service,
        bucket_prefix=shared_pg18_topology.s3_bucket_prefix,
    )
    return shared_seaweedfs_service


@pytest.fixture
def isolated_worker_pg18_env(
    shared_pg18_topology: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> Iterator[SharedIntegrationTopology]:
    """Reset worker PG18/DBOS DBs, clear unused Redis/S3 env, and bind lazy service hooks."""
    topo = shared_pg18_topology
    admin_sync_url = f"postgresql+psycopg://{PG_CREDS}@/postgres?host={topo.pg_sock_dir}"
    clone_worker_database_from_template(
        admin_sync_url,
        template_db=topo.template_db,
        dbos_template_db=topo.dbos_template_db,
        app_db_name=topo.app_db_name,
        dbos_db_name=topo.dbos_db_name,
        lock_path=topo.template_clone_lock_path,
    )
    monkeypatch.setenv("DATABASE_URL", topo.async_database_url)
    monkeypatch.setenv("DBOS_SYSTEM_DATABASE_URL", topo.dbos_system_database_url)
    uses_redis_fixture = any(
        n in request.fixturenames for n in ("isolated_worker_redis_env", "shared_redis_service")
    )
    uses_s3_fixture = any(
        n in request.fixturenames for n in ("isolated_worker_s3_env", "shared_seaweedfs_service")
    )
    if not uses_redis_fixture:
        monkeypatch.setenv("REDIS_URL", "")
    if not uses_s3_fixture:
        for var in _S3_ENV_VARS:
            monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("ORCIA_ENV_FILE", str(_REPO_ROOT / ".orcia-run" / "does-not-exist.env"))
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")

    activated_redis_url: str | None = None
    activated_s3 = False

    def _on_redis(url: str) -> None:
        nonlocal activated_redis_url
        if activated_redis_url is None:
            _flush_worker_redis(url)
            monkeypatch.setenv("REDIS_URL", url)
            activated_redis_url = url

    def _on_s3(endpoint_url: str) -> None:
        nonlocal activated_s3
        if not activated_s3:
            _apply_s3_env(
                monkeypatch,
                endpoint_url=endpoint_url,
                bucket_prefix=topo.s3_bucket_prefix,
            )
            activated_s3 = True

    topo.bind_optional_service_hooks(
        on_redis=None if uses_redis_fixture else _on_redis,
        on_s3=None if uses_s3_fixture else _on_s3,
    )
    try:
        yield topo
    finally:
        topo.bind_optional_service_hooks(on_redis=None, on_s3=None)
        if activated_redis_url is not None:
            _flush_worker_redis(activated_redis_url)

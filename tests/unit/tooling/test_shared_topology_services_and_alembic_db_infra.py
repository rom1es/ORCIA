"""Unit tests for lazy optional topology services, shared Alembic DBs, and Redis isolation."""

from __future__ import annotations

import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from testcontainers.core.wait_strategies import LogMessageWaitStrategy
from tests.integration import conftest as integ_conftest
from tests.integration._shared_topology_fixture import (
    DEFAULT_DBOS_TEMPLATE_DB,
    DEFAULT_TEMPLATE_DB,
    PG_CREDS,
    SharedIntegrationTopology,
    _LazyOptionalServices,
    open_shared_integration_topology,
)
from tests.integration._tc_socket_helpers import open_shared_pg18_alembic_database

pytestmark = pytest.mark.story("32.3")
REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_test_topology(
    tmp_path: Path, stack: ExitStack, wid: str = "gw1", widx: int = 1
) -> SharedIntegrationTopology:
    return SharedIntegrationTopology(
        worker_id=wid,
        pg_sock_dir=tmp_path,
        template_db=DEFAULT_TEMPLATE_DB,
        dbos_template_db=DEFAULT_DBOS_TEMPLATE_DB,
        app_db_name=f"orcia_test_{wid}",
        dbos_db_name=f"orcia_dbos_{wid}",
        async_database_url=f"postgresql+asyncpg://u:p@/orcia_test_{wid}",
        sync_database_url=f"postgresql+psycopg://u:p@/orcia_test_{wid}",
        dbos_system_database_url=f"postgresql://u:p@/orcia_dbos_{wid}",
        redis_db_index=widx,
        s3_bucket_prefix=f"orcia-{wid}",
        template_clone_lock_path=tmp_path / "template_clone.lock",
        _services=_LazyOptionalServices(worker_idx=widx, stack=stack),
    )


class _FakeDockerContainer:
    def __init__(self, image: str, started: list[str], exited: list[str]) -> None:
        self.image, self._started, self._exited = image, started, exited
        self._sock: Path | None = None
        self.wait_strategy: Any = None

    def with_exposed_ports(self, *_ports: int) -> _FakeDockerContainer:
        return self

    def with_command(self, _cmd: str) -> _FakeDockerContainer:
        return self

    def with_env(self, _k: str, _v: str) -> _FakeDockerContainer:
        return self

    def with_volume_mapping(self, host_dir: str, *_args: object) -> _FakeDockerContainer:
        self._sock = Path(host_dir)
        return self

    def waiting_for(self, strategy: Any) -> _FakeDockerContainer:
        self.wait_strategy = strategy
        return self

    def __enter__(self) -> _FakeDockerContainer:
        self._started.append(self.image)
        if self._sock is not None:
            (self._sock / ".s.PGSQL.5432").touch()
        return self

    def __exit__(self, *_args: object) -> None:
        self._exited.append(self.image)

    def get_exposed_port(self, port: int) -> int:
        return 16379 if port == 6379 else 19000

    def get_logs(self) -> tuple[bytes, bytes]:
        return (b"database system is ready to accept connections\n" * 2, b"")


def _fake_container_factory(
    started: list[str],
    exited: list[str],
    created: list[_FakeDockerContainer] | None = None,
) -> Any:
    def _factory(img: str) -> _FakeDockerContainer:
        box = _FakeDockerContainer(img, started, exited)
        if created is not None:
            created.append(box)
        return box

    return _factory


@pytest.mark.story("OPT-06")
def test_lazy_optional_services_single_boot_and_fresh_topology_state(tmp_path: Path) -> None:
    started_images: list[str] = []
    exited_images: list[str] = []
    created_containers: list[_FakeDockerContainer] = []
    with (
        patch(
            "tests.integration._shared_topology_fixture.DockerContainer",
            side_effect=_fake_container_factory(started_images, exited_images, created_containers),
        ),
        patch("tests.integration._shared_topology_fixture._warmup_seaweedfs") as mock_warmup,
    ):
        with ExitStack() as stack_pg_only:
            topo_pg = _make_test_topology(tmp_path, stack_pg_only, "gw1", 1)
            assert topo_pg.redis_started is False and topo_pg.seaweedfs_started is False
        assert started_images == [] and exited_images == []

        redis_hooks: list[str] = []
        s3_hooks: list[str] = []
        with ExitStack() as stack_lazy:
            topo = _make_test_topology(tmp_path, stack_lazy, "gw2", 2)
            topo.bind_optional_service_hooks(on_redis=redis_hooks.append, on_s3=s3_hooks.append)
            assert topo.redis_url == topo.redis_url == "redis://127.0.0.1:16379/2?socket_timeout=30"
            assert topo.redis_started is True and topo.seaweedfs_started is False
            assert started_images == ["redis:7.4.2-alpine"]
            assert topo.s3_endpoint_url == topo.s3_endpoint_url == "http://127.0.0.1:19000"
            assert topo.seaweedfs_started is True
            assert started_images == ["redis:7.4.2-alpine", "chrislusf/seaweedfs:4.17"]
        assert len(created_containers) == 2
        assert all(isinstance(c.wait_strategy, LogMessageWaitStrategy) for c in created_containers)
        assert len(redis_hooks) == 2 and len(s3_hooks) == 2
        mock_warmup.assert_called_once_with("http://127.0.0.1:19000")
        assert set(exited_images) == {"redis:7.4.2-alpine", "chrislusf/seaweedfs:4.17"}


@pytest.mark.story("OPT-11")
def test_open_shared_pg18_alembic_database_lifecycle_and_suffix_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with ExitStack() as stack:
        topo = _make_test_topology(tmp_path, stack, "gw1", 1)
        for bad_suffix in ("bad-suffix", "a;DROP", ""):
            with (
                pytest.raises(ValueError, match="Invalid Alembic db_suffix"),
                open_shared_pg18_alembic_database(topo, bad_suffix, monkeypatch, REPO_ROOT),
            ):
                pass
        with (
            pytest.raises(ValueError, match="PostgreSQL database identifier too long"),
            open_shared_pg18_alembic_database(topo, "s" * 50, monkeypatch, REPO_ROOT),
        ):
            pass

        autocommit_calls: list[tuple[str, tuple[tuple[str, object], ...]]] = []

        def _fake_exec(admin_url: str, *stmts: tuple[str, object]) -> None:
            autocommit_calls.append((admin_url, stmts))

        fake_engine = MagicMock()
        exec_patch = "tests.integration._tc_socket_helpers._exec_autocommit"
        eng_patch = "tests.integration._tc_socket_helpers.sa.create_engine"
        with (
            patch(exec_patch, side_effect=_fake_exec),
            patch(eng_patch, return_value=fake_engine),
        ):
            with open_shared_pg18_alembic_database(topo, "tc_0013", monkeypatch, REPO_ROOT) as (
                engine,
                alembic_cfg,
            ):
                assert engine is fake_engine
                expected_url = (
                    f"postgresql+psycopg://{PG_CREDS}@/orcia_alembic_gw1_tc_0013?host={tmp_path}"
                )
                assert os.environ["DATABASE_URL"] == expected_url
                assert os.environ["ORCIA_ENV_FILE"] == str(
                    REPO_ROOT / ".orcia-run" / "does-not-exist.env"
                )
                assert alembic_cfg.get_main_option("sqlalchemy.url") == expected_url
                assert len(autocommit_calls) == 1
                assert autocommit_calls[0][1] == (
                    ('DROP DATABASE IF EXISTS "orcia_alembic_gw1_tc_0013" WITH (FORCE)', None),
                    ('CREATE DATABASE "orcia_alembic_gw1_tc_0013"', None),
                )
                assert fake_engine.dispose.call_count == 0
            assert fake_engine.dispose.call_count == 1
            assert len(autocommit_calls) == 2
            assert autocommit_calls[1][1] == (
                ('DROP DATABASE IF EXISTS "orcia_alembic_gw1_tc_0013" WITH (FORCE)', None),
            )

            with (
                pytest.raises(RuntimeError, match="boom"),
                open_shared_pg18_alembic_database(topo, "tc_0015", monkeypatch, REPO_ROOT),
            ):
                raise RuntimeError("boom")
            assert fake_engine.dispose.call_count == 2
            assert len(autocommit_calls) == 4
            assert autocommit_calls[3][1] == (
                ('DROP DATABASE IF EXISTS "orcia_alembic_gw1_tc_0015" WITH (FORCE)', None),
            )

        with (
            patch(exec_patch, side_effect=_fake_exec),
            patch(eng_patch, side_effect=RuntimeError("engine init failed")),
        ):
            with (
                pytest.raises(RuntimeError, match="engine init failed"),
                open_shared_pg18_alembic_database(topo, "tc_0016", monkeypatch, REPO_ROOT),
            ):
                pass
            assert fake_engine.dispose.call_count == 2
            assert len(autocommit_calls) == 6
            assert autocommit_calls[5][1] == (
                ('DROP DATABASE IF EXISTS "orcia_alembic_gw1_tc_0016" WITH (FORCE)', None),
            )


@pytest.mark.story("OPT-06")
def test_open_shared_integration_topology_lazy_defaults() -> None:
    started: list[str] = []
    exited: list[str] = []
    with (
        patch(
            "tests.integration._shared_topology_fixture.DockerContainer",
            side_effect=_fake_container_factory(started, exited),
        ),
        patch("tests.integration._shared_topology_fixture.prepare_pg18_template_database"),
        patch("tests.integration._shared_topology_fixture.prepare_dbos_template_database"),
        patch("tests.integration._shared_topology_fixture.clone_worker_database_from_template"),
        open_shared_integration_topology() as topo,
    ):
        assert topo.redis_started is False and topo.seaweedfs_started is False
    assert started == ["pgvector/pgvector:pg18"] and exited == ["pgvector/pgvector:pg18"]


@pytest.mark.story("OPT-06")
def test_conftest_pg18_and_redis_env_isolation_and_flush_behavior(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_redis = MagicMock()
    redis_url = "redis://127.0.0.1:16379/1?socket_timeout=30"
    monkeypatch.setenv("REDIS_URL", "redis://stale:6379/0")
    for var in integ_conftest._S3_ENV_VARS:
        monkeypatch.setenv(var, "stale")
    with (
        ExitStack() as stack,
        patch("tests.integration.conftest.clone_worker_database_from_template"),
        patch("tests.integration.conftest.redis.Redis.from_url", return_value=fake_redis),
    ):
        topo = _make_test_topology(tmp_path, stack, "gw1", 1)
        topo._services._redis_url = redis_url
        pg_gen = contextmanager(
            integ_conftest.isolated_worker_pg18_env.__wrapped__  # type: ignore[attr-defined]
        )
        redis_gen = contextmanager(
            integ_conftest.isolated_worker_redis_env.__wrapped__  # type: ignore[attr-defined]
        )
        req_pg = SimpleNamespace(fixturenames=("isolated_worker_pg18_env",))
        with pg_gen(topo, monkeypatch, req_pg):
            assert os.environ.get("REDIS_URL") == ""
            assert all(v not in os.environ for v in integ_conftest._S3_ENV_VARS)
            assert fake_redis.flushdb.call_count == 0
        assert fake_redis.flushdb.call_count == 0

        with pg_gen(topo, monkeypatch, req_pg):
            assert topo.redis_url == topo.redis_url == redis_url
            assert os.environ.get("REDIS_URL") == redis_url and fake_redis.flushdb.call_count == 1
        assert fake_redis.flushdb.call_count == 2

        fake_redis.flushdb.reset_mock()
        req = SimpleNamespace(
            fixturenames=("isolated_worker_redis_env", "isolated_worker_pg18_env")
        )
        with redis_gen(redis_url, monkeypatch), pg_gen(topo, monkeypatch, req):
            assert os.environ.get("REDIS_URL") == redis_url and fake_redis.flushdb.call_count == 1
            assert topo.redis_url == redis_url and fake_redis.flushdb.call_count == 1
        assert fake_redis.flushdb.call_count == 2

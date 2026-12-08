"""Unit tests for shared unit/PG18 fixtures, PEP 562 lazy imports, and AST index."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
import tempfile
from contextlib import ExitStack, contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from testcontainers.core.wait_strategies import LogMessageWaitStrategy
from tests.integration import conftest as integ_conftest
from tests.integration._shared_topology_fixture import (
    DEFAULT_DBOS_TEMPLATE_DB,
    DEFAULT_TEMPLATE_DB,
    PG_CREDS,
    SharedIntegrationTopology,
    _LazyOptionalServices,
    clone_worker_database_from_template,
    open_shared_integration_topology,
    prepare_dbos_template_database,
    prepare_pg18_template_database,
    resolve_template_clone_lock_path,
    resolve_worker_identity,
)
from tests.integration._tc_socket_helpers import open_shared_pg18_alembic_database
from tests.unit.fakes.test_app_helpers import (
    RepoSourceIndex,
    create_seeded_test_app,
    run_with_lifespan,
    use_cassette_llm,
)

pytestmark = pytest.mark.story("32.3")
REPO_ROOT = Path(__file__).resolve().parents[3]


def test_seeded_test_app_fixture_isolation_step1(seeded_test_app: FastAPI) -> None:
    assert isinstance(seeded_test_app, FastAPI)
    seeded_test_app.dependency_overrides[object] = lambda: "mutated"
    seeded_test_app.state.custom_transient_flag = "leaked"


def test_seeded_test_app_fixture_isolation_step2(seeded_test_app: FastAPI) -> None:
    assert seeded_test_app.dependency_overrides == {}
    assert not hasattr(seeded_test_app.state, "custom_transient_flag")
    assert len(seeded_test_app.state.workflows_v2_sql_store._memory_fallback) >= 1


@pytest.fixture
def _mutating_transitive_app_fixture(seeded_test_app: FastAPI) -> FastAPI:
    seeded_test_app.dependency_overrides[object] = lambda: "transitive_leak"
    seeded_test_app.state.transitive_flag = True
    seeded_test_app.state.workflows_v2_sql_store._memory_fallback["leaked:1"] = {"id": "leaked"}
    use_cassette_llm(seeded_test_app)
    return seeded_test_app


def test_seeded_test_app_transitive_fixture_isolation_step1(
    _mutating_transitive_app_fixture: FastAPI,
) -> None:
    assert object in _mutating_transitive_app_fixture.dependency_overrides
    assert _mutating_transitive_app_fixture.state.transitive_flag is True


def test_seeded_test_app_transitive_fixture_isolation_step2(seeded_test_app: FastAPI) -> None:
    assert seeded_test_app.dependency_overrides == {}
    assert not hasattr(seeded_test_app.state, "transitive_flag")
    assert "leaked:1" not in seeded_test_app.state.workflows_v2_sql_store._memory_fallback
    assert type(seeded_test_app.state.llm_gateway).__name__ != "DeterministicCassetteLLM"


def test_isolate_seeded_test_app_state_resets_on_exception_and_skips_non_app(
    seeded_test_app: FastAPI,
) -> None:
    from tests import conftest as root_conftest

    iso_gen = contextmanager(
        root_conftest._isolate_seeded_test_app_state.__wrapped__  # type: ignore[attr-defined]
    )
    with iso_gen(SimpleNamespace(fixturenames=("repo_source_index",))):
        seeded_test_app.dependency_overrides[object] = lambda: "no_app_skip"
    assert object in seeded_test_app.dependency_overrides

    with (
        pytest.raises(RuntimeError, match="boom"),
        iso_gen(SimpleNamespace(fixturenames=("seeded_test_app",))),
    ):
        seeded_test_app.state.exception_flag = "leaked"
        use_cassette_llm(seeded_test_app)
        raise RuntimeError("boom")

    assert seeded_test_app.dependency_overrides == {}
    assert not hasattr(seeded_test_app.state, "exception_flag")
    assert type(seeded_test_app.state.llm_gateway).__name__ != "DeterministicCassetteLLM"


@pytest.mark.asyncio
async def test_create_seeded_test_app_and_run_with_lifespan() -> None:
    app = create_seeded_test_app()
    async with run_with_lifespan(app) as booted:
        assert booted is app
        assert hasattr(booted.state, "auth_service")


def test_repo_source_index_caches_files_text_and_ast(repo_source_index: RepoSourceIndex) -> None:
    files = repo_source_index.files_under("scripts/agent_check_lib")
    assert any(p.name == "stages.py" for p in files)
    stages_path = next(p for p in files if p.name == "stages.py")
    assert repo_source_index.read_text(stages_path) is repo_source_index.read_text(stages_path)
    assert repo_source_index.parse_ast(stages_path) is repo_source_index.parse_ast(stages_path)


def test_pep562_lazy_exports_resolve_all_symbols() -> None:
    from orcia_api.dependencies import _lazy_exports as dep_lazy
    from orcia_core.bootstrap import _lazy_exports as boot_lazy
    from orcia_core.orchestration import _lazy_exports as orch_lazy

    for pkg_name, lazy_mod in (
        ("orcia_api.dependencies", dep_lazy),
        ("orcia_core.bootstrap", boot_lazy),
        ("orcia_core.orchestration", orch_lazy),
    ):
        pkg = importlib.import_module(pkg_name)
        assert set(pkg.__all__) == set(lazy_mod.ALL_EXPORTS)
        for sym in lazy_mod.ALL_EXPORTS:
            assert hasattr(pkg, sym), f"{pkg_name}.{sym} failed lazy resolution"
        missing_attr = "__nonexistent_symbol_32_3__"
        with pytest.raises(AttributeError):
            getattr(pkg, missing_attr)


def test_orcia_api_main_lazy_app_and_entrypoint_compatibility() -> None:
    code = (
        "import orcia_api.main as m; "
        "assert m._LAZY_APP is None; "
        "import orcia_api; "
        "assert callable(orcia_api.create_app); "
        "sentinel = object(); "
        "m.create_app = lambda: sentinel; "
        "assert m.app is sentinel; "
        "assert m.app is orcia_api.app; "
        "assert m._LAZY_APP is sentinel"
    )
    py_paths = os.pathsep.join(
        str(REPO_ROOT / p)
        for p in (
            "packages/orcia-core/src",
            "packages/orcia-connectors/src",
            "apps/api/src",
            "apps/worker/src",
            ".",
        )
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=REPO_ROOT,
        env={**os.environ, "PYTHONPATH": py_paths},
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr


def test_integration_worker_isolation_and_flock_template_clone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PYTEST_XDIST_WORKER", "gw2")
    assert resolve_worker_identity() == ("gw2", 2)
    monkeypatch.delenv("PYTEST_XDIST_WORKER", raising=False)
    assert resolve_worker_identity() == ("master", 0)

    executed_sql: list[str] = []

    class _Conn:
        def execute(self, stmt: Any, _params: Any = None) -> None:
            executed_sql.append(str(stmt))

        def __enter__(self) -> _Conn:
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    fake_engine = MagicMock()
    fake_engine.connect.return_value = _Conn()
    lock_file = tmp_path / "tpl.lock"
    with patch(
        "tests.integration._shared_topology_fixture.sa.create_engine",
        return_value=fake_engine,
    ):
        clone_worker_database_from_template(
            "postgresql+psycopg://u:p@/postgres",  # pragma: allowlist secret
            template_db="orcia_template",
            app_db_name="orcia_test_gw2",
            dbos_db_name="orcia_dbos_gw2",
            lock_path=lock_file,
        )
    assert lock_file.exists()
    assert any(
        'CREATE DATABASE "orcia_test_gw2" TEMPLATE "orcia_template"' in s for s in executed_sql
    )
    assert any('CREATE DATABASE "orcia_dbos_gw2"' in s for s in executed_sql)
    fake_engine.dispose.assert_called_once()
    assert isinstance(SimpleNamespace(ok=True), SimpleNamespace)


@pytest.mark.story("OPT-06")
def test_resolve_template_clone_lock_path_per_container_and_invalid_ident(tmp_path: Path) -> None:
    sock_a, sock_b = tmp_path / "pg_gw0", tmp_path / "pg_gw1"
    lock_a = resolve_template_clone_lock_path(f"postgresql+psycopg://u:p@/postgres?host={sock_a}")
    lock_b = resolve_template_clone_lock_path(f"postgresql+psycopg://u:p@/postgres?host={sock_b}")
    assert lock_a == sock_a / "template_clone.lock" and lock_b == sock_b / "template_clone.lock"
    assert lock_a != lock_b and str(lock_a) != "/tmp/orcia_pg18_template_clone.lock"

    tcp_a = resolve_template_clone_lock_path("postgresql+psycopg://u:p@127.0.0.1:54321/postgres")
    tcp_b = resolve_template_clone_lock_path("postgresql+psycopg://u:p@127.0.0.1:54322/postgres")
    empty_host = resolve_template_clone_lock_path("postgresql+psycopg://u:p@/postgres")
    tcp_q = resolve_template_clone_lock_path("postgresql+psycopg://u:p@/postgres?host=127.0.0.1")
    for p in (tcp_a, tcp_b, empty_host, tcp_q):
        assert p.parent == Path(tempfile.gettempdir())
        assert str(p) != "/tmp/orcia_pg18_template_clone.lock"
    assert tcp_a != tcp_b and tcp_q != Path("127.0.0.1") / "template_clone.lock"

    override = tmp_path / "custom.lock"
    assert (
        resolve_template_clone_lock_path("postgresql+psycopg://u:p@/postgres", lock_path=override)
        == override
    )
    with pytest.raises(ValueError, match="Invalid PostgreSQL identifier"):
        clone_worker_database_from_template(
            f"postgresql+psycopg://u:p@/postgres?host={sock_a}",
            template_db=DEFAULT_TEMPLATE_DB,
            app_db_name="bad-db;drop",
            dbos_db_name="orcia_dbos_gw0",
        )


@pytest.mark.story("OPT-06")
def test_dual_template_preparation_and_clone_sql_with_backend_termination(tmp_path: Path) -> None:
    executed_sql: list[str] = []

    fake_engine = MagicMock()
    fake_engine.connect.return_value.__enter__.return_value.execute.side_effect = (
        lambda stmt, _params=None: executed_sql.append(str(stmt))
    )
    sock_dir = tmp_path / "sock"
    admin_url = f"postgresql+psycopg://u:p@/postgres?host={sock_dir}"

    with (
        patch(
            "tests.integration._shared_topology_fixture.sa.create_engine", return_value=fake_engine
        ),
        patch(
            "tests.integration._shared_topology_fixture.run_alembic_upgrade_head"
        ) as mock_alembic,
        patch("tests.integration._shared_topology_fixture.DBOS.migrate") as mock_dbos_mig,
        patch(
            "tests.integration._shared_topology_fixture.SQLAlchemyDatasource.migrate"
        ) as mock_ds_mig,
    ):
        prepare_dbos_template_database(admin_url, sock_dir=sock_dir)
        assert mock_dbos_mig.call_count == 1 and mock_ds_mig.call_count == 0
        assert any(
            f'ALTER DATABASE "{DEFAULT_DBOS_TEMPLATE_DB}" IS_TEMPLATE true' in s
            for s in executed_sql
        )

        executed_sql.clear()
        prepare_pg18_template_database(admin_url, sock_dir=sock_dir)
        mock_alembic.assert_called_once()
        assert mock_dbos_mig.call_count == 2 and mock_ds_mig.call_count == 1
        for pat in (
            f'ALTER DATABASE "{DEFAULT_TEMPLATE_DB}" IS_TEMPLATE true',
            "pg_terminate_backend",
        ):
            assert any(pat in s for s in executed_sql)

        executed_sql.clear()
        clone_worker_database_from_template(
            admin_url,
            template_db=DEFAULT_TEMPLATE_DB,
            app_db_name="orcia_test_gw2",
            dbos_db_name="orcia_dbos_gw2",
        )
        assert (sock_dir / "template_clone.lock").exists()
        for pat in (
            "pg_terminate_backend",
            f'CREATE DATABASE "orcia_test_gw2" TEMPLATE "{DEFAULT_TEMPLATE_DB}"',
            f'CREATE DATABASE "orcia_dbos_gw2" TEMPLATE "{DEFAULT_DBOS_TEMPLATE_DB}"',
        ):
            assert any(pat in s for s in executed_sql)
    assert fake_engine.dispose.call_count == 5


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
        with (
            patch(
                "tests.integration._tc_socket_helpers._exec_autocommit",
                side_effect=_fake_exec,
            ),
            patch(
                "tests.integration._tc_socket_helpers.sa.create_engine",
                return_value=fake_engine,
            ),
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
            patch(
                "tests.integration._tc_socket_helpers._exec_autocommit",
                side_effect=_fake_exec,
            ),
            patch(
                "tests.integration._tc_socket_helpers.sa.create_engine",
                side_effect=RuntimeError("engine init failed"),
            ),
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

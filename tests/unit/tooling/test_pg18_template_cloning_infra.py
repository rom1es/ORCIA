"""Unit tests for PG18/DBOS template cloning and per-container flock isolation."""

from __future__ import annotations

import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from tests.integration._shared_topology_fixture import (
    DEFAULT_DBOS_TEMPLATE_DB,
    DEFAULT_TEMPLATE_DB,
    clone_worker_database_from_template,
    prepare_dbos_template_database,
    prepare_pg18_template_database,
    resolve_template_clone_lock_path,
    resolve_worker_identity,
)

pytestmark = pytest.mark.story("32.3")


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

"""Shared `/tmp` socket & shared-PG18 Alembic helpers for integration tests."""

from __future__ import annotations

import re
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
import sqlalchemy as sa
from alembic.config import Config
from tests.integration._shared_topology_fixture import (
    PG_CREDS,
    SharedIntegrationTopology,
    _exec_autocommit,
    _quote_pg_ident,
)


def prepare_tc_sock_dir(prefix: str) -> Path:
    """Create a world-writable `/tmp` socket directory short enough for `AF_UNIX` sockets."""
    target = Path(tempfile.mkdtemp(prefix=f"orcia_{prefix}_"))
    target.chmod(0o777)
    return target


@contextmanager
def open_shared_pg18_alembic_database(
    topo: SharedIntegrationTopology,
    db_suffix: str,
    monkeypatch: pytest.MonkeyPatch,
    repo_root: Path,
) -> Iterator[tuple[sa.Engine, Config]]:
    """Create a fresh empty DB on `topo` PG18, yield `(engine, alembic_cfg)`, and drop it."""
    if not re.fullmatch(r"[A-Za-z0-9_]+", db_suffix):
        raise ValueError(f"Invalid Alembic db_suffix: {db_suffix!r}")
    db_name = f"orcia_alembic_{topo.worker_id}_{db_suffix}"
    if len(db_name) > 63:
        raise ValueError(f"PostgreSQL database identifier too long: {db_name!r}")

    admin_sync_url = f"postgresql+psycopg://{PG_CREDS}@/postgres?host={topo.pg_sock_dir}"
    db_ident = _quote_pg_ident(db_name)
    _exec_autocommit(
        admin_sync_url,
        (f"DROP DATABASE IF EXISTS {db_ident} WITH (FORCE)", None),
        (f"CREATE DATABASE {db_ident}", None),
    )

    sync_url = f"postgresql+psycopg://{PG_CREDS}@/{db_name}?host={topo.pg_sock_dir}"
    engine: sa.Engine | None = None
    try:
        monkeypatch.setenv("DATABASE_URL", sync_url)
        monkeypatch.setenv("ORCIA_ENV_FILE", str(repo_root / ".orcia-run" / "does-not-exist.env"))
        alembic_cfg = Config(str(repo_root / "infra" / "migrations" / "alembic.ini"))
        alembic_cfg.set_main_option("script_location", str(repo_root / "infra" / "migrations"))
        alembic_cfg.set_main_option("sqlalchemy.url", sync_url)
        engine = sa.create_engine(sync_url)
        yield engine, alembic_cfg
    finally:
        if engine is not None:
            engine.dispose()
        _exec_autocommit(
            admin_sync_url,
            (f"DROP DATABASE IF EXISTS {db_ident} WITH (FORCE)", None),
        )

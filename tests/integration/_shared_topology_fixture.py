"""Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers."""

from __future__ import annotations

import fcntl
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
import sqlalchemy as sa
from dbos import DBOS, SQLAlchemyDatasource
from testcontainers.core.container import DockerContainer
from testcontainers.core.wait_strategies import LogMessageWaitStrategy
from tests.integration import _shared_pg18_seeds_fixture as _seeds

from orcia_core.catalog import SeaweedFsS3HttpBackend

activate_pack_with_slots = _seeds.activate_pack_with_slots
seed_org_workspace_admin = _seeds.seed_org_workspace_admin

REPO_ROOT = Path(__file__).resolve().parents[2]
PG_CREDS = "orcia:orcia_dev_secret"  # pragma: allowlist secret
DEFAULT_TEMPLATE_DB = "orcia_template"
DEFAULT_DBOS_TEMPLATE_DB = "orcia_dbos_template"
_S3_SECRET = "orcia_seaweed_secret"  # pragma: allowlist secret


def _warmup_seaweedfs(endpoint_url: str) -> None:
    with httpx.Client(timeout=25.0) as client:
        backend = SeaweedFsS3HttpBackend(endpoint_url=endpoint_url, http_client=client)
        for key in ("w0", "w1"):
            backend.put_bytes("orcia-warmup", f"cas/{key}", key.encode(), "text/plain")


class _LazyOptionalServices:
    """Lazy session-scoped Redis 7.4 and SeaweedFS container controller."""

    def __init__(self, *, worker_idx: int, stack: ExitStack) -> None:
        self._worker_idx, self._stack = worker_idx, stack
        self._redis_url: str | None = None
        self._s3_endpoint_url: str | None = None
        self._on_redis: Callable[[str], None] | None = None
        self._on_s3: Callable[[str], None] | None = None

    @property
    def redis_started(self) -> bool:
        return self._redis_url is not None

    @property
    def seaweedfs_started(self) -> bool:
        return self._s3_endpoint_url is not None

    def bind_hooks(
        self,
        on_redis: Callable[[str], None] | None = None,
        on_s3: Callable[[str], None] | None = None,
    ) -> None:
        self._on_redis, self._on_s3 = on_redis, on_s3

    def ensure_redis(self) -> str:
        if self._redis_url is None:
            wait = LogMessageWaitStrategy("Ready to accept connections").with_startup_timeout(20)
            rc = self._stack.enter_context(
                DockerContainer("redis:7.4.2-alpine").with_exposed_ports(6379).waiting_for(wait)
            )
            p = int(rc.get_exposed_port(6379))
            self._redis_url = f"redis://127.0.0.1:{p}/{self._worker_idx}?socket_timeout=30"
        if self._on_redis is not None:
            self._on_redis(self._redis_url)
        return self._redis_url

    def ensure_seaweedfs(self) -> str:
        if self._s3_endpoint_url is None:
            w = LogMessageWaitStrategy("Start Seaweed S3 API Server").with_startup_timeout(30)
            s3 = self._stack.enter_context(
                DockerContainer("chrislusf/seaweedfs:4.17")
                .with_command("server -s3 -s3.port=9000 -ip.bind=0.0.0.0 -dir=/tmp")
                .with_env("AWS_ACCESS_KEY_ID", "orcia_seaweed")
                .with_env("AWS_SECRET_ACCESS_KEY", _S3_SECRET)
                .with_exposed_ports(9000)
                .waiting_for(w)
            )
            endpoint_url = f"http://127.0.0.1:{int(s3.get_exposed_port(9000))}"
            _warmup_seaweedfs(endpoint_url)
            self._s3_endpoint_url = endpoint_url
        if self._on_s3 is not None:
            self._on_s3(self._s3_endpoint_url)
        return self._s3_endpoint_url


@dataclass(frozen=True, slots=True)
class SharedIntegrationTopology:
    """Isolated per-xdist-worker connection endpoints for PG18, DBOS, Redis, and SeaweedFS."""

    worker_id: str
    pg_sock_dir: Path
    template_db: str
    dbos_template_db: str
    app_db_name: str
    dbos_db_name: str
    async_database_url: str
    sync_database_url: str
    dbos_system_database_url: str
    redis_db_index: int
    s3_bucket_prefix: str
    template_clone_lock_path: Path
    _services: _LazyOptionalServices

    @property
    def redis_started(self) -> bool:
        return self._services.redis_started

    @property
    def seaweedfs_started(self) -> bool:
        return self._services.seaweedfs_started

    @property
    def redis_url(self) -> str:
        return self._services.ensure_redis()

    @property
    def s3_endpoint_url(self) -> str:
        return self._services.ensure_seaweedfs()

    def bind_optional_service_hooks(
        self,
        on_redis: Callable[[str], None] | None = None,
        on_s3: Callable[[str], None] | None = None,
    ) -> None:
        self._services.bind_hooks(on_redis, on_s3)


def resolve_worker_identity() -> tuple[str, int]:
    """Return `(worker_id, worker_index)` isolated for `pytest-xdist` (`gw0..gwN` or `master`)."""
    worker_id = os.environ.get("PYTEST_XDIST_WORKER", "master").strip() or "master"
    if worker_id.startswith("gw") and worker_id[2:].isdigit():
        return worker_id, int(worker_id[2:]) % 8
    return worker_id, 0


@contextmanager
def _acquire_file_lock(lock_path: Path) -> Iterator[None]:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a+", encoding="utf-8") as handle:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _quote_pg_ident(name: str) -> str:
    if not name.replace("_", "").isalnum():
        raise ValueError(f"Invalid PostgreSQL identifier: {name!r}")
    return f'"{name}"'


def run_alembic_upgrade_head(pg_url: str) -> None:
    """Run Alembic `upgrade head` against `pg_url` with isolated environment."""
    ini = "infra/migrations/alembic.ini"
    cmd = [f"{Path(sys.executable).parent}/alembic", "-c", ini, "upgrade", "head"]
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": pg_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }
    subprocess.run(cmd, cwd=REPO_ROOT, env=env, check=True)


def resolve_template_clone_lock_path(admin_sync_url: str, *, lock_path: Path | None = None) -> Path:
    """Resolve a per-container template clone lock path from Unix socket dir or TCP endpoint."""
    if lock_path is not None:
        return lock_path
    parsed = sa.make_url(admin_sync_url)
    hp = parsed.query.get("host")
    raw_hp = (
        hp[0] if isinstance(hp, tuple) and hp else (hp if isinstance(hp, str) else "")
    ).strip()
    if raw_hp.startswith("/"):
        return Path(raw_hp) / "template_clone.lock"
    digest = hashlib.sha256(
        f"{parsed.host or 'localhost'}:{parsed.port or 5432}".encode()
    ).hexdigest()[:16]
    return Path(tempfile.gettempdir()) / f"orcia_pg18_template_clone_{digest}.lock"


def run_dbos_schema_migrations(db_url: str, *, include_datasource: bool = False) -> None:
    """Run public DBOS system (and optional datasource) schema migrations once on `db_url`."""
    sync_url = (
        sa.make_url(db_url)
        .set(drivername="postgresql+psycopg")
        .render_as_string(hide_password=False)
    )
    DBOS.migrate(sync_url, schema="dbos")
    if include_datasource:
        SQLAlchemyDatasource.migrate(sync_url, schema="dbos")


_TERMINATE_SQL = (
    "SELECT pg_terminate_backend(pid, 5000) FROM pg_stat_activity "
    "WHERE datname = ANY(:names) AND pid <> pg_backend_pid()"
)


def _exec_autocommit(
    admin_sync_url: str, *statements: tuple[str, dict[str, object] | None]
) -> None:
    engine = sa.create_engine(admin_sync_url, isolation_level="AUTOCOMMIT")
    try:
        with engine.connect() as conn:
            for sql_text, params in statements:
                conn.execute(sa.text(sql_text), params or {})
    finally:
        engine.dispose()


def _prepare_template_database(
    admin_sync_url: str, template_db: str, sock_dir: Path, *, with_app: bool
) -> None:
    tpl_ident = _quote_pg_ident(template_db)
    _exec_autocommit(
        admin_sync_url,
        (f"DROP DATABASE IF EXISTS {tpl_ident} WITH (FORCE)", None),
        (f"CREATE DATABASE {tpl_ident}", None),
    )
    tpl_q = f"@/{template_db}?host={sock_dir}"
    if with_app:
        run_alembic_upgrade_head(f"postgresql+asyncpg://{PG_CREDS}{tpl_q}")
    run_dbos_schema_migrations(
        f"postgresql+psycopg://{PG_CREDS}{tpl_q}", include_datasource=with_app
    )
    _exec_autocommit(
        admin_sync_url,
        (_TERMINATE_SQL, {"names": [template_db]}),
        (f"ALTER DATABASE {tpl_ident} IS_TEMPLATE true", None),
    )


def prepare_pg18_template_database(
    admin_sync_url: str, *, template_db: str = DEFAULT_TEMPLATE_DB, sock_dir: Path
) -> None:
    """Create `template_db`, run Alembic + DBOS migrations, and mark `IS_TEMPLATE`."""
    _prepare_template_database(admin_sync_url, template_db, sock_dir, with_app=True)


def prepare_dbos_template_database(
    admin_sync_url: str, *, template_db: str = DEFAULT_DBOS_TEMPLATE_DB, sock_dir: Path
) -> None:
    """Create `template_db`, run public `DBOS.migrate`, and mark `IS_TEMPLATE`."""
    _prepare_template_database(admin_sync_url, template_db, sock_dir, with_app=False)


def clone_worker_database_from_template(
    admin_sync_url: str,
    *,
    template_db: str,
    app_db_name: str,
    dbos_db_name: str,
    dbos_template_db: str = DEFAULT_DBOS_TEMPLATE_DB,
    lock_path: Path | None = None,
) -> None:
    """Serialize `CREATE DATABASE ... TEMPLATE` under per-container `fcntl.flock`."""
    effective_lock = resolve_template_clone_lock_path(admin_sync_url, lock_path=lock_path)
    stmts: list[tuple[str, dict[str, object] | None]] = [
        (_TERMINATE_SQL, {"names": [template_db, dbos_template_db]})
    ]
    for target, tpl in ((app_db_name, template_db), (dbos_db_name, dbos_template_db)):
        t_id, s_id = _quote_pg_ident(target), _quote_pg_ident(tpl)
        stmts += [
            (f"DROP DATABASE IF EXISTS {t_id} WITH (FORCE)", None),
            (f"CREATE DATABASE {t_id} TEMPLATE {s_id} STRATEGY = FILE_COPY", None),
        ]
    with _acquire_file_lock(effective_lock):
        _exec_autocommit(admin_sync_url, *stmts)


@contextmanager
def open_shared_integration_topology(
    *, start_redis: bool = False, start_seaweedfs: bool = False
) -> Iterator[SharedIntegrationTopology]:
    """Boot session PG18 (plus lazy Redis/SeaweedFS) isolated per xdist worker."""
    os.environ["TESTCONTAINERS_RYUK_DISABLED"] = "true"
    worker_id, worker_idx = resolve_worker_identity()
    sock_dir = Path(tempfile.mkdtemp(prefix=f"orcia_shared_pg_{worker_id}_"))
    sock_dir.chmod(0o777)
    pg_box = (
        DockerContainer("pgvector/pgvector:pg18")
        .with_command(
            "postgres -c fsync=off -c synchronous_commit=off "
            "-c full_page_writes=off -c max_wal_size=1GB"
        )
        .with_env("POSTGRES_USER", "orcia")
        .with_env("POSTGRES_PASSWORD", "orcia_dev_secret")
        .with_env("POSTGRES_DB", "postgres")
        .with_volume_mapping(str(sock_dir), "/var/run/postgresql", "rw")
    )
    try:
        with ExitStack() as stack:
            pg = stack.enter_context(pg_box)
            for _ in range(150):
                logs = b"".join(pg.get_logs()).decode("utf-8", "ignore")
                if (
                    logs.count("database system is ready to accept connections") >= 2
                    and (sock_dir / ".s.PGSQL.5432").exists()
                ):
                    break
                time.sleep(0.2)
            admin_sync_url = f"postgresql+psycopg://{PG_CREDS}@/postgres?host={sock_dir}"
            lock_path = resolve_template_clone_lock_path(admin_sync_url)
            prepare_pg18_template_database(admin_sync_url, sock_dir=sock_dir)
            prepare_dbos_template_database(admin_sync_url, sock_dir=sock_dir)
            app_db, dbos_db = f"orcia_test_{worker_id}", f"orcia_dbos_{worker_id}"
            clone_worker_database_from_template(
                admin_sync_url,
                template_db=DEFAULT_TEMPLATE_DB,
                app_db_name=app_db,
                dbos_db_name=dbos_db,
                lock_path=lock_path,
            )
            services = _LazyOptionalServices(worker_idx=worker_idx, stack=stack)
            _ = services.ensure_redis() if start_redis else None
            _ = services.ensure_seaweedfs() if start_seaweedfs else None
            yield SharedIntegrationTopology(
                worker_id=worker_id,
                pg_sock_dir=sock_dir,
                template_db=DEFAULT_TEMPLATE_DB,
                dbos_template_db=DEFAULT_DBOS_TEMPLATE_DB,
                app_db_name=app_db,
                dbos_db_name=dbos_db,
                async_database_url=f"postgresql+asyncpg://{PG_CREDS}@/{app_db}?host={sock_dir}",
                sync_database_url=f"postgresql+psycopg://{PG_CREDS}@/{app_db}?host={sock_dir}",
                dbos_system_database_url=f"postgresql://{PG_CREDS}@/{dbos_db}?host={sock_dir}",
                redis_db_index=worker_idx,
                s3_bucket_prefix=f"orcia-{worker_id}",
                template_clone_lock_path=lock_path,
                _services=services,
            )
    finally:
        shutil.rmtree(sock_dir, ignore_errors=True)

"""Stdlib TCP socket guard keeping the Python fast-suite network- and DB-hermetic."""

from __future__ import annotations

import os
import socket
from collections.abc import Iterator, Mapping, MutableMapping
from collections.abc import Set as AbstractSet
from contextlib import contextmanager
from typing import Any

FAST_SUITE_NEUTRALIZED_ENV_FILE: str = "/nonexistent/.env"
FAST_SUITE_NEUTRALIZED_INFRA_ENV_VARS: tuple[str, ...] = (
    "REDIS_URL",
    "REDIS_HOST",
    "REDIS_PORT",
    "REDIS_DB",
    "DATABASE_URL",
    "POSTGRES_HOST",
    "POSTGRES_PORT",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_DB",
    "ORCIA_DB_HOST",
    "ORCIA_DB_PORT",
    "ORCIA_DB_USER",
    "ORCIA_DB_PASSWORD",
    "ORCIA_DB_NAME",
    "ORCIA_ENABLE_PG_SESSION_MAKER",
    "ORCIA_SEAWEEDFS_ENDPOINT_URL",
    "SEAWEEDFS_ENDPOINT_URL",
    "S3_ENDPOINT_URL",
    "MINIO_ENDPOINT_URL",
)

BLOCKED_INFRA_PORTS: frozenset[int] = frozenset(
    {
        5432,  # PostgreSQL default
        5433,  # ORCIA PG18 default
        6379,  # Redis default
        6380,  # Redis TLS / alt
        8333,  # SeaweedFS S3
        9000,  # MinIO / object storage
        9200,  # OpenSearch / Elasticsearch
        9333,  # SeaweedFS master
    }
)
EXEMPT_MARKERS: frozenset[str] = frozenset({"integration", "pg18", "e2e", "perf"})
LIVE_EVAL_OPT_IN_ENV_VAR: str = "ORCIA_L4B_LIVE_ENABLED"
LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost"})


class FastSuiteNetworkBlockedError(RuntimeError):
    """Raised when a fast-suite test attempts a TCP connection to an external or infra socket."""


def is_live_eval_socket_opt_in(environ: Mapping[str, str] | None = None) -> bool:
    """Return True iff the L4b live-eval socket opt-in env var is explicitly enabled."""
    target: Mapping[str, str] = os.environ if environ is None else environ
    return target.get(LIVE_EVAL_OPT_IN_ENV_VAR, "").strip().lower() in {"1", "true", "yes"}


def is_fast_suite_guarded(
    node_path: str,
    marker_names: AbstractSet[str],
    *,
    environ: Mapping[str, str] | None = None,
) -> bool:
    """Return True when a pytest item belongs to the hermetic fast-suite."""
    norm = node_path.replace("\\", "/")
    if norm.startswith("tests/integration/") or "/tests/integration/" in f"/{norm}":
        return False
    if marker_names & EXEMPT_MARKERS:
        return False
    return not ("eval_live" in marker_names and is_live_eval_socket_opt_in(environ))


def neutralize_fast_suite_infra_env(
    environ: MutableMapping[str, str] | None = None,
    *,
    neutralize_env_file: bool = True,
) -> dict[str, str | None]:
    """Set infra env vars to `""` so `load_dotenv(override=False)` cannot inject `.env` values."""
    target: MutableMapping[str, str] = os.environ if environ is None else environ
    previous: dict[str, str | None] = {}
    for var in FAST_SUITE_NEUTRALIZED_INFRA_ENV_VARS:
        previous[var] = target.get(var)
        target[var] = ""
    if neutralize_env_file:
        previous["ORCIA_ENV_FILE"] = target.get("ORCIA_ENV_FILE")
        target["ORCIA_ENV_FILE"] = FAST_SUITE_NEUTRALIZED_ENV_FILE
    return previous


def restore_fast_suite_infra_env(
    snapshot: Mapping[str, str | None],
    environ: MutableMapping[str, str] | None = None,
) -> None:
    """Restore environment keys from a snapshot captured by `neutralize_fast_suite_infra_env`."""
    target: MutableMapping[str, str] = os.environ if environ is None else environ
    for var, value in snapshot.items():
        if value is None:
            target.pop(var, None)
        else:
            target[var] = value


@contextmanager
def fast_suite_infra_env_guard(
    environ: MutableMapping[str, str] | None = None,
    *,
    neutralize_env_file: bool = True,
) -> Iterator[None]:
    """Neutralize `.env`/shell infra variables for fast-suite scope and restore on exit."""
    snapshot = neutralize_fast_suite_infra_env(
        environ,
        neutralize_env_file=neutralize_env_file,
    )
    try:
        yield
    finally:
        restore_fast_suite_infra_env(snapshot, environ)


def _extract_host_port(address: Any) -> tuple[str, int] | None:
    if (
        isinstance(address, tuple)
        and len(address) >= 2
        and isinstance(address[0], str)
        and isinstance(address[1], int)
    ):
        return address[0], address[1]
    return None


def _is_loopback_host(host: str) -> bool:
    return host.strip().lower() in LOOPBACK_HOSTS


@contextmanager
def fast_suite_socket_guard(
    *,
    nodeid: str,
    allow_local_socket: bool = False,
) -> Iterator[None]:
    """Intercept `AF_INET`/`AF_INET6` `connect`/`connect_ex` calls inside a fast-suite test."""
    orig_connect = socket.socket.connect
    orig_connect_ex = socket.socket.connect_ex

    def _assert_allowed(sock: socket.socket, address: Any) -> None:
        if sock.family not in (socket.AF_INET, socket.AF_INET6):
            return
        host_port = _extract_host_port(address)
        if host_port is None:
            raise FastSuiteNetworkBlockedError(
                f"Fast-suite TCP socket blocked (unrecognized target {address!r}) in {nodeid}."
            )
        host, port = host_port
        if port in BLOCKED_INFRA_PORTS:
            raise FastSuiteNetworkBlockedError(
                f"Fast-suite TCP socket blocked to infra port {host}:{port} in {nodeid}. "
                "Inject an InMemory* fake/DI override or move PG18/Redis/SeaweedFS tests "
                "under tests/integration/ (SharedIntegrationTopology)."
            )
        if allow_local_socket and _is_loopback_host(host):
            return
        raise FastSuiteNetworkBlockedError(
            f"Fast-suite TCP socket blocked: {host}:{port} in {nodeid}. "
            "Inject an InMemory* fake/DI override, use httpx.MockTransport, move DB tests "
            "under tests/integration/, or mark ephemeral in-process loopback tests with "
            "@pytest.mark.allow_local_socket."
        )

    def _guarded_connect(self: socket.socket, address: Any) -> None:
        _assert_allowed(self, address)
        orig_connect(self, address)

    def _guarded_connect_ex(self: socket.socket, address: Any) -> int:
        _assert_allowed(self, address)
        return orig_connect_ex(self, address)

    socket.socket.connect = _guarded_connect  # type: ignore[assignment,method-assign]
    socket.socket.connect_ex = _guarded_connect_ex  # type: ignore[assignment,method-assign]
    try:
        yield
    finally:
        socket.socket.connect = orig_connect  # type: ignore[method-assign]
        socket.socket.connect_ex = orig_connect_ex  # type: ignore[method-assign]

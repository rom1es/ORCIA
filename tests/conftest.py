"""Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app."""

from __future__ import annotations

import logging
import os
from collections.abc import Iterator
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from tests._fast_suite_socket_guard import (
    fast_suite_infra_env_guard,
    fast_suite_socket_guard,
    is_fast_suite_guarded,
)

if TYPE_CHECKING:
    from fastapi import FastAPI

os.environ.setdefault("ORCIA_ENV", "test")
if os.environ.get("ORCIA_SQL_ECHO", "").strip().lower() not in {"1", "true", "yes"}:
    for _sql_logger_name in ("sqlalchemy.engine.Engine", "sqlalchemy.pool"):
        logging.getLogger(_sql_logger_name).setLevel(logging.WARNING)


@pytest.fixture(scope="module", autouse=True)
def _enforce_fast_suite_module_env_hermeticity(
    request: pytest.FixtureRequest,
) -> Iterator[None]:
    """Neutralize `.env` / shell infra vars for module-scoped fast-suite fixtures."""
    if not is_fast_suite_guarded(str(request.path), set()):
        yield
        return
    with fast_suite_infra_env_guard():
        yield


@pytest.fixture(autouse=True)
def _enforce_fast_suite_socket_hermeticity(request: pytest.FixtureRequest) -> Iterator[None]:
    """Block outbound/infra TCP sockets and neutralize infra env during fast-suite pytest runs."""
    marker_names = {m.name for m in request.node.iter_markers()}
    if not is_fast_suite_guarded(str(request.node.path), marker_names):
        yield
        return
    with (
        fast_suite_infra_env_guard(),
        fast_suite_socket_guard(
            nodeid=request.node.nodeid,
            allow_local_socket="allow_local_socket" in marker_names,
        ),
    ):
        yield


@pytest.fixture(autouse=True)
def _isolate_gitnexus_api_url_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure host `GITNEXUS_API_URL` never triggers outbound sockets during pytest."""
    monkeypatch.delenv("GITNEXUS_API_URL", raising=False)


class _ReadonlyAppHermeticityMiddleware:
    """Enforce infra env/socket blocking per sequential ASGI call (`TestClient`/Schemathesis)."""

    def __init__(self, asgi_app: Any) -> None:
        self._asgi_app = asgi_app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        with (
            fast_suite_infra_env_guard(),
            fast_suite_socket_guard(
                nodeid="shared_readonly_fastapi_app",
                allow_local_socket=False,
            ),
        ):
            await self._asgi_app(scope, receive, send)


@pytest.fixture(scope="session")
def shared_readonly_fastapi_app() -> FastAPI:
    """Session-scoped read-only FastAPI app for OpenAPI schema and route-audit tests."""
    from orcia_api.main import create_app

    mp = pytest.MonkeyPatch()
    mp.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    mp.delenv("DATABASE_URL", raising=False)
    mp.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    try:
        with fast_suite_infra_env_guard():
            app = create_app()
            app.openapi()
            app.middleware_stack = None
            app.add_middleware(_ReadonlyAppHermeticityMiddleware)
            app.middleware_stack = app.build_middleware_stack()
            return app
    finally:
        mp.undo()


@pytest.fixture(scope="session")
def shared_openapi_schema(shared_readonly_fastapi_app: FastAPI) -> dict[str, Any]:
    """Session-scoped cached OpenAPI 3.1 schema dict from `shared_readonly_fastapi_app`."""
    return shared_readonly_fastapi_app.openapi()


@pytest.fixture(scope="session")
def seeded_test_app() -> FastAPI:
    """Provide a session-scoped `create_seeded_test_app()` protected by per-test state isolation."""
    from tests.unit.fakes.test_app_helpers import ensure_seeded_test_app

    return ensure_seeded_test_app()


@pytest.fixture(autouse=True)
def _isolate_seeded_test_app_state(request: pytest.FixtureRequest) -> Iterator[None]:
    """Reset `seeded_test_app` state in `finally:` when the test or a fixture requests it."""
    if "seeded_test_app" not in request.fixturenames:
        yield
        return
    try:
        yield
    finally:
        from tests.unit.fakes.test_app_helpers import (
            SESSION_APP_STATE,
            reset_seeded_test_app_state,
        )

        app: FastAPI | None = SESSION_APP_STATE["app"]
        if app is not None:
            reset_seeded_test_app_state(app)


_LAYER_DIR_MARKERS: dict[str, str] = {
    "unit": "unit",
    "security": "security",
    "contract": "contract",
    "conformance": "contract",
    "evals": "eval",
    "integration": "integration",
}


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Auto-attach canonical layer markers based on top-level `tests/<layer>/` directory."""
    tests_root = (Path(config.rootpath) / "tests").resolve()
    for item in items:
        try:
            rel = Path(item.path).resolve().relative_to(tests_root)
        except ValueError:
            continue
        if not rel.parts:
            continue
        marker_name = _LAYER_DIR_MARKERS.get(rel.parts[0])
        if (
            marker_name is not None
            and not (marker_name == "eval" and item.get_closest_marker("eval_live") is not None)
            and item.get_closest_marker(marker_name) is None
        ):
            item.add_marker(getattr(pytest.mark, marker_name))
        if (
            len(rel.parts) >= 2
            and rel.parts[0] == "integration"
            and rel.parts[1] == "resilience"
            and item.get_closest_marker("resilience") is None
        ):
            item.add_marker(pytest.mark.resilience)


def pytest_collection_finish(session: pytest.Session) -> None:
    """Pre-warm `seeded_test_app` once per worker when collected tests request it."""
    if session.config.option.collectonly:
        return
    if any("seeded_test_app" in getattr(item, "fixturenames", ()) for item in session.items):
        from tests.unit.fakes.test_app_helpers import ensure_seeded_test_app

        ensure_seeded_test_app()

"""Global pytest configuration defaulting `ORCIA_ENV` to `"test"` and shared read-only app."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from fastapi import FastAPI

os.environ.setdefault("ORCIA_ENV", "test")


@pytest.fixture(scope="session")
def shared_readonly_fastapi_app() -> FastAPI:
    """Session-scoped read-only FastAPI app for OpenAPI schema and route-audit tests."""
    from orcia_api.main import create_app

    mp = pytest.MonkeyPatch()
    mp.setenv("ORCIA_ENV_FILE", "/nonexistent/.env")
    mp.delenv("DATABASE_URL", raising=False)
    mp.delenv("ORCIA_ENABLE_PG_SESSION_MAKER", raising=False)
    try:
        app = create_app()
        app.openapi()
        return app
    finally:
        mp.undo()


@pytest.fixture(scope="session")
def shared_openapi_schema(shared_readonly_fastapi_app: FastAPI) -> dict[str, Any]:
    """Session-scoped cached OpenAPI 3.1 schema dict from `shared_readonly_fastapi_app`."""
    return shared_readonly_fastapi_app.openapi()

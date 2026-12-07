"""Shared unit-test fixtures with env neutralization and cached `RepoSourceIndex`."""

from __future__ import annotations

import pytest
from tests._fast_suite_socket_guard import neutralize_fast_suite_infra_env

# Neutralize `.env` / shell infra vars before importing `orcia_api.main` or `orcia_worker.broker`
# (many unit modules trigger `load_orcia_env()` at import time).
neutralize_fast_suite_infra_env()

from tests.unit.fakes.test_app_helpers import (  # noqa: E402
    RepoSourceIndex,
    get_repo_source_index,
)


@pytest.fixture(scope="session")
def repo_source_index() -> RepoSourceIndex:
    """Provide a cached `RepoSourceIndex` for unit AST/file audits."""
    return get_repo_source_index()

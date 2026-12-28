"""Unit tests for shared unit fixtures, PEP 562 lazy exports, and AST index."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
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
    files = repo_source_index.files_under("scripts/generate_vitest_openapi_mocks_lib")
    assert any(p.name == "synthesizer.py" for p in files)
    target_path = next(p for p in files if p.name == "synthesizer.py")
    assert repo_source_index.read_text(target_path) is repo_source_index.read_text(target_path)
    assert repo_source_index.parse_ast(target_path) is repo_source_index.parse_ast(target_path)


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

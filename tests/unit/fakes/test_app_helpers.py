"""Canonical shared unit-test app, lifespan, and cached repo AST/file index helpers."""

from __future__ import annotations

import ast
import copy
import os
from collections import deque
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests._fast_suite_socket_guard import fast_suite_infra_env_guard

from orcia_api.main import create_app
from orcia_core.orchestration import register_default_step_executors
from orcia_core.packs import ApmPackCodec
from orcia_core.packs.models import LoadedPackBundleV2
from orcia_core.testing.cassette_llm import DeterministicCassetteLLM
from orcia_core.workflows import SqlVsmDefinitionsV2Store, SqlWorkflowDefinitionsV2Store

_REPO_ROOT = Path(__file__).resolve().parents[3]
_IGNORED_PARTS: frozenset[str] = frozenset({".venv", "__pycache__", "node_modules", ".git"})


@lru_cache(maxsize=1)
def _cached_sdlc_bundle() -> LoadedPackBundleV2:
    return ApmPackCodec().decode_directory(_REPO_ROOT / "packs" / "sdlc")


def create_seeded_test_app() -> FastAPI:
    """Return a real `create_app()` instance with SDLC workflows & VSMs pre-seeded in RAM stores."""
    app = create_app()
    bundle = _cached_sdlc_bundle()
    wf_store = SqlWorkflowDefinitionsV2Store(strict_sql=False)
    for wf in bundle.workflows:
        wf_store._memory_fallback[f"{wf.id}:{wf.version}"] = wf.model_dump(mode="json")
    vsm_store = SqlVsmDefinitionsV2Store(strict_sql=False)
    for vsm in bundle.vsm_specs:
        vsm_store._memory_fallback[vsm.id] = vsm.model_dump(mode="json")
    app.state.workflows_v2_sql_store = wf_store
    app.state.vsm_v2_sql_store = vsm_store
    return app


@asynccontextmanager
async def run_with_lifespan(app: FastAPI) -> AsyncIterator[FastAPI]:
    """Run FastAPI's real `lifespan_context` around `app` and yield it cleanly."""
    async with app.router.lifespan_context(app):
        yield app


class RepoSourceIndex:
    """Cached per-process repository `.py` file walker, source reader, and AST parser."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root.resolve()
        self._text_cache: dict[Path, str] = {}
        self._ast_cache: dict[Path, ast.Module] = {}
        self._dir_files_cache: dict[tuple[str, str], tuple[Path, ...]] = {}

    def files_under(self, rel_dir: str, *, suffix: str = ".py") -> tuple[Path, ...]:
        """Return cached sorted file paths under `rel_dir` matching `suffix`."""
        key = (rel_dir.strip("/"), suffix)
        cached = self._dir_files_cache.get(key)
        if cached is not None:
            return cached
        target = (self.repo_root / key[0]).resolve()
        if not target.is_dir():
            self._dir_files_cache[key] = ()
            return ()
        items = tuple(
            p
            for p in sorted(target.rglob(f"*{suffix}"))
            if p.is_file() and not any(part in _IGNORED_PARTS for part in p.parts)
        )
        self._dir_files_cache[key] = items
        return items

    def files_under_many(
        self, rel_dirs: tuple[str, ...], *, suffix: str = ".py"
    ) -> tuple[Path, ...]:
        """Return deduplicated sorted files across multiple repository-relative directories."""
        seen: dict[Path, None] = {}
        for rel_dir in rel_dirs:
            for path in self.files_under(rel_dir, suffix=suffix):
                seen[path] = None
        return tuple(sorted(seen))

    def read_text(self, path: Path) -> str:
        """Read and cache UTF-8 file text."""
        resolved = path.resolve()
        cached = self._text_cache.get(resolved)
        if cached is not None:
            return cached
        text = resolved.read_text(encoding="utf-8")
        self._text_cache[resolved] = text
        return text

    def parse_ast(self, path: Path) -> ast.Module:
        """Parse and cache AST module for `path`."""
        resolved = path.resolve()
        cached = self._ast_cache.get(resolved)
        if cached is not None:
            return cached
        rel = resolved.relative_to(self.repo_root)
        tree = ast.parse(self.read_text(resolved), filename=str(rel))
        self._ast_cache[resolved] = tree
        return tree


@lru_cache(maxsize=4)
def get_repo_source_index(repo_root: Path | None = None) -> RepoSourceIndex:
    """Return a cached `RepoSourceIndex` singleton for `repo_root`."""
    return RepoSourceIndex(repo_root or _REPO_ROOT)


SESSION_APP_STATE: dict[str, Any] = {
    "app": None,
    "base_state": None,
    "base_wf_fallback": None,
    "base_vsm_fallback": None,
    "base_evaluator_snapshot": None,
    "base_llm_gateway": None,
    "llm_swapped": False,
    "base_service_snapshots": None,
}


def _safe_snapshot_container(value: dict[Any, Any] | list[Any] | set[Any] | deque[Any]) -> Any:
    try:
        return copy.deepcopy(value)
    except Exception:
        return value.copy()


def _capture_service_snapshots(state: dict[str, Any]) -> dict[str, Any]:
    """Capture in-place resettable snapshots for `app.state` services without copying locks."""
    service_ids: set[int] = {id(v) for v in state.values() if v is not None}
    auth_svc = state.get("auth_service")
    ev = getattr(auth_svc, "evaluator", None)
    if ev is not None:
        service_ids.add(id(ev))

    visited: set[int] = set()
    containers: list[tuple[Any, Any]] = []
    attr_bindings: list[tuple[Any, str, Any]] = []

    def _walk(obj: Any, *, depth: int) -> None:
        if obj is None or depth > 4:
            return
        oid = id(obj)
        if oid in visited:
            return
        visited.add(oid)
        if isinstance(obj, (httpx.AsyncClient, type)) or callable(obj):
            return
        if not hasattr(obj, "__dict__"):
            return
        for attr, val in list(vars(obj).items()):
            if type(val).__name__ in {"lock", "RLock"}:
                continue
            if isinstance(val, (dict, list, set, deque)):
                containers.append((val, _safe_snapshot_container(val)))
                if isinstance(val, dict):
                    for nested in val.values():
                        if id(nested) not in service_ids and hasattr(nested, "__dict__"):
                            _walk(nested, depth=depth + 1)
                continue
            if (
                id(val) in service_ids
                or isinstance(val, (bool, int, float, str, bytes, tuple, frozenset))
                or val is None
            ):
                attr_bindings.append((obj, attr, val))
                continue
            if type(val).__module__ != "builtins" and hasattr(val, "__dict__"):
                attr_bindings.append((obj, attr, val))
                _walk(val, depth=depth + 1)

    for key, svc in state.items():
        if key in {"http_client", "workflows_v2_sql_store", "vsm_v2_sql_store"}:
            continue
        _walk(svc, depth=0)
    return {"containers": containers, "attr_bindings": attr_bindings}


def _restore_container(target: Any, snapshot: Any) -> None:
    if not target and not snapshot:
        return
    try:
        if target == snapshot:
            return
    except Exception:
        pass
    if isinstance(target, dict):
        target.clear()
        try:
            target.update(copy.deepcopy(snapshot))
        except Exception:
            target.update(snapshot)
    elif isinstance(target, list):
        target.clear()
        try:
            target.extend(copy.deepcopy(snapshot))
        except Exception:
            target.extend(snapshot)
    elif isinstance(target, set):
        target.clear()
        try:
            target.update(copy.deepcopy(snapshot))
        except Exception:
            target.update(snapshot)
    elif isinstance(target, deque):
        target.clear()
        try:
            target.extend(copy.deepcopy(snapshot))
        except Exception:
            target.extend(snapshot)


def _wire_llm_gateway(app: FastAPI, gateway: Any) -> None:
    app.state.llm_gateway = gateway
    boot = getattr(app.state, "bootstrap_service", None)
    gate_svc = getattr(boot, "gate_service", None)
    agentic_svc = getattr(gate_svc, "agentic_service", None)
    if agentic_svc is not None:
        agentic_svc.llm_port = gateway
    router_svc = getattr(app.state, "cognitive_router_service", None)
    if router_svc is not None and hasattr(router_svc, "_llm_gateway"):
        router_svc._llm_gateway = gateway
    assistant_svc = getattr(app.state, "assistant_service", None)
    if assistant_svc is not None and hasattr(assistant_svc, "_llm"):
        assistant_svc._llm = gateway
    agents_svc = getattr(app.state, "agents_and_skills_service", None)
    if agents_svc is not None and hasattr(agents_svc, "_llm_gateway"):
        agents_svc._llm_gateway = gateway
    connector_invoker = getattr(app.state, "connector_invoker", None)
    if connector_invoker is not None:
        register_default_step_executors(
            llm_gateway=gateway,
            connector_invoker=connector_invoker,
        )


def use_cassette_llm(
    app: FastAPI,
    cassette: DeterministicCassetteLLM | None = None,
) -> DeterministicCassetteLLM:
    """Attach `DeterministicCassetteLLM` to `app` for a single test; reset in `finally:`."""
    active = cassette if cassette is not None else DeterministicCassetteLLM()
    _wire_llm_gateway(app, active)
    SESSION_APP_STATE["llm_swapped"] = True
    return active


def reset_seeded_test_app_state(app: FastAPI) -> None:
    """Restore `app.dependency_overrides`, `app.state`, evaluator, stores, and `llm_gateway`."""
    app.dependency_overrides.clear()
    base_state = SESSION_APP_STATE["base_state"]
    if isinstance(base_state, dict):
        app.state._state.clear()
        app.state._state.update(base_state)

    wf_store = getattr(app.state, "workflows_v2_sql_store", None)
    base_wf = SESSION_APP_STATE["base_wf_fallback"]
    if wf_store is not None and isinstance(base_wf, dict):
        wf_store._memory_fallback.clear()
        wf_store._memory_fallback.update(copy.deepcopy(base_wf))

    vsm_store = getattr(app.state, "vsm_v2_sql_store", None)
    base_vsm = SESSION_APP_STATE["base_vsm_fallback"]
    if vsm_store is not None and isinstance(base_vsm, dict):
        vsm_store._memory_fallback.clear()
        vsm_store._memory_fallback.update(copy.deepcopy(base_vsm))

    auth_svc = getattr(app.state, "auth_service", None)
    ev = getattr(auth_svc, "evaluator", None)
    base_ev = SESSION_APP_STATE["base_evaluator_snapshot"]
    if ev is not None and isinstance(base_ev, tuple):
        org_map, ws_map, memberships, catalog_acls = base_ev
        ev._org_units_by_id.clear()
        ev._org_units_by_id.update(org_map)
        ev._workspaces_by_id.clear()
        ev._workspaces_by_id.update(ws_map)
        ev._memberships = tuple(memberships)
        ev._catalog_acls = tuple(catalog_acls)

    svc_snaps = SESSION_APP_STATE["base_service_snapshots"]
    if isinstance(svc_snaps, dict):
        for obj, attr, val in svc_snaps.get("attr_bindings", ()):
            if getattr(obj, attr, None) is not val:
                setattr(obj, attr, val)
        for target, snapshot in svc_snaps.get("containers", ()):
            _restore_container(target, snapshot)

    base_gw = SESSION_APP_STATE["base_llm_gateway"]
    if base_gw is not None and (
        SESSION_APP_STATE["llm_swapped"] or getattr(app.state, "llm_gateway", None) is not base_gw
    ):
        _wire_llm_gateway(app, base_gw)
    SESSION_APP_STATE["llm_swapped"] = False

    http_client = getattr(app.state, "http_client", None)
    if http_client is not None and getattr(http_client, "is_closed", False):
        fresh_client = httpx.AsyncClient(
            timeout=httpx.Timeout(300.0, connect=10.0),
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        )
        app.state.http_client = fresh_client
        if isinstance(base_state, dict):
            base_state["http_client"] = fresh_client


def ensure_seeded_test_app() -> FastAPI:
    """Create, warm up all routes, and snapshot `seeded_test_app` once per worker process."""
    cached_app: FastAPI | None = SESSION_APP_STATE["app"]
    if cached_app is not None:
        return cached_app

    prev_pg_sm = os.environ.pop("ORCIA_ENABLE_PG_SESSION_MAKER", None)
    prev_use_cassette = os.environ.pop("ORCIA_USE_CASSETTE_LLM", None)
    prev_llm_gateway = os.environ.pop("ORCIA_LLM_GATEWAY", None)
    try:
        with fast_suite_infra_env_guard():
            app = create_seeded_test_app()
            from orcia_api.main import _resolve_rehydrate_bearer_fn

            _resolve_rehydrate_bearer_fn()
            TestClient(app).get("/__orcia_test_route_warmup__")
            assert getattr(app.state, "db_engine", None) is None
    finally:
        if prev_pg_sm is not None:
            os.environ["ORCIA_ENABLE_PG_SESSION_MAKER"] = prev_pg_sm
        if prev_use_cassette is not None:
            os.environ["ORCIA_USE_CASSETTE_LLM"] = prev_use_cassette
        if prev_llm_gateway is not None:
            os.environ["ORCIA_LLM_GATEWAY"] = prev_llm_gateway

    SESSION_APP_STATE["app"] = app
    SESSION_APP_STATE["base_state"] = dict(app.state._state)
    wf_store = getattr(app.state, "workflows_v2_sql_store", None)
    vsm_store = getattr(app.state, "vsm_v2_sql_store", None)
    SESSION_APP_STATE["base_wf_fallback"] = (
        copy.deepcopy(wf_store._memory_fallback) if wf_store is not None else None
    )
    SESSION_APP_STATE["base_vsm_fallback"] = (
        copy.deepcopy(vsm_store._memory_fallback) if vsm_store is not None else None
    )
    auth_svc = getattr(app.state, "auth_service", None)
    ev = getattr(auth_svc, "evaluator", None)
    SESSION_APP_STATE["base_evaluator_snapshot"] = (
        (
            dict(ev._org_units_by_id),
            dict(ev._workspaces_by_id),
            tuple(ev._memberships),
            tuple(ev._catalog_acls),
        )
        if ev is not None
        else None
    )
    SESSION_APP_STATE["base_llm_gateway"] = getattr(app.state, "llm_gateway", None)
    SESSION_APP_STATE["llm_swapped"] = False
    SESSION_APP_STATE["base_service_snapshots"] = _capture_service_snapshots(
        SESSION_APP_STATE["base_state"]
    )
    return app

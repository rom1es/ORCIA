"""Tests for `infra/scripts/e2e/e2e_stack_config.py` (TEST-01 — isolated E2E stack)."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
MODULE_PATH = REPO_ROOT / "infra" / "scripts" / "e2e" / "e2e_stack_config.py"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("e2e_stack_config", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _url(host: str, port: int, db: str) -> str:
    return f"postgresql+asyncpg://orcia:{'pw'}@{host}:{port}/{db}"


PG_URL = _url("127.0.0.1", 49321, "orcia_e2e")


def test_isolated_url_accepts_only_e2e_database_on_non_dev_port() -> None:
    mod = _load()
    assert mod.is_isolated_e2e_database_url(PG_URL)


@pytest.mark.parametrize(
    "url",
    [
        _url("127.0.0.1", 5433, "orcia"),  # base de dev
        _url("127.0.0.1", 5433, "orcia_e2e"),  # port de dev
        _url("127.0.0.1", 49321, "orcia"),  # mauvais nom de base
        _url("db.prod.internal", 49321, "orcia_e2e"),  # hôte distant
        "",
    ],
)
def test_isolated_url_rejects_dev_remote_or_unnamed_databases(url: str) -> None:
    assert not _load().is_isolated_e2e_database_url(url)


def test_build_api_env_isolates_from_dev_dotenv_and_forces_cassette() -> None:
    mod = _load()
    env = mod.build_api_env(
        base_env={
            "PATH": "/usr/bin",
            "DATABASE_URL": "postgresql+asyncpg://dev@127.0.0.1:5433/orcia",
        },
        database_url=PG_URL,
        redis_url="redis://127.0.0.1:49322/0",
        api_port=8100,
    )
    assert env["DATABASE_URL"] == PG_URL
    assert env["REDIS_URL"] == "redis://127.0.0.1:49322/0"
    assert env["ORCIA_USE_CASSETTE_LLM"] == "true"
    assert env["ORCIA_API_PORT"] == "8100"
    assert env["PATH"] == "/usr/bin"
    # `.env` de développement jamais lu : fichier inexistant
    assert not Path(env["ORCIA_ENV_FILE"]).exists()
    # secrets non faibles (sinon le démarrage les remplace / refuse)
    assert env["ORCIA_JWT_SIGNING_SECRET"] not in mod.WEAK_E2E_SECRETS
    assert env["ORCIA_PASSTHROUGH_MASTER_KEY"] not in mod.WEAK_E2E_SECRETS
    assert env["LOG_LEVEL"] == "WARNING"

    env_echo = mod.build_api_env(
        base_env={"ORCIA_SQL_ECHO": "1"},
        database_url=PG_URL,
        redis_url="redis://127.0.0.1:49322/0",
        api_port=8100,
    )
    assert "LOG_LEVEL" not in env_echo


def test_build_api_env_refuses_non_isolated_database() -> None:
    mod = _load()
    with pytest.raises(ValueError, match="isol"):
        mod.build_api_env(
            base_env={},
            database_url=_url("127.0.0.1", 5433, "orcia"),
            redis_url="redis://127.0.0.1:6380/0",
            api_port=8100,
        )


def test_state_roundtrip(tmp_path: Path) -> None:
    mod = _load()
    state_file = tmp_path / "state.json"
    mod.write_state(
        state_file, database_url=PG_URL, redis_url="redis://127.0.0.1:1/0", api_port=8100
    )
    state = mod.read_state(state_file)
    assert state["database_url"] == PG_URL
    assert state["api_port"] == 8100


def test_read_state_missing_file_is_explicit(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="e2e_stack"):
        _load().read_state(tmp_path / "absent.json")


def test_resolve_state_file_defaults_and_honors_env_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    mod = _load()
    assert mod.resolve_state_file({}) == mod.STATE_FILE
    assert mod.resolve_state_file({"ORCIA_E2E_STATE_FILE": "   "}) == mod.STATE_FILE

    abs_state = tmp_path / "custom-shard-state.json"
    assert mod.resolve_state_file({"ORCIA_E2E_STATE_FILE": str(abs_state)}) == abs_state

    rel_state = ".orcia-run/e2e-stack-state-shard-2.json"
    assert mod.resolve_state_file({"ORCIA_E2E_STATE_FILE": rel_state}) == (
        mod.REPO_ROOT / rel_state
    )

    mod.write_state(
        abs_state,
        database_url=PG_URL,
        redis_url="redis://127.0.0.1:49322/0",
        api_port=8102,
    )
    monkeypatch.setenv("ORCIA_E2E_STATE_FILE", str(abs_state))
    loaded = mod.read_state()
    assert loaded["api_port"] == 8102
    assert loaded["database_url"] == PG_URL


def test_build_api_env_defaults_codegraph_provider_and_allows_override() -> None:
    mod = _load()
    env_default = mod.build_api_env(
        base_env={},
        database_url=PG_URL,
        redis_url="redis://127.0.0.1:49322/0",
        api_port=8100,
    )
    assert env_default["CODEGRAPH_PROVIDER"] == "pg_ast"

    env_override = mod.build_api_env(
        base_env={"CODEGRAPH_PROVIDER": "gitnexus"},
        database_url=PG_URL,
        redis_url="redis://127.0.0.1:49322/0",
        api_port=8100,
    )
    assert env_override["CODEGRAPH_PROVIDER"] == "gitnexus"


def test_run_codegraph_indexer_cli_guard_and_serialization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    for _env_key in (
        "CODEGRAPH_PROVIDER",
        "ORCIA_PASSTHROUGH_MASTER_KEY",
        "ORCIA_LLM_ALLOWED_PRIVATE_HOSTS",
    ):
        monkeypatch.setenv(_env_key, os.environ.get(_env_key, ""))
        monkeypatch.delenv(_env_key, raising=False)

    indexer_path = REPO_ROOT / "infra" / "scripts" / "e2e" / "run_codegraph_indexer.py"
    spec = importlib.util.spec_from_file_location("run_codegraph_indexer", indexer_path)
    assert spec is not None and spec.loader is not None
    indexer_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(indexer_mod)

    with pytest.raises(ValueError, match="non-isolated"):
        indexer_mod.run_indexer_cli(
            workspace_id="ws-1",
            datasource_id="ds-1",
            state={"database_url": _url("127.0.0.1", 5433, "orcia")},
        )

    import orcia_worker.codegraph_indexer as cg_mod

    async def _fake_exec(**kwargs: Any) -> Any:
        return SimpleNamespace(
            workspace_id=kwargs["workspace_id"],
            datasource_id=kwargs["datasource_id"],
            status="READY",
            freshness_status="SYNCED",
            head_sha="a" * 40,
            status_reason=None,
            purged=False,
        )

    monkeypatch.setattr(cg_mod, "execute_codegraph_index_job_async", _fake_exec)
    out = indexer_mod.run_indexer_cli(
        workspace_id="ws-1",
        datasource_id="ds-1",
        state={"database_url": PG_URL},
    )
    assert out == {
        "workspace_id": "ws-1",
        "datasource_id": "ds-1",
        "status": "READY",
        "freshness_status": "SYNCED",
        "head_sha": "a" * 40,
        "status_reason": None,
        "purged": False,
    }

"""L1a Unit Tests for Git repo doc/AST indexing and sidecar status (`REQ-05`..`REQ-09`)."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncEngine
from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter

from orcia_core.bootstrap._internal.sql_datasource_freshness import DatasourceWebhookContext
from orcia_core.orchestration.ai_models_crypto import pack_encrypted_api_key
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.rag._git_ast_indexer import index_git_ast_and_code_graph_impl
from orcia_core.rag.vector_and_ast import (
    bounded_rag_key,
    datasource_key_tag,
    normalize_git_repo_uri_for_source_uri,
)
from orcia_worker import _git_repo_runtime as rt_mod
from orcia_worker import codegraph_indexer as idx_mod
from orcia_worker._git_repo_rag_indexer import _collect_repo_bundles, _embed_doc_children_async
from orcia_worker._git_repo_runtime import (
    CODEGRAPH_SIDECAR_UNAVAILABLE,
    probe_codegraph_sidecar_async,
    resolve_codegraph_final_status,
)

SHA40 = "b2c3d4e5f60123456789abcdef0123456789abcd"  # pragma: allowlist secret
TRACE_ID = "0123456789abcdef0123456789abcdef"  # pragma: allowlist secret
MASTER_KEY = "unit-master-key-for-story-2-tests"


def _make_ctx(*, codegraph_enabled: bool = True) -> DatasourceWebhookContext:
    return DatasourceWebhookContext(
        datasource_id="11111111-1111-7111-8111-111111111111",
        workspace_id="22222222-2222-7222-8222-222222222222",
        alias="orcia-demo",
        source_nature="SOURCE_CODE",
        target_ref="main",
        target_scope=None,
        fingerprint_hash=None,
        freshness_status="PENDING_INITIAL_SYNC",
        connector_id=None,
        connector_base_url=None,
        connector_scheme="git",
        webhook_secret_encrypted=None,
        codegraph_enabled=codegraph_enabled,
        codegraph_auth_mode="SERVICE_ACCOUNT",
        codegraph_owner_user_id=None,
        codegraph_status="INDEXING" if codegraph_enabled else "DISABLED",
        datasource_uri="https://github.com/org/orcia-demo.git",
    )


class _DummyEngineStub(AsyncEngine):
    """Minimal AsyncEngine subclass stub verifying dispose() and connect() without sockets."""

    def __init__(self) -> None:
        self.disposed = False

    def connect(self) -> Any:
        class _CtxMgr:
            async def __aenter__(self) -> object:
                return object()

            async def __aexit__(self, *_args: object) -> None:
                return None

        return _CtxMgr()

    async def dispose(self, close: bool = True) -> None:
        self.disposed = True


class _FakeHttpClient:
    def __init__(self, **_kwargs: Any) -> None:
        self.closed = False

    async def aclose(self) -> None:
        self.closed = True


@pytest.mark.parametrize("raise_on_sync", [False, True])
def test_actor_engine_cipher_embedding_resolution_and_finally_cleanup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    raise_on_sync: bool,
) -> None:
    """REQ-05: actor resolves DB engine, cipher, EmbeddingPort, and cleans up in finally."""
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://localhost:5432/orcia_test")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", MASTER_KEY)

    dummy_engine = _DummyEngineStub()
    created_clients: list[_FakeHttpClient] = []
    seen_ciphers: list[PassthroughVaultCipher] = []
    model_id = "33333333-3333-7333-8333-333333333333"
    cipher = PassthroughVaultCipher(master_key=MASTER_KEY)
    enc_key = pack_encrypted_api_key(
        cipher,
        mapping_id=model_id,
        plaintext_key="sk-embedding-secret-unit",
        target_host="api.openai.com",
    )
    mapping_rec = SimpleNamespace(
        id=model_id,
        endpoint_uri="https://api.openai.com/v1",
        model_name="text-embedding-3-small",
        protocol_mode="openai_compatible",
        encrypted_api_key=enc_key,
    )

    def _fake_create_engine(_url: str, **_kw: Any) -> AsyncEngine:
        return dummy_engine

    def _fake_http_client(**kwargs: Any) -> _FakeHttpClient:
        client = _FakeHttpClient(**kwargs)
        created_clients.append(client)
        return client

    async def _fake_active_model(_conn: Any, *, cipher: PassthroughVaultCipher) -> tuple[Any, str]:
        seen_ciphers.append(cipher)
        return mapping_rec, "sk-embedding-secret-unit"

    async def _fake_ctx(_eng: Any, *, datasource_id: str) -> DatasourceWebhookContext:
        return _make_ctx(codegraph_enabled=True)

    async def _fake_sync(*_a: Any, **_kw: Any) -> Any:
        if raise_on_sync:
            raise RuntimeError("boom-during-git-sync")
        return SimpleNamespace(head_sha=SHA40)

    async def _fake_index_repo(**kw: Any) -> None:
        assert kw["embedding_port"] is not None
        assert kw["embedding_model_id"] == model_id

    updates: list[dict[str, Any]] = []

    async def _rec_update(_eng: Any, **kw: Any) -> None:
        updates.append(kw)

    async def _ok_sidecar() -> bool:
        return True

    monkeypatch.setattr(idx_mod, "create_async_engine", _fake_create_engine)
    monkeypatch.setattr(idx_mod, "update_datasource_freshness_state", _rec_update)
    monkeypatch.setattr(idx_mod, "get_datasource_webhook_context_from_postgres18", _fake_ctx)
    monkeypatch.setattr(rt_mod, "get_active_global_embedding_model_pg18", _fake_active_model)
    monkeypatch.setattr(httpx, "AsyncClient", _fake_http_client)
    monkeypatch.setattr(rt_mod, "sync_git_repository_shallow", _fake_sync)
    monkeypatch.setattr(rt_mod, "index_checked_out_repository_async", _fake_index_repo)
    monkeypatch.setattr(rt_mod, "probe_codegraph_sidecar_async", _ok_sidecar)

    ctx = _make_ctx(codegraph_enabled=True)
    if raise_on_sync:
        with pytest.raises(RuntimeError, match="boom-during-git-sync"):
            idx_mod.codegraph_indexer_actor(
                ctx.workspace_id, ctx.datasource_id, TRACE_ID, str(tmp_path)
            )
    else:
        idx_mod.codegraph_indexer_actor(
            ctx.workspace_id, ctx.datasource_id, TRACE_ID, str(tmp_path)
        )
        assert updates[-1]["freshness_status"] == "SYNCED"
        assert updates[-1]["codegraph_status"] == "READY"

    assert dummy_engine.disposed is True
    assert len(created_clients) == 1 and created_clients[0].closed is True
    assert len(seen_ciphers) == 1


@pytest.mark.asyncio
async def test_repo_walker_markdown_ast_exclusions_and_embedding_resilience(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-06: bounded Markdown DOC_PARENT_CHILD + Python AST, exclusions, and fallback."""
    (tmp_path / "README.md").write_text(
        "# Orcia Architecture\n\nIntro section.\n\n## Retrieval\n\nHybrid RRF details.\n",
        encoding="utf-8",
    )
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "engine.py").write_text(
        "import os\n\ndef compute_score(x: int) -> int:\n    return abs(x)\n",
        encoding="utf-8",
    )
    # Excluded artifacts: .git, node_modules, binary with NUL byte, >256KB file, symlink
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "ignored.md").write_text("# Ignore\n\nSecret.\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "pkg.py").write_text("def nope():\n    pass\n", encoding="utf-8")
    (tmp_path / "binary.py").write_bytes(b"def bad():\n\x00\x01\x02")
    (tmp_path / "huge.md").write_text("# Huge\n\n" + ("a" * (260 * 1024)), encoding="utf-8")
    outside = tmp_path.parent / "outside_secret.md"
    outside.write_text("# Outside\n\nDo not index.\n", encoding="utf-8")
    os.symlink(outside, tmp_path / "escape_link.md")

    bundles = _collect_repo_bundles(
        repo_dir=tmp_path,
        workspace_id="ws-1",
        datasource_id="ds-1",
        datasource_alias="repo",
        repo_uri="https://github.com/org/orcia-demo.git/",
        commit_sha=SHA40,
    )
    titles = {b.document.title for b in bundles}
    assert titles == {"Orcia Architecture", "src/engine.py"}

    md_bundle = next(b for b in bundles if b.document.indexing_regime == "DOC_PARENT_CHILD")
    assert (
        md_bundle.document.source_uri == f"https://github.com/org/orcia-demo/blob/{SHA40}/README.md"
    )
    assert md_bundle.chunks[0].chunk_role == "PARENT"
    assert md_bundle.chunks[0].embedding is None
    assert all(c.chunk_role == "CHILD" and c.embedding is None for c in md_bundle.chunks[1:])

    ast_bundle = next(b for b in bundles if b.document.indexing_regime == "CODE_AST_GRAPH")
    assert any(c.chunk_role == "AST_SYMBOL" and c.embedding is None for c in ast_bundle.chunks)
    assert any(
        e.source_repo_uri == "https://github.com/org/orcia-demo.git/" for e in ast_bundle.code_edges
    )

    # With active EmbeddingPort -> only DOC_PARENT_CHILD CHILD chunks receive vectors
    adapter = FakeDeterministicEmbeddingAdapter()
    embedded = await _embed_doc_children_async(
        bundles,
        embedding_port=adapter,
        embedding_model_id="44444444-4444-7444-8444-444444444444",
        secrets=[],
    )
    md_emb = next(b for b in embedded if b.document.indexing_regime == "DOC_PARENT_CHILD")
    ast_emb = next(b for b in embedded if b.document.indexing_regime == "CODE_AST_GRAPH")
    assert md_emb.chunks[0].embedding is None  # PARENT stays NULL
    assert all(c.embedding is not None and len(c.embedding) == 1024 for c in md_emb.chunks[1:])
    assert all(c.embedding is None for c in ast_emb.chunks)

    # Embedding failure falls back to NULL vectors and scrubs secrets
    failing_port = AsyncMock()
    failing_port.embed_texts.side_effect = RuntimeError("HTTP 401 Bearer ghp_secret_embed_token")
    with caplog.at_level(logging.WARNING):
        fallback = await _embed_doc_children_async(
            bundles,
            embedding_port=failing_port,
            embedding_model_id="44444444-4444-7444-8444-444444444444",
            secrets=["ghp_secret_embed_token"],
        )
    md_fb = next(b for b in fallback if b.document.indexing_regime == "DOC_PARENT_CHILD")
    assert all(c.embedding is None for c in md_fb.chunks)
    assert "ghp_secret_embed_token" not in caplog.text


def test_bounded_keys_disambiguate_workspaces_and_preserve_edge_prefix() -> None:
    """REQ-07: <=128 char collision-free keys, normalized source_uri, verbatim repo_uri."""
    long_path = "services/" + "/".join(["very_long_package_segment"] * 6) + "/module.py"
    source = (
        "import sys\n\ndef very_long_symbol_handler_name_for_overflow_testing():\n    return 1\n"
    )

    doc_a, chunks_a, edges_a = index_git_ast_and_code_graph_impl(
        workspace_id="ws-alpha",
        datasource_id="ds-alpha-1111",
        datasource_alias="shared-alias",
        repo_uri="https://github.com/org/repo.git",
        file_path=long_path,
        python_source=source,
        commit_sha=SHA40,
    )
    doc_b, chunks_b, edges_b = index_git_ast_and_code_graph_impl(
        workspace_id="ws-beta",
        datasource_id="ds-beta-2222",
        datasource_alias="shared-alias",
        repo_uri="https://github.com/org/repo.git",
        file_path=long_path,
        python_source=source,
        commit_sha=SHA40,
    )
    assert len(doc_a.doc_key) <= 128 and doc_a.doc_key != doc_b.doc_key
    assert all(len(c.chunk_key) <= 128 for c in chunks_a + chunks_b)
    assert chunks_a[0].chunk_key != chunks_b[0].chunk_key
    assert all(len(e.edge_key) <= 128 for e in edges_a + edges_b)
    assert {e.edge_key for e in edges_a}.isdisjoint({e.edge_key for e in edges_b})
    assert doc_a.source_uri == f"https://github.com/org/repo/blob/{SHA40}/{long_path}"
    assert edges_a[0].source_repo_uri == "https://github.com/org/repo.git"
    assert normalize_git_repo_uri_for_source_uri("https://github.com/org/repo.git/") == (
        "https://github.com/org/repo"
    )
    assert len(bounded_rag_key("x" * 200, "seed")) == 128

    _, _, normal_edges = index_git_ast_and_code_graph_impl(
        workspace_id="ws-alpha",
        datasource_id="ds-alpha-1111",
        datasource_alias="repo",
        repo_uri="https://github.com/org/repo.git",
        file_path="app.py",
        python_source="def run():\n    return 1\n",
        commit_sha=SHA40,
    )
    assert normal_edges[0].edge_key.startswith("edge-repo-app.py-")
    tag_a = datasource_key_tag("ds-alpha-1111")
    assert all(f"-{tag_a}-" in e.edge_key for e in edges_a)


@pytest.mark.asyncio
async def test_disabled_codegraph_uses_ephemeral_clone_and_purges_graph_dir(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """REQ-06: codegraph_enabled=False purges graph dir and clones into an ephemeral temp dir."""
    ctx = _make_ctx(codegraph_enabled=False)
    confined = tmp_path / ctx.workspace_id / ctx.datasource_id
    confined.mkdir(parents=True)
    (confined / "stale.bin").write_text("old", encoding="utf-8")

    observed_dirs: list[Path] = []
    updates: list[dict[str, Any]] = []

    async def _fake_ctx(_eng: Any, *, datasource_id: str) -> DatasourceWebhookContext:
        return ctx

    async def _fake_sync(_uri: str, target_dir: Path, **_kw: Any) -> SimpleNamespace:
        observed_dirs.append(target_dir)
        (target_dir / "README.md").write_text("# Ephemeral\n\nContent.\n", encoding="utf-8")
        return SimpleNamespace(head_sha=SHA40)

    async def _rec_update(_eng: Any, **kw: Any) -> None:
        updates.append(kw)

    monkeypatch.setattr(idx_mod, "get_datasource_webhook_context_from_postgres18", _fake_ctx)
    monkeypatch.setattr(idx_mod, "update_datasource_freshness_state", _rec_update)
    monkeypatch.setattr(rt_mod, "sync_git_repository_shallow", _fake_sync)

    res = await idx_mod.execute_codegraph_index_job_async(
        workspace_id=ctx.workspace_id,
        datasource_id=ctx.datasource_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path,
        engine=object(),  # type: ignore[arg-type]
    )
    assert res.status == "DISABLED"
    assert res.freshness_status == "SYNCED"
    assert res.purged is True
    assert not confined.exists()
    assert len(observed_dirs) == 1
    assert observed_dirs[0] != confined
    assert not observed_dirs[0].exists()
    assert updates[-1]["freshness_status"] == "SYNCED"
    assert updates[-1]["codegraph_status"] == "DISABLED"
    assert updates[-1]["clear_codegraph_head_sha"] is True


@pytest.mark.asyncio
async def test_decoupled_sidecar_status_and_probe_token_handling(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """REQ-09: sidecar down -> SYNCED + ERROR; healthy -> READY; pg_ast -> READY."""
    ctx = _make_ctx(codegraph_enabled=True)
    updates: list[dict[str, Any]] = []

    async def _fake_ctx(_eng: Any, *, datasource_id: str) -> DatasourceWebhookContext:
        return ctx

    async def _fake_sync(_uri: str, _dir: Path, **_kw: Any) -> SimpleNamespace:
        return SimpleNamespace(head_sha=SHA40)

    async def _rec_update(_eng: Any, **kw: Any) -> None:
        updates.append(kw)

    monkeypatch.setattr(idx_mod, "get_datasource_webhook_context_from_postgres18", _fake_ctx)
    monkeypatch.setattr(idx_mod, "update_datasource_freshness_state", _rec_update)
    monkeypatch.setattr(rt_mod, "sync_git_repository_shallow", _fake_sync)

    async def _down_probe() -> bool:
        return False

    res_down = await idx_mod.execute_codegraph_index_job_async(
        workspace_id=ctx.workspace_id,
        datasource_id=ctx.datasource_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path,
        engine=object(),  # type: ignore[arg-type]
        sidecar_probe=_down_probe,
    )
    assert res_down.freshness_status == "SYNCED"
    assert res_down.status == "ERROR"
    assert res_down.status_reason == CODEGRAPH_SIDECAR_UNAVAILABLE
    assert updates[-1]["freshness_status"] == "SYNCED"
    assert updates[-1]["codegraph_status"] == "ERROR"

    monkeypatch.setenv("CODEGRAPH_PROVIDER", "pg_ast")
    res_pg_ast = await idx_mod.execute_codegraph_index_job_async(
        workspace_id=ctx.workspace_id,
        datasource_id=ctx.datasource_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path,
        engine=object(),  # type: ignore[arg-type]
        sidecar_probe=_down_probe,
    )
    assert res_pg_ast.freshness_status == "SYNCED"
    assert res_pg_ast.status == "READY"
    assert res_pg_ast.status_reason is None
    monkeypatch.delenv("CODEGRAPH_PROVIDER", raising=False)

    # Probe reads ORCIA_CODEGRAPH_INTERNAL_TOKEN and scrubs token from errors
    seen_headers: list[dict[str, str]] = []

    def _mock_transport(request: httpx.Request) -> httpx.Response:
        seen_headers.append(dict(request.headers))
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"ok": True}})

    real_async_client = httpx.AsyncClient

    class _MockClient(real_async_client):  # type: ignore[valid-type, misc]
        def __init__(self, **kw: Any) -> None:
            super().__init__(transport=httpx.MockTransport(_mock_transport), **kw)

    monkeypatch.setenv("ORCIA_CODEGRAPH_INTERNAL_TOKEN", "tok-orcia-primary-secret")
    monkeypatch.setattr(httpx, "AsyncClient", _MockClient)
    assert await probe_codegraph_sidecar_async(endpoint="http://sidecar.local/mcp") is True
    assert seen_headers[-1]["x-orcia-internal-token"] == "tok-orcia-primary-secret"

    def _bad_result_transport(request: httpx.Request) -> httpx.Response:
        if "null" in str(request.url):
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": None})
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"isError": True}})

    class _BadResultClient(real_async_client):  # type: ignore[valid-type, misc]
        def __init__(self, **kw: Any) -> None:
            super().__init__(transport=httpx.MockTransport(_bad_result_transport), **kw)

    monkeypatch.setattr(httpx, "AsyncClient", _BadResultClient)
    assert await probe_codegraph_sidecar_async(endpoint="http://sidecar.local/null") is False
    assert await probe_codegraph_sidecar_async(endpoint="http://sidecar.local/iserr") is False

    class _FailingClient:
        def __init__(self, **_kw: Any) -> None:
            pass

        async def __aenter__(self) -> _FailingClient:
            return self

        async def __aexit__(self, *_a: object) -> None:
            return None

        async def post(self, *_a: Any, **_kw: Any) -> Any:
            raise httpx.ConnectError("connect failed with tok-orcia-primary-secret")

    monkeypatch.setattr(httpx, "AsyncClient", _FailingClient)
    with caplog.at_level(logging.WARNING):
        assert await probe_codegraph_sidecar_async(endpoint="http://sidecar.local/mcp") is False
    assert "tok-orcia-primary-secret" not in caplog.text
    assert await resolve_codegraph_final_status(
        codegraph_enabled=True, index_runner_injected=True, sidecar_probe=None
    ) == ("READY", None)

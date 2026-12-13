"""L2 PG18 Integration Tests for real Git repo indexing, atomic pruning, and RRF hygiene."""

from __future__ import annotations

import asyncio
import os
import subprocess
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from tests.unit.fakes.fake_embedding import FakeDeterministicEmbeddingAdapter

from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.rag import SqlHybridRagRepository
from orcia_core.rag._git_ast_indexer import index_git_ast_and_code_graph_impl
from orcia_core.rag._internal.sql_git_rag_prune import (
    GitDocumentBundle,
    sync_git_repository_bundles_pg18,
)
from orcia_core.rag._internal.sql_reindex import (
    count_indexed_corpus_pg18,
    create_or_replace_reindex_job_pg18,
    fetch_unindexed_chunks_batch_pg18,
)
from orcia_worker._git_repo_runtime import CODEGRAPH_SIDECAR_UNAVAILABLE
from orcia_worker.codegraph_indexer import execute_codegraph_index_job_async

TRACE_ID = "0123456789abcdef0123456789abcdef"  # pragma: allowlist secret
REPO_URI = "https://github.com/org/orcia-demo.git"


@pytest.fixture
def database_url(isolated_worker_pg18_env: SharedIntegrationTopology) -> str:
    return isolated_worker_pg18_env.async_database_url


def _git_exec(cwd: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Orcia Test",
        "GIT_AUTHOR_EMAIL": "orcia@example.com",
        "GIT_COMMITTER_NAME": "Orcia Test",
        "GIT_COMMITTER_EMAIL": "orcia@example.com",
        "GIT_ALLOW_PROTOCOL": "file",
    }
    res = subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
    )
    return res.stdout.strip()


def _create_bare_git_repo(tmp_path: Path) -> tuple[Path, Path]:
    bare = tmp_path / "orcia-demo-bare.git"
    work = tmp_path / "orcia-demo-work"
    bare.mkdir(parents=True)
    _git_exec(bare, "init", "--bare", "-b", "main")
    _git_exec(tmp_path, "clone", str(bare), str(work))
    _git_exec(work, "checkout", "-b", "main")

    (work / "README.md").write_text(
        "# Orcia Demo\n\nPrimary deployment runbook.\n\n## Architecture\n\nPostgres RRF.\n",
        encoding="utf-8",
    )
    (work / "docs").mkdir()
    (work / "docs" / "guide.md").write_text(
        "# Operations Guide\n\nLegacy guide content.\n", encoding="utf-8"
    )
    (work / "src").mkdir()
    (work / "src" / "app.py").write_text(
        "import math\n\n"
        "def compute_premium(amount: float) -> float:\n"
        "    return round(amount, 2)\n\n"
        "def deprecated_helper() -> int:\n"
        "    return 0\n",
        encoding="utf-8",
    )
    (work / "blob.py").write_bytes(b"def bin_sym():\n\x00\xff\n")
    (work / "huge.md").write_text("# Huge\n\n" + ("x" * (260 * 1024)), encoding="utf-8")
    outside = tmp_path / "outside.md"
    outside.write_text("# Secret\n\nOutside repo.\n", encoding="utf-8")
    os.symlink(outside, work / "symlink.md")

    _git_exec(work, "add", "-A")
    _git_exec(work, "commit", "-m", "v1 initial")
    _git_exec(work, "push", "-u", "origin", "main")
    return bare, work


def _make_bare_git_runner(bare_repo: Path) -> Any:
    async def _runner(argv: list[str], env: dict[str, str], timeout: float) -> tuple[int, str, str]:
        rewritten = [str(bare_repo) if arg == REPO_URI else arg for arg in argv]
        merged_env = {**os.environ, **env, "GIT_ALLOW_PROTOCOL": "file"}
        proc = await asyncio.create_subprocess_exec(
            *rewritten,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=merged_env,
        )
        out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return (
            int(proc.returncode or 0),
            out_b.decode("utf-8", errors="replace"),
            err_b.decode("utf-8", errors="replace"),
        )

    return _runner


async def _seed_workspace_and_git_ds(
    engine: Any, *, ws_id: str, ds_id: str, alias: str, codegraph_enabled: bool = True
) -> None:
    ou_id = new_uuid7_str()
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type) "
                "VALUES (:id, :slug, 'OU Git Test', 'TEAM') ON CONFLICT DO NOTHING;"
            ),
            {"id": UUID(ou_id), "slug": f"ou-git-{ws_id[:8]}"},
        )
        resolved_ou = (
            await conn.execute(sa.text("SELECT id FROM org_units LIMIT 1;"))
        ).scalar_one()
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                "VALUES (:wid, :slug, 'WS Git Test', :ou_id, 'STANDARD');"
            ),
            {"wid": UUID(ws_id), "slug": f"ws-git-{ws_id[:8]}", "ou_id": resolved_ou},
        )
        await conn.execute(
            sa.text(
                """
                INSERT INTO workspace_datasources (
                    id, workspace_id, alias, scheme, uri, role, source_nature,
                    sync_mode, target_ref, freshness_status, codegraph_enabled,
                    codegraph_auth_mode, codegraph_status
                ) VALUES (
                    :ds_id, :wid, :alias, 'git', :uri, 'DOCUMENT', 'SOURCE_CODE',
                    'WEBHOOK_PUSH', 'main', 'PENDING_INITIAL_SYNC', :cg_enabled,
                    'SERVICE_ACCOUNT', :cg_status
                );
                """
            ),
            {
                "ds_id": UUID(ds_id),
                "wid": UUID(ws_id),
                "alias": alias,
                "uri": REPO_URI,
                "cg_enabled": codegraph_enabled,
                "cg_status": "INDEXING" if codegraph_enabled else "DISABLED",
            },
        )


@pytest.mark.asyncio
async def test_real_bare_git_repo_indexing_embeddings_and_atomic_pruning_postgres18(
    database_url: str, tmp_path: Path
) -> None:
    """REQ-06 & REQ-07: real bare Git repo indexed with/without vectors, atomic re-sync pruning."""
    bare_repo, work_dir = _create_bare_git_repo(tmp_path)
    git_runner = _make_bare_git_runner(bare_repo)
    engine = create_async_engine(database_url)
    ws_id = new_uuid7_str()
    ds_id = new_uuid7_str()
    model_id = new_uuid7_str()
    storage_root = tmp_path / "graphs"

    async def _ok_sidecar() -> bool:
        return True

    try:
        await _seed_workspace_and_git_ds(engine, ws_id=ws_id, ds_id=ds_id, alias="demo-repo")

        # Seed legacy doc-* stub row on this datasource to assert atomic cleanup
        stub_id = new_uuid7_str()
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO kb_documents (
                        id, doc_key, workspace_id, datasource_id, source_uri,
                        source_scheme, indexing_regime, title, revision_tag, content_sha256
                    ) VALUES (
                        :id, :doc_key, :wid, :ds_id, :uri,
                        'git', 'DOC_PARENT_CHILD', 'legacy-stub', 'old', 'deadbeef'
                    );
                    """
                ),
                {
                    "id": UUID(stub_id),
                    "doc_key": f"doc-legacy-{ds_id[:8]}",
                    "wid": UUID(ws_id),
                    "ds_id": UUID(ds_id),
                    "uri": REPO_URI,
                },
            )

        # 1. Index v1 WITHOUT active embedding model -> embedding IS NULL everywhere
        res_null = await execute_codegraph_index_job_async(
            workspace_id=ws_id,
            datasource_id=ds_id,
            trace_id=TRACE_ID,
            storage_root=storage_root,
            engine=engine,
            git_runner=git_runner,
            sidecar_probe=_ok_sidecar,
        )
        assert res_null.status == "READY" and res_null.freshness_status == "SYNCED"

        async with engine.connect() as conn:
            docs_v1 = (
                await conn.execute(
                    sa.text(
                        "SELECT doc_key, source_uri, indexing_regime FROM kb_documents "
                        "WHERE datasource_id = :ds ORDER BY title"
                    ),
                    {"ds": UUID(ds_id)},
                )
            ).fetchall()
            chunks_v1 = (
                await conn.execute(
                    sa.text(
                        "SELECT chunk_role, embedding IS NOT NULL FROM kb_chunks "
                        "WHERE workspace_id = :w"
                    ),
                    {"w": UUID(ws_id)},
                )
            ).fetchall()
            edges_v1 = (
                await conn.execute(
                    sa.text(
                        "SELECT source_repo_uri, target_symbol FROM code_graph_edges "
                        "WHERE workspace_id = :w"
                    ),
                    {"w": UUID(ws_id)},
                )
            ).fetchall()

        doc_keys_v1 = {r[0] for r in docs_v1}
        assert f"doc-legacy-{ds_id[:8]}" not in doc_keys_v1
        assert len(docs_v1) == 3  # README.md, docs/guide.md, src/app.py
        assert all(not r[1].endswith(".git") and "/blob/" in r[1] for r in docs_v1)
        assert any(r[0] == "PARENT" for r in chunks_v1)
        assert any(r[0] == "CHILD" for r in chunks_v1)
        assert any(r[0] == "AST_SYMBOL" for r in chunks_v1)
        assert all(r[1] is False for r in chunks_v1)  # zero fake vectors
        assert len(edges_v1) >= 2 and all(r[0] == REPO_URI for r in edges_v1)

        # 2. Seed global embedding model and push commit v2 deleting docs/guide.md + symbol
        async with engine.begin() as conn:
            scope_id = UUID(new_uuid7_str())
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspace_llm_tier_mappings (
                        id, scope_level, scope_id, inference_tier, effort, provider_slug,
                        model_family, model_name, endpoint_uri, auth_mode, protocol_mode,
                        fallback_order, is_active, draining, usage, created_at, updated_at
                    ) VALUES (
                        :id, 'GLOBAL', :scope_id, 'simple', 'balanced', 'openai',
                        'OpenAI', 'text-embedding-3-small', 'https://api.openai.com/v1',
                        'none_local', 'openai_compatible', 1, TRUE, FALSE, 'embedding', NOW(), NOW()
                    );
                    """
                ),
                {"id": UUID(model_id), "scope_id": scope_id},
            )

        (work_dir / "docs" / "guide.md").unlink()
        (work_dir / "src" / "app.py").write_text(
            "import math\n\n"
            "def compute_premium(amount: float) -> float:\n"
            "    return round(amount, 2)\n",
            encoding="utf-8",
        )
        _git_exec(work_dir, "add", "-A")
        _git_exec(work_dir, "commit", "-m", "v2 remove guide and deprecated_helper")
        _git_exec(work_dir, "push", "origin", "main")

        adapter = FakeDeterministicEmbeddingAdapter()
        res_emb = await execute_codegraph_index_job_async(
            workspace_id=ws_id,
            datasource_id=ds_id,
            trace_id=TRACE_ID,
            storage_root=storage_root,
            engine=engine,
            embedding_port=adapter,
            embedding_model_id=model_id,
            git_runner=git_runner,
            sidecar_probe=_ok_sidecar,
        )
        assert res_emb.status == "READY" and adapter.call_count >= 1

        async with engine.connect() as conn:
            docs_v2 = (
                await conn.execute(
                    sa.text(
                        "SELECT title FROM kb_documents WHERE datasource_id = :ds ORDER BY title"
                    ),
                    {"ds": UUID(ds_id)},
                )
            ).fetchall()
            chunks_v2 = (
                await conn.execute(
                    sa.text(
                        "SELECT chunk_role, content_text, "
                        "embedding IS NOT NULL, embedding_model_id "
                        "FROM kb_chunks WHERE workspace_id = :w"
                    ),
                    {"w": UUID(ws_id)},
                )
            ).fetchall()
            edges_v2 = (
                await conn.execute(
                    sa.text("SELECT target_symbol FROM code_graph_edges WHERE workspace_id = :w"),
                    {"w": UUID(ws_id)},
                )
            ).fetchall()

        assert [r[0] for r in docs_v2] == ["Orcia Demo", "src/app.py"]
        assert not any("deprecated_helper" in r[1] for r in chunks_v2)
        assert not any(r[0] == "deprecated_helper" for r in edges_v2)
        for role, _txt, has_vec, emb_mid in chunks_v2:
            if role == "CHILD":
                assert has_vec is True and str(emb_mid) == model_id
            else:
                assert has_vec is False and emb_mid is None

        # 3. codegraph_enabled=False purges graph dir and persists commit v3 via ephemeral clone
        (work_dir / "README.md").unlink()
        (work_dir / "docs").mkdir(exist_ok=True)
        (work_dir / "docs" / "ephemeral.md").write_text(
            "# Ephemeral Sync\n\nIndexed without graph dir.\n", encoding="utf-8"
        )
        _git_exec(work_dir, "add", "-A")
        _git_exec(work_dir, "commit", "-m", "v3 ephemeral doc update")
        _git_exec(work_dir, "push", "origin", "main")
        v3_sha = _git_exec(work_dir, "rev-parse", "HEAD")

        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE workspace_datasources SET codegraph_enabled = FALSE WHERE id = :ds"
                ),
                {"ds": UUID(ds_id)},
            )
        confined_dir = storage_root / ws_id / ds_id
        assert confined_dir.exists()
        res_dis = await execute_codegraph_index_job_async(
            workspace_id=ws_id,
            datasource_id=ds_id,
            trace_id=TRACE_ID,
            storage_root=storage_root,
            engine=engine,
            embedding_port=adapter,
            embedding_model_id=model_id,
            git_runner=git_runner,
        )
        assert res_dis.status == "DISABLED"
        assert res_dis.freshness_status == "SYNCED"
        assert res_dis.purged is True
        assert not confined_dir.exists()
        async with engine.connect() as conn:
            ds_row = (
                await conn.execute(
                    sa.text(
                        "SELECT freshness_status, codegraph_status, codegraph_head_sha "
                        "FROM workspace_datasources WHERE id = :ds"
                    ),
                    {"ds": UUID(ds_id)},
                )
            ).fetchone()
            docs_v3 = (
                await conn.execute(
                    sa.text(
                        "SELECT title, revision_tag FROM kb_documents "
                        "WHERE datasource_id = :ds ORDER BY title"
                    ),
                    {"ds": UUID(ds_id)},
                )
            ).fetchall()
        assert ds_row == ("SYNCED", "DISABLED", None)
        assert docs_v3 == [("Ephemeral Sync", v3_sha), ("src/app.py", v3_sha)]
    finally:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text("DELETE FROM workspace_llm_tier_mappings WHERE id = :id"),
                {"id": UUID(model_id)},
            )
        await engine.dispose()


@pytest.mark.asyncio
async def test_reindex_parent_exclusion_and_rrf_prefilter_hygiene_postgres18(
    database_url: str,
) -> None:
    """REQ-08: Reindex excludes PARENT & AST_SYMBOL; RRF prevents NULL-vector crowding."""
    engine = create_async_engine(database_url)
    adapter = FakeDeterministicEmbeddingAdapter()
    ws_id = new_uuid7_str()
    ds_id = new_uuid7_str()
    model_id = new_uuid7_str()
    other_model_id = new_uuid7_str()
    doc_md_id = new_uuid7_str()
    doc_code_id = new_uuid7_str()

    try:
        await _seed_workspace_and_git_ds(engine, ws_id=ws_id, ds_id=ds_id, alias="rrf-hygiene")
        query_text = "claims reserve payout threshold"
        match_vec = await adapter.embed_query(query_text)
        other_vec = await adapter.embed_query("completely unrelated astronomy topic")

        async with engine.begin() as conn:
            scope_id = UUID(new_uuid7_str())
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspace_llm_tier_mappings (
                        id, scope_level, scope_id, inference_tier, effort, provider_slug,
                        model_family, model_name, endpoint_uri, auth_mode, protocol_mode,
                        fallback_order, is_active, draining, usage, created_at, updated_at
                    ) VALUES (
                        :id, 'GLOBAL', :scope_id, 'simple', 'balanced', 'openai',
                        'OpenAI', 'text-embedding-3-small', 'https://api.openai.com/v1',
                        'none_local', 'openai_compatible', 1, TRUE, FALSE, 'embedding', NOW(), NOW()
                    ), (
                        :other_id, 'GLOBAL', :scope_id, 'simple', 'balanced', 'mistral',
                        'Mistral', 'mistral-embed', 'https://api.mistral.ai/v1',
                        'none_local', 'openai_compatible', 2, FALSE, FALSE,
                        'embedding', NOW(), NOW()
                    );
                    """
                ),
                {"id": UUID(model_id), "other_id": UUID(other_model_id), "scope_id": scope_id},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO kb_documents (
                        id, doc_key, workspace_id, datasource_id, source_uri,
                        source_scheme, indexing_regime, title, revision_tag, content_sha256
                    ) VALUES (
                        :d_md, :k_md, :w, :ds, 'https://github.com/org/orcia-demo/blob/main/README.md',
                        'git', 'DOC_PARENT_CHILD', 'README', 'sha1', 'sha1'
                    ), (
                        :d_py, :k_py, :w, :ds, 'https://github.com/org/orcia-demo/blob/main/app.py',
                        'git', 'CODE_AST_GRAPH', 'app.py', 'sha1', 'sha2'
                    );
                    """
                ),
                {
                    "d_md": UUID(doc_md_id),
                    "k_md": f"doc-md-{ws_id[:8]}",
                    "d_py": UUID(doc_code_id),
                    "k_py": f"doc-py-{ws_id[:8]}",
                    "w": UUID(ws_id),
                    "ds": UUID(ds_id),
                },
            )

            parent_id = new_uuid7_str()
            vec_lit = "[" + ",".join(f"{v:.6f}" for v in match_vec) + "]"
            other_lit = "[" + ",".join(f"{v:.6f}" for v in other_vec) + "]"
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO kb_chunks (
                        id, chunk_key, document_id, workspace_id, datasource_alias,
                        parent_chunk_id, chunk_role, contextual_header, content_text,
                        token_count, embedding, embedding_model_id
                    ) VALUES (
                        :p_id, :p_key, :d_md, :w, 'rrf-hygiene',
                        NULL, 'PARENT', 'Header',
                        'Full claims reserve payout threshold parent body',
                        120, NULL, NULL
                    ), (
                        :c_id, :c_key, :d_md, :w, 'rrf-hygiene',
                        :p_id, 'CHILD', 'Header', 'claims reserve payout threshold section',
                        40, CAST(:vec AS halfvec(1024)), :m_id
                    ), (
                        :o_id, :o_key, :d_md, :w, 'rrf-hygiene',
                        :p_id, 'CHILD', 'Other', 'claims reserve payout threshold wrong model',
                        40, CAST(:ovec AS halfvec(1024)), :om_id
                    );
                    """
                ),
                {
                    "p_id": UUID(parent_id),
                    "p_key": f"chk-parent-{ws_id[:8]}",
                    "c_id": UUID(new_uuid7_str()),
                    "c_key": f"chk-child-match-{ws_id[:8]}",
                    "o_id": UUID(new_uuid7_str()),
                    "o_key": f"chk-child-othermodel-{ws_id[:8]}",
                    "d_md": UUID(doc_md_id),
                    "w": UUID(ws_id),
                    "vec": vec_lit,
                    "ovec": other_lit,
                    "m_id": UUID(model_id),
                    "om_id": UUID(other_model_id),
                },
            )

            # Seed 55 NULL-embedding non-matching AST_SYMBOL chunks (lexicographically first keys!)
            for idx in range(55):
                await conn.execute(
                    sa.text(
                        """
                        INSERT INTO kb_chunks (
                            id, chunk_key, document_id, workspace_id, datasource_alias,
                            parent_chunk_id, chunk_role, contextual_header, content_text,
                            token_count, embedding, embedding_model_id
                        ) VALUES (
                            :id, :ckey, :d_py, :w, 'rrf-hygiene',
                            NULL, 'AST_SYMBOL', 'Code', 'def unrelated_helper(): return 42',
                            20, NULL, NULL
                        );
                        """
                    ),
                    {
                        "id": UUID(new_uuid7_str()),
                        "ckey": f"aaa-ast-{ws_id[:6]}-{idx:03d}",
                        "d_py": UUID(doc_code_id),
                        "w": UUID(ws_id),
                    },
                )

            # Verify reindex exclusion: PARENT and AST_SYMBOL are skipped
            corpus_chunks, _ = await count_indexed_corpus_pg18(conn)
            batch = await fetch_unindexed_chunks_batch_pg18(conn, model_id, batch_size=200)
            batch_keys = {row["chunk_key"] for row in batch}
            assert f"chk-parent-{ws_id[:8]}" not in batch_keys
            assert not any(k.startswith(f"aaa-ast-{ws_id[:6]}") for k in batch_keys)
            assert f"chk-child-othermodel-{ws_id[:8]}" in batch_keys
            assert corpus_chunks >= 2

            job = await create_or_replace_reindex_job_pg18(
                conn,
                target_model_id=model_id,
                target_model_name="text-embedding-3-small",
                actor_id="tester",
                trace_id=TRACE_ID,
            )
            assert job.total_chunks == corpus_chunks

        # Verify RRF returns matching CHILD chunk, excluding wrong model & AST noise
        repo = SqlHybridRagRepository(lambda: None)  # type: ignore[arg-type]
        async with engine.connect() as conn:
            hits = await repo.search_hybrid_rrf(
                workspace_id=ws_id,
                query_text=query_text,
                query_embedding=tuple(match_vec),
                embedding_model_id=model_id,
                limit=5,
                conn=conn,
            )
            assert len(hits) == 1
            assert hits[0].chunk_key == f"chk-child-match-{ws_id[:8]}"
            assert "Full claims reserve payout threshold parent body" in hits[0].injected_content

            # Empty query_text still returns vector hits via vector_candidates CTE
            vec_only_hits = await repo.search_hybrid_rrf(
                workspace_id=ws_id,
                query_text="   ",
                query_embedding=tuple(match_vec),
                embedding_model_id=model_id,
                limit=5,
                conn=conn,
            )
            assert len(vec_only_hits) == 1
            assert vec_only_hits[0].chunk_key == f"chk-child-match-{ws_id[:8]}"
    finally:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text("DELETE FROM rag_reindexing_jobs WHERE target_model_id = :m"),
                {"m": UUID(model_id)},
            )
            await conn.execute(
                sa.text("DELETE FROM workspace_llm_tier_mappings WHERE id IN (:id, :other_id)"),
                {"id": UUID(model_id), "other_id": UUID(other_model_id)},
            )
        await engine.dispose()


@pytest.mark.asyncio
async def test_database_url_lifecycle_and_decoupled_sidecar_status_postgres18(
    database_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """REQ-05 & REQ-09: database_url engine disposal & sidecar down vs pg_ast status matrix."""
    bare_repo, _ = _create_bare_git_repo(tmp_path)
    git_runner = _make_bare_git_runner(bare_repo)
    engine = create_async_engine(database_url)
    ws_id = new_uuid7_str()
    ds_id = new_uuid7_str()
    await _seed_workspace_and_git_ds(engine, ws_id=ws_id, ds_id=ds_id, alias="status-repo")
    await engine.dispose()

    async def _down_sidecar() -> bool:
        return False

    res_err = await execute_codegraph_index_job_async(
        workspace_id=ws_id,
        datasource_id=ds_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path / "graphs",
        database_url=database_url,
        git_runner=git_runner,
        sidecar_probe=_down_sidecar,
    )
    assert res_err.freshness_status == "SYNCED"
    assert res_err.status == "ERROR"
    assert res_err.status_reason == CODEGRAPH_SIDECAR_UNAVAILABLE

    monkeypatch.setenv("CODEGRAPH_PROVIDER", "pg_ast")
    res_pg_ast = await execute_codegraph_index_job_async(
        workspace_id=ws_id,
        datasource_id=ds_id,
        trace_id=TRACE_ID,
        storage_root=tmp_path / "graphs",
        database_url=database_url,
        git_runner=git_runner,
        sidecar_probe=_down_sidecar,
    )
    assert res_pg_ast.freshness_status == "SYNCED"
    assert res_pg_ast.status == "READY"
    assert res_pg_ast.status_reason is None

    verify_engine = create_async_engine(database_url)
    try:
        async with verify_engine.connect() as conn:
            row = (
                await conn.execute(
                    sa.text(
                        "SELECT freshness_status, codegraph_status FROM workspace_datasources "
                        "WHERE id = :ds"
                    ),
                    {"ds": UUID(ds_id)},
                )
            ).fetchone()
            assert row == ("SYNCED", "READY")
    finally:
        await verify_engine.dispose()


@pytest.mark.asyncio
async def test_shared_repo_uri_prunes_only_target_datasource_edges_postgres18(
    database_url: str,
) -> None:
    """REQ-07: shared workspace repo URI prunes ds_a long-path edges without touching ds_b."""
    engine = create_async_engine(database_url)
    ws_id = new_uuid7_str()
    ds_a = new_uuid7_str()
    ds_b = new_uuid7_str()
    deep_path = "services/" + "/".join(["very_deep_domain_package"] * 5) + "/handler.py"
    src_v1 = "def keep_fn():\n    return 1\n\ndef obsolete_fn():\n    return 2\n"
    src_v2 = "def keep_fn():\n    return 1\n"

    try:
        await _seed_workspace_and_git_ds(engine, ws_id=ws_id, ds_id=ds_a, alias="shared-a")
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspace_datasources (
                        id, workspace_id, alias, scheme, uri, role, source_nature,
                        sync_mode, target_ref, freshness_status, codegraph_enabled,
                        codegraph_auth_mode, codegraph_status
                    ) VALUES (
                        :ds_id, :wid, 'shared-b', 'git', :uri, 'DOCUMENT', 'SOURCE_CODE',
                        'WEBHOOK_PUSH', 'develop', 'SYNCED', TRUE, 'SERVICE_ACCOUNT', 'READY'
                    );
                    """
                ),
                {"ds_id": UUID(ds_b), "wid": UUID(ws_id), "uri": REPO_URI},
            )

        doc_a1, ch_a1, ed_a1 = index_git_ast_and_code_graph_impl(
            workspace_id=ws_id,
            datasource_id=ds_a,
            datasource_alias="shared-a",
            repo_uri=REPO_URI,
            file_path=deep_path,
            python_source=src_v1,
            commit_sha="1" * 40,
        )
        doc_b1, ch_b1, ed_b1 = index_git_ast_and_code_graph_impl(
            workspace_id=ws_id,
            datasource_id=ds_b,
            datasource_alias="shared-b",
            repo_uri=REPO_URI,
            file_path=deep_path,
            python_source=src_v1,
            commit_sha="2" * 40,
        )
        await sync_git_repository_bundles_pg18(
            engine,
            workspace_id=ws_id,
            datasource_id=ds_a,
            repo_uri=REPO_URI,
            bundles=[GitDocumentBundle(doc_a1, ch_a1, ed_a1)],
        )
        await sync_git_repository_bundles_pg18(
            engine,
            workspace_id=ws_id,
            datasource_id=ds_b,
            repo_uri=REPO_URI,
            bundles=[GitDocumentBundle(doc_b1, ch_b1, ed_b1)],
        )

        # Re-sync ds_a removing obsolete_fn -> only ds_a's obsolete edge is pruned
        doc_a2, ch_a2, ed_a2 = index_git_ast_and_code_graph_impl(
            workspace_id=ws_id,
            datasource_id=ds_a,
            datasource_alias="shared-a",
            repo_uri=REPO_URI,
            file_path=deep_path,
            python_source=src_v2,
            commit_sha="3" * 40,
        )
        summary = await sync_git_repository_bundles_pg18(
            engine,
            workspace_id=ws_id,
            datasource_id=ds_a,
            repo_uri=REPO_URI,
            bundles=[GitDocumentBundle(doc_a2, ch_a2, ed_a2)],
        )
        assert summary.edges_pruned >= 1

        async with engine.connect() as conn:
            all_edges = {
                r[0]
                for r in (
                    await conn.execute(
                        sa.text("SELECT edge_key FROM code_graph_edges WHERE workspace_id = :w"),
                        {"w": UUID(ws_id)},
                    )
                ).fetchall()
            }
        expected_b_keys = {e.edge_key for e in ed_b1}
        expected_a2_keys = {e.edge_key for e in ed_a2}
        removed_a1_keys = {e.edge_key for e in ed_a1} - expected_a2_keys
        assert expected_b_keys.issubset(all_edges)
        assert expected_a2_keys.issubset(all_edges)
        assert removed_a1_keys.isdisjoint(all_edges)
    finally:
        await engine.dispose()

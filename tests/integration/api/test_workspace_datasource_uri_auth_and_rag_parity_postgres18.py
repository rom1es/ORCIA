"""Story 3 — Real PG18 Workspace Datasource URI Authorization & RAG Parity Tests (`L2`)."""

from __future__ import annotations

import os
from pathlib import Path
from uuid import UUID

import pytest
import sqlalchemy as sa
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from starlette.requests import Request
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.dependencies._assistant_tools_helpers import build_tool_execution_callbacks
from orcia_api.main import create_app
from orcia_api.routers._assistant_context_assembly import (
    assemble_real_workspace_context_for_turn_async,
)
from orcia_core.bootstrap import list_workspace_datasources_from_postgres18
from orcia_core.permissions.models import CatalogAclEntry, UserIdentity
from orcia_core.testing.cassette_llm import DeterministicCassetteEmbedding
from orcia_kernel.ids import new_uuid7_str

REPO_ROOT = Path(__file__).resolve().parents[3]
_README_URI = "https://github.com/romles/ORCIA/blob/abc1234/README.md"
_PAUSED_URI = "https://github.com/romles/ORCIA-PAUSED/README.md"
_OTHER_URI = "https://github.com/romles/OTHER/README.md"
_CONF_URI = "confidential://vault/orcia-secret"
_BASE_GIT = "https://github.com/romles/ORCIA.git"


def _make_pg_request(
    app: FastAPI,
    *,
    headers: list[tuple[bytes, bytes]] | None = None,
) -> Request:
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/api/v1/assistant/turns",
            "headers": headers or [],
            "app": app,
        }
    )


async def _seed_pg18_story3(
    engine: AsyncEngine,
    *,
    emb_model_id: str,
) -> dict[str, str]:
    ou_id = new_uuid7_str()
    ou_other = new_uuid7_str()
    ws_orcia = new_uuid7_str()
    ws_other = new_uuid7_str()
    ws_secret = new_uuid7_str()
    user_member = new_uuid7_str()
    user_outsider = new_uuid7_str()
    conn_id = new_uuid7_str()
    ds_active = new_uuid7_str()
    ds_paused = new_uuid7_str()
    ds_other = new_uuid7_str()
    ds_conf = new_uuid7_str()
    c_ont_id = new_uuid7_str()

    emb = DeterministicCassetteEmbedding(mapping_id=emb_model_id)
    vec = await emb.embed_query("a quoi sert ORCIA")
    vec_literal = "[" + ",".join(f"{v:.6f}" for v in vec) + "]"

    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type, member_user_ids_jsonb) VALUES "
                "(CAST(:ou AS uuid), 'team-orcia-s3', 'Team ORCIA', 'TEAM', "
                "CAST(:members AS jsonb)), "
                "(CAST(:ou2 AS uuid), 'team-other-s3', 'Team Other', 'TEAM', CAST('[]' AS jsonb))"
            ),
            {"ou": ou_id, "ou2": ou_other, "members": f'["{user_member}"]'},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO users (id, email, display_name, auth_mode, "
                "human_profile_archetype, platform_role, primary_org_unit_id) VALUES "
                "(CAST(:u1 AS uuid), 'member-s3@orcia.io', 'Member S3', 'LOCAL', "
                "'ARCHITECT', 'CONTRIBUTOR', CAST(:ou AS uuid)), "
                "(CAST(:u2 AS uuid), 'outsider-s3@orcia.io', 'Outsider S3', 'LOCAL', "
                "'DEVELOPER', 'CONTRIBUTOR', CAST(:ou2 AS uuid))"
            ),
            {"u1": user_member, "u2": user_outsider, "ou": ou_id, "ou2": ou_other},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO workspaces "
                "(id, slug, name, owner_org_unit_id, visibility_mode) VALUES "
                "(CAST(:w1 AS uuid), 'ws-orcia', 'ORCIA', CAST(:ou AS uuid), 'STANDARD'), "
                "(CAST(:w2 AS uuid), 'ws-other', 'Other', CAST(:ou AS uuid), 'STANDARD'), "
                "(CAST(:w3 AS uuid), 'ws-secret', 'Secret', "
                "CAST(:ou AS uuid), 'CONFIDENTIAL_RESTRICTED')"
            ),
            {"w1": ws_orcia, "w2": ws_other, "w3": ws_secret, "ou": ou_id},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO enterprise_connectors "
                "(id, connector_kind, name, base_url, auth_mode, enabled) "
                "VALUES (CAST(:cid AS uuid), 'GITHUB', 'GitHub ORCIA', :base_url, "
                "'PERSONAL_ACCESS_TOKEN', true)"
            ),
            {"cid": conn_id, "base_url": _BASE_GIT},
        )
        # Seed inactive global embedding mapping first; activated after Phase A zero-embedding check
        await conn.execute(
            sa.text(
                "INSERT INTO workspace_llm_tier_mappings ("
                "id, scope_level, scope_id, inference_tier, effort, provider_slug, "
                "model_family, model_name, endpoint_uri, auth_mode, protocol_mode, "
                "fallback_order, is_active, draining, usage, created_at, updated_at"
                ") VALUES ("
                "CAST(:mid AS uuid), 'GLOBAL', CAST(:sid AS uuid), 'simple', 'balanced', 'openai', "
                "'OpenAI', 'text-embedding-3-small', 'https://api.openai.com/v1', "
                "'none_local', 'openai_compatible', 1, FALSE, FALSE, 'embedding', NOW(), NOW())"
            ),
            {"mid": emb_model_id, "sid": new_uuid7_str()},
        )
        await conn.execute(
            sa.text(
                "INSERT INTO workspace_datasources "
                "(id, workspace_id, alias, scheme, uri, role, connector_id, "
                "sync_identity_mode, referent_user_id, source_nature) VALUES "
                "(CAST(:d1 AS uuid), CAST(:w1 AS uuid), 'orcia-repo', 'git', '', 'REFERENCE', "
                "CAST(:cid AS uuid), 'SERVICE_ACCOUNT', NULL, 'SOURCE_CODE'), "
                "(CAST(:d2 AS uuid), CAST(:w1 AS uuid), 'paused-repo', 'git', "
                "'https://github.com/romles/ORCIA-PAUSED.git', 'ACTIVE', CAST(:cid AS uuid), "
                "'TEAM_REFERENT_USER', 'missing-referent', 'SOURCE_CODE'), "
                "(CAST(:d3 AS uuid), CAST(:w2 AS uuid), 'other-repo', 'git', "
                "'https://github.com/romles/OTHER.git', 'ACTIVE', NULL, "
                "'SERVICE_ACCOUNT', NULL, 'SOURCE_CODE'), "
                "(CAST(:d4 AS uuid), CAST(:w1 AS uuid), 'conf-vault', 'confluence', "
                "'confidential://vault', 'ACTIVE', NULL, 'SERVICE_ACCOUNT', NULL, 'DOCUMENT_KB')"
            ),
            {
                "d1": ds_active,
                "d2": ds_paused,
                "d3": ds_other,
                "d4": ds_conf,
                "w1": ws_orcia,
                "w2": ws_other,
                "cid": conn_id,
            },
        )
        await conn.execute(
            sa.text(
                "INSERT INTO ontology_concepts "
                "(id, concept_key, canonical_term, level, scope_id, definition_text, "
                "synonyms_jsonb, banned_terms_jsonb, profile_translations_jsonb, "
                "expected_schema_jsonb, snapshot_branch_status) VALUES "
                "(CAST(:cid AS uuid), 'concept-orcia-platform', 'ORCIA', '3_WORKSPACE', :ws, "
                "'Governed AI orchestration platform.', CAST('[]' AS jsonb), CAST('[]' AS jsonb), "
                "CAST('{}' AS jsonb), CAST('{}' AS jsonb), 'ACTIVE')"
            ),
            {"cid": c_ont_id, "ws": ws_orcia},
        )
        doc_ids = [new_uuid7_str() for _ in range(4)]
        await conn.execute(
            sa.text(
                "INSERT INTO kb_documents "
                "(id, doc_key, workspace_id, datasource_id, source_uri, source_scheme, "
                "indexing_regime, title, revision_tag, content_sha256, freshness_ttl_days, "
                "is_stale) VALUES "
                "(CAST(:doc1 AS uuid), 'doc-orcia-readme', CAST(:w1 AS uuid), CAST(:d1 AS uuid), "
                ":u1, 'git', 'DOC_PARENT_CHILD', 'ORCIA README', 'abc1234', 'sha1', 30, FALSE), "
                "(CAST(:doc2 AS uuid), 'doc-paused-readme', CAST(:w1 AS uuid), CAST(:d2 AS uuid), "
                ":u2, 'git', 'DOC_PARENT_CHILD', 'Paused README', 'abc1234', 'sha2', 30, FALSE), "
                "(CAST(:doc3 AS uuid), 'doc-other-readme', CAST(:w2 AS uuid), CAST(:d3 AS uuid), "
                ":u3, 'git', 'DOC_PARENT_CHILD', 'Other README', 'abc1234', 'sha3', 30, FALSE), "
                "(CAST(:doc4 AS uuid), 'doc-conf', CAST(:w1 AS uuid), CAST(:d4 AS uuid), "
                ":u4, 'confluence', 'DOC_PARENT_CHILD', 'Conf Secret', 'v1', 'sha4', 30, FALSE)"
            ),
            {
                "doc1": doc_ids[0],
                "doc2": doc_ids[1],
                "doc3": doc_ids[2],
                "doc4": doc_ids[3],
                "w1": ws_orcia,
                "w2": ws_other,
                "d1": ds_active,
                "d2": ds_paused,
                "d3": ds_other,
                "d4": ds_conf,
                "u1": _README_URI,
                "u2": _PAUSED_URI,
                "u3": _OTHER_URI,
                "u4": _CONF_URI,
            },
        )
        await conn.execute(
            sa.text(
                "INSERT INTO kb_chunks "
                "(id, chunk_key, document_id, workspace_id, datasource_alias, chunk_role, "
                "contextual_header, content_text, token_count, embedding, "
                "embedding_model_id) VALUES "
                "(CAST(:c1 AS uuid), 'chk-orcia-readme', CAST(:doc1 AS uuid), CAST(:w1 AS uuid), "
                "'orcia-repo', 'CHILD', '[orcia-repo | README.md]', "
                "'ORCIA sert a orchestrer des agents IA gouvernes et le RAG.', 12, "
                "CAST(:vec AS halfvec(1024)), CAST(:em AS uuid)), "
                "(CAST(:c2 AS uuid), 'chk-paused', CAST(:doc2 AS uuid), CAST(:w1 AS uuid), "
                "'paused-repo', 'CHILD', '[paused-repo | README.md]', "
                "'PAUSED_LEAK ORCIA sert a quoi.', 8, "
                "CAST(:vec AS halfvec(1024)), CAST(:em AS uuid)), "
                "(CAST(:c3 AS uuid), 'chk-other', CAST(:doc3 AS uuid), CAST(:w2 AS uuid), "
                "'other-repo', 'CHILD', '[other-repo | README.md]', "
                "'OTHER_WS_LEAK ORCIA sert a quoi.', 8, "
                "CAST(:vec AS halfvec(1024)), CAST(:em AS uuid)), "
                "(CAST(:c4 AS uuid), 'chk-conf', CAST(:doc4 AS uuid), CAST(:w1 AS uuid), "
                "'conf-vault', 'CHILD', '[conf | Secret]', "
                "'CONF_SECRET_LEAK ORCIA sert a quoi.', 8, "
                "CAST(:vec AS halfvec(1024)), CAST(:em AS uuid))"
            ),
            {
                "c1": new_uuid7_str(),
                "c2": new_uuid7_str(),
                "c3": new_uuid7_str(),
                "c4": new_uuid7_str(),
                "doc1": doc_ids[0],
                "doc2": doc_ids[1],
                "doc3": doc_ids[2],
                "doc4": doc_ids[3],
                "w1": ws_orcia,
                "w2": ws_other,
                "vec": vec_literal,
                "em": emb_model_id,
            },
        )

    return {
        "ou_id": ou_id,
        "ou_other": ou_other,
        "ws_orcia": ws_orcia,
        "ws_other": ws_other,
        "ws_secret": ws_secret,
        "user_member": user_member,
        "user_outsider": user_outsider,
    }


@pytest.mark.asyncio
async def test_pg18_workspace_datasource_uri_auth_rag_parity_and_precedence(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-10/11/12 & OKR-3: Real PG18 SPEED_1_FAST (<50ms warm) and _rag_search parity."""
    db_url = isolated_worker_pg18_env.async_database_url
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("REDIS_URL", isolated_worker_pg18_env.redis_url)
    monkeypatch.setenv("ORCIA_ENV_FILE", str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"))
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "0")
    monkeypatch.setenv("ORCIA_FORCE_REAL_RUNTIME", "1")
    monkeypatch.setenv("ORCIA_ENABLE_PG_SESSION_MAKER", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    monkeypatch.setenv("ORCIA_ENV", "local")
    monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-3-jwt-secret-0001")
    monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-3-vault-key-0001")

    emb_model_id = new_uuid7_str()
    engine = create_async_engine(db_url)
    try:
        ids = await _seed_pg18_story3(engine, emb_model_id=emb_model_id)

        # 1. Verify connector.base_url fallback for blank ds.uri + cached warm schema path
        ds_records = await list_workspace_datasources_from_postgres18(
            engine, workspace_id=ids["ws_orcia"]
        )
        by_alias = {r.alias: r for r in ds_records}
        assert by_alias["orcia-repo"].uri == _BASE_GIT
        assert by_alias["orcia-repo"].sync_status == "ACTIVE"
        assert by_alias["paused-repo"].sync_status == "PAUSED_REFERENT_RENEWAL_REQUIRED"

        member = UserIdentity(
            id=ids["user_member"],
            email="member-s3@orcia.io",
            display_name="Member S3",
            auth_mode="LOCAL",
            human_profile_archetype="ARCHITECT",
            platform_role="CONTRIBUTOR",
            primary_org_unit_id=ids["ou_id"],
            roles=("ARCHITECT",),
        )
        outsider = UserIdentity(
            id=ids["user_outsider"],
            email="outsider-s3@orcia.io",
            display_name="Outsider S3",
            auth_mode="LOCAL",
            human_profile_archetype="DEVELOPER",
            platform_role="CONTRIBUTOR",
            primary_org_unit_id=ids["ou_other"],
            roles=("CONTRIBUTOR",),
        )

        app = create_app()
        async with app.router.lifespan_context(app):
            req = _make_pg_request(app)

            # Phase A (0 active embedding models): SPEED_1_FAST + _rag_search lexical parity
            warm_zero = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=None,
            )
            ctx_zero = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=None,
            )
            ctx_zero_b = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=None,
            )
            assert warm_zero.evidence_table is not None
            assert ctx_zero.evidence_table is not None
            uris_zero = [s.uri for s in ctx_zero.evidence_table.sources]
            assert _README_URI in uris_zero
            assert _PAUSED_URI not in uris_zero
            assert _OTHER_URI not in uris_zero
            assert _CONF_URI not in uris_zero
            assert ctx_zero.ontology_summary is not None and "ORCIA" in ctx_zero.ontology_summary
            budget_ms = 75.0 if os.environ.get("COVERAGE_PROCESS_START") else 50.0
            assert min(ctx_zero.assembly_latency_ms, ctx_zero_b.assembly_latency_ms) < budget_ms

            rag_fn, _, _, _ = build_tool_execution_callbacks(req)
            rag_zero_hits = await rag_fn(ids["ws_orcia"], "a quoi sert ORCIA", 5, member)
            assert [h["source_uri"] for h in rag_zero_hits] == [_README_URI]

            # Phase B: Activate PG18 global embedding mapping (real get_optional_embedding_port)
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "UPDATE workspace_llm_tier_mappings SET is_active = TRUE WHERE id = :mid"
                    ),
                    {"mid": UUID(emb_model_id)},
                )
            emb_adapter = DeterministicCassetteEmbedding(mapping_id=emb_model_id)
            warm_active = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=emb_adapter,
            )
            assert warm_active.evidence_table is not None
            ctx_active = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=emb_adapter,
            )
            ctx_active_b = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=emb_adapter,
            )
            assert ctx_active.evidence_table is not None
            assert [s.uri for s in ctx_active.evidence_table.sources] == [_README_URI]
            assert min(ctx_active.assembly_latency_ms, ctx_active_b.assembly_latency_ms) < budget_ms

            rag_active_hits = await rag_fn(ids["ws_orcia"], "a quoi sert ORCIA", 5, member)
            assert [h["source_uri"] for h in rag_active_hits] == [_README_URI]

            # REQ-11 Precedence checks on real PG18:
            # 1) READ_ONLY_OBSERVER header denies repo URI
            req_obs = _make_pg_request(
                app,
                headers=[(b"x-orcia-access-mode", b"READ_ONLY_OBSERVER")],
            )
            ctx_obs = await assemble_real_workspace_context_for_turn_async(
                req_obs,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=None,
            )
            assert ctx_obs.evidence_table is not None
            assert _README_URI not in [s.uri for s in ctx_obs.evidence_table.sources]

            # 2) CONFIDENTIAL_RESTRICTED non-member denies everything
            ctx_outsider = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_secret"],
                user_id=outsider.id,
                hat="DEVELOPER",
                user_prompt="a quoi sert ORCIA",
                user=outsider,
                embedding_port=None,
            )
            assert ctx_outsider.evidence_table is not None
            assert ctx_outsider.evidence_table.sources == ()

            # 3) Explicit Catalog ACL deny on base repo URI overrides active datasource prefix
            app.state.auth_service.evaluator.upsert_catalog_acl(
                CatalogAclEntry(
                    id="acl-pg18-deny",
                    resource_id="res-pg18-deny",
                    resource_uri=_BASE_GIT,
                    title="Denied ORCIA Git",
                    visibility_scope="SHARED_WORKSPACE",
                    owner_org_unit_id=ids["ou_id"],
                    owner_workspace_id=ids["ws_orcia"],
                    can_read_source=False,
                )
            )
            ctx_acl_deny = await assemble_real_workspace_context_for_turn_async(
                req,
                workspace_id=ids["ws_orcia"],
                user_id=member.id,
                hat="ARCHITECT",
                user_prompt="a quoi sert ORCIA",
                user=member,
                embedding_port=None,
            )
            assert ctx_acl_deny.evidence_table is not None
            assert _README_URI not in [s.uri for s in ctx_acl_deny.evidence_table.sources]
    finally:
        await engine.dispose()

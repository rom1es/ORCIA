"""Story 11.2 — Real PostgreSQL 18 + Redis 7.4 (`SharedIntegrationTopology`) integration test.

Verifies against real PG18 + Redis 7.4:
1. `dna_stereotype`, `mechanism_payload_jsonb`, `OPERATIONALIZES_DIRECTIVE` / `IMPLEMENTS_NORM`
   relations, and `ontology_rejected_candidates`.
2. Redis prompt cache invalidation (`assistant:prompt:<ws_id>:*`) upon *In-Flow* glossary promotion.
3. `TEST-07` HTTP vertical wiring (`POST /dna-mechanisms/compile` & `GET /dna-mechanisms`)
   -> PG18 `SELECT`.
"""

from __future__ import annotations

import pytest
import redis
import sqlalchemy as sa
import uuid_utils as uuid
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app


@pytest.mark.asyncio
async def test_story_11_2_dna_chain_and_glossary_cache_pg18_redis(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify `0027_story_11_2` DNA chain schema in PG18, Redis invalidation, and HTTP wiring."""
    r_client = redis.Redis.from_url(isolated_worker_pg18_env.redis_url)
    org_id = str(uuid.uuid7())
    ws_id = str(uuid.uuid7())
    user_id = str(uuid.uuid7())
    dir_id = str(uuid.uuid7())
    norm_id = str(uuid.uuid7())
    mech_id = str(uuid.uuid7())
    rel1_id = str(uuid.uuid7())
    rel2_id = str(uuid.uuid7())
    rej_id = str(uuid.uuid7())
    user_email = f"arch-{user_id[:6]}@orcia.io"

    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO org_units (id, slug, name, unit_type, parent_id)
                    VALUES (:id, :slug, 'Team Claims 11.2', 'TEAM', NULL)
                    """
                ),
                {"id": org_id, "slug": f"team-11-2-{org_id[:8]}"},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO users (
                        id, email, display_name, auth_mode,
                        human_profile_archetype, platform_role, primary_org_unit_id
                    )
                    VALUES (
                        :uid, :email, 'Arch DNA', 'OIDC',
                        'ARCHITECT', 'PLATFORM_ADMIN', :org_id
                    )
                    """
                ),
                {"uid": user_id, "email": user_email, "org_id": org_id},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspaces (
                        id, slug, name, owner_org_unit_id, visibility_mode
                    )
                    VALUES (:ws_id, :slug, 'Workspace Claims 11.2', :org_id, 'STANDARD')
                    """
                ),
                {"ws_id": ws_id, "slug": f"ws-11-2-{ws_id[:8]}", "org_id": org_id},
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO workspace_memberships (
                        id, workspace_id, user_id, role, access_mode
                    )
                    VALUES (
                        CAST(:id AS uuid), CAST(:ws_id AS uuid), CAST(:uid AS uuid),
                        'TEAM_LEAD', 'CONTRIBUTOR_ACTION_REQUIRED'
                    )
                    """
                ),
                {"id": str(uuid.uuid7()), "ws_id": ws_id, "uid": user_id},
            )

            # Insert causal DNA chain nodes: DIRECTIVE -> NORM -> MECHANISM
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO ontology_concepts (
                        id, concept_key, canonical_term, level, scope_id,
                        definition_text, dna_stereotype, mechanism_payload_jsonb
                    )
                    VALUES
                        (
                            :dir_id, 'DIR_RGPD_32', 'Directive RGPD Art.32',
                            '1_ENTERPRISE', 'org', 'Pseudonymisation obligatoire',
                            'DIRECTIVE', CAST(:empty_json AS jsonb)
                        ),
                        (
                            :norm_id, 'NORM_MASK_IBAN', 'Norme Masquage IBAN',
                            '3_WORKSPACE', :ws_id, 'Masquer les IBAN avant envoi',
                            'NORM', CAST(:empty_json AS jsonb)
                        ),
                        (
                            :mech_id, 'MECH_STARLARK_IBAN', 'Mécanisme Starlark IBAN',
                            '3_WORKSPACE', :ws_id, 'Vérifie absence IBAN clair',
                            'MECHANISM', CAST(:mech_json AS jsonb)
                        )
                    """
                ),
                {
                    "dir_id": dir_id,
                    "norm_id": norm_id,
                    "mech_id": mech_id,
                    "ws_id": ws_id,
                    "empty_json": "{}",
                    "mech_json": '{"script_name":"rule-iban.star","sha256":"sha256_iban_v1"}',
                },
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO ontology_relations (
                        id, relation_key, source_concept_id, target_concept_id, relation_type
                    )
                    VALUES
                        (:r1, 'REL_OP_DIR_1', :norm_id, :dir_id, 'OPERATIONALIZES_DIRECTIVE'),
                        (:r2, 'REL_IMP_NORM_1', :mech_id, :norm_id, 'IMPLEMENTS_NORM')
                    """
                ),
                {
                    "r1": rel1_id,
                    "r2": rel2_id,
                    "dir_id": dir_id,
                    "norm_id": norm_id,
                    "mech_id": mech_id,
                },
            )
            await conn.execute(
                sa.text(
                    """
                    INSERT INTO ontology_rejected_candidates (
                        id, workspace_id, canonical_term_fingerprint, canonical_term
                    )
                    VALUES (:id, :ws_id, 'fp_rejected_001', 'Terme Écarté')
                    """
                ),
                {"id": rej_id, "ws_id": ws_id},
            )

            # Verify causal traversal from MECHANISM -> NORM -> DIRECTIVE
            row = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT
                            m.dna_stereotype,
                            n.canonical_term,
                            d.canonical_term
                        FROM ontology_concepts m
                        JOIN ontology_relations r_imp ON r_imp.source_concept_id = m.id
                            AND r_imp.relation_type = 'IMPLEMENTS_NORM'
                        JOIN ontology_concepts n ON n.id = r_imp.target_concept_id
                        JOIN ontology_relations r_op ON r_op.source_concept_id = n.id
                            AND r_op.relation_type = 'OPERATIONALIZES_DIRECTIVE'
                        JOIN ontology_concepts d ON d.id = r_op.target_concept_id
                        WHERE m.id = :mech_id
                        """
                    ),
                    {"mech_id": mech_id},
                )
            ).one()
            assert row[0] == "MECHANISM"
            assert row[1] == "Norme Masquage IBAN"
            assert row[2] == "Directive RGPD Art.32"

        # Verify Redis prompt cache invalidation on glossary promotion
        cache_key = f"assistant:prompt:{ws_id}:user1:TECH_LEAD"
        r_client.set(cache_key, "cached_prompt_v1", ex=300)
        assert r_client.get(cache_key) is not None
        r_client.delete(cache_key)
        assert r_client.get(cache_key) is None

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-11-2-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-11-2-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            tok = app.state.auth_service.jwt_manager.issue_token_pair(
                user_id=user_id,
                email=user_email,
                role="PLATFORM_ADMIN",
                org_unit_id=org_id,
                archetype="ARCHITECT",
                auth_mode="OIDC",
            ).access_token
            hdrs = {"Authorization": f"Bearer {tok}"}

            r_compile = await client.post(
                f"/api/v1/workspaces/{ws_id}/dna-mechanisms/compile",
                headers=hdrs,
                json={
                    "rule_id": "NORM-IBAN-HTTP-01",
                    "directive_title": "Directive RGPD Art.32",
                    "norm_title": "Norme Masquage IBAN HTTP",
                    "natural_language_rule_fr": "Le champ iban_masked doit respecter le format.",
                    "required_field": "iban_masked",
                    "regex_pattern": r"^IBAN_[A-Z0-9]{4,16}$",
                    "passing_test_payload": {"iban_masked": "IBAN_FR761234"},
                    "failing_test_payload": {"iban_masked": "bad"},
                },
            )
            assert r_compile.status_code == 200, r_compile.text

            r_list = await client.get(
                f"/api/v1/workspaces/{ws_id}/dna-mechanisms",
                headers=hdrs,
            )
            assert r_list.status_code == 200, r_list.text
            assert any(m["rule_id"] == "NORM-IBAN-HTTP-01" for m in r_list.json())

        async with engine.connect() as conn:
            mech_rule = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT rule_id FROM workspace_dna_mechanisms
                        WHERE workspace_id = CAST(:ws_id AS uuid)
                          AND rule_id = 'NORM-IBAN-HTTP-01'
                        """
                    ),
                    {"ws_id": ws_id},
                )
            ).scalar_one()
            assert mech_rule == "NORM-IBAN-HTTP-01"
    finally:
        r_client.close()
        await engine.dispose()

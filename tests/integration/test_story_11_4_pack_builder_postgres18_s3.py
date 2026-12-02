"""Integration test for Story 11.4 against PG18 + SeaweedFS S3 (`SharedIntegrationTopology`)."""

from __future__ import annotations

import hashlib

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology

from orcia_api.main import create_app
from orcia_core.catalog import (
    CasObjectEntry,
    S3CompatibleCasObjectStore,
    SeaweedFsS3HttpBackend,
)
from orcia_core.orchestration.pack_builder_processes import (
    DnaChainPackSeedSpec,
    PackBuilderSystemService,
)

SAMPLE_STARLARK_RULE = """
def evaluate(ctx):
    data = orcia_sys.input("CheckPayload")
    orcia_sys.assert_rule(
        rule_id="NORM-OPS-01",
        condition=(data.get("slo_pct", 0) >= 99),
        message="SLO >= 99% requis.",
        evidence_ref="slo_pct"
    )
"""


@pytest.mark.asyncio
async def test_story_11_4_pack_builder_persists_catalog_outbox_and_s3_cas(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Process 1 persists `BUSINESS_PACK` in PG18, Outbox, SeaweedFS S3 CAS & HTTP."""
    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        svc = PackBuilderSystemService(session_factory=session_factory)

        res = await svc.create_business_pack(
            pack_slug="ops-sre",
            title="Pack SRE & Résilience Opérationnelle",
            version="1.0.0",
            domain_name="OPS_SRE",
            human_anchor_intent=(
                "Assurer la résilience opérationnelle DORA et le respect des SLO critiques."
            ),
            dna_seeds=[
                DnaChainPackSeedSpec(
                    directive_code="DIR-DORA-01",
                    directive_title="Résilience opérationnelle numérique DORA",
                    norm_code="NORM-OPS-01",
                    norm_title="SLO de disponibilité >= 99%",
                    mechanism_code="MECH-OPS-SLO",
                    rule_id="NORM-OPS-01",
                    starlark_source=SAMPLE_STARLARK_RULE,
                    passing_test_payload={"slo_pct": 99.9},
                    failing_test_payload={"slo_pct": 95.0},
                )
            ],
            human_profiles=["SRE Lead"],
            agents=["@SRE-Postmortem"],
            workflows=["ops/postmortem-review"],
            actor_id="karim-sre",
        )

        # Store generated pack.yaml in SeaweedFS S3 CAS
        bucket_name = f"{isolated_worker_pg18_env.s3_bucket_prefix}-cas"
        backend = SeaweedFsS3HttpBackend(endpoint_url=isolated_worker_pg18_env.s3_endpoint_url)
        cas_store = S3CompatibleCasObjectStore(backend, bucket_name=bucket_name)
        pack_yaml_bytes = res.generated_files[f"{res.target_directory}/pack.yaml"].encode("utf-8")
        digest = hashlib.sha256(pack_yaml_bytes).hexdigest()
        cas_key = f"cas/{digest}"
        cas_store.put_object(
            CasObjectEntry(
                sha256=digest,
                cas_key=cas_key,
                content_bytes=pack_yaml_bytes,
                content_type="application/yaml",
            )
        )
        assert cas_store.has_object(cas_key) is True
        assert backend.head_key(bucket_name, cas_key) is True

        async with session_factory() as session:
            cat_row = (
                await session.execute(
                    sa.text(
                        """
                        SELECT item_type, visibility_scope, version
                        FROM catalog_items
                        WHERE resource_id = 'pack-ops-sre'
                        """
                    )
                )
            ).one()
            assert cat_row.item_type == "BUSINESS_PACK"
            assert cat_row.visibility_scope == "PUBLISHED_ORG"
            assert cat_row.version == "1.0.0"

            outbox_count = (
                await session.execute(
                    sa.text(
                        """
                        SELECT COUNT(*) FROM domain_events_outbox
                        WHERE aggregate_type = 'BusinessPack'
                          AND aggregate_id = :pack_id
                        """
                    ),
                    {"pack_id": res.pack_id},
                )
            ).scalar_one()
            assert int(outbox_count) == 1

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-11-4-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-11-4-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_create = await client.post(
                "/api/v1/pack-builder/processes/create-pack",
                json={
                    "pack_slug": "ops-sre-http",
                    "title": "Pack SRE HTTP",
                    "version": "1.0.0",
                    "domain_name": "OPS_SRE",
                    "human_anchor_intent": "Valider la création de pack via HTTP.",
                    "dna_seeds": [
                        {
                            "directive_code": "DIR-DORA-HTTP-01",
                            "directive_title": "Résilience opérationnelle HTTP",
                            "norm_code": "NORM-OPS-HTTP-01",
                            "norm_title": "SLO HTTP >= 99%",
                            "mechanism_code": "MECH-OPS-HTTP",
                            "rule_id": "NORM-OPS-01",
                            "starlark_source": SAMPLE_STARLARK_RULE,
                            "passing_test_payload": {"slo_pct": 99.9},
                            "failing_test_payload": {"slo_pct": 95.0},
                        }
                    ],
                    "human_profiles": ["SRE Lead"],
                    "agents": ["@SRE-Postmortem"],
                    "workflows": ["ops/postmortem-review"],
                    "actor_role": "ARCHITECT",
                    "actor_id": "arch-11-4",
                },
            )
            assert r_create.status_code == 201, r_create.text
            http_pack_id = r_create.json()["pack_id"]

            r_list = await client.get("/api/v1/pack-builder/installed-packs")
            assert r_list.status_code == 200, r_list.text

        async with engine.connect() as conn:
            http_cat = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT item_type, visibility_scope
                        FROM catalog_items
                        WHERE resource_id = 'pack-ops-sre-http'
                        """
                    )
                )
            ).one()
            assert http_cat[0] == "BUSINESS_PACK"
            assert http_cat[1] == "PUBLISHED_ORG"
            http_outbox = int(
                (
                    await conn.execute(
                        sa.text(
                            """
                            SELECT COUNT(*) FROM domain_events_outbox
                            WHERE aggregate_type = 'BusinessPack'
                              AND aggregate_id = :pack_id
                            """
                        ),
                        {"pack_id": http_pack_id},
                    )
                ).scalar_one()
            )
            assert http_outbox == 1
    finally:
        await engine.dispose()

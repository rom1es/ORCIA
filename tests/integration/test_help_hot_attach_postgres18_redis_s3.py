"""Integration test for Story 11.5 against PG18 + Redis + S3 (`SharedIntegrationTopology`)."""

from __future__ import annotations

from pathlib import Path

import pytest
import redis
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
from orcia_core.orchestration.help_generator_and_validator import (
    HelpGenerationAndHotAttachmentService,
)


@pytest.mark.asyncio
async def test_story_11_5_help_hot_attach_pg18_redis_and_s3_cas(
    isolated_worker_pg18_env: SharedIntegrationTopology,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Verify Process 5 persists `HELP_ARTICLE` in PG18, SeaweedFS S3 CAS, Redis & HTTP."""
    r_client = redis.Redis.from_url(isolated_worker_pg18_env.redis_url)
    engine = create_async_engine(
        isolated_worker_pg18_env.async_database_url, pool_size=2, max_overflow=2
    )
    try:
        r_client.set("help:route:/cockpit:claims:fr", "stale-cache-fr", ex=3600)
        r_client.set("help:route:/cockpit:claims:en", "stale-cache-en", ex=3600)

        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        svc = HelpGenerationAndHotAttachmentService(
            session_factory=session_factory,
            redis_client=r_client,
        )

        res = await svc.generate_and_attach_help(
            article_id="help.claims.triage",
            article_slug="claims-triage",
            version="1.0.0",
            pack_slug="claims",
            title_fr="Aide Triage Sinistres",
            title_en="Claims Triage Help",
            bound_routes=["/cockpit"],
            roles_allowed=["CONTRIBUTOR", "ARCHITECT"],
            glossary_terms=["Franchise Contractuelle"],
            related_workflows=["claims/triage-flow"],
            purpose_fr="Explique le triage rapide des sinistres.",
            purpose_en="Explains rapid claims triage.",
            steps_fr=["Ouvrir le Cockpit", "Valider les pièces"],
            steps_en=["Open the Cockpit", "Validate documents"],
            faq_fr=["Que faire en cas d'écart ?"],
            faq_en=["What to do on discrepancy?"],
            ui_component_name="ContextualHelpColumnAndCenter",
            known_glossary_terms=["Franchise Contractuelle"],
            export_root_dir=tmp_path,
        )

        # Verify Redis cache keys invalidated
        assert r_client.get("help:route:/cockpit:claims:fr") is None
        assert r_client.get("help:route:/cockpit:claims:en") is None

        # Store bilingual Markdown blobs in SeaweedFS S3 CAS
        bucket_name = f"{isolated_worker_pg18_env.s3_bucket_prefix}-cas"
        backend = SeaweedFsS3HttpBackend(endpoint_url=isolated_worker_pg18_env.s3_endpoint_url)
        cas_store = S3CompatibleCasObjectStore(backend, bucket_name=bucket_name)
        for sha, cas_key, md_text in (
            (res.fr_sha256, res.fr_cas_key, res.fr_markdown),
            (res.en_sha256, res.en_cas_key, res.en_markdown),
        ):
            cas_store.put_object(
                CasObjectEntry(
                    sha256=sha,
                    cas_key=cas_key,
                    content_bytes=md_text.encode("utf-8"),
                    content_type="text/markdown",
                )
            )
            assert cas_store.has_object(cas_key) is True
            assert backend.head_key(bucket_name, cas_key) is True

        async with session_factory() as session:
            rows = (
                await session.execute(
                    sa.text(
                        """
                        SELECT resource_id, item_type,
                               metadata_jsonb->>'authority_role' AS role
                        FROM catalog_items
                        WHERE resource_id IN (
                            'help.claims.triage-fr',
                            'help.claims.triage-en'
                        )
                        ORDER BY resource_id
                        """
                    )
                )
            ).all()
            assert len(rows) == 2
            for row in rows:
                assert row.item_type == "HELP_ARTICLE"
                assert row.role == "REFERENCE"

        # TEST-07 HTTP Vertical Wiring via create_app() -> PG18 SELECT
        monkeypatch.setenv("ORCIA_ENV", "local")
        monkeypatch.setenv("ORCIA_JWT_SIGNING_SECRET", "orcia-story-34-4i-11-5-jwt-secret-0001")
        monkeypatch.setenv("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-34-4i-11-5-vault-key-0001")
        app = create_app()
        assert app.dependency_overrides == {}

        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client,
        ):
            r_gen = await client.post(
                "/api/v1/pack-builder/processes/generate-and-attach-help",
                json={
                    "article_id": "help.claims.triage-http",
                    "article_slug": "claims-triage-http",
                    "version": "1.0.0",
                    "pack_slug": "claims",
                    "title_fr": "Aide Triage HTTP",
                    "title_en": "HTTP Triage Help",
                    "bound_routes": ["/cockpit"],
                    "roles_allowed": ["CONTRIBUTOR", "ARCHITECT"],
                    "glossary_terms": ["Franchise Contractuelle"],
                    "related_workflows": ["claims/triage-flow"],
                    "purpose_fr": "Explique le triage rapide des sinistres via HTTP.",
                    "purpose_en": "Explains rapid claims triage via HTTP.",
                    "steps_fr": ["Ouvrir le Cockpit", "Valider les pièces"],
                    "steps_en": ["Open the Cockpit", "Validate documents"],
                    "faq_fr": ["Que faire en cas d'écart ?"],
                    "faq_en": ["What to do on discrepancy?"],
                    "ui_component_name": "ContextualHelpColumnAndCenter",
                    "trigger_regime": "AUTONOMOUS_CONTRACT",
                    "known_glossary_terms": ["Franchise Contractuelle"],
                    "actor_role": "ARCHITECT",
                },
            )
            assert r_gen.status_code == 201, r_gen.text

        async with engine.connect() as conn:
            http_rows = (
                await conn.execute(
                    sa.text(
                        """
                        SELECT resource_id, item_type
                        FROM catalog_items
                        WHERE resource_id IN (
                            'help.claims.triage-http-fr',
                            'help.claims.triage-http-en'
                        )
                        ORDER BY resource_id
                        """
                    )
                )
            ).all()
            assert len(http_rows) == 2
            assert all(r[1] == "HELP_ARTICLE" for r in http_rows)
    finally:
        r_client.close()
        await engine.dispose()

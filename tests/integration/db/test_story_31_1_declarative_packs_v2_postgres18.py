"""Layer 2 PG18 Migration (`20261126_311`) & `SqlPackBundleV2Repository` integration test."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from uuid import UUID

import pytest
import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from tests.integration._shared_topology_fixture import SharedIntegrationTopology
from uuid_utils import uuid7

from orcia_core.packs import (
    LoadedPackBundleV2,
    PackBundleKind,
    PackDnaMechanismSpec,
    PackManifestV2,
    PackScopeType,
    PackSourceOrigin,
    ResourcePinnedByActiveRunsError,
    SqlPackBundleV2Repository,
)

REPO_ROOT = Path(__file__).resolve().parents[3]


def _run_alembic(pg_url: str, *args: str) -> None:
    alembic_bin = str(Path(sys.executable).with_name("alembic"))
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
        "DATABASE_URL": pg_url,
        "ORCIA_ENV_FILE": str(REPO_ROOT / ".orcia-run" / "does-not-exist.env"),
    }
    subprocess.run(
        [alembic_bin, "-c", "infra/migrations/alembic.ini", *args],
        cwd=REPO_ROOT,
        env=env,
        check=True,
    )


async def _seed_workspaces(engine: AsyncEngine) -> tuple[str, str]:
    ou_id = str(uuid7())
    ws_a, ws_b = str(uuid7()), str(uuid7())
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO org_units (id, slug, name, unit_type) "
                "VALUES (:id, 'ou-31-1', 'OU', 'TEAM')"
            ),
            {"id": ou_id},
        )
        for idx, ws_id in (("a", ws_a), ("b", ws_b)):
            await conn.execute(
                sa.text(
                    "INSERT INTO workspaces (id, slug, name, owner_org_unit_id, visibility_mode) "
                    "VALUES (:id, :slug, :name, :ou_id, 'STANDARD')"
                ),
                {"id": ws_id, "slug": f"ws-31-1-{idx}", "name": f"WS {idx}", "ou_id": ou_id},
            )
    return ws_a, ws_b


def _make_bundle(
    *, slug: str, version: str, scope_id: str, mech_payload: bool = False
) -> LoadedPackBundleV2:
    mechs = []
    if mech_payload:
        mechs.append(
            PackDnaMechanismSpec(
                mechanism_slug="title-check",
                name="Title Check",
                starlark_source=(
                    "def evaluate(p):\n"
                    "    orcia_sys.assert_rule(\n"
                    "        rule_id='R', condition=bool(p.get('ok')), message='m'\n"
                    "    )\n"
                ),
                source_sha256=hashlib.sha256(b"title-check").hexdigest(),
                passing_test_payload={"ok": True},
                failing_test_payload={"ok": False},
            )
        )
    return LoadedPackBundleV2(
        manifest=PackManifestV2(
            id=f"orcia-pack-{slug}",
            slug=slug,
            name=f"Pack {slug}",
            version=version,
            bundle_kind=PackBundleKind.IMPORTED,
            scope_type=PackScopeType.WORKSPACE,
            scope_id=scope_id,
            source_origin=PackSourceOrigin.APM_ZIP,
        ),
        archive_sha256=hashlib.sha256(f"{slug}:{version}:{scope_id}".encode()).hexdigest(),
        manifest_yaml=f"name: {slug}\nversion: {version}\n",
        dna_mechanisms=mechs,
    )


@pytest.mark.asyncio
async def test_story_31_1_pg18_migration_constraints_repo_and_downgrade(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Verify 20261126_311 DDL constraints, triggers, repo CRUD, and clean downgrade/upgrade."""
    pg18_url = isolated_worker_pg18_env.async_database_url
    engine = create_async_engine(pg18_url)
    try:
        async with engine.connect() as conn:
            scheme = (
                await conn.execute(
                    sa.text("SELECT id::text FROM connector_schemes WHERE scheme = 'pack'")
                )
            ).scalar_one()
        assert scheme == "0192c4e0-0000-7000-8000-00000000c008"

        ws_a, ws_b = await _seed_workspaces(engine)
        repo = SqlPackBundleV2Repository(engine)

        await repo.upsert_bundle_v2(
            _make_bundle(slug="demo-pack", version="1.0.0", scope_id=ws_a, mech_payload=True),
            cas_object_key="cas/ws-a-100",
        )
        await repo.upsert_bundle_v2(
            _make_bundle(slug="demo-pack", version="1.1.0", scope_id=ws_a),
            cas_object_key="cas/ws-a-110",
        )
        await repo.upsert_bundle_v2(
            _make_bundle(slug="demo-pack", version="1.0.0", scope_id=ws_b),
            cas_object_key="cas/ws-b-100",
        )

        ws_a_rows = await repo.list_bundles_v2(scope_type=PackScopeType.WORKSPACE, scope_id=ws_a)
        assert {r["version"] for r in ws_a_rows} == {"1.0.0", "1.1.0"}
        ws_b_rows = await repo.list_bundles_v2(scope_type=PackScopeType.WORKSPACE, scope_id=ws_b)
        assert len(ws_b_rows) == 1

        b1_id = str(next(r["id"] for r in ws_a_rows if r["version"] == "1.0.0"))
        b2_id = str(next(r["id"] for r in ws_a_rows if r["version"] == "1.1.0"))
        loaded = await repo.get_bundle_v2(b1_id)
        assert loaded is not None and loaded["cas_object_key"] == "cas/ws-a-100"
        mechs = await repo.list_dna_mechanisms(pack_bundle_id=b1_id)
        assert len(mechs) == 1
        assert mechs[0].passing_test_payload == {"ok": True}
        assert mechs[0].failing_test_payload == {"ok": False}

        # Typed FK CHECK guard on pack_draft_memberships
        with pytest.raises(sa.exc.IntegrityError):
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "INSERT INTO pack_draft_memberships "
                        "(id, draft_bundle_id, entity_type, entity_id, entity_slug) "
                        "VALUES (:id, :bid, 'WORKFLOW_V2', 'wf-1', 'wf-1')"
                    ),
                    {"id": str(uuid7()), "bid": b1_id},
                )

        # Cross-workspace activation trigger guard
        with pytest.raises(sa.exc.DBAPIError, match="Cross-workspace pack activation forbidden"):
            async with engine.begin() as conn:
                await conn.execute(
                    sa.text(
                        "INSERT INTO workspace_pack_activations "
                        "(id, workspace_id, pack_bundle_id, pack_slug, priority_order, is_active, activated_by) "  # noqa: E501
                        "VALUES (:id, :ws, :bid, 'demo-pack', 1, TRUE, 'admin')"
                    ),
                    {"id": str(uuid7()), "ws": UUID(ws_b), "bid": UUID(b1_id)},
                )

        # DEFERRABLE INITIALLY DEFERRED priority swap inside one transaction
        act1_id, act2_id = str(uuid7()), str(uuid7())
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO workspace_pack_activations "
                    "(id, workspace_id, pack_bundle_id, pack_slug, priority_order, is_active, activated_by) "  # noqa: E501
                    "VALUES (:id, :ws, :bid, :slug, :prio, TRUE, 'admin')"
                ),
                [
                    {"id": act1_id, "ws": ws_a, "bid": b1_id, "slug": "pack-1", "prio": 1},
                    {"id": act2_id, "ws": ws_a, "bid": b2_id, "slug": "pack-2", "prio": 2},
                ],
            )
            await conn.execute(
                sa.text("UPDATE workspace_pack_activations SET priority_order = 2 WHERE id = :id"),
                {"id": act1_id},
            )
            await conn.execute(
                sa.text("UPDATE workspace_pack_activations SET priority_order = 1 WHERE id = :id"),
                {"id": act2_id},
            )

        # Active bundle deletion fails; deactivated bundle deletion succeeds cleanly
        with pytest.raises(ResourcePinnedByActiveRunsError):
            await repo.delete_bundle(b1_id)

        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "UPDATE workspace_pack_activations "
                    "SET is_active = FALSE, priority_order = NULL WHERE id = :id"
                ),
                {"id": act2_id},
            )
        await repo.delete_bundle(b2_id)
        assert await repo.get_bundle_v2(b2_id) is None

        # Downgrade 20261125_303 and exercise v1 declarative_pack_bundles SQL before re-upgrade
        _run_alembic(pg18_url, "downgrade", "20261125_303")
        from types import SimpleNamespace

        from orcia_core.bootstrap._internal.sql_declarative_packs import (
            upsert_declarative_pack_bundles_sql,
        )

        v1_bundle = SimpleNamespace(
            manifest=SimpleNamespace(
                id="boot-v1-pack",
                slug="boot-v1-pack",
                name="Boot V1",
                version="1.0.0",
                description="v1",
                rbac_namespace="boot",
                model_dump=lambda *, mode="json": {"id": "boot-v1-pack", "mode": mode},
            ),
            bundle_sha256="b" * 64,
            agents_markdown={"a": "# A"},
            skills_markdown={},
            gates_specs={},
            vsm_specs=[],
            workflows=[],
        )
        v1_recs = await upsert_declarative_pack_bundles_sql(engine, [v1_bundle])
        assert len(v1_recs) == 1 and v1_recs[0].pack_id == "boot-v1-pack"
        async with engine.begin() as conn:
            await conn.execute(
                sa.text("DELETE FROM declarative_pack_bundles WHERE pack_id = 'boot-v1-pack'")
            )
        async with engine.connect() as conn:
            has_tbl = (
                await conn.execute(sa.text("SELECT to_regclass('public.pack_draft_memberships')"))
            ).scalar()
            has_pack_scheme = (
                await conn.execute(sa.text("SELECT 1 FROM connector_schemes WHERE scheme = 'pack'"))
            ).scalar()
        assert has_tbl is None
        assert has_pack_scheme is None

        _run_alembic(pg18_url, "upgrade", "head")
        async with engine.connect() as conn:
            restored_tbl = (
                await conn.execute(
                    sa.text("SELECT to_regclass('public.workspace_pack_activations')")
                )  # noqa: E501
            ).scalar()
        assert restored_tbl is not None
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_bootstrap_packs_vsm_v2_and_composer_scope_sql_pg18(
    isolated_worker_pg18_env: SharedIntegrationTopology,
) -> None:
    """Exercise PG18 SQL branches for bootstrap packs, VSM v2 store, and composer scope."""
    from types import SimpleNamespace

    from sqlalchemy.ext.asyncio import async_sessionmaker

    from orcia_core.bootstrap._internal.sql_declarative_packs import (
        get_declarative_pack_bundle_sql,
        list_declarative_pack_bundles_sql,
        upsert_declarative_pack_bundles_sql,
    )
    from orcia_core.packs._internal._sql_pack_composer_scope import assert_bundle_visible_conn
    from orcia_core.permissions.errors import ScopeAccessDeniedError
    from orcia_core.workflows._internal.sql_vsm_v2 import (
        SqlVsmDefinitionsV2Store,
        upsert_vsm_definitions_v2_sql,
    )
    from orcia_core.workflows.schemas_v2 import ValueStreamMapSpec

    pg18_url = isolated_worker_pg18_env.async_database_url
    empty_url = sa.engine.make_url(pg18_url).set(database="postgres")
    engine = create_async_engine(pg18_url)
    empty_engine = create_async_engine(empty_url)
    try:
        # 1. Bootstrap declarative_pack_bundles SQL (v2 cols + empty + missing table)
        assert await upsert_declarative_pack_bundles_sql(engine, []) == []
        bundle = SimpleNamespace(
            manifest=SimpleNamespace(
                id="boot-v2-pack",
                slug="boot-v2-pack",
                name="Boot V2",
                version="1.0.0",
                description="desc",
                rbac_namespace="boot",
                model_dump=lambda *, mode="json": {"id": "boot-v2-pack", "mode": mode},
            ),
            bundle_sha256="c" * 64,
            agents_markdown={"a": "# A"},
            skills_markdown={},
            gates_specs={},
            vsm_specs=[],
            workflows=[],
        )
        upserted = await upsert_declarative_pack_bundles_sql(engine, {"boot": bundle})
        assert len(upserted) == 1 and upserted[0].pack_id == "boot-v2-pack"
        listed = await list_declarative_pack_bundles_sql(engine)
        assert any(r.pack_id == "boot-v2-pack" for r in listed)
        assert await get_declarative_pack_bundle_sql(engine, "  ") is None
        fetched = await get_declarative_pack_bundle_sql(engine, "boot-v2-pack")
        assert fetched is not None and fetched.slug == "boot-v2-pack"
        assert await get_declarative_pack_bundle_sql(engine, "no-such-pack") is None

        assert await upsert_declarative_pack_bundles_sql(empty_engine, {"boot": bundle}) == []
        assert await list_declarative_pack_bundles_sql(empty_engine) == []
        assert await get_declarative_pack_bundle_sql(empty_engine, "boot-v2-pack") is None

        # 2. VSM v2 PG18 store + missing table / error fallback
        vsm1 = ValueStreamMapSpec(
            id="vsm-pg-1",
            slug="vsm-pg-slug",
            title="VSM PG18",
            subtitle="Sub",
            source_note="Src",
            guiding_principle="GP",
            pack_id="boot-v2-pack",
            phases=[{"id": "p1", "title": "P1"}],
            nodes=[],
        )
        assert await upsert_vsm_definitions_v2_sql(engine, []) == []
        seeded_vsm = await upsert_vsm_definitions_v2_sql(
            engine, [SimpleNamespace(vsm_specs=[vsm1])]
        )
        assert [s.id for s in seeded_vsm] == ["vsm-pg-1"]

        maker = async_sessionmaker(engine, expire_on_commit=False)
        store = SqlVsmDefinitionsV2Store(session_maker=maker, strict_sql=True)
        vsm2 = vsm1.model_copy(update={"id": "vsm-pg-2", "title": "Updated"})
        await store.upsert_vsm(vsm2)
        all_vsm = await store.list_vsm()
        assert any(v.id == "vsm-pg-2" for v in all_vsm)
        got_vsm = await store.get_vsm("vsm-pg-slug")
        assert got_vsm is not None and got_vsm.id == "vsm-pg-2"
        assert await store.get_vsm("vsm-does-not-exist") is None

        assert await upsert_vsm_definitions_v2_sql(empty_engine, [vsm1]) == []
        empty_maker = async_sessionmaker(empty_engine, expire_on_commit=False)
        lenient = SqlVsmDefinitionsV2Store(session_maker=empty_maker, strict_sql=False)
        await lenient.upsert_many_vsm([vsm1])
        assert len(await lenient.list_vsm()) == 1
        assert (await lenient.get_vsm("vsm-pg-1")) is not None
        strict_empty = SqlVsmDefinitionsV2Store(session_maker=empty_maker, strict_sql=True)
        with pytest.raises(RuntimeError, match="does not exist"):
            await strict_empty.upsert_many_vsm([vsm1])
        with pytest.raises(sa.exc.DBAPIError):
            await strict_empty.list_vsm()
        with pytest.raises(sa.exc.DBAPIError):
            await strict_empty.get_vsm("vsm-pg-1")

        # 3. Composer scope assert_bundle_visible_conn on real PG18 rows
        ws_a, ws_b = await _seed_workspaces(engine)
        repo = SqlPackBundleV2Repository(engine)
        await repo.upsert_bundle_v2(
            _make_bundle(slug="scope-ws-a", version="1.0.0", scope_id=ws_a),
            cas_object_key="cas/scope-ws-a",
        )
        await repo.upsert_bundle_v2(
            _make_bundle(slug="scope-ws-b", version="1.0.0", scope_id=ws_b),
            cas_object_key="cas/scope-ws-b",
        )
        ws_a_id = str(
            (await repo.list_bundles_v2(scope_type=PackScopeType.WORKSPACE, scope_id=ws_a))[0]["id"]
        )
        ws_b_id = str(
            (await repo.list_bundles_v2(scope_type=PackScopeType.WORKSPACE, scope_id=ws_b))[0]["id"]
        )
        global_id = upserted[0].id
        bu_id = str(uuid7())
        async with engine.begin() as conn:
            await conn.execute(
                sa.text(
                    "INSERT INTO declarative_pack_bundles "
                    "(id, pack_id, slug, name, version, rbac_namespace, bundle_sha256, "
                    "archive_sha256, manifest_jsonb, bundle_kind, scope_type, scope_id, "
                    "source_origin, status) "
                    "VALUES (CAST(:id AS uuid), 'bu-p', 'bu-p', 'BU P', '1.0.0', 'ns', "
                    ":sha, :sha, '{}'::jsonb, 'IMPORTED', 'BU', "
                    "'org-scope', 'APM_ZIP', 'PUBLISHED')"
                ),
                {"id": bu_id, "sha": "d" * 64},
            )
            await assert_bundle_visible_conn(
                conn,
                pack_bundle_id=None,
                draft_scope_type="WORKSPACE",
                draft_scope_id=ws_a,
                ancestor_orgs=frozenset(),
                instance=None,
            )
            await assert_bundle_visible_conn(
                conn,
                pack_bundle_id=str(uuid7()),
                draft_scope_type="WORKSPACE",
                draft_scope_id=ws_a,
                ancestor_orgs=frozenset(),
                instance=None,
            )
            await assert_bundle_visible_conn(
                conn,
                pack_bundle_id=global_id,
                draft_scope_type="WORKSPACE",
                draft_scope_id=ws_a,
                ancestor_orgs=frozenset(),
                instance=None,
            )
            await assert_bundle_visible_conn(
                conn,
                pack_bundle_id=ws_a_id,
                draft_scope_type="WORKSPACE",
                draft_scope_id=ws_a,
                ancestor_orgs=frozenset(),
                instance=None,
            )
            await assert_bundle_visible_conn(
                conn,
                pack_bundle_id=bu_id,
                draft_scope_type="BU",
                draft_scope_id="org-scope",
                ancestor_orgs=frozenset(),
                instance=None,
            )
            with pytest.raises(ScopeAccessDeniedError):
                await assert_bundle_visible_conn(
                    conn,
                    pack_bundle_id=ws_b_id,
                    draft_scope_type="WORKSPACE",
                    draft_scope_id=ws_a,
                    ancestor_orgs=frozenset(),
                    instance=None,
                )
            with pytest.raises(ScopeAccessDeniedError):
                await assert_bundle_visible_conn(
                    conn,
                    pack_bundle_id=ws_a_id,
                    draft_scope_type="GLOBAL",
                    draft_scope_id="global",
                    ancestor_orgs=frozenset(),
                    instance=None,
                )
    finally:
        await engine.dispose()
        await empty_engine.dispose()

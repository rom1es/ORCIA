"""L2 PG18 Integration Tests for `PgAstFallbackCodegraphProvider` and `codegraph_*` Tools."""

from __future__ import annotations

from typing import Any
from uuid import UUID

import pytest
import sqlalchemy as sa
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import create_async_engine
from starlette.requests import Request
from tests.integration.api._assistant_turn_engine_pg18_helpers import (
    configure_assistant_turn_pg18_env,
)
from tests.integration.api._pg18_story_26_5_helpers import pg_and_redis_urls

from orcia_api.dependencies.assistant_tools import get_governed_assistant_tool_router
from orcia_api.main import create_app
from orcia_api.routers._assistant_llm_tools_and_budget import (
    build_workspace_tools_and_catalog_async,
)
from orcia_connectors.codegraph.providers import (
    PgAstFallbackCodegraphProvider,
    build_codegraph_provider,
)
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.permissions.models import UserIdentity
from orcia_core.ports.assistant_tool_executor_port import AssistantToolExecutionRequest
from orcia_core.rag._git_ast_indexer import index_git_ast_and_code_graph_impl
from orcia_core.rag._internal.sql_git_rag_prune import (
    GitDocumentBundle,
    sync_git_repository_bundles_pg18,
)

__all__ = ["pg_and_redis_urls"]

REPO_URI_A = "https://github.com/org/alpha-core.git"
REPO_URI_B = "https://github.com/org/beta-foreign.git"


async def _insert_datasource(
    engine: Any,
    *,
    ws_id: str,
    ds_id: str,
    alias: str,
    repo_uri: str,
    source_nature: str,
    cg_enabled: bool,
    cg_status: str,
    head_sha: str,
) -> None:
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                """
                INSERT INTO workspace_datasources (
                    id, workspace_id, alias, scheme, uri, role, source_nature,
                    sync_mode, target_ref, freshness_status, codegraph_enabled,
                    codegraph_auth_mode, codegraph_status, codegraph_head_sha
                ) VALUES (
                    :ds_id, :wid, :alias, :scheme, :uri, 'DOCUMENT', :nature,
                    'WEBHOOK_PUSH', 'main', 'SYNCED', :cg_enabled,
                    'SERVICE_ACCOUNT', :cg_status, :head_sha
                );
                """
            ),
            {
                "ds_id": UUID(ds_id),
                "wid": UUID(ws_id),
                "alias": alias,
                "scheme": "git" if source_nature == "SOURCE_CODE" else "confluence",
                "uri": repo_uri,
                "nature": source_nature,
                "cg_enabled": cg_enabled,
                "cg_status": cg_status,
                "head_sha": head_sha,
            },
        )


@pytest.mark.asyncio
async def test_pg_ast_provider_and_governed_codegraph_tools_postgres18(
    pg_and_redis_urls: tuple[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-14..16: PG18 AST queries, tenant scoping, Speed 1/2/3 catalog, and audit_ledger."""
    pg_url, redis_url = pg_and_redis_urls
    configure_assistant_turn_pg18_env(monkeypatch, pg_url=pg_url, redis_url=redis_url)
    monkeypatch.setenv("CODEGRAPH_PROVIDER", "pg_ast")

    engine = create_async_engine(pg_url)
    app = create_app()
    try:
        async with (
            app.router.lifespan_context(app),
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test-cg-l2") as client,
        ):
            boot = await client.post(
                "/api/v1/bootstrap/welcome-setup/first-admin",
                json={
                    "email": "admin-cg@orcia.io",
                    "display_name": "Admin CG",
                    "password": "AdminCg!StrongPassword1",  # pragma: allowlist secret
                    "orcia_env": "local",
                },
            )
            assert boot.status_code == 200, boot.text
            admin_id = boot.json()["user_id"]
            hdrs = {"Authorization": f"Bearer {boot.json()['access_token']}"}

            bu = await client.post(
                "/api/v1/org-units",
                headers=hdrs,
                json={"name": "BU CG", "slug": "bu-cg", "kind": "BU"},
            )
            assert bu.status_code == 200, bu.text
            ou_id = bu.json()["id"]

            ws_a = (
                await client.post(
                    "/api/v1/workspaces",
                    headers=hdrs,
                    json={
                        "name": "WS CG Alpha",
                        "slug": "ws-cg-alpha",
                        "owner_org_unit_id": ou_id,
                        "visibility_mode": "STANDARD",
                    },
                )
            ).json()["id"]
            ws_b = (
                await client.post(
                    "/api/v1/workspaces",
                    headers=hdrs,
                    json={
                        "name": "WS CG Beta",
                        "slug": "ws-cg-beta",
                        "owner_org_unit_id": ou_id,
                        "visibility_mode": "STANDARD",
                    },
                )
            ).json()["id"]

            ds_ready = new_uuid7_str()
            ds_indexing = new_uuid7_str()
            ds_doc = new_uuid7_str()
            ds_foreign = new_uuid7_str()

            await _insert_datasource(
                engine,
                ws_id=ws_a,
                ds_id=ds_ready,
                alias="alpha-core",
                repo_uri=REPO_URI_A,
                source_nature="SOURCE_CODE",
                cg_enabled=True,
                cg_status="READY",
                head_sha="sha-alpha-111",
            )
            await _insert_datasource(
                engine,
                ws_id=ws_a,
                ds_id=ds_indexing,
                alias="alpha-indexing",
                repo_uri="https://github.com/org/alpha-indexing.git",
                source_nature="SOURCE_CODE",
                cg_enabled=True,
                cg_status="INDEXING",
                head_sha="sha-idx-222",
            )
            await _insert_datasource(
                engine,
                ws_id=ws_a,
                ds_id=ds_doc,
                alias="alpha-wiki",
                repo_uri="https://wiki.local/alpha",
                source_nature="DOCUMENT_KB",
                cg_enabled=True,
                cg_status="READY",
                head_sha="sha-doc-333",
            )
            await _insert_datasource(
                engine,
                ws_id=ws_b,
                ds_id=ds_foreign,
                alias="beta-foreign",
                repo_uri=REPO_URI_B,
                source_nature="SOURCE_CODE",
                cg_enabled=True,
                cg_status="READY",
                head_sha="sha-beta-444",
            )

            src_billing = (
                "def compute_invoice(amount: float) -> float:\n"
                "    return apply_tax(amount)\n\n"
                "def apply_tax(val: float) -> float:\n"
                "    return round(val * 1.2, 2)\n\n"
                "class InvoiceCalculator:\n"
                "    def calc(self, x: float) -> float:\n"
                "        return x * 2.0\n"
            )
            doc_a, chunks_a, edges_a = index_git_ast_and_code_graph_impl(
                workspace_id=ws_a,
                datasource_id=ds_ready,
                datasource_alias="alpha-core",
                repo_uri=REPO_URI_A,
                file_path="src/billing.py",
                python_source=src_billing,
                commit_sha="sha-alpha-111",
            )
            await sync_git_repository_bundles_pg18(
                engine,
                workspace_id=ws_a,
                datasource_id=ds_ready,
                repo_uri=REPO_URI_A,
                bundles=[GitDocumentBundle(document=doc_a, chunks=chunks_a, code_edges=edges_a)],
            )

            doc_b, chunks_b, edges_b = index_git_ast_and_code_graph_impl(
                workspace_id=ws_b,
                datasource_id=ds_foreign,
                datasource_alias="beta-foreign",
                repo_uri=REPO_URI_B,
                file_path="src/secret.py",
                python_source="def secret_foreign_fn():\n    return 42\n",
                commit_sha="sha-beta-444",
            )
            await sync_git_repository_bundles_pg18(
                engine,
                workspace_id=ws_b,
                datasource_id=ds_foreign,
                repo_uri=REPO_URI_B,
                bundles=[GitDocumentBundle(document=doc_b, chunks=chunks_b, code_edges=edges_b)],
            )

            # 1. Direct PgAstFallbackCodegraphProvider queries on real PG18
            prov = build_codegraph_provider(
                engine=engine, workspace_id=ws_a, datasource_id=ds_ready
            )
            assert isinstance(prov, PgAstFallbackCodegraphProvider)
            assert (await prov.provider_healthcheck())["ok"] is True

            sym = await prov.locate_symbol(repo_alias="alpha-core", query="compute_invoice")
            assert sym.status == "ok" and any(
                s.symbol_name == "compute_invoice" for s in sym.symbols
            )
            assert not any(s.symbol_name == "secret_foreign_fn" for s in sym.symbols)

            cg = await prov.get_call_hierarchy(
                repo_alias="alpha-core", symbol="apply_tax", file_path="src/billing.py"
            )
            assert cg.status == "ok" and cg.nodes and "compute_invoice" in cg.nodes[0].callers

            cg_callees = await prov.get_call_hierarchy(
                repo_alias="alpha-core",
                symbol="compute_invoice",
                file_path="src/billing.py",
                direction="callees",
            )
            assert (
                cg_callees.status == "ok"
                and cg_callees.nodes
                and "apply_tax" in cg_callees.nodes[0].callees
                and cg_callees.nodes[0].callers == []
            )

            empty_sym = await prov.locate_symbol(repo_alias="alpha-core", query="   ")
            assert empty_sym.status == "ok" and empty_sym.symbols == []

            refs = await prov.find_references(repo_alias="alpha-core", symbol="apply_tax")
            assert refs.status == "ok" and any(
                r.file_path == "src/billing.py" for r in refs.references
            )

            blast = await prov.calculate_blast_radius(
                repo_alias="alpha-core",
                modified_files=["src/billing.py"],
                run_lock_commit_sha="old-sha",
            )
            assert blast.status == "ok" and blast.drift_warning == "GRAPH_MOVED_SINCE_RUN_LOCK"
            assert "compute_invoice" in blast.impacted_symbols

            span = await prov.read_span(
                repo_alias="alpha-core", file_path="src/billing.py", start_line=1, end_line=20
            )
            assert span.status == "ok" and "def compute_invoice" in span.content
            assert span.content.count("def calc(self") == 1

            missing_span = await prov.read_span(
                repo_alias="alpha-core", file_path="src/missing.py", start_line=1, end_line=5
            )
            assert (
                missing_span.status == "unavailable"
                and missing_span.content == ""
                and missing_span.total_lines == 0
            )

            cross = await prov.locate_symbol(repo_alias="beta-foreign", query="secret_foreign_fn")
            assert cross.status == "unavailable" and cross.symbols == []
            with pytest.raises(ValueError, match="traversal or absolute path"):
                await prov.read_span(
                    repo_alias="alpha-core",
                    file_path="%2e%2e/secret.py",
                    start_line=1,
                    end_line=2,
                )

            # 2. Composition Root wiring + GovernedAssistantToolRouter + PG18 audit_ledger
            user = UserIdentity(
                id=admin_id,
                email="admin-cg@orcia.io",
                display_name="Admin CG",
                auth_mode="LOCAL",
                human_profile_archetype="ARCHITECT",
                platform_role="PLATFORM_ADMIN",
                primary_org_unit_id=ou_id,
            )
            req_real = Request({"type": "http", "app": app, "headers": [], "path": "/"})

            s1_tools, s1_cat = await build_workspace_tools_and_catalog_async(
                req_real,
                speed_mode="SPEED_1_FAST",
                user=user,
                workspace_id=ws_a,
            )
            assert s1_tools == [] and s1_cat == ()

            s2_tools, s2_cat = await build_workspace_tools_and_catalog_async(
                req_real,
                speed_mode="SPEED_2_AGENT_TOOLS",
                user=user,
                workspace_id=ws_a,
            )
            cg_descs = [d for d in s2_cat if d.tool_name.startswith("codegraph_")]
            assert len(cg_descs) == 5
            assert cg_descs[0].parameters_schema["properties"]["repo_alias"]["enum"] == [
                "alpha-core"
            ]
            assert any(t["function"]["name"] == "codegraph_locate_symbol" for t in s2_tools)

            router = get_governed_assistant_tool_router(req_real)
            res_ok = await router.execute_tool_call(
                AssistantToolExecutionRequest(
                    turn_id="t-pg18-1",
                    iteration=0,
                    tool_call_id="c-pg18-ok",
                    tool_name="codegraph_locate_symbol",
                    workspace_id=ws_a,
                    user_id=user.id,
                    user_role=user.platform_role,
                    user_identity=user,
                    arguments={"repo_alias": "alpha-core", "query": "compute_invoice"},
                ),
                catalog=s2_cat,
            )
            assert (
                res_ok.verdict == "EXECUTED" and "<untrusted_tool_output" in res_ok.delimited_output
            )
            assert "compute_invoice" in res_ok.delimited_output

            res_denied = await router.execute_tool_call(
                AssistantToolExecutionRequest(
                    turn_id="t-pg18-1",
                    iteration=0,
                    tool_call_id="c-pg18-deny",
                    tool_name="codegraph_locate_symbol",
                    workspace_id=ws_a,
                    user_id=user.id,
                    user_role=user.platform_role,
                    user_identity=user,
                    arguments={"repo_alias": "alpha-indexing", "query": "compute_invoice"},
                ),
                catalog=s2_cat,
            )
            assert (
                res_denied.verdict == "DENIED"
                and res_denied.audit_event_type == "ASSISTANT_TOOL_DENIED"
            )

            # Composition-root runner validates bool/traversal/bounds on codegraph_read_span
            for bad_idx, bad_args in enumerate(
                (
                    {
                        "repo_alias": "alpha-core",
                        "file_path": "src/billing.py",
                        "start_line": True,
                        "end_line": 5,
                    },
                    {
                        "repo_alias": "alpha-core",
                        "file_path": "%2e%2e/secret.py",
                        "start_line": 1,
                        "end_line": 5,
                    },
                    {
                        "repo_alias": "alpha-core",
                        "file_path": "src/billing.py",
                        "start_line": 1,
                        "end_line": 251,
                    },
                ),
                start=1,
            ):
                res_bad_span = await router.execute_tool_call(
                    AssistantToolExecutionRequest(
                        turn_id="t-pg18-1",
                        iteration=0,
                        tool_call_id=f"c-pg18-bad-span-{bad_idx}",
                        tool_name="codegraph_read_span",
                        workspace_id=ws_a,
                        user_id=user.id,
                        user_role=user.platform_role,
                        user_identity=user,
                        arguments=bad_args,
                    ),
                    catalog=s2_cat,
                )
                assert (
                    res_bad_span.verdict == "ERROR"
                    and res_bad_span.audit_event_type == "ASSISTANT_TOOL_DENIED"
                )

            async with engine.connect() as conn:
                audit_rows = (
                    await conn.execute(
                        sa.text(
                            "SELECT event_type, summary FROM audit_ledger "
                            "WHERE workspace_id = :wid ORDER BY created_at ASC"
                        ),
                        {"wid": UUID(ws_a)},
                    )
                ).fetchall()
            assert len(audit_rows) >= 2
            ev_types = {str(r[0]) for r in audit_rows}
            assert "ASSISTANT_TOOL_INVOKED" in ev_types
            assert "ASSISTANT_TOOL_DENIED" in ev_types
    finally:
        await engine.dispose()

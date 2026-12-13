"""L1a unit tests for `GitNexusMcpHttpProvider` (`REQ-13`) and `PgAstFallbackCodegraphProvider`."""

from __future__ import annotations

import json
import logging
from typing import Any, cast

import httpx
import pytest

from orcia_connectors.codegraph._pg_ast_sql import (
    _extract_symbol_name,
    _infer_symbol_kind,
    escape_ilike,
    parse_uuid,
)
from orcia_connectors.codegraph.models import compute_drift_warning, validate_read_span_params
from orcia_connectors.codegraph.providers import (
    GitNexusMcpHttpProvider,
    PgAstFallbackCodegraphProvider,
    SourcegraphScipMcpProvider,
    _extract_rpc_result,
    build_codegraph_provider,
)


def test_gitnexus_token_env_precedence_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ORCIA_CODEGRAPH_INTERNAL_TOKEN", raising=False)
    monkeypatch.delenv("CODEGRAPH_INTERNAL_TOKEN", raising=False)
    assert GitNexusMcpHttpProvider()._get_headers()["X-Orcia-Internal-Token"] == (
        "orcia-internal-codegraph-key"
    )

    monkeypatch.setenv("CODEGRAPH_INTERNAL_TOKEN", "legacy-token-123")  # pragma: allowlist secret
    assert GitNexusMcpHttpProvider()._get_headers()["X-Orcia-Internal-Token"] == "legacy-token-123"

    monkeypatch.setenv(
        "ORCIA_CODEGRAPH_INTERNAL_TOKEN",
        "primary-token-456",  # pragma: allowlist secret
    )
    assert GitNexusMcpHttpProvider()._get_headers()["X-Orcia-Internal-Token"] == "primary-token-456"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure_mode",
    [
        "connect_error",
        "http_500",
        "json_rpc_error",
        "tool_is_error",
        "result_error_only",
        "invalid_json",
    ],
)
async def test_gitnexus_provider_returns_honest_unavailable_without_fake_content(
    failure_mode: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret = "canary-gitnexus-secret-xyz"  # pragma: allowlist secret
    monkeypatch.setenv("ORCIA_CODEGRAPH_INTERNAL_TOKEN", secret)
    seen_headers: list[str] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        seen_headers.append(request.headers.get("X-Orcia-Internal-Token", ""))
        if failure_mode == "connect_error":
            raise httpx.ConnectError(f"Connection refused token={secret}", request=request)
        if failure_mode == "http_500":
            return httpx.Response(500, text=f"Upstream error {secret}", request=request)
        if failure_mode == "json_rpc_error":
            return httpx.Response(
                200, json={"jsonrpc": "2.0", "id": 1, "error": {"message": f"boom {secret}"}}
            )
        if failure_mode == "tool_is_error":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"isError": True, "error": f"index missing {secret}"},
                },
            )
        if failure_mode == "result_error_only":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"error": f"sidecar err {secret}"},
                },
            )
        return httpx.Response(200, content=b"not-json", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        provider = GitNexusMcpHttpProvider(
            endpoint="http://mock-gitnexus:8095/mcp", http_client=client
        )
        with caplog.at_level(logging.WARNING):
            hc = await provider.provider_healthcheck()
            sym = await provider.locate_symbol(repo_alias="core", query="User")
            cg = await provider.get_call_hierarchy(
                repo_alias="core", symbol="run", file_path="a.py"
            )
            refs = await provider.find_references(repo_alias="core", symbol="User")
            blast = await provider.calculate_blast_radius(
                repo_alias="core", modified_files=["a.py"]
            )
            span = await provider.read_span(
                repo_alias="core", file_path="a.py", start_line=1, end_line=10
            )

    assert all(h == secret for h in seen_headers)
    assert hc == {
        "provider": "gitnexus",
        "ok": False,
        "status": "unavailable",
        "endpoint": "http://mock-gitnexus:8095/mcp",
        "error": hc["error"],
    }
    assert hc["error"] is not None
    assert sym.repo_alias == "core" and sym.query == "User" and sym.kind is None
    assert sym.status == "unavailable" and sym.symbols == [] and sym.indexed_commit_sha is None
    assert sym.error == hc["error"]
    assert cg.repo_alias == "core" and cg.symbol == "run" and cg.file_path == "a.py"
    assert cg.direction == "both" and cg.status == "unavailable" and cg.nodes == []
    assert cg.indexed_commit_sha is None and cg.error == hc["error"]
    assert refs.repo_alias == "core" and refs.symbol == "User"
    assert refs.status == "unavailable" and refs.references == []
    assert refs.indexed_commit_sha is None and refs.error == hc["error"]
    assert blast.repo_alias == "core" and blast.modified_files == ["a.py"]
    assert blast.run_lock_commit_sha is None and blast.indexed_commit_sha is None
    assert blast.status == "unavailable" and blast.blast_radius_score == 0.0
    assert blast.impacted_files == [] and blast.impacted_symbols == []
    assert blast.risk_level == "LOW" and blast.drift_warning is None and blast.error == hc["error"]
    assert span.repo_alias == "core" and span.file_path == "a.py"
    assert span.start_line == 1 and span.end_line == 10
    assert span.status == "unavailable" and span.content == "" and span.total_lines == 0
    assert span.indexed_commit_sha is None and span.error == hc["error"]
    assert "// a.py" not in span.content

    for payload in (hc.get("error"), sym.error, cg.error, refs.error, blast.error, span.error):
        assert secret not in str(payload or "")
    for record in caplog.records:
        assert secret not in record.getMessage()
        assert secret not in str(record.__dict__)
    if failure_mode in ("connect_error", "http_500", "invalid_json"):
        warn_recs = [r for r in caplog.records if "GitNexus MCP HTTP call failed" in r.getMessage()]
        assert len(warn_recs) >= 1
        rec_str = warn_recs[0].getMessage()
        assert "http://mock-gitnexus:8095/mcp" in rec_str
        assert "healthcheck" in rec_str
        assert "'error':" in rec_str or '"error":' in rec_str


@pytest.mark.asyncio
async def test_gitnexus_read_span_success_returns_real_content_only() -> None:
    def _handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "result": {"content": "def a():\n    return 1", "indexed_commit_sha": "sha123"},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        provider = GitNexusMcpHttpProvider(
            endpoint="http://mock-gitnexus:8095/mcp", http_client=client
        )
        span = await provider.read_span(
            repo_alias="core", file_path="a.py", start_line=1, end_line=2
        )
        assert span.status == "ok"
        assert span.content == "def a():\n    return 1"
        assert span.total_lines == 2
        assert span.indexed_commit_sha == "sha123"


@pytest.mark.asyncio
async def test_gitnexus_blast_radius_handles_null_score_and_invalid_risk_level() -> None:
    def _handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "result": {
                    "blast_radius_score": None,
                    "risk_level": "UNKNOWN_LEVEL",
                    "indexed_commit_sha": "sha1",
                },
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        provider = GitNexusMcpHttpProvider(
            endpoint="http://mock-gitnexus:8095/mcp", http_client=client
        )
        blast = await provider.calculate_blast_radius(repo_alias="core", modified_files=["a.py"])
        assert (
            blast.status == "ok" and blast.blast_radius_score == 0.1 and blast.risk_level == "LOW"
        )


def test_build_codegraph_provider_selects_pg_ast(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CODEGRAPH_PROVIDER", "pg_ast")
    prov = build_codegraph_provider(workspace_id="018f0000-0000-7000-8000-000000000001")
    assert isinstance(prov, PgAstFallbackCodegraphProvider)
    assert prov.provider_name == "pg_ast"


def test_escape_ilike_and_parse_uuid_helpers() -> None:
    assert escape_ilike(r"a_b%c\d") == r"a\_b\%c\\d"
    assert (
        parse_uuid("018f0000-0000-7000-8000-000000000001") == "018f0000-0000-7000-8000-000000000001"
    )
    assert parse_uuid("not-a-uuid") is None
    assert parse_uuid("") is None


@pytest.mark.asyncio
async def test_pg_ast_provider_unavailable_when_no_engine_and_rejects_bad_span() -> None:
    prov = PgAstFallbackCodegraphProvider(
        engine=None, workspace_id="018f0000-0000-7000-8000-000000000001"
    )
    hc = await prov.provider_healthcheck()
    assert hc["ok"] is False and hc["status"] == "unavailable"
    assert (await prov.locate_symbol(repo_alias="r", query="foo")).status == "unavailable"
    assert (
        await prov.get_call_hierarchy(repo_alias="r", symbol="foo", file_path="a.py")
    ).status == "unavailable"
    assert (await prov.find_references(repo_alias="r", symbol="foo")).status == "unavailable"
    assert (
        await prov.calculate_blast_radius(repo_alias="r", modified_files=["a.py"])
    ).status == "unavailable"
    assert (
        await prov.read_span(repo_alias="r", file_path="a.py", start_line=1, end_line=10)
    ).status == "unavailable"

    with pytest.raises(ValueError, match="traversal or absolute path"):
        await prov.read_span(repo_alias="r", file_path="%2e%2e/secret.py", start_line=1, end_line=5)
    with pytest.raises(ValueError, match="start_line must be >= 1"):
        await prov.read_span(repo_alias="r", file_path="a.py", start_line=0, end_line=5)
    with pytest.raises(ValueError, match="cannot be less than start_line"):
        await prov.read_span(repo_alias="r", file_path="a.py", start_line=10, end_line=5)
    with pytest.raises(ValueError, match="exceeds maximum limit of 250"):
        await prov.read_span(repo_alias="r", file_path="a.py", start_line=1, end_line=251)
    with pytest.raises(ValueError, match="must be integers"):
        validate_read_span_params("a.py", True, 5)
    with pytest.raises(ValueError, match="must be integers"):
        validate_read_span_params("a.py", cast("int", 1.5), 5)
    assert _extract_symbol_name("[r : src/a.py > MyCls.fn | default]", "src/a.py") == "MyCls.fn"
    assert _extract_symbol_name("no-sep", "src/a.py") == "src/a.py"
    assert _infer_symbol_kind("class Foo:") == "class"
    assert _infer_symbol_kind("  async def run():") == "function"
    assert _infer_symbol_kind("CONST = 1") == "symbol"


def test_models_validation_and_drift_boundaries() -> None:
    assert compute_drift_warning(indexed_commit_sha="  sha1  ", run_lock_commit_sha="sha1") is None
    assert compute_drift_warning(indexed_commit_sha="   ", run_lock_commit_sha="sha1") is None
    assert (
        compute_drift_warning(indexed_commit_sha="sha1", run_lock_commit_sha="sha2")
        == "GRAPH_MOVED_SINCE_RUN_LOCK"
    )
    validate_read_span_params("a.py", 1, 1)
    validate_read_span_params("a.py", 1, 250)
    for empty_fp in ("", "   "):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_read_span_params(empty_fp, 1, 5)
    for bad_fp in ("%2fetc/passwd", "%5cwin\\ini", "%2e%2e/x", "a\x00b"):
        with pytest.raises(ValueError, match="traversal or absolute path"):
            validate_read_span_params(bad_fp, 1, 5)
    with pytest.raises(ValueError, match="must be integers"):
        validate_read_span_params("a.py", 1, True)
    with pytest.raises(ValueError, match="must be integers"):
        validate_read_span_params("a.py", 1, cast("int", 2.5))


@pytest.mark.asyncio
async def test_gitnexus_success_paths_headers_rpc_and_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CODEGRAPH_MCP_ENDPOINT", "http://env-gitnexus:8095/mcp")
    monkeypatch.setenv("CODEGRAPH_PROVIDER", "scip")
    assert isinstance(build_codegraph_provider(), SourcegraphScipMcpProvider)
    assert isinstance(build_codegraph_provider("pg-ast"), PgAstFallbackCodegraphProvider)
    default_gitnexus = build_codegraph_provider("gitnexus")
    assert isinstance(default_gitnexus, GitNexusMcpHttpProvider)
    assert default_gitnexus.endpoint == "http://env-gitnexus:8095/mcp"
    headers = default_gitnexus._get_headers()
    assert headers["Content-Type"] == "application/json" and headers["X-Orcia-Internal-Token"]

    assert _extract_rpc_result(["not-dict"], "tok")["status"] == "unavailable"
    assert _extract_rpc_result({"result": None}, "tok")["error"] == "Empty MCP result"
    assert _extract_rpc_result({"result": "plain"}, "tok") == {"content": "plain"}
    assert _extract_rpc_result({"result": {"status": "unavailable", "detail": "d tok"}}, "tok") == {
        "error": "d [REDACTED]",
        "status": "unavailable",
    }
    assert _extract_rpc_result({"result": {"ok": False, "message": "m tok"}}, "tok") == {
        "error": "m [REDACTED]",
        "status": "unavailable",
    }

    calls: list[dict[str, Any]] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        tool = body["params"]["name"]
        if tool == "healthcheck":
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"ok": True}})
        if tool == "codegraph_locate_symbol":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {
                        "symbols": [
                            {
                                "file_path": "a.py",
                                "start_line": 1,
                                "end_line": 2,
                                "symbol_name": "fn",
                            }
                        ]
                    },
                },
            )
        if tool == "codegraph_get_call_hierarchy":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"nodes": [{"symbol": "fn", "file_path": "a.py", "line": 1}]},
                },
            )
        if tool == "codegraph_find_references":
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"references": [{"file_path": "b.py", "line": 3}]},
                },
            )
        if tool == "codegraph_calculate_blast_radius":
            n = len(body["params"]["arguments"]["modified_files"])
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "result": {"blast_radius_score": 6.0 if n > 1 else 2.0},
                },
            )
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"content": 123}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler)) as client:
        prov = GitNexusMcpHttpProvider(
            endpoint="http://mock-gitnexus:8095/mcp",
            http_client=client,
            internal_token="tok-1",  # pragma: allowlist secret
        )
        hc = await prov.provider_healthcheck()
        assert hc == {
            "provider": "gitnexus",
            "ok": True,
            "status": "ok",
            "endpoint": "http://mock-gitnexus:8095/mcp",
            "error": None,
        }
        sym = await prov.locate_symbol(repo_alias="r", query="fn", kind="function")
        assert sym.indexed_commit_sha == "HEAD" and sym.kind == "function"
        assert sym.symbols[0].symbol_name == "fn"
        cg = await prov.get_call_hierarchy(
            repo_alias="r", symbol="fn", file_path="a.py", direction="callers"
        )
        assert cg.direction == "callers" and cg.nodes[0].symbol == "fn"
        refs = await prov.find_references(repo_alias="r", symbol="fn")
        assert refs.references[0].file_path == "b.py"
        b_med = await prov.calculate_blast_radius(repo_alias="r", modified_files=["a.py"])
        assert b_med.risk_level == "MEDIUM" and b_med.impacted_files == ["a.py"]
        b_high = await prov.calculate_blast_radius(
            repo_alias="r", modified_files=["a.py", "b.py"], run_lock_commit_sha="other"
        )
        assert b_high.risk_level == "HIGH" and b_high.drift_warning == "GRAPH_MOVED_SINCE_RUN_LOCK"
        span_non_str = await prov.read_span(
            repo_alias="r", file_path="a.py", start_line=1, end_line=2
        )
        assert span_non_str.content == "" and span_non_str.total_lines == 0
        assert span_non_str.repo_alias == "r" and span_non_str.file_path == "a.py"
        assert span_non_str.start_line == 1 and span_non_str.end_line == 2
        assert span_non_str.indexed_commit_sha == "HEAD" and span_non_str.status == "ok"

    assert [c["params"]["name"] for c in calls] == [
        "healthcheck",
        "codegraph_locate_symbol",
        "codegraph_get_call_hierarchy",
        "codegraph_find_references",
        "codegraph_calculate_blast_radius",
        "codegraph_calculate_blast_radius",
        "codegraph_read_span",
    ]
    assert all(
        c["jsonrpc"] == "2.0" and c["id"] == 1 and c["method"] == "tools/call" for c in calls
    )
    assert calls[0]["params"]["arguments"] == {}
    assert calls[1]["params"]["arguments"] == {"repo_alias": "r", "query": "fn", "kind": "function"}
    assert calls[2]["params"]["arguments"] == {
        "repo_alias": "r",
        "symbol": "fn",
        "file_path": "a.py",
        "direction": "callers",
    }
    assert calls[3]["params"]["arguments"] == {"repo_alias": "r", "symbol": "fn"}
    assert calls[4]["params"]["arguments"] == {
        "repo_alias": "r",
        "modified_files": ["a.py"],
        "run_lock_commit_sha": None,
    }
    assert calls[5]["params"]["arguments"] == {
        "repo_alias": "r",
        "modified_files": ["a.py", "b.py"],
        "run_lock_commit_sha": "other",
    }
    assert calls[6]["params"]["arguments"] == {
        "repo_alias": "r",
        "file_path": "a.py",
        "start_line": 1,
        "end_line": 2,
    }


@pytest.mark.asyncio
async def test_gitnexus_rpc_edge_cases_blast_thresholds_and_owned_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _extract_rpc_result(["bad"], "tok") == {
        "error": "Invalid MCP JSON response",
        "status": "unavailable",
    }
    assert _extract_rpc_result({"error": "rpc tok"}, "tok") == {
        "error": "rpc [REDACTED]",
        "status": "unavailable",
    }
    assert _extract_rpc_result({"result": {"isError": True}}, "tok") == {
        "error": "GitNexus tool call unavailable",
        "status": "unavailable",
    }

    # Test build_codegraph_provider variants & forwarded args
    for name in ("sourcegraph", "sourcegraph_scip", "scip"):
        assert isinstance(build_codegraph_provider(name), SourcegraphScipMcpProvider)
    for name in ("pg_ast", "pg-ast", "postgres_ast", "pg18_ast", " PG_AST "):
        p = build_codegraph_provider(name, workspace_id="ws-1", datasource_id="ds-1")
        assert isinstance(p, PgAstFallbackCodegraphProvider)
        assert p._workspace_id == "ws-1" and p._datasource_id == "ds-1"

    # Blast radius thresholds + bad score + CRITICAL risk + healthcheck ok=False without error
    async def _call_blast(res_body: dict[str, Any]) -> Any:
        def _h(_r: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": res_body})

        async with httpx.AsyncClient(transport=httpx.MockTransport(_h)) as cli:
            p = GitNexusMcpHttpProvider(endpoint="http://m/mcp", http_client=cli)
            return await p.calculate_blast_radius(
                repo_alias="r", modified_files=["a.py", "b.py"], run_lock_commit_sha="sha"
            )

    b_low = await _call_blast({"blast_radius_score": 1.0, "indexed_commit_sha": "sha"})
    assert b_low.risk_level == "LOW" and b_low.drift_warning is None
    b_med = await _call_blast({"blast_radius_score": 1.01})
    assert b_med.risk_level == "MEDIUM"
    b_med5 = await _call_blast({"blast_radius_score": 5.0})
    assert b_med5.risk_level == "MEDIUM"
    b_hi = await _call_blast({"blast_radius_score": 5.01, "impacted_symbols": ["S1"]})
    assert b_hi.risk_level == "HIGH" and b_hi.impacted_symbols == ["S1"]
    b_bad = await _call_blast({"blast_radius_score": "not-a-float", "risk_level": "CRITICAL"})
    assert b_bad.blast_radius_score == 0.2 and b_bad.risk_level == "CRITICAL"

    def _ok_false(_r: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": 1, "result": {"ok": False}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(_ok_false)) as cli:
        p = GitNexusMcpHttpProvider(endpoint="http://m/mcp", http_client=cli)
        hc = await p.provider_healthcheck()
        assert hc["ok"] is False and hc["status"] == "unavailable"
        assert hc["error"] == "GitNexus tool call unavailable"

    # Test http_client=None owned AsyncClient creation & aclose()
    closed_flags: list[bool] = []
    timeouts: list[Any] = []

    class _OwnedClient:
        def __init__(self, *, timeout: float) -> None:
            timeouts.append(timeout)

        async def post(self, url: str, **kwargs: Any) -> httpx.Response:
            return httpx.Response(
                200,
                json={"jsonrpc": "2.0", "id": 1, "result": {"ok": True}},
                request=httpx.Request("POST", url, headers=kwargs.get("headers")),
            )

        async def aclose(self) -> None:
            closed_flags.append(True)

    monkeypatch.setattr(httpx, "AsyncClient", _OwnedClient)
    owned_prov = GitNexusMcpHttpProvider(endpoint="http://owned/mcp")
    hc_owned = await owned_prov.provider_healthcheck()
    assert hc_owned["ok"] is True and timeouts == [10.0] and closed_flags == [True]

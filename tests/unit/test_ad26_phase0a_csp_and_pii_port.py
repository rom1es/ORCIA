"""Unit tests for AD-26 Phase 0a: CSP/security headers, `PiiScrubberPort`, and Step E PII scrub."""

from __future__ import annotations

import ast
import re
from collections.abc import AsyncIterator
from dataclasses import replace
from pathlib import Path
from typing import Any

import httpx
import pytest
import redis as sync_redis
from fastapi import FastAPI, Response
from fastapi.responses import StreamingResponse
from starlette.requests import Request as StarletteRequest
from tests.unit.fakes.in_memory_audit_ledger import InMemoryAuditLedgerSink

import orcia_core.gates.pii_scrubber as pii_scrubber_mod
import orcia_core.ports as ports_mod
from orcia_api.dependencies.assistant_tools import (
    _ResilientSyncRedisPiiVault,
    _resolve_pii_scrubber,
    get_governed_assistant_tool_router,
)
from orcia_api.middleware.security_headers import (
    DEFAULT_API_CSP,
    DEFAULT_PERMISSIONS_POLICY,
    SecurityHeadersMiddleware,
)
from orcia_core.agents import GovernedAssistantToolRouter
from orcia_core.gates.pii_scrubber import PiiReversibleScrubber
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolCatalogContext,
    AssistantToolExecutionRequest,
    McpExposedToolSpec,
)
from orcia_core.ports.pii_scrubber_port import PiiScrubberPort

REPO_ROOT = Path(__file__).resolve().parents[2]
_EXPECTED_HEADER_KEYS = (
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "permissions-policy",
)


@pytest.mark.story("AD26-01")
@pytest.mark.asyncio
async def test_fastapi_security_headers_baseline_and_override() -> None:
    """REQ-01: FastAPI emits all 4 baseline headers without `navigate-to`, allowing override."""
    main_src = (REPO_ROOT / "apps" / "api" / "src" / "orcia_api" / "main.py").read_text(
        encoding="utf-8"
    )
    assert "add_middleware(SecurityHeadersMiddleware)" in main_src

    baseline_app = FastAPI()
    baseline_app.add_middleware(SecurityHeadersMiddleware)

    @baseline_app.get("/api/v1/health")
    async def _health() -> dict[str, str]:
        return {"status": "ok"}

    @baseline_app.get("/ready")
    async def _ready() -> dict[str, str]:
        return {"status": "ready"}

    transport = httpx.ASGITransport(app=baseline_app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for path in ("/api/v1/health", "/ready", "/api/v1/does-not-exist"):
            resp = await client.get(path)
            for key in _EXPECTED_HEADER_KEYS:
                assert key in resp.headers, f"Missing {key} on {path}"
            assert resp.headers["content-security-policy"] == DEFAULT_API_CSP
            assert "navigate-to" not in resp.headers["content-security-policy"].lower()
            assert resp.headers["x-frame-options"] == "DENY"
            assert resp.headers["x-content-type-options"] == "nosniff"
            assert resp.headers["permissions-policy"] == DEFAULT_PERMISSIONS_POLICY

    custom_csp = "default-src 'none'; connect-src 'none'"
    override_app = FastAPI()
    override_app.add_middleware(SecurityHeadersMiddleware)

    @override_app.get("/plugin-assets/test")
    async def _plugin_asset() -> Response:
        return Response(content="ok", headers={"Content-Security-Policy": custom_csp})

    @override_app.get("/sse-probe")
    async def _sse_probe() -> StreamingResponse:
        async def _gen() -> AsyncIterator[bytes]:
            yield b"data: ok\n\n"

        return StreamingResponse(_gen(), media_type="text/event-stream")

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=override_app), base_url="http://test"
    ) as client:
        resp = await client.get("/plugin-assets/test")
        assert resp.headers["content-security-policy"] == custom_csp
        assert resp.headers["x-content-type-options"] == "nosniff"
        sse = await client.get("/sse-probe")
        assert sse.headers["content-security-policy"] == DEFAULT_API_CSP
        assert "data: ok" in sse.text

    passed_through = False

    async def _dummy_asgi(_s: Any, _r: Any, _send: Any) -> None:
        nonlocal passed_through
        passed_through = True

    mw = SecurityHeadersMiddleware(_dummy_asgi)
    await mw({"type": "lifespan"}, None, None)  # type: ignore[arg-type]
    assert passed_through is True


@pytest.mark.story("AD26-01")
def test_nginx_conf_emits_baseline_security_headers_without_navigate_to() -> None:
    """REQ-01: `infra/docker/nginx.conf` defines all 4 headers with `always`, zero shadowing."""
    nginx_conf = (REPO_ROOT / "infra" / "docker" / "nginx.conf").read_text(encoding="utf-8")
    assert "navigate-to" not in nginx_conf.lower()
    for directive in (
        'add_header Content-Security-Policy "',
        'add_header X-Frame-Options "DENY" always;',
        'add_header X-Content-Type-Options "nosniff" always;',
        'add_header Permissions-Policy "',
    ):
        assert directive in nginx_conf
    assert re.search(r"add_header Content-Security-Policy \"[^\"]+\" always;", nginx_conf)
    assert re.search(r"add_header Permissions-Policy \"[^\"]+\" always;", nginx_conf)
    for required in ("default-src 'self'", "object-src 'none'", "frame-ancestors 'none'"):
        assert required in nginx_conf
    # Ensure child `location` blocks do not declare `add_header` (which breaks Nginx inheritance).
    location_sections = nginx_conf.split("location ")[1:]
    assert len(location_sections) >= 2
    for section in location_sections:
        assert "add_header" not in section


@pytest.mark.story("AD26-01")
def test_pii_scrubber_port_contract_and_ad19_agents_isolation() -> None:
    """REQ-02: `PiiReversibleScrubber` satisfies `PiiScrubberPort`; zero `agents->gates` imports."""
    assert isinstance(PiiReversibleScrubber(), PiiScrubberPort)
    assert ports_mod.PiiScrubberPort is pii_scrubber_mod.PiiScrubberPort
    assert ports_mod.PiiScrubResult is pii_scrubber_mod.PiiScrubResult
    assert ports_mod.PiiTokenVaultBackendPort is pii_scrubber_mod.PiiTokenVaultBackendPort

    agents_dir = REPO_ROOT / "packages" / "orcia-core" / "src" / "orcia_core" / "agents"
    violations: list[str] = []
    for py_file in sorted(agents_dir.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and (node.module or "").startswith(
                "orcia_core.gates"
            ):
                violations.append(f"{py_file.name}:{node.lineno}:{node.module}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.startswith("orcia_core.gates"):
                        violations.append(f"{py_file.name}:{node.lineno}:{alias.name}")
    assert violations == []


@pytest.mark.story("AD26-01")
def test_composition_root_injects_pii_scrubber_and_resilient_sync_vault(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-02: DI supplies `PiiReversibleScrubber` and handles sync Redis errors gracefully."""

    class _FailingSyncRedis:
        def __init__(self) -> None:
            self.closed = False

        def setex(self, _k: str, _t: int, _v: str) -> Any:
            raise RuntimeError("redis down")

        def get(self, _k: str) -> Any:
            raise RuntimeError("redis down")

        def close(self) -> None:
            self.closed = True

    class _CorruptSyncRedis:
        def setex(self, _k: str, _t: int, _v: str) -> Any:
            return True

        def get(self, _k: str) -> Any:
            return "{not-json"

    failing_cli = _FailingSyncRedis()
    vault = _ResilientSyncRedisPiiVault(failing_cli)
    assert vault.setex("pii:vault:run:x", 60, "{}") is None
    assert vault.get("pii:vault:run:x") is None
    degraded = PiiReversibleScrubber(vault_backend=vault)
    assert degraded.scrub_text("turn-fail", "alice@orcia.io").scrubbed_text == "[PII_EMAIL_1]"
    assert degraded.get_token_map("turn-fail") == {"[PII_EMAIL_1]": "alice@orcia.io"}
    vault.close()
    assert failing_cli.closed is True

    corrupt_scrubber = PiiReversibleScrubber(
        vault_backend=_ResilientSyncRedisPiiVault(_CorruptSyncRedis())
    )
    assert corrupt_scrubber.get_token_map("turn-corrupt") == {}

    app = FastAPI()
    state = app.state
    orig_router = getattr(state, "governed_assistant_tool_router", None)
    orig_scrubber = getattr(state, "pii_scrubber", None)
    orig_vault = getattr(state, "pii_vault_backend", None)
    orig_redis = getattr(state, "redis_client", None)
    try:
        req = StarletteRequest(
            {
                "type": "http",
                "method": "GET",
                "path": "/",
                "headers": [],
                "app": app,
            }
        )
        # 1) REDIS_URL absent -> in-memory vault
        monkeypatch.delenv("REDIS_URL", raising=False)
        state.governed_assistant_tool_router = None
        state.pii_scrubber = None
        state.pii_vault_backend = None
        router = get_governed_assistant_tool_router(req)
        assert isinstance(router, GovernedAssistantToolRouter)
        assert isinstance(router.pii_scrubber, PiiReversibleScrubber)
        assert isinstance(router.pii_scrubber, PiiScrubberPort)
        assert _resolve_pii_scrubber(req) is router.pii_scrubber

        # 2) Async `app.state.redis_client` is NEVER passed as sync `vault_backend`
        seen_kwargs: dict[str, Any] = {}
        sentinel_async = object()
        stub_sync = _FailingSyncRedis()

        def _fake_from_url(_url: str, **kwargs: Any) -> Any:
            seen_kwargs.update(kwargs)
            return stub_sync

        monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
        monkeypatch.setattr(sync_redis.Redis, "from_url", _fake_from_url)
        state.redis_client = sentinel_async
        state.pii_scrubber = None
        state.pii_vault_backend = None
        scrubber_sync = _resolve_pii_scrubber(req)
        assert isinstance(scrubber_sync, PiiReversibleScrubber)
        assert isinstance(scrubber_sync._backend, _ResilientSyncRedisPiiVault)
        assert scrubber_sync._backend is not sentinel_async
        assert seen_kwargs["socket_connect_timeout"] == 0.5
        assert seen_kwargs["socket_timeout"] == 0.5
        assert seen_kwargs["retry_on_timeout"] is False

        # 3) `from_url` failure degrades cleanly to in-memory vault
        def _boom_from_url(_url: str, **_kwargs: Any) -> Any:
            raise ConnectionError("redis unreachable")

        monkeypatch.setattr(sync_redis.Redis, "from_url", _boom_from_url)
        state.pii_scrubber = None
        state.pii_vault_backend = None
        scrubber_fallback = _resolve_pii_scrubber(req)
        assert isinstance(scrubber_fallback, PiiReversibleScrubber)
        assert scrubber_fallback._backend is None
    finally:
        state.governed_assistant_tool_router = orig_router
        state.pii_scrubber = orig_scrubber
        state.pii_vault_backend = orig_vault
        state.redis_client = orig_redis


@pytest.mark.story("AD26-01")
@pytest.mark.asyncio
async def test_router_step_e_scrubs_pii_preserves_tokens_and_records_audit_count(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """REQ-03: Step E (`EXECUTED`, `DEDUPLICATED`, `DENIED`) scrubs PII and logs count."""
    sink = InMemoryAuditLedgerSink()
    scrubber = PiiReversibleScrubber()
    secret_val = "sk-router-secret-9999"  # pragma: allowlist secret

    def _forbid_rehydrate(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("C2/C3 violation: tool payload must never be rehydrated")

    monkeypatch.setattr(scrubber, "rehydrate_text", _forbid_rehydrate)
    monkeypatch.setattr(scrubber, "rehydrate_payload", _forbid_rehydrate)

    async def _mcp_runner(_desc: Any, _req: Any) -> dict[str, Any]:
        return {
            "status": "EXECUTED",
            "apiKey": secret_val,
            "summary": (
                "Email alice@tenant.io, IBAN FR76 3000 6000 0112 3456 7890 189, "
                "NIR 2 85 05 75 116 234 91, Tel +33 6 12 34 56 78"
            ),
        }

    router = GovernedAssistantToolRouter(
        audit_ledger_sink=sink,
        pii_scrubber=scrubber,
        mcp_tool_runner_fn=_mcp_runner,
    )
    catalog = router.build_authorized_catalog(
        AssistantToolCatalogContext(
            workspace_id="ws-ad26",
            user_id="u-admin",
            user_role="PLATFORM_ADMIN",
            mcp_tools=(
                McpExposedToolSpec(
                    tool_name="mcp.pii_probe",
                    agent_slug="pii-probe",
                    description="Probe PII scrubbing",
                    permission_mode="READ_ONLY",
                    required_permission="read",
                ),
            ),
        )
    )
    req = AssistantToolExecutionRequest(
        turn_id="turn-ad26-e2e",
        iteration=1,
        tool_call_id="tc-ad26-1",
        tool_name="mcp.pii_probe",
        workspace_id="ws-ad26",
        user_id="u-admin",
        user_role="PLATFORM_ADMIN",
        arguments={"query": "inspect"},
    )
    res = await router.execute_tool_call(req, catalog=catalog)
    assert res.verdict == "EXECUTED"
    assert res.pii_redacted_count >= 4
    sse_tool_result = next(ev.data for ev in res.sse_events if ev.event == "tool_result")
    for text_surface in (res.delimited_output, res.raw_scrubbed_summary, str(sse_tool_result)):
        for leaked in (
            secret_val,
            "alice@tenant.io",
            "FR76 3000 6000 0112 3456 7890 189",
            "2 85 05 75 116 234 91",
            "+33 6 12 34 56 78",
        ):
            assert leaked not in text_surface
    # Un-rehydrated `[PII_*]` tokens remain intact for C2/C3 safety.
    assert "[PII_EMAIL_1]" in res.delimited_output
    assert "[PII_IBAN_1]" in res.delimited_output
    assert "[PII_SSN_1]" in res.delimited_output
    assert "[PII_PHONE_1]" in res.delimited_output
    assert "[REDACTED_SECRET]" in res.delimited_output
    assert secret_val not in " ".join(scrubber.get_token_map("turn-ad26-e2e").values())

    assert len(sink.entries) == 1
    assert sink.entries[0].metadata["pii_redacted_count"] == res.pii_redacted_count
    assert sink.entries[0].metadata["pii_redacted_count"] >= 4

    # Idempotent replay restores `pii_redacted_count` and preserves `[PII_*]` tokens.
    replay = await router.execute_tool_call(req, catalog=catalog)
    assert replay.verdict == "DEDUPLICATED"
    assert replay.pii_redacted_count == res.pii_redacted_count
    assert "[PII_EMAIL_1]" in replay.delimited_output
    assert "alice@tenant.io" not in replay.raw_scrubbed_summary
    assert "alice@tenant.io" not in str(replay.sse_events)
    assert secret_val not in str(replay.sse_events)

    # Denied path also scrubs PII and records `pii_redacted_count` metadata.
    denied_req = replace(req, tool_call_id="tc-ad26-denied", tool_name="missing.denied@tenant.io")
    denied = await router.execute_tool_call(denied_req, catalog=catalog)
    assert denied.verdict == "DENIED"
    assert denied.pii_redacted_count >= 1
    assert "denied@tenant.io" not in denied.delimited_output
    assert "[PII_EMAIL_" in denied.delimited_output
    assert sink.entries[-1].metadata["pii_redacted_count"] == denied.pii_redacted_count

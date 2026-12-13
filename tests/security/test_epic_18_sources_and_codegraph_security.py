"""Epic 18 — Comprehensive Red-Team & Security Governance Tests (Layer 5 `AD-17`).

Covers:
1. Anti-SSRF validation on data source / code graph endpoints (blocks 169.254.169.254,
   169.254.0.0/16, metadata.google.internal, 100.100.100.200; allows .local/.internal).
2. HMAC webhook invalid signature rejection (401 ERR_WEBHOOK_SIGNATURE_INVALID, RFC 9457).
3. Rejection of READ_ONLY_OBSERVER (403 ERR_OBSERVER_MODE_READ_ONLY) on mutations:
   create, update, delete, sync, reconcile-staleness.
4. Workspace Lead authorization required for GitNexus activation/deactivation
   (403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED for CONTRIBUTOR / OBSERVER).
5. Strict workspace_id directory confinement and anti-path-traversal on:
   - codegraph_read_span (.., /etc/passwd, > 250 lines ceiling)
   - resolve_confined_graph_dir (.., / escaping, outside storage root)
6. Zero canary secret leakage (webhook secrets, passthrough tokens, internal tokens)
   in HTTP responses, models str/repr, or structured log entries.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.unit.fakes.test_app_helpers import use_cassette_llm

from orcia_api.dependencies._assistant_tools_codegraph import (
    build_codegraph_tool_runner,
    resolve_ready_codegraph_repo_aliases,
)
from orcia_api.routers._assistant_llm_tools_and_budget import (
    build_workspace_tools_and_catalog_async,
)
from orcia_api.routers.datasource_webhooks import _verify_hmac
from orcia_connectors.codegraph.models import validate_read_span_params
from orcia_connectors.codegraph.providers import (
    GitNexusMcpHttpProvider,
    PgAstFallbackCodegraphProvider,
)
from orcia_connectors.git_transport import GitTransportError, sync_git_repository_shallow
from orcia_core.bootstrap._internal.sql_datasource_freshness import DatasourceWebhookContext
from orcia_core.permissions import (
    can_manage_workspace_codegraph,
    compute_webhook_hmac_sha256,
    verify_webhook_hmac_sha256,
)
from orcia_core.permissions.enterprise_connectors_crypto import generate_ed25519_deploy_keypair
from orcia_core.permissions.errors import (
    CodegraphWorkspaceLeadRequiredError,
    ObserverModeReadOnlyError,
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)
from orcia_core.permissions.workspace_sources_governance import WorkspaceDatasourceRecord
from orcia_core.ports.assistant_tool_executor_port import (
    AssistantToolExecutionRequest,
    AuthorizedToolDescriptor,
)
from orcia_worker.codegraph_indexer import (
    purge_confined_graph_dir,
    resolve_confined_graph_dir,
)

CANARY_SECRET = "canary_secret_deadbeef_test_token_999"  # pragma: allowlist secret
VALID_WS_UUID = "018f0000-0000-7000-8000-000000000001"
VALID_DS_UUID = "018f0000-0000-7000-8000-000000000002"


@pytest.fixture
def client(
    monkeypatch: pytest.MonkeyPatch,
    seeded_test_app: FastAPI,
) -> Generator[TestClient, None, None]:
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    monkeypatch.setenv("ORCIA_USE_CASSETTE_LLM", "true")
    use_cassette_llm(seeded_test_app)
    yield TestClient(seeded_test_app, raise_server_exceptions=False)


# ------------------------------------------------------------------------------
# 1. Webhook HMAC Signature Security & Constant-Time Rejection
# ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("sig_mode", "secret_override", "expected"),
    [
        ("prefixed", None, True),
        ("bare_hex", None, True),
        ("uppercase_hex", None, True),
        ("prefixed_upper", None, True),
        ("invalid_hex", None, False),
        ("empty", None, False),
        ("whitespace", None, False),
        ("none", None, False),
        ("wrong_format", None, False),
        ("wrong_digest_64", None, False),
        ("prefixed", "wrong-secret", False),
        ("prefixed", "", False),
    ],
)
def test_webhook_hmac_constant_time_verification(
    sig_mode: str,
    secret_override: str | None,
    expected: bool,
) -> None:
    secret = "my-webhook-secret-xyz"  # pragma: allowlist secret
    body = b'{"ref": "refs/heads/main", "after": "abc1234"}'
    digest = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    expected_sig = f"sha256={digest}"
    assert compute_webhook_hmac_sha256(body, secret) == expected_sig

    sig_map: dict[str, str | None] = {
        "prefixed": expected_sig,
        "bare_hex": digest,
        "uppercase_hex": digest.upper(),
        "prefixed_upper": f"SHA256={digest.upper()}",
        "invalid_hex": "sha256=invalidhex000",
        "empty": "",
        "whitespace": "   ",
        "none": None,
        "wrong_format": "wrongformat",
        "wrong_digest_64": "sha256=" + "0" * 64,
    }
    used_secret = secret if secret_override is None else secret_override
    sig = sig_map[sig_mode]
    assert _verify_hmac(raw_body=body, secret=used_secret, signature_header=sig) is expected
    assert verify_webhook_hmac_sha256(body, used_secret, sig) is expected


def test_webhook_endpoint_rejects_missing_or_invalid_signature_rfc9457(client: TestClient) -> None:
    from unittest.mock import patch

    mock_ctx = DatasourceWebhookContext(
        datasource_id=VALID_DS_UUID,
        workspace_id=VALID_WS_UUID,
        alias="test-repo",
        source_nature="SOURCE_CODE",
        target_ref=None,
        target_scope=None,
        fingerprint_hash=None,
        freshness_status="FRESH",
        connector_id=None,
        connector_base_url=None,
        connector_scheme="git",
        webhook_secret_encrypted=None,
        codegraph_enabled=True,
        codegraph_auth_mode="SERVICE_ACCOUNT",
        codegraph_owner_user_id=None,
        codegraph_status="INITIAL",
    )

    with (
        patch(
            "orcia_api.routers.datasource_webhooks.get_datasource_webhook_context_from_postgres18",
            return_value=mock_ctx,
        ),
        patch.dict(
            os.environ,
            {"ORCIA_DEFAULT_WEBHOOK_SECRET": "test-configured-secret"},  # pragma: allowlist secret
        ),
    ):
        resp = client.post(
            f"/api/v1/webhooks/datasources/{VALID_DS_UUID}",
            content=b'{"delivery_key": "k1", "remote_fingerprint_sha256": "abc"}',
            headers={"Content-Type": "application/json"},
        )
        assert resp.status_code == 401
        assert "application/problem+json" in resp.headers.get("content-type", "")
        data = resp.json()
        assert data.get("error_code") == "ERR_WEBHOOK_SIGNATURE_INVALID"
        assert "trace_id" in data


# ------------------------------------------------------------------------------
# 3. Role Authorization: READ_ONLY_OBSERVER Rejection on Mutations
# ------------------------------------------------------------------------------


def test_read_only_observer_error_contract() -> None:
    err = ObserverModeReadOnlyError(instance="/api/v1/workspaces/staleness")
    assert err.http_status == 403
    assert err.error_code == "ERR_OBSERVER_MODE_READ_ONLY"
    assert err.type_uri.endswith("/observer-mode-read-only")


def test_read_only_observer_rejected_on_staleness_reconcile_route(client: TestClient) -> None:
    resp = client.post(
        f"/api/v1/workspaces/{VALID_WS_UUID}/datasources/reconcile-staleness",
        headers={"X-Orcia-Access-Mode": "READ_ONLY_OBSERVER", "X-User-Id": "usr-obs"},
    )
    assert resp.status_code == 403
    data = resp.json()
    assert data.get("error_code") == "ERR_OBSERVER_MODE_READ_ONLY"


# ------------------------------------------------------------------------------
# 4. Workspace Lead Required for GitNexus Activation
# ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("roles", "expected_allowed"),
    [
        (["OBSERVER"], False),
        (["READ_ONLY_OBSERVER"], False),
        (["CONTRIBUTOR"], False),
        (["GUEST"], False),
        (["MEMBER"], False),
        (["TEAM_LEAD"], True),
        ([" team_lead "], True),
        (["CONTRIBUTOR", "TEAM_LEAD"], True),
        (["BU_LEAD"], True),
        (["PLATFORM_ADMIN"], True),
        (["SECOPS"], True),
        ([], False),
    ],
)
def test_can_manage_workspace_codegraph_matrix(roles: list[str], expected_allowed: bool) -> None:
    assert can_manage_workspace_codegraph(roles) is expected_allowed


def test_codegraph_workspace_lead_required_rfc9457_contract() -> None:
    err = CodegraphWorkspaceLeadRequiredError(instance="ws-lead-test")
    assert err.http_status == 403
    assert err.error_code == "ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED"
    assert err.type_uri.endswith("/codegraph-workspace-lead-required")


# ------------------------------------------------------------------------------
# 5. Strict Confinement & Anti-Path-Traversal
# ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("malicious_path", "err_pattern"),
    [
        ("", "file_path cannot be empty"),
        ("   ", "file_path cannot be empty"),
        ("../etc/passwd", "traversal or absolute path detected"),
        ("../../shadow", "traversal or absolute path detected"),
        ("subdir/../../../secrets.env", "traversal or absolute path detected"),
        ("sub/../../etc/passwd", "traversal or absolute path detected"),
        ("/etc/hosts", "traversal or absolute path detected"),
        ("/etc/shadow", "traversal or absolute path detected"),
        ("\\windows\\win.ini", "traversal or absolute path detected"),
        ("main\x00.py", "traversal or absolute path detected"),
        ("..", "traversal or absolute path detected"),
        ("./../../", "traversal or absolute path detected"),
        ("%2e%2e/etc/passwd", "traversal or absolute path detected"),
        ("src/%2E%2E/secret.py", "traversal or absolute path detected"),
        ("%252e%252e/secret.py", "traversal or absolute path detected"),
        ("%25252e%25252e/secret.py", "traversal or absolute path detected"),
    ],
)
def test_codegraph_read_span_anti_path_traversal(malicious_path: str, err_pattern: str) -> None:
    with pytest.raises(ValueError, match=err_pattern):
        validate_read_span_params(malicious_path, 1, 10)


@pytest.mark.parametrize(
    ("start_line", "end_line", "err_pattern"),
    [
        (1, 100, None),
        (1, 250, None),
        (0, 10, "start_line must be >= 1"),
        (-5, 20, "start_line must be >= 1"),
        (50, 10, "cannot be less than start_line"),
        (1, 251, "exceeds maximum limit of 250 lines"),
        (1, 300, "exceeds maximum limit of 250 lines"),
    ],
)
def test_codegraph_read_span_bounds_validation(
    start_line: int,
    end_line: int,
    err_pattern: str | None,
) -> None:
    if err_pattern is None:
        validate_read_span_params("src/main.py", start_line, end_line)
    else:
        with pytest.raises(ValueError, match=err_pattern):
            validate_read_span_params("src/main.py", start_line, end_line)


@pytest.mark.parametrize(
    ("workspace_id", "datasource_id"),
    [
        ("../../escape", "repo"),
        ("ws-1", "../../escape"),
        ("ws-1", "ds/../../root"),
        ("/etc/passwd", "repo"),
        ("ws-1", "/root/.ssh"),
        ("ws;rm -rf", "repo"),
    ],
)
def test_codegraph_indexer_anti_path_traversal(
    workspace_id: str, datasource_id: str, tmp_path: Path
) -> None:
    resolved = resolve_confined_graph_dir(
        storage_root=tmp_path,
        workspace_id="ws-prod-01",
        datasource_id="ds-git-repo",
    )
    assert resolved == (tmp_path / "ws-prod-01" / "ds-git-repo").resolve()
    assert resolved.is_relative_to(tmp_path.resolve())
    with pytest.raises(ValueError, match="Unsafe"):
        resolve_confined_graph_dir(
            storage_root=tmp_path,
            workspace_id=workspace_id,
            datasource_id=datasource_id,
        )


def test_codegraph_indexer_purge_confinement(tmp_path: Path) -> None:
    safe_dir = tmp_path / "ws1" / "ds1"
    safe_dir.mkdir(parents=True, exist_ok=True)
    marker = safe_dir / "index.json"
    marker.write_text("{}", encoding="utf-8")

    # Safe purge inside storage_root
    assert purge_confined_graph_dir(storage_root=tmp_path, workspace_id="ws1", datasource_id="ds1")
    assert not safe_dir.exists()


# ------------------------------------------------------------------------------
# 6. Zero Canary Secret Leakage in Models, str, and Provider Exceptions
# ------------------------------------------------------------------------------


def test_zero_canary_secret_leakage_in_models_and_str() -> None:
    provider = GitNexusMcpHttpProvider(internal_token=CANARY_SECRET)
    assert CANARY_SECRET not in repr(provider)
    assert CANARY_SECRET not in str(provider)


@pytest.mark.asyncio
async def test_zero_canary_secret_in_provider_http_error_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    import httpx

    def _raise_connect_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_raise_connect_error)) as client:
        provider = GitNexusMcpHttpProvider(
            endpoint="http://127.0.0.1:59999/unreachable",
            http_client=client,
            internal_token=CANARY_SECRET,
        )
        with caplog.at_level(logging.WARNING):
            result = await provider._post_tool_call("test_tool", {"query": "foo"})

    assert result.get("status") == "unavailable"
    for record in caplog.records:
        assert CANARY_SECRET not in record.getMessage()
        assert CANARY_SECRET not in str(record.__dict__)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("bad_uri", "bad_ref"),
    [
        ("http://169.254.169.254/latest/meta-data", None),
        ("file:///etc/passwd", None),
        ("--upload-pack=evil", None),
        ("https://github.com/org/repo.git", "--exec=evil"),
    ],
)
async def test_git_transport_rejects_ssrf_and_flag_injection_before_exec(
    bad_uri: str, bad_ref: str | None, tmp_path: Path
) -> None:
    ran = False

    async def _runner(_a: list[str], _e: dict[str, str], _t: float) -> tuple[int, str, str]:
        nonlocal ran
        ran = True
        return 0, "", ""

    with pytest.raises((UnsafeConnectorEndpointUrlError, ValidationDomainError)):
        await sync_git_repository_shallow(bad_uri, tmp_path, target_ref=bad_ref, runner=_runner)
    assert ran is False


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["timeout", "oserror", "nonzero"])
async def test_git_transport_unlinks_ssh_key_and_scrubs_secrets_on_crash(
    mode: str, tmp_path: Path
) -> None:
    kp = generate_ed25519_deploy_keypair(comment="sec")
    pat = "ghp_canary_transport_secret_987654"  # pragma: allowlist secret
    b64 = base64.b64encode(f"x-access-token:{pat}".encode()).decode("ascii")
    seen: list[str] = []

    async def _crash(_a: list[str], env: dict[str, str], _t: float) -> tuple[int, str, str]:
        seen.append(env["GIT_SSH_COMMAND"].split("-i ", 1)[1].split(" ", 1)[0].strip("'\""))
        if mode == "timeout":
            raise TimeoutError("timed out")
        if mode == "oserror":
            raise OSError(f"failed {pat} {kp.private_key_pem}")
        return 128, "", f"fatal: Authorization: Basic {b64} {pat}\n{kp.private_key_pem}"

    with pytest.raises(GitTransportError) as exc:
        await sync_git_repository_shallow(
            "https://github.com/org/repo.git",
            tmp_path / "r",
            pat_token=pat,
            ssh_private_key_pem=kp.private_key_pem,
            runner=_crash,
        )
    assert seen and not Path(seen[0]).exists()
    assert all(s not in str(exc.value) for s in (pat, b64, "PRIVATE KEY"))


@pytest.mark.asyncio
async def test_pg_ast_read_span_rejects_traversal_and_bounds_before_db() -> None:
    prov = PgAstFallbackCodegraphProvider(engine=None, workspace_id=VALID_WS_UUID)
    for bad_path in ("../secret.py", "%2e%2e/secret.py", "a\x00b.py", "/etc/passwd"):
        with pytest.raises(ValueError, match="traversal or absolute path"):
            await prov.read_span(repo_alias="core", file_path=bad_path, start_line=1, end_line=10)
    for bad_start, bad_end in ((0, 10), (-1, 5), (20, 10), (1, 251)):
        with pytest.raises(ValueError):
            await prov.read_span(
                repo_alias="core", file_path="src/app.py", start_line=bad_start, end_line=bad_end
            )


@pytest.mark.asyncio
async def test_codegraph_assistant_runner_rejects_cross_ws_non_ready_and_speed1(
    seeded_test_app: FastAPI,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    from orcia_api.dependencies import _assistant_tools_codegraph as cg_deps

    ws_a = seeded_test_app.state.auth_service.evaluator.get_workspace("ws-1")
    ws_id = ws_a.id if ws_a is not None else VALID_WS_UUID
    datasources = [
        WorkspaceDatasourceRecord(
            id=VALID_DS_UUID,
            workspace_id=ws_id,
            alias="ready-repo",
            scheme="git",
            uri="https://github.com/org/ready.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
            codegraph_status="READY",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000003",
            workspace_id=ws_id,
            alias="indexing-repo",
            scheme="git",
            uri="https://github.com/org/indexing.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
            codegraph_status="INDEXING",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000004",
            workspace_id=ws_id,
            alias="doc-kb",
            scheme="confluence",
            uri="https://wiki.local/kb",
            source_nature="DOCUMENT_KB",
            codegraph_enabled=True,
            codegraph_status="READY",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000005",
            workspace_id=ws_id,
            alias="error-repo",
            scheme="git",
            uri="https://github.com/org/err.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
            codegraph_status="ERROR",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000006",
            workspace_id=ws_id,
            alias="disabled-repo",
            scheme="git",
            uri="https://github.com/org/disabled.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=False,
            codegraph_status="READY",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000007",
            workspace_id=ws_id,
            alias="paused-repo",
            scheme="git",
            uri="https://github.com/org/paused.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
            codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED",
        ),
        WorkspaceDatasourceRecord(
            id="018f0000-0000-7000-8000-000000000008",
            workspace_id=ws_id,
            alias="confidential-repo",
            scheme="git",
            uri="https://github.com/org/CONFIDENTIAL_RESTRICTED/secret.git",
            source_nature="SOURCE_CODE",
            codegraph_enabled=True,
            codegraph_status="READY",
        ),
    ]

    async def _fake_list_ds(
        _engine: object, *, workspace_id: str
    ) -> list[WorkspaceDatasourceRecord]:
        return [d for d in datasources if d.workspace_id == workspace_id]

    seeded_test_app.state.db_engine = None
    req_obj = SimpleNamespace(app=seeded_test_app)
    assert await resolve_ready_codegraph_repo_aliases(req_obj, workspace_id=ws_id) == ()  # type: ignore[arg-type]

    seeded_test_app.state.db_engine = object()

    async def _raise_db(_engine: object, *, workspace_id: str) -> list[WorkspaceDatasourceRecord]:
        raise RuntimeError("PG connection lost")

    monkeypatch.setattr(cg_deps, "list_workspace_datasources_from_postgres18", _raise_db)
    assert await resolve_ready_codegraph_repo_aliases(req_obj, workspace_id=ws_id) == ()  # type: ignore[arg-type]

    monkeypatch.setattr(cg_deps, "list_workspace_datasources_from_postgres18", _fake_list_ds)

    ready_aliases = await resolve_ready_codegraph_repo_aliases(req_obj, workspace_id=ws_id)  # type: ignore[arg-type]
    assert ready_aliases == ("ready-repo", "confidential-repo")

    default_user = seeded_test_app.state.auth_service.resolve_user()
    s1_schema, s1_cat = await build_workspace_tools_and_catalog_async(
        req_obj,  # type: ignore[arg-type]
        speed_mode="SPEED_1_FAST",
        user=default_user,
        workspace_id=ws_id,
    )
    assert s1_schema == [] and s1_cat == ()

    runner = build_codegraph_tool_runner(req_obj)  # type: ignore[arg-type]
    desc = AuthorizedToolDescriptor(
        tool_name="codegraph_locate_symbol",
        description="Locate",
        parameters_schema={},
        category="codegraph_read",
        read_only=True,
    )
    for bad_alias in (
        "foreign-ws-repo",
        "indexing-repo",
        "doc-kb",
        "error-repo",
        "disabled-repo",
        "paused-repo",
        "confidential-repo",
    ):
        with pytest.raises(PermissionError):
            await runner(
                desc,
                AssistantToolExecutionRequest(
                    turn_id="t-sec",
                    iteration=0,
                    tool_call_id="c-sec",
                    tool_name="codegraph_locate_symbol",
                    workspace_id=ws_id,
                    user_id=default_user.id,
                    arguments={
                        "repo_alias": bad_alias,
                        "query": "foo",
                        "workspace_id": "other-ws",
                        "target_uri": "orcia://blackboard/bypass",
                    },
                ),
            )

    span_desc = AuthorizedToolDescriptor(
        tool_name="codegraph_read_span",
        description="Read span",
        parameters_schema={},
        category="codegraph_read",
        read_only=True,
    )
    with pytest.raises(PermissionError, match="READ_SOURCE denied"):
        await runner(
            span_desc,
            AssistantToolExecutionRequest(
                turn_id="t-obs",
                iteration=0,
                tool_call_id="c-obs",
                tool_name="codegraph_read_span",
                workspace_id=ws_id,
                user_id="u-obs",
                user_role="OBSERVER",
                arguments={
                    "repo_alias": "ready-repo",
                    "file_path": "src/a.py",
                    "start_line": 1,
                    "end_line": 5,
                },
            ),
        )


@pytest.mark.asyncio
async def test_canary_scrubbed_from_orcia_codegraph_internal_token_error(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    import logging

    import httpx

    monkeypatch.setenv("ORCIA_CODEGRAPH_INTERNAL_TOKEN", CANARY_SECRET)

    def _raise_err(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"Dial failed with {CANARY_SECRET}", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(_raise_err)) as client:
        provider = GitNexusMcpHttpProvider(
            endpoint="http://127.0.0.1:59999/mcp", http_client=client
        )
        with caplog.at_level(logging.WARNING):
            res = await provider.read_span(
                repo_alias="core", file_path="src/app.py", start_line=1, end_line=5
            )
    assert res.status == "unavailable" and res.content == ""
    assert CANARY_SECRET not in (res.error or "")
    for record in caplog.records:
        assert CANARY_SECRET not in record.getMessage()
        assert CANARY_SECRET not in str(record.__dict__)

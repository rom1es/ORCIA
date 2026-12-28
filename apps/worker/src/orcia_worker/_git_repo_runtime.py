"""Worker runtime helpers for cipher/embedding resolution, repo checkout, and sidecar probe."""

from __future__ import annotations

import asyncio
import os
import tempfile
from collections.abc import Awaitable, Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

import httpx
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_connectors.git_probe import GitCommandRunner, _scrub_secrets
from orcia_connectors.git_transport import GitTransportError, sync_git_repository_shallow
from orcia_core.bootstrap._internal.sql_datasource_freshness import DatasourceWebhookContext
from orcia_core.config import resolve_runtime_secret
from orcia_core.observability.logging import get_logger
from orcia_core.orchestration import get_active_global_embedding_model_pg18
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors_crypto import (
    NormalizedGitUri,
    normalize_and_validate_git_uri,
    validate_probe_target_matches_bound_uri,
    validate_safe_connector_base_url,
)
from orcia_core.ports.embedding import EmbeddingPort
from orcia_core.rag.adapters.embedding_httpx import (
    HttpxGeminiNativeEmbeddingAdapter,
    HttpxOpenAiCompatibleEmbeddingAdapter,
)
from orcia_worker._git_repo_rag_indexer import index_checked_out_repository_async

logger = get_logger("orcia.worker.git_repo_runtime")

DEFAULT_GITNEXUS_ENDPOINT = "http://gitnexus-mcp:8095/mcp"
CODEGRAPH_SIDECAR_UNAVAILABLE = "CODEGRAPH_SIDECAR_UNAVAILABLE"

SidecarProbe = Callable[[], Awaitable[bool]]


def resolve_worker_vault_cipher(
    vault_cipher: PassthroughVaultCipher | None = None,
) -> PassthroughVaultCipher:
    """Resolve `PassthroughVaultCipher` using `ORCIA_PASSTHROUGH_MASTER_KEY`."""
    if vault_cipher is not None:
        return vault_cipher
    master_key = resolve_runtime_secret("ORCIA_PASSTHROUGH_MASTER_KEY")
    return PassthroughVaultCipher(master_key=master_key)


async def resolve_optional_embedding_port_async(
    engine: object,
    *,
    cipher: PassthroughVaultCipher,
    embedding_port: EmbeddingPort | None = None,
    embedding_model_id: str | None = None,
    secrets: list[str] | None = None,
) -> tuple[EmbeddingPort | None, str | None, httpx.AsyncClient | None]:
    """Resolve optional active GLOBAL `EmbeddingPort` without failing when absent (`AD-24.6`)."""
    if embedding_port is not None:
        resolved_id = embedding_model_id
        if resolved_id is None and isinstance(engine, AsyncEngine):
            try:
                async with engine.connect() as conn:
                    active = await get_active_global_embedding_model_pg18(conn, cipher=cipher)
                if active is not None:
                    resolved_id = active[0].id
            except Exception as exc:
                logger.warning(
                    "Unable to resolve active global embedding model id: %s",
                    _scrub_secrets(str(exc), []),
                )
        return embedding_port, resolved_id, None

    if not isinstance(engine, AsyncEngine):
        return None, None, None

    owned_client: httpx.AsyncClient | None = None
    try:
        async with engine.connect() as conn:
            active = await get_active_global_embedding_model_pg18(conn, cipher=cipher)
        if active is None:
            return None, None, None
        rec, decrypted_key = active
        if decrypted_key and secrets is not None:
            secrets.append(decrypted_key)
        owned_client = httpx.AsyncClient(timeout=30.0)
        if rec.protocol_mode == "gemini_native":
            port: EmbeddingPort = HttpxGeminiNativeEmbeddingAdapter(
                http_client=owned_client,
                endpoint_uri=rec.endpoint_uri,
                model_name=rec.model_name,
                api_key=decrypted_key,
            )
        else:
            port = HttpxOpenAiCompatibleEmbeddingAdapter(
                http_client=owned_client,
                endpoint_uri=rec.endpoint_uri,
                model_name=rec.model_name,
                api_key=decrypted_key,
            )
        return port, rec.id, owned_client
    except Exception as exc:
        if owned_client is not None:
            await owned_client.aclose()
        logger.warning(
            "Falling back to zero-embedding Git indexing; model resolution failed: %s",
            _scrub_secrets(str(exc), []),
        )
        return None, None, None


def validate_and_normalize_repo_uri(
    ds_ctx: DatasourceWebhookContext, repo_uri: str
) -> NormalizedGitUri | None:
    """Validate connector & datasource URIs against SSRF and host-drift."""
    if ds_ctx.connector_base_url:
        validate_safe_connector_base_url(ds_ctx.connector_base_url)
    if ds_ctx.connector_id and ds_ctx.connector_base_url and repo_uri:
        return validate_probe_target_matches_bound_uri(repo_uri, ds_ctx.connector_base_url)
    return normalize_and_validate_git_uri(repo_uri) if repo_uri else None


async def checkout_and_index_git_repo_async(
    *,
    engine: object,
    ds_ctx: DatasourceWebhookContext,
    workspace_id: str,
    datasource_id: str,
    repo_uri: str,
    checkout_root: Path | None,
    token: str | None,
    ssh_key: str | None,
    embedding_port: EmbeddingPort | None,
    embedding_model_id: str | None,
    secrets: Sequence[str],
    index_runner: Callable[[Path, str | None, str | None], tuple[str, int]] | None,
    git_runner: GitCommandRunner | None,
) -> str:
    """Clone/checkout into confined dir (or ephemeral temp dir when disabled) and index."""

    async def _run_in_dir(target_dir: Path) -> str:
        if index_runner is not None:
            sha, _count = index_runner(target_dir, repo_uri or None, token)
        else:
            if not repo_uri:
                raise GitTransportError(
                    "No repository URI configured for codegraph indexing.",
                    status_code="UNREACHABLE",
                    remediation="Configure a Git URI on the datasource or connector.",
                    normalized_uri=None,
                )
            sync_res = await sync_git_repository_shallow(
                repo_uri,
                target_dir,
                pat_token=token,
                ssh_private_key_pem=ssh_key,
                target_ref=ds_ctx.target_ref,
                runner=git_runner,
            )
            sha = sync_res.head_sha
        await index_checked_out_repository_async(
            engine=engine,
            repo_dir=target_dir,
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            datasource_alias=ds_ctx.alias,
            repo_uri=repo_uri,
            commit_sha=sha,
            embedding_port=embedding_port,
            embedding_model_id=embedding_model_id,
            secrets=secrets,
        )
        return sha

    if checkout_root is not None:
        await asyncio.to_thread(checkout_root.mkdir, parents=True, exist_ok=True)
        return await _run_in_dir(checkout_root)
    with tempfile.TemporaryDirectory(prefix="orcia_git_ephemeral_") as tmp_dir:
        return await _run_in_dir(Path(tmp_dir))


async def probe_codegraph_sidecar_async(
    *,
    endpoint: str | None = None,
    internal_token: str | None = None,
    timeout_seconds: float = 3.0,
) -> bool:
    """Probe the GitNexus MCP sidecar `healthcheck` tool with short timeout."""
    url = (
        endpoint
        or os.environ.get("CODEGRAPH_MCP_ENDPOINT")
        or os.environ.get("GITNEXUS_MCP_URL")
        or DEFAULT_GITNEXUS_ENDPOINT
    ).strip()
    token = (
        internal_token
        or os.environ.get("ORCIA_CODEGRAPH_INTERNAL_TOKEN")
        or os.environ.get("CODEGRAPH_INTERNAL_TOKEN")
        or "orcia-internal-codegraph-key"
    )
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "healthcheck", "arguments": {}},
    }
    try:
        async with httpx.AsyncClient(timeout=timeout_seconds) as client:
            resp = await client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json", "X-Orcia-Internal-Token": token},
                timeout=timeout_seconds,
            )
            resp.raise_for_status()
            data = resp.json()
        if not isinstance(data, dict) or data.get("error"):
            return False
        result = data.get("result")
        if not isinstance(result, dict):
            return False
        return not (
            result.get("isError") is True
            or result.get("status") == "unavailable"
            or result.get("error")
            or result.get("ok") is False
        )
    except (httpx.HTTPError, ValueError, OSError) as exc:
        logger.warning(
            "Codegraph sidecar healthcheck failed (%s): %s",
            url,
            _scrub_secrets(str(exc), [token]),
        )
        return False


async def resolve_codegraph_final_status(
    *,
    codegraph_enabled: bool,
    index_runner_injected: bool,
    sidecar_probe: SidecarProbe | None = None,
) -> tuple[str, str | None]:
    """Return truthful `(codegraph_status, status_reason)` decoupled from `freshness_status`."""
    if not codegraph_enabled:
        return ("DISABLED", None)
    provider = (os.environ.get("CODEGRAPH_PROVIDER") or "gitnexus").strip().lower()
    if provider == "pg_ast":
        return ("READY", None)
    if sidecar_probe is not None:
        try:
            ok = await sidecar_probe()
        except Exception as exc:
            logger.warning("Injected sidecar_probe raised: %s", _scrub_secrets(str(exc), []))
            ok = False
        return ("READY", None) if ok else ("ERROR", CODEGRAPH_SIDECAR_UNAVAILABLE)
    if index_runner_injected:
        return ("READY", None)
    ok = await probe_codegraph_sidecar_async()
    return ("READY", None) if ok else ("ERROR", CODEGRAPH_SIDECAR_UNAVAILABLE)


async def record_auth_renewal_result_async(
    engine: AsyncEngine,
    *,
    update_fn: Callable[..., Awaitable[None]],
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    purged: bool,
    codegraph_enabled: bool,
    result_cls: type,
) -> object:
    """Persist auth-renewal/disabled state and build `CodegraphIndexExecutionResult`."""
    cg_status = "PAUSED_REFERENT_RENEWAL_REQUIRED" if codegraph_enabled else "DISABLED"
    await update_fn(
        engine,
        datasource_id=datasource_id,
        freshness_status="SYNC_ERROR",
        codegraph_status=cg_status,
        clear_codegraph_head_sha=not codegraph_enabled,
    )
    return result_cls(
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        status=cg_status,
        head_sha=None,
        purged=purged,
        trace_id=trace_id,
        freshness_status="SYNC_ERROR",
    )


async def finalize_codegraph_success_async(
    engine: AsyncEngine,
    *,
    update_fn: Callable[..., Awaitable[None]],
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    head_sha: str,
    purged: bool,
    codegraph_enabled: bool,
    index_runner_injected: bool,
    sidecar_probe: SidecarProbe | None,
    result_cls: type,
) -> object:
    """Compute decoupled status, update PG18 freshness state, and build result."""
    cg_status, status_reason = await resolve_codegraph_final_status(
        codegraph_enabled=codegraph_enabled,
        index_runner_injected=index_runner_injected,
        sidecar_probe=sidecar_probe,
    )
    now = datetime.now(UTC)
    if cg_status == "DISABLED":
        await update_fn(
            engine,
            datasource_id=datasource_id,
            freshness_status="SYNCED",
            last_sync_at=now,
            codegraph_status="DISABLED",
            codegraph_head_sha=None,
            clear_codegraph_head_sha=True,
        )
    else:
        if cg_status == "ERROR":
            logger.warning(
                "Codegraph sidecar unavailable for ds=%s (%s); freshness_status=SYNCED",
                datasource_id,
                status_reason,
            )
        await update_fn(
            engine,
            datasource_id=datasource_id,
            freshness_status="SYNCED",
            last_sync_at=now,
            codegraph_status=cg_status,
            codegraph_head_sha=head_sha,
            codegraph_last_indexed_at=now if cg_status == "READY" else None,
        )
    return result_cls(
        workspace_id=workspace_id,
        datasource_id=datasource_id,
        status=cg_status,
        head_sha=head_sha if cg_status != "DISABLED" else None,
        purged=purged,
        trace_id=trace_id,
        freshness_status="SYNCED",
        status_reason=status_reason,
    )

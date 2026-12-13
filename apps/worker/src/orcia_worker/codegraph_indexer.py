"""Idempotent Dramatiq actor `codegraph_indexer` for Git doc/AST and GitNexus maintenance."""

from __future__ import annotations

import asyncio
import os
import re
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import dramatiq
import httpx
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from orcia_connectors.git_probe import GitCommandRunner, _scrub_secrets
from orcia_connectors.git_transport import GitTransportAuthError, GitTransportError
from orcia_core.bootstrap._internal.sql_datasource_freshness import (
    DatasourceWebhookContext,
    get_datasource_webhook_context_from_postgres18,
    resolve_codegraph_indexer_token,
    resolve_codegraph_ssh_private_key,
    update_datasource_freshness_state,
)
from orcia_core.config import resolve_database_url
from orcia_core.observability.logging import (
    bind_trace_context,
    ensure_logging_configured,
    get_logger,
)
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
)
from orcia_core.ports.embedding import EmbeddingPort
from orcia_worker._git_repo_runtime import (
    SidecarProbe,
    checkout_and_index_git_repo_async,
    finalize_codegraph_success_async,
    record_auth_renewal_result_async,
    resolve_optional_embedding_port_async,
    resolve_worker_vault_cipher,
    validate_and_normalize_repo_uri,
)

logger = get_logger("orcia.worker.codegraph_indexer")

_SAFE_PATH_COMPONENT_RE = re.compile(r"^[a-zA-Z0-9_\-]+$")


@dataclass(frozen=True, slots=True)
class CodegraphIndexExecutionResult:
    """Result of a `codegraph_indexer` execution."""

    workspace_id: str
    datasource_id: str
    status: str
    head_sha: str | None
    purged: bool
    trace_id: str
    freshness_status: str | None = None
    status_reason: str | None = None


def resolve_confined_graph_dir(
    storage_root: str | Path,
    workspace_id: str,
    datasource_id: str,
) -> Path:
    """Safely resolve confined directory `${storage_root}/${workspace_id}/${datasource_id}`."""
    ws = (workspace_id or "").strip()
    ds = (datasource_id or "").strip()
    if not _SAFE_PATH_COMPONENT_RE.match(ws):
        raise ValueError(f"Unsafe workspace_id for storage directory: {workspace_id!r}")
    if not _SAFE_PATH_COMPONENT_RE.match(ds):
        raise ValueError(f"Unsafe datasource_id for storage directory: {datasource_id!r}")

    root = Path(storage_root).resolve()
    target = (root / ws / ds).resolve()
    if not target.is_relative_to(root):
        raise ValueError(f"Target path escapes storage root: {target} not inside {root}")
    return target


def purge_confined_graph_dir(
    storage_root: str | Path,
    workspace_id: str,
    datasource_id: str,
) -> bool:
    """Purge graph directory when codegraph is disabled or removed."""
    target = resolve_confined_graph_dir(storage_root, workspace_id, datasource_id)
    if not target.exists() or not target.is_dir():
        return False

    def _ignore_missing(_func: Callable[..., object], _path: str, exc: BaseException) -> None:
        if isinstance(exc, FileNotFoundError):
            return
        raise exc

    try:
        shutil.rmtree(target, onexc=_ignore_missing)
    except FileNotFoundError:
        return False
    return True


async def _resolve_git_credentials(
    engine: AsyncEngine,
    *,
    datasource_id: str,
    ds_ctx: DatasourceWebhookContext,
    parsed_scheme: str | None,
    cipher: PassthroughVaultCipher,
) -> tuple[str | None, str | None, bool]:
    """Resolve PAT or SSH private key for indexing, respecting public HTTPS."""
    needs_ssh = (
        parsed_scheme == "ssh"
        or ds_ctx.connector_auth_mode == "SSH_DEPLOY_KEY"
        or (ds_ctx.connector_id is None and ds_ctx.has_datasource_ssh_key)
    )
    is_public_https = (
        not needs_ssh
        and ds_ctx.connector_id is None
        and parsed_scheme in ("http", "https")
        and ds_ctx.codegraph_auth_mode != "WORKSPACE_LEAD_TOKEN"
    )
    if needs_ssh:
        ssh_key = await resolve_codegraph_ssh_private_key(
            engine, datasource_id=datasource_id, vault_cipher=cipher
        )
        return (None, ssh_key, ssh_key is not None)
    if is_public_https:
        return (None, None, True)
    token, _ = await resolve_codegraph_indexer_token(
        engine, datasource_id=datasource_id, vault_cipher=cipher
    )
    return (token, None, token is not None)


async def execute_codegraph_index_job_async(
    *,
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | Path | None = None,
    engine: AsyncEngine | None = None,
    database_url: str | None = None,
    vault_cipher: PassthroughVaultCipher | None = None,
    embedding_port: EmbeddingPort | None = None,
    embedding_model_id: str | None = None,
    index_runner: Callable[[Path, str | None, str | None], tuple[str, int]] | None = None,
    git_runner: GitCommandRunner | None = None,
    sidecar_probe: SidecarProbe | None = None,
) -> CodegraphIndexExecutionResult:
    """Async execution of Git doc/AST + GitNexus code graph indexing or purge."""
    ctx = bind_trace_context(trace_id)
    resolved_root = (
        Path(storage_root)
        if storage_root is not None
        else Path(os.getenv("GITNEXUS_STORAGE_ROOT", "/tmp/gitnexus_storage"))
    )
    owned_engine: AsyncEngine | None = None
    eff_engine = engine
    if eff_engine is None and database_url is not None:
        owned_engine = create_async_engine(database_url, echo=False)
        eff_engine = owned_engine

    if eff_engine is None:
        purged = purge_confined_graph_dir(resolved_root, workspace_id, datasource_id)
        return CodegraphIndexExecutionResult(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            status="DISABLED",
            head_sha=None,
            purged=purged,
            trace_id=ctx.trace_id,
        )

    owned_http_client: httpx.AsyncClient | None = None
    try:
        cipher = resolve_worker_vault_cipher(vault_cipher)
        ds_ctx = await get_datasource_webhook_context_from_postgres18(
            eff_engine, datasource_id=datasource_id
        )
        if ds_ctx is not None and ds_ctx.workspace_id != workspace_id:
            logger.warning(
                "Tenant isolation mismatch in codegraph_indexer: ds=%s ws=%s expected=%s",
                datasource_id,
                workspace_id,
                ds_ctx.workspace_id,
            )
            raise ValidationDomainError(detail_override="Datasource workspace_id mismatch.")

        if ds_ctx is None:
            purged = purge_confined_graph_dir(resolved_root, workspace_id, datasource_id)
            return CodegraphIndexExecutionResult(
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                status="DISABLED",
                head_sha=None,
                purged=purged,
                trace_id=ctx.trace_id,
            )

        purged = (
            purge_confined_graph_dir(resolved_root, workspace_id, datasource_id)
            if not ds_ctx.codegraph_enabled
            else False
        )
        repo_uri = (ds_ctx.datasource_uri or "").strip() or (
            ds_ctx.connector_base_url or ""
        ).strip()
        if not ds_ctx.codegraph_enabled and (ds_ctx.source_nature != "SOURCE_CODE" or not repo_uri):
            await update_datasource_freshness_state(
                eff_engine,
                datasource_id=datasource_id,
                codegraph_status="DISABLED",
                codegraph_head_sha=None,
                clear_codegraph_head_sha=True,
            )
            return CodegraphIndexExecutionResult(
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                status="DISABLED",
                head_sha=None,
                purged=purged,
                trace_id=ctx.trace_id,
            )

        secrets: list[str] = []
        try:
            parsed_uri = validate_and_normalize_repo_uri(ds_ctx, repo_uri)
            token, ssh_key, auth_ok = await _resolve_git_credentials(
                eff_engine,
                datasource_id=datasource_id,
                ds_ctx=ds_ctx,
                parsed_scheme=parsed_uri.scheme if parsed_uri is not None else None,
                cipher=cipher,
            )
            secrets = [s for s in (token, ssh_key) if s]
            if not auth_ok:
                return await record_auth_renewal_result_async(  # type: ignore[return-value]
                    eff_engine,
                    update_fn=update_datasource_freshness_state,
                    workspace_id=workspace_id,
                    datasource_id=datasource_id,
                    trace_id=ctx.trace_id,
                    purged=purged,
                    codegraph_enabled=ds_ctx.codegraph_enabled,
                    result_cls=CodegraphIndexExecutionResult,
                )

            (
                eff_emb_port,
                resolved_model_id,
                owned_http_client,
            ) = await resolve_optional_embedding_port_async(
                eff_engine,
                cipher=cipher,
                embedding_port=embedding_port,
                embedding_model_id=embedding_model_id,
                secrets=secrets,
            )
            checkout_root = (
                resolve_confined_graph_dir(resolved_root, workspace_id, datasource_id)
                if ds_ctx.codegraph_enabled
                else None
            )
            head_sha = await checkout_and_index_git_repo_async(
                engine=eff_engine,
                ds_ctx=ds_ctx,
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                repo_uri=repo_uri,
                checkout_root=checkout_root,
                token=token,
                ssh_key=ssh_key,
                embedding_port=eff_emb_port,
                embedding_model_id=resolved_model_id,
                secrets=secrets,
                index_runner=index_runner,
                git_runner=git_runner,
            )
            return await finalize_codegraph_success_async(  # type: ignore[return-value]
                eff_engine,
                update_fn=update_datasource_freshness_state,
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                trace_id=ctx.trace_id,
                head_sha=head_sha,
                purged=purged,
                codegraph_enabled=ds_ctx.codegraph_enabled,
                index_runner_injected=index_runner is not None,
                sidecar_probe=sidecar_probe,
                result_cls=CodegraphIndexExecutionResult,
            )
        except GitTransportAuthError as exc:
            logger.warning(
                "Git authentication rejected during codegraph indexing: %s",
                _scrub_secrets(str(exc), secrets),
            )
            return await record_auth_renewal_result_async(  # type: ignore[return-value]
                eff_engine,
                update_fn=update_datasource_freshness_state,
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                trace_id=ctx.trace_id,
                purged=purged,
                codegraph_enabled=ds_ctx.codegraph_enabled,
                result_cls=CodegraphIndexExecutionResult,
            )
        except Exception as exc:
            logger.error(
                "Failed during GitNexus index runner execution: %s",
                _scrub_secrets(str(exc), secrets),
            )
            cg_err = "ERROR" if ds_ctx.codegraph_enabled else "DISABLED"
            await update_datasource_freshness_state(
                eff_engine,
                datasource_id=datasource_id,
                freshness_status="SYNC_ERROR",
                codegraph_status=cg_err,
                clear_codegraph_head_sha=not ds_ctx.codegraph_enabled,
            )
            raise
    finally:
        try:
            if owned_http_client is not None:
                await owned_http_client.aclose()
        finally:
            if owned_engine is not None:
                await owned_engine.dispose()


def execute_codegraph_index_job(
    *,
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | Path | None = None,
    engine: AsyncEngine | None = None,
    database_url: str | None = None,
    vault_cipher: PassthroughVaultCipher | None = None,
    embedding_port: EmbeddingPort | None = None,
    embedding_model_id: str | None = None,
    index_runner: Callable[[Path, str | None, str | None], tuple[str, int]] | None = None,
    git_runner: GitCommandRunner | None = None,
    sidecar_probe: SidecarProbe | None = None,
) -> CodegraphIndexExecutionResult:
    """Synchronous facade running the async indexing job."""
    return asyncio.run(
        execute_codegraph_index_job_async(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            trace_id=trace_id,
            storage_root=storage_root,
            engine=engine,
            database_url=database_url,
            vault_cipher=vault_cipher,
            embedding_port=embedding_port,
            embedding_model_id=embedding_model_id,
            index_runner=index_runner,
            git_runner=git_runner,
            sidecar_probe=sidecar_probe,
        )
    )


@dramatiq.actor(queue_name="indexing", actor_name="codegraph_indexer", max_retries=3)
def codegraph_indexer_actor(
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | None = None,
) -> None:
    """Idempotent Dramatiq actor for background Git doc/AST and GitNexus graph indexing."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    try:
        execute_codegraph_index_job(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            trace_id=trace_id,
            storage_root=storage_root,
            database_url=resolve_database_url(),
        )
    except (UnsafeConnectorEndpointUrlError, ValidationDomainError) as exc:
        logger.error("Deterministic validation failure in codegraph_indexer_actor: %s", exc)
    except GitTransportError as exc:
        if exc.status_code == "NOT_FOUND":
            logger.error("Deterministic repository not found in codegraph_indexer_actor: %s", exc)
            return
        raise

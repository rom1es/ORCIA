"""Idempotent Dramatiq actor `codegraph_indexer` for GitNexus graph maintenance (`Story 18.2`).

Conventions (AGENTS.md, ARCHITECTURE-SPINE.md):
- Safe path confinement under `storage_root` (anti-path-traversal ValueError on `..` or escaping).
- Immediate disk directory purge when `codegraph_enabled=False`.
- Anti-SSRF URL validation before connector access.
- Zero silent `except Exception:` without structured warning/error logging (Rule 4).
"""

from __future__ import annotations

import asyncio
import os
import re
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import dramatiq
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_connectors.git_probe import GitCommandRunner, _scrub_secrets
from orcia_connectors.git_transport import (
    GitTransportAuthError,
    GitTransportError,
    sync_git_repository_shallow,
)
from orcia_core.bootstrap._internal.sql_datasource_freshness import (
    DatasourceWebhookContext,
    get_datasource_webhook_context_from_postgres18,
    resolve_codegraph_indexer_token,
    resolve_codegraph_ssh_private_key,
    update_datasource_freshness_state,
)
from orcia_core.observability.logging import (
    bind_trace_context,
    ensure_logging_configured,
    get_logger,
)
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors_crypto import (
    NormalizedGitUri,
    normalize_and_validate_git_uri,
    validate_probe_target_matches_bound_uri,
    validate_safe_connector_base_url,
)
from orcia_core.permissions.errors import (
    UnsafeConnectorEndpointUrlError,
    ValidationDomainError,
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


def resolve_confined_graph_dir(
    storage_root: str | Path,
    workspace_id: str,
    datasource_id: str,
) -> Path:
    """Safely resolve confined directory `${storage_root}/${workspace_id}/${datasource_id}`.

    Raises:
        ValueError: if path components contain dangerous characters or escape `storage_root`.
    """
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
    """Purge graph directory when codegraph is disabled or removed.

    Returns:
        True if directory existed and was deleted, False otherwise.
    """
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
    vault_cipher: PassthroughVaultCipher | None = None,
    index_runner: Callable[[Path, str | None, str | None], tuple[str, int]] | None = None,
    git_runner: GitCommandRunner | None = None,
) -> CodegraphIndexExecutionResult:
    """Async execution of GitNexus code graph indexing or purge."""
    ctx = bind_trace_context(trace_id)
    resolved_root = (
        Path(storage_root)
        if storage_root is not None
        else Path(os.getenv("GITNEXUS_STORAGE_ROOT", "/tmp/gitnexus_storage"))
    )
    cipher = vault_cipher or PassthroughVaultCipher(b"0" * 32)

    # If no database engine provided, perform directory confinement / purge logic directly
    if engine is None:
        purged = purge_confined_graph_dir(resolved_root, workspace_id, datasource_id)
        return CodegraphIndexExecutionResult(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            status="DISABLED",
            head_sha=None,
            purged=purged,
            trace_id=ctx.trace_id,
        )

    ds_ctx = await get_datasource_webhook_context_from_postgres18(
        engine, datasource_id=datasource_id
    )
    if ds_ctx is not None and ds_ctx.workspace_id != workspace_id:
        logger.warning(
            "Tenant isolation mismatch in codegraph_indexer: ds=%s ws=%s expected=%s",
            datasource_id,
            workspace_id,
            ds_ctx.workspace_id,
        )
        raise ValidationDomainError(detail_override="Datasource workspace_id mismatch.")

    if ds_ctx is None or not ds_ctx.codegraph_enabled:
        purged = purge_confined_graph_dir(resolved_root, workspace_id, datasource_id)
        if ds_ctx is not None:
            await update_datasource_freshness_state(
                engine,
                datasource_id=datasource_id,
                codegraph_status="DISABLED",
                codegraph_head_sha=None,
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
        # Validate connector & datasource URIs against SSRF / host-drift before creds or disk ops
        if ds_ctx.connector_base_url:
            validate_safe_connector_base_url(ds_ctx.connector_base_url)
        repo_uri = (ds_ctx.datasource_uri or "").strip() or (
            ds_ctx.connector_base_url or ""
        ).strip()
        parsed_uri: NormalizedGitUri | None
        if ds_ctx.connector_id and ds_ctx.connector_base_url and repo_uri:
            parsed_uri = validate_probe_target_matches_bound_uri(
                repo_uri, ds_ctx.connector_base_url
            )
        else:
            parsed_uri = normalize_and_validate_git_uri(repo_uri) if repo_uri else None

        token, ssh_key, auth_ok = await _resolve_git_credentials(
            engine,
            datasource_id=datasource_id,
            ds_ctx=ds_ctx,
            parsed_scheme=parsed_uri.scheme if parsed_uri is not None else None,
            cipher=cipher,
        )
        secrets = [s for s in (token, ssh_key) if s]
        if not auth_ok:
            await update_datasource_freshness_state(
                engine,
                datasource_id=datasource_id,
                freshness_status="SYNC_ERROR",
                codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED",
            )
            return CodegraphIndexExecutionResult(
                workspace_id=workspace_id,
                datasource_id=datasource_id,
                status="PAUSED_REFERENT_RENEWAL_REQUIRED",
                head_sha=None,
                purged=False,
                trace_id=ctx.trace_id,
            )

        confined_dir = resolve_confined_graph_dir(resolved_root, workspace_id, datasource_id)
        confined_dir.mkdir(parents=True, exist_ok=True)

        if index_runner is not None:
            head_sha, _count = index_runner(confined_dir, repo_uri or None, token)
        else:
            if not repo_uri:
                raise GitTransportError(
                    "No repository URI configured for codegraph indexing.",
                    status_code="UNREACHABLE",
                    remediation="Configure a Git repository URI on the datasource or connector.",
                    normalized_uri=None,
                )
            sync_res = await sync_git_repository_shallow(
                repo_uri,
                confined_dir,
                pat_token=token,
                ssh_private_key_pem=ssh_key,
                target_ref=ds_ctx.target_ref,
                runner=git_runner,
            )
            head_sha = sync_res.head_sha

        now = datetime.now(UTC)
        await update_datasource_freshness_state(
            engine,
            datasource_id=datasource_id,
            freshness_status="SYNCED",
            last_sync_at=now,
            codegraph_status="READY",
            codegraph_head_sha=head_sha,
            codegraph_last_indexed_at=now,
        )
        return CodegraphIndexExecutionResult(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            status="READY",
            head_sha=head_sha,
            purged=False,
            trace_id=ctx.trace_id,
        )
    except GitTransportAuthError as exc:
        logger.warning(
            "Git authentication rejected during codegraph indexing: %s",
            _scrub_secrets(str(exc), secrets),
        )
        await update_datasource_freshness_state(
            engine,
            datasource_id=datasource_id,
            freshness_status="SYNC_ERROR",
            codegraph_status="PAUSED_REFERENT_RENEWAL_REQUIRED",
        )
        return CodegraphIndexExecutionResult(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            status="PAUSED_REFERENT_RENEWAL_REQUIRED",
            head_sha=None,
            purged=False,
            trace_id=ctx.trace_id,
        )
    except Exception as exc:
        logger.error(
            "Failed during GitNexus index runner execution: %s",
            _scrub_secrets(str(exc), secrets),
        )
        await update_datasource_freshness_state(
            engine,
            datasource_id=datasource_id,
            freshness_status="SYNC_ERROR",
            codegraph_status="ERROR",
        )
        raise


def execute_codegraph_index_job(
    *,
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | Path | None = None,
    engine: AsyncEngine | None = None,
    vault_cipher: PassthroughVaultCipher | None = None,
    index_runner: Callable[[Path, str | None, str | None], tuple[str, int]] | None = None,
    git_runner: GitCommandRunner | None = None,
) -> CodegraphIndexExecutionResult:
    """Synchronous facade running the async indexing job."""
    return asyncio.run(
        execute_codegraph_index_job_async(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            trace_id=trace_id,
            storage_root=storage_root,
            engine=engine,
            vault_cipher=vault_cipher,
            index_runner=index_runner,
            git_runner=git_runner,
        )
    )


@dramatiq.actor(queue_name="indexing", actor_name="codegraph_indexer", max_retries=3)
def codegraph_indexer_actor(
    workspace_id: str,
    datasource_id: str,
    trace_id: str,
    storage_root: str | None = None,
) -> None:
    """Idempotent Dramatiq actor for background GitNexus graph maintenance."""
    ensure_logging_configured(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))
    try:
        execute_codegraph_index_job(
            workspace_id=workspace_id,
            datasource_id=datasource_id,
            trace_id=trace_id,
            storage_root=storage_root,
        )
    except (UnsafeConnectorEndpointUrlError, ValidationDomainError) as exc:
        logger.error("Deterministic validation failure in codegraph_indexer_actor: %s", exc)
    except GitTransportError as exc:
        if exc.status_code == "NOT_FOUND":
            logger.error("Deterministic repository not found in codegraph_indexer_actor: %s", exc)
            return
        raise

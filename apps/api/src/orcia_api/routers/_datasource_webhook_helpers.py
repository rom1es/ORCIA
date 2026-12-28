"""Fail-closed HMAC-SHA256 verification helper for `datasource_webhooks.py` (`ACTION_ITEM-32.1`)."""

from __future__ import annotations

import os
import re
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import UUID

from fastapi import Request

from orcia_core.observability.logging import get_logger
from orcia_core.permissions.crypto import PassthroughVaultCipher
from orcia_core.permissions.enterprise_connectors_crypto import (
    extract_url_host,
    unpack_encrypted_secret,
)
from orcia_core.permissions.errors import WebhookSignatureInvalidError
from orcia_core.permissions.webhook_security import verify_webhook_hmac_sha256

logger = get_logger("orcia.api.datasource_webhooks")
_SHA256_HEADER_RE = re.compile(r"^(?:sha256=)?[0-9a-fA-F]{64}$", re.IGNORECASE)


async def verify_workspace_datasource_webhook(
    request: Request,
    *,
    engine: Any,
    datasource_id: str,
    raw_body: bytes,
    signature_header: str | None,
    fetch_context: Callable[..., Awaitable[Any]],
) -> Any:
    """Validate HMAC header format, UUID, and constant-time signature without a 404 oracle."""
    path = str(request.url.path)
    clean_sig = (signature_header or "").strip()
    if not clean_sig or not _SHA256_HEADER_RE.match(clean_sig):
        raise WebhookSignatureInvalidError(instance=path)
    try:
        UUID(datasource_id)
    except (ValueError, TypeError, AttributeError) as err:
        raise WebhookSignatureInvalidError(instance=path) from err

    ctx = await fetch_context(engine, datasource_id=datasource_id)
    if ctx is None:
        raise WebhookSignatureInvalidError(instance=path)

    auth_svc = getattr(request.app.state, "auth_service", None)
    cipher = getattr(auth_svc, "vault_cipher", None) or getattr(
        request.app.state, "vault_cipher", None
    )
    if cipher is None:
        master_key = os.environ.get("ORCIA_PASSTHROUGH_MASTER_KEY", "").strip()
        if master_key:
            cipher = PassthroughVaultCipher(master_key)

    webhook_secret: str | None = None
    if ctx.webhook_secret_encrypted:
        if cipher is None:
            raise WebhookSignatureInvalidError(instance=path)
        try:
            webhook_secret = unpack_encrypted_secret(
                cipher,
                owner_id=ctx.connector_id or ctx.datasource_id,
                packed=ctx.webhook_secret_encrypted,
                scheme=ctx.connector_scheme or "git",
                host=extract_url_host(ctx.connector_base_url or ""),
            )
        except Exception as exc:
            logger.warning("Failed to decrypt webhook secret: %s", exc)
            raise WebhookSignatureInvalidError(instance=path) from exc
        if not webhook_secret:
            raise WebhookSignatureInvalidError(instance=path)
    else:
        webhook_secret = os.environ.get("ORCIA_DEFAULT_WEBHOOK_SECRET", "").strip() or None

    if not webhook_secret or not verify_webhook_hmac_sha256(raw_body, webhook_secret, clean_sig):
        raise WebhookSignatureInvalidError(instance=path)
    return ctx

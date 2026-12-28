"""HMAC-SHA256 verification and DTO serialization helpers for `jira_and_mcp.py`."""

from __future__ import annotations

import os

from fastapi import Request

from orcia_api.schemas.jira_and_mcp import StagedJiraActionItemSchema
from orcia_connectors.jira_actions import StagedJiraActionItem
from orcia_core.permissions.errors import WebhookSignatureInvalidError
from orcia_core.permissions.webhook_security import verify_webhook_hmac_sha256


def authorize_jira_webhook_request(
    request: Request,
    raw_body: bytes,
    *,
    x_orcia_webhook_signature: str | None,
    x_hub_signature_256: str | None,
) -> None:
    """Verify fail-closed HMAC-SHA256 signature on `POST /api/v1/webhooks/jira/issue-updated`."""
    sig_hdr = (x_orcia_webhook_signature or x_hub_signature_256 or "").strip()
    secret = (
        os.environ.get("ORCIA_JIRA_WEBHOOK_SECRET", "").strip()
        or os.environ.get("ORCIA_DEFAULT_WEBHOOK_SECRET", "").strip()
    )
    if not secret or not sig_hdr or not verify_webhook_hmac_sha256(raw_body, secret, sig_hdr):
        raise WebhookSignatureInvalidError(instance=str(request.url.path))


def serialize_staged_jira_action(item: StagedJiraActionItem) -> StagedJiraActionItemSchema:
    """Serialize `StagedJiraActionItem` into OpenAPI response DTO."""
    return StagedJiraActionItemSchema(
        staged_action_id=item.staged_action_id,
        workspace_id=item.workspace_id,
        run_id=item.run_id,
        step_execution_id=item.step_execution_id,
        project_alias=item.project_alias,
        project_key=item.project_key,
        action_type=item.action_type,
        issue_key=item.issue_key,
        summary=item.summary,
        target_transition=item.target_transition,
        fields_payload=item.fields_payload,
        status=item.status,
        idempotency_key=item.idempotency_key,
        provenance_run_lock_uri=item.provenance_run_lock_uri,
        provenance_run_lock_sha256=item.provenance_run_lock_sha256,
        executed_issue_key=item.executed_issue_key,
        replayed_from_cache=item.replayed_from_cache,
    )

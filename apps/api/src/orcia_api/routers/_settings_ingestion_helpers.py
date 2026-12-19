"""Guarded document ingestion & settings helpers from `settings_and_studio.py` (`<= 300` L)."""

from __future__ import annotations

from fastapi import Request, Response

from orcia_api.routers._route_security_guards import enforce_workspace_write_access
from orcia_api.routers._settings_helpers import to_setting_response
from orcia_api.routers.auth import resolve_request_user
from orcia_api.routers.ontology_rag_helpers import persist_ingested_document_pg
from orcia_api.schemas.settings_and_studio import (
    DocumentIngestionRequest,
    DocumentIngestionResponse,
    PatchPlatformSettingRequest,
    PlatformSettingResponse,
)
from orcia_core.audit_finops import SqlAuditLedgerService, map_domain_event_to_ledger_entry
from orcia_core.kernel.events import SettingsChanged
from orcia_core.permissions import (
    AuthAndOrganizationService,
    PlatformSettingsService,
    SecretInputSpec,
)
from orcia_core.permissions.errors import AuthenticationRequiredError
from orcia_core.rag import ConnectorHubAndIngestionService


async def execute_patch_platform_setting(
    payload: PatchPlatformSettingRequest,
    request: Request,
    response: Response,
    *,
    auth: AuthAndOrganizationService,
    settings_svc: PlatformSettingsService,
    audit_svc: SqlAuditLedgerService,
    if_match: str | None,
) -> PlatformSettingResponse:
    """Mutate a versioned platform setting with `If-Match` and audit ledger recording."""
    actor = resolve_request_user(request, persona_key=payload.actor_persona)
    sec_in = (
        SecretInputSpec(
            action=payload.secret_input.action,
            plaintext_value=payload.secret_input.plaintext_value,
        )
        if payload.secret_input is not None
        else None
    )
    updated = settings_svc.patch_setting(
        actor,
        scope_level=payload.scope_level,
        scope_id=payload.scope_id,
        category=payload.category,
        key=payload.key,
        value_jsonb=payload.value_jsonb,
        if_match=if_match,
        secret_input=sec_in,
        instance=str(request.url.path),
    )
    response.headers["ETag"] = updated.etag
    if settings_svc._outbox_events:
        last_evt = settings_svc._outbox_events[-1]
        if isinstance(last_evt, SettingsChanged):
            entry = map_domain_event_to_ledger_entry(last_evt)
            await audit_svc.record_entry(entry)
    return to_setting_response(updated)


async def execute_guarded_document_ingestion(
    payload: DocumentIngestionRequest,
    request: Request,
    hub_svc: ConnectorHubAndIngestionService,
) -> DocumentIngestionResponse:
    """Enforce strict Bearer-only auth (zero actor_persona fallback), write guard, and ingest."""
    if not (request.headers.get("Authorization") or "").strip():
        raise AuthenticationRequiredError(instance=str(request.url.path))
    actor = resolve_request_user(request)
    await enforce_workspace_write_access(request, actor, payload.workspace_id)
    rep = hub_svc.ingest_document_with_guardrails(
        actor,
        workspace_id=payload.workspace_id,
        uri=payload.uri,
        title=payload.title,
        raw_extracted_text=payload.raw_extracted_text,
        classification=payload.classification,
        pii_decision=payload.pii_decision,
        instance=str(request.url.path),
    )
    if rep.status == "INDEXED":
        await persist_ingested_document_pg(
            request,
            document_id=rep.document_id,
            workspace_id=rep.workspace_id,
            datasource_id=None,
            datasource_alias=rep.title,
            uri=rep.uri,
            title=rep.title,
            content_text=payload.raw_extracted_text,
        )
    return DocumentIngestionResponse(
        document_id=rep.document_id,
        workspace_id=rep.workspace_id,
        uri=rep.uri,
        title=rep.title,
        classification=rep.classification,
        status=rep.status,
        extracted_char_count=rep.extracted_char_count,
        pii_detected=rep.pii_detected,
        pii_categories=list(rep.pii_categories),
        arbitration_options=list(rep.arbitration_options),
        pseudonymized=rep.pseudonymized,
        audit_derogation_recorded=rep.audit_derogation_recorded,
        indexed_chunk_id=rep.indexed_chunk_id,
    )

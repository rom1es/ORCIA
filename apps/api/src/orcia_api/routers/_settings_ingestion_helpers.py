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
from orcia_core.audit_finops import (
    SqlAuditLedgerService,
    map_domain_event_to_ledger_entry,
)
from orcia_core.kernel.events import SettingsChanged
from orcia_core.kernel.ids import new_uuid7_str
from orcia_core.observability.logging import get_current_trace_id
from orcia_core.permissions import (
    AuthAndOrganizationService,
    PlatformSettingsService,
    SecretInputSpec,
    extract_approved_digests,
    extract_execute_approved_digests,
    is_tier2_allowlist_key,
)
from orcia_core.permissions.errors import AuthenticationRequiredError
from orcia_core.ports.finops_telemetry import FinopsCostLedgerEntry
from orcia_core.rag import ConnectorHubAndIngestionService


async def _record_tier2_allowlist_audit_diff(
    audit_svc: SqlAuditLedgerService,
    *,
    actor_id: str,
    actor_email: str | None,
    prev_approved: frozenset[str],
    next_approved: frozenset[str],
    prev_exec: frozenset[str],
    next_exec: frozenset[str],
) -> None:
    trace_id = get_current_trace_id() or new_uuid7_str()
    added = sorted(next_approved - prev_approved)
    removed = sorted(prev_approved - next_approved)
    added_exec = sorted(next_exec - prev_exec)
    removed_exec = sorted(prev_exec - next_exec)
    if added or added_exec:
        await audit_svc.record_entry(
            FinopsCostLedgerEntry(
                id=new_uuid7_str(),
                source_event_id=new_uuid7_str(),
                scope_path="GLOBAL:global",
                actor_type="HUMAN",
                actor_id=actor_id,
                actor_email=actor_email,
                event_type="PLUGIN_TIER2_APPROVED",
                summary=f"Approved {len(added)} Tier 2 plugin digest(s)",
                trace_id=trace_id,
                metadata={
                    "added_digests": added,
                    "added_execute_digests": added_exec,
                    "approved_digests": sorted(next_approved),
                },
            )
        )
    if removed or removed_exec:
        await audit_svc.record_entry(
            FinopsCostLedgerEntry(
                id=new_uuid7_str(),
                source_event_id=new_uuid7_str(),
                scope_path="GLOBAL:global",
                actor_type="HUMAN",
                actor_id=actor_id,
                actor_email=actor_email,
                event_type="PLUGIN_TIER2_REVOKED",
                summary=f"Revoked {len(removed)} Tier 2 plugin digest(s)",
                trace_id=trace_id,
                metadata={
                    "revoked_digests": removed,
                    "revoked_execute_digests": removed_exec,
                    "approved_digests": sorted(next_approved),
                },
            )
        )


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
    is_allowlist = is_tier2_allowlist_key(
        payload.scope_level, payload.scope_id, payload.category, payload.key
    )
    prev_approved = settings_svc.get_tier2_approved_digests() if is_allowlist else frozenset()
    prev_exec = settings_svc.get_tier2_execute_approved_digests() if is_allowlist else frozenset()
    effective_value = dict(payload.value_jsonb)
    if is_allowlist:
        existing_rec = settings_svc.ensure_tier2_plugin_allowlist_setting()
        if "execute_approved_digests" not in effective_value:
            effective_value["execute_approved_digests"] = sorted(prev_exec)
        if (
            "pinned_mcp_apps" not in effective_value
            and isinstance(existing_rec.value_jsonb, dict)
            and "pinned_mcp_apps" in existing_rec.value_jsonb
        ):
            effective_value["pinned_mcp_apps"] = existing_rec.value_jsonb["pinned_mcp_apps"]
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
        value_jsonb=effective_value,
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
    if is_allowlist:
        await _record_tier2_allowlist_audit_diff(
            audit_svc,
            actor_id=str(actor.id),
            actor_email=actor.email,
            prev_approved=prev_approved,
            next_approved=extract_approved_digests(updated.value_jsonb),
            prev_exec=prev_exec,
            next_exec=extract_execute_approved_digests(updated.value_jsonb),
        )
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

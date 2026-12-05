"""Parent FK resolution helpers for `SqlGateEvaluationRepository` (`0017`, `0018`, `REM-11`)."""

from __future__ import annotations

import hashlib
from uuid import UUID, uuid5

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncConnection

from orcia_kernel.errors import ResourceNotFoundError, ScopeAccessDeniedError
from orcia_kernel.ids import new_uuid7_str

_GATE_NS = UUID("0195f000-0000-7000-8000-00000000e000")


def _parse_strict_uuid(raw_id: str | None, field_name: str) -> UUID:
    if not raw_id or not raw_id.strip():
        raise ResourceNotFoundError(detail_override=f"Missing or invalid UUID for '{field_name}'.")
    try:
        return UUID(raw_id.strip())
    except (ValueError, TypeError, AttributeError) as err:
        raise ResourceNotFoundError(
            detail_override=f"Invalid UUID format for '{field_name}': {raw_id!r}."
        ) from err


def coerce_gate_uuid(raw_id: str | None) -> UUID:
    """Convert any identifier string into a valid UUID (deterministic UUIDv5 fallback)."""
    if raw_id is None or not raw_id.strip():
        return UUID(new_uuid7_str())
    cleaned = raw_id.strip()
    try:
        return UUID(cleaned)
    except ValueError:
        return uuid5(_GATE_NS, cleaned)


async def resolve_gate_user_id(conn: AsyncConnection, user_id: str | None) -> str | None:
    """Resolve `users.id` in PG18 if present; else return `None`."""
    if not user_id or not user_id.strip():
        return None
    row = (
        await conn.execute(
            sa.text(
                "SELECT id::text FROM users "
                "WHERE id::text = :uid OR lower(email) = lower(:uid) LIMIT 1"
            ),
            {"uid": user_id.strip()},
        )
    ).first()
    return str(row[0]) if row is not None else None


async def resolve_existing_gate_parents(
    conn: AsyncConnection,
    *,
    workspace_id: str,
    run_id: str,
    step_execution_id: str,
) -> tuple[str, str, str]:
    """Fail-closed lookup of existing `workspaces`, `workflow_runs`, and `step_executions`."""
    cleaned_ws = (workspace_id or "").strip()
    if not cleaned_ws:
        raise ResourceNotFoundError(detail_override="Missing workspace_id for gate persistence.")
    try:
        parsed_ws = UUID(cleaned_ws)
    except (ValueError, TypeError, AttributeError):
        ws_row = (
            await conn.execute(
                sa.text("SELECT id FROM workspaces WHERE slug = :raw LIMIT 1"),
                {"raw": cleaned_ws},
            )
        ).first()
    else:
        ws_row = (
            await conn.execute(
                sa.text("SELECT id FROM workspaces WHERE id = CAST(:ws AS uuid) LIMIT 1"),
                {"ws": str(parsed_ws)},
            )
        ).first()
    if ws_row is None:
        raise ResourceNotFoundError(detail_override=f"Workspace '{cleaned_ws}' not found.")
    ws_uuid = UUID(str(ws_row[0]))

    run_uuid = _parse_strict_uuid(run_id, "run_id")
    step_uuid = _parse_strict_uuid(step_execution_id, "step_execution_id")

    run_row = (
        await conn.execute(
            sa.text(
                "SELECT workspace_id FROM workflow_runs WHERE id = CAST(:run_id AS uuid) LIMIT 1"
            ),
            {"run_id": str(run_uuid)},
        )
    ).first()
    if run_row is None:
        raise ResourceNotFoundError(detail_override=f"Workflow run '{run_uuid}' not found.")
    if UUID(str(run_row[0])) != ws_uuid:
        raise ScopeAccessDeniedError(
            detail_override=f"Workflow run '{run_uuid}' does not belong to workspace '{ws_uuid}'."
        )

    step_row = (
        await conn.execute(
            sa.text("SELECT run_id FROM step_executions WHERE id = CAST(:step_id AS uuid) LIMIT 1"),
            {"step_id": str(step_uuid)},
        )
    ).first()
    if step_row is None or UUID(str(step_row[0])) != run_uuid:
        raise ResourceNotFoundError(
            detail_override=(
                f"Step execution '{step_uuid}' not found for workflow run '{run_uuid}'."
            )
        )
    return str(ws_uuid), str(run_uuid), str(step_uuid)


async def ensure_chunk_anchor_signature(
    conn: AsyncConnection,
    *,
    signature_id: str | None,
    workspace_id: str,
    run_id: str,
    step_execution_id: str,
    step_key: str,
    chunk_key: str,
    content_markdown: str,
    content_sha256: str | None,
    reviewer_user_id: str | None,
) -> str | None:
    """Resolve or persist a `human_anchor_signatures` row when co-editing a >=30-char chunk."""
    if not signature_id:
        return None
    sig_uuid = coerce_gate_uuid(signature_id)
    existing = (
        await conn.execute(
            sa.text(
                "SELECT id::text FROM human_anchor_signatures WHERE id = CAST(:id AS uuid) LIMIT 1"
            ),
            {"id": str(sig_uuid)},
        )
    ).scalar_one_or_none()
    if existing is not None:
        return str(existing)

    cleaned = content_markdown.strip()
    if len(cleaned) < 30:
        return None
    resolved_uid = await resolve_gate_user_id(conn, reviewer_user_id)
    if resolved_uid is None:
        resolved_uid = (
            await conn.execute(
                sa.text("SELECT id::text FROM users ORDER BY created_at ASC LIMIT 1")
            )
        ).scalar_one_or_none()
    if resolved_uid is None:
        return None

    sha = (content_sha256 or hashlib.sha256(cleaned.encode("utf-8")).hexdigest())[:64]
    sig_hash = hashlib.sha256(f"{resolved_uid}:{sha}".encode()).hexdigest()
    sig_key = f"chunk-{run_id[-6:]}-{chunk_key}-{str(sig_uuid)[-6:]}"[:160]
    await conn.execute(
        sa.text(
            """
            INSERT INTO human_anchor_signatures (
                id, signature_key, workspace_id, run_id, step_execution_id,
                step_key, section_key, content_text, content_sha256,
                char_length, authored_by_user_id, author_display_name, signature_hash
            ) VALUES (
                CAST(:id AS uuid), :signature_key, CAST(:workspace_id AS uuid),
                CAST(:run_id AS uuid), CAST(:step_execution_id AS uuid),
                :step_key, :section_key, :content_text, :content_sha256,
                :char_length, CAST(:authored_by_user_id AS uuid),
                'Reviewer', :signature_hash
            )
            ON CONFLICT (signature_key) DO NOTHING;
            """
        ),
        {
            "id": str(sig_uuid),
            "signature_key": sig_key,
            "workspace_id": workspace_id,
            "run_id": run_id,
            "step_execution_id": step_execution_id,
            "step_key": step_key[:128],
            "section_key": chunk_key[:128],
            "content_text": cleaned,
            "content_sha256": sha,
            "char_length": len(cleaned),
            "authored_by_user_id": resolved_uid,
            "signature_hash": sig_hash,
        },
    )
    verified = (
        await conn.execute(
            sa.text(
                "SELECT id::text FROM human_anchor_signatures WHERE id = CAST(:id AS uuid) LIMIT 1"
            ),
            {"id": str(sig_uuid)},
        )
    ).scalar_one_or_none()
    return str(verified) if verified is not None else None

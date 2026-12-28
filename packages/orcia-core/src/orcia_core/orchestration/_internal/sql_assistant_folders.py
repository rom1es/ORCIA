"""PG18 repository for `assistant_folders`, `assistant_threads` & `assistant_folder_shares`."""

from __future__ import annotations

import contextlib
import json
import weakref
from typing import Any

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine

from orcia_core.orchestration._assistant_folders_models import (
    AssistantFolderRecord,
    AssistantThreadSummary,
    FolderShareGrant,
    FolderVisibilityMode,
)
from orcia_core.orchestration._internal._sql_assistant_folders_mutations import (
    configure_sharing_sql,
    create_thread_sql,
    get_thread_sql,
    update_thread_turn_sql,
)
from orcia_core.orchestration._internal._sql_assistant_folders_queries import (
    SQL_UPSERT_FOLDER,
    coerce_folder_uuid,
    fetch_workspace_folders_and_threads,
    find_or_provision_user_uuid,
    load_shares_for_folder,
    resolve_user_uuid,
    resolve_workspace_uuid,
    row_to_folder,
)
from orcia_core.orchestration.errors import ResourceNotFoundError, ScopeAccessDeniedError
from orcia_core.permissions.models import UserIdentity

_READY_ASSISTANT_FOLDER_ENGINES: weakref.WeakSet[Any] = weakref.WeakSet()


def clear_assistant_folders_readiness_caches() -> None:
    """Clear `assistant_folders` table-readiness WeakSet for test cache eviction."""
    _READY_ASSISTANT_FOLDER_ENGINES.clear()


class SqlAssistantFoldersRepository:
    """Async SQLAlchemy repository for `assistant_folders`, `assistant_threads`, and shares."""

    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine
        self._tables_ready_verified = False

    async def pg_tables_ready(self) -> bool:
        """Return `True` when `assistant_folders` exists in PG18 (cached per engine/repo)."""
        if self._tables_ready_verified:
            return True
        with contextlib.suppress(TypeError):
            if self._engine in _READY_ASSISTANT_FOLDER_ENGINES:
                self._tables_ready_verified = True
                return True
        async with self._engine.connect() as conn:
            reg = (
                await conn.execute(sa.text("SELECT to_regclass('public.assistant_folders')"))
            ).scalar()
        if reg is not None:
            self._tables_ready_verified = True
            with contextlib.suppress(TypeError):
                _READY_ASSISTANT_FOLDER_ENGINES.add(self._engine)
            return True
        return False

    async def upsert_folder(
        self, *, folder: AssistantFolderRecord, user: UserIdentity
    ) -> AssistantFolderRecord:
        """Create or update a folder in `assistant_folders` including attachment/tag metadata."""
        folder_uuid = coerce_folder_uuid(folder.folder_id)
        async with self._engine.begin() as conn:
            ws_uuid = await resolve_workspace_uuid(conn, folder.workspace_id, required=True)
            assert ws_uuid is not None
            is_owner_actor = folder.owner_user_id == user.id
            owner_uuid = await resolve_user_uuid(
                conn,
                user_id=folder.owner_user_id,
                email=user.email if is_owner_actor else "",
                user=user if is_owner_actor else None,
            )
            actor_uuid = await find_or_provision_user_uuid(conn, user=user)
            if actor_uuid is None:
                raise ScopeAccessDeniedError(detail_code="ERR_FOLDER_ACCESS_DENIED")
            row = (
                (
                    await conn.execute(
                        SQL_UPSERT_FOLDER,
                        {
                            "folder_id": str(folder_uuid),
                            "workspace_id": str(ws_uuid),
                            "owner_user_id": str(owner_uuid),
                            "actor_user_id": str(actor_uuid),
                            "title": folder.title,
                            "pinned_notes_markdown": folder.pinned_notes_markdown,
                            "visibility_mode": folder.visibility_mode,
                            "consolidated_summary": folder.consolidated_summary,
                            "has_restricted_sources": folder.has_restricted_sources,
                            "working_attachments_uris": json.dumps(
                                list(folder.working_attachments_uris), ensure_ascii=False
                            ),
                            "evidence_tags": list(folder.evidence_tags),
                        },
                    )
                )
                .mappings()
                .first()
            )
            if row is None:
                same_ws_exists = (
                    await conn.execute(
                        sa.text(
                            "SELECT 1 FROM assistant_folders "
                            "WHERE folder_id = CAST(:folder_id AS uuid) "
                            "AND workspace_id = CAST(:workspace_id AS uuid) LIMIT 1"
                        ),
                        {"folder_id": str(folder_uuid), "workspace_id": str(ws_uuid)},
                    )
                ).first()
                if same_ws_exists is not None:
                    raise ScopeAccessDeniedError(detail_code="ERR_FOLDER_ACCESS_DENIED")
                raise ResourceNotFoundError(
                    detail_override=f"Dossier introuvable : {folder.folder_id}"
                )
            shares = await load_shares_for_folder(conn, folder_uuid)
            return row_to_folder(row, shares)

    async def get_folder(
        self, *, workspace_id: str, folder_id: str
    ) -> AssistantFolderRecord | None:
        """Fetch a single folder by `(workspace_id, folder_id)` from PG18."""
        folder_uuid = coerce_folder_uuid(folder_id)
        async with self._engine.connect() as conn:
            ws_uuid = await resolve_workspace_uuid(conn, workspace_id, required=False)
            if ws_uuid is None:
                return None
            row = (
                (
                    await conn.execute(
                        sa.text(
                            "SELECT folder_id, workspace_id, owner_user_id, title, "
                            "pinned_notes_markdown, visibility_mode, consolidated_summary, "
                            "has_restricted_sources, working_attachments_uris, evidence_tags "
                            "FROM assistant_folders "
                            "WHERE folder_id = CAST(:folder_id AS uuid) "
                            "AND workspace_id = CAST(:workspace_id AS uuid) LIMIT 1"
                        ),
                        {"folder_id": str(folder_uuid), "workspace_id": str(ws_uuid)},
                    )
                )
                .mappings()
                .first()
            )
            if row is None:
                return None
            return row_to_folder(row, await load_shares_for_folder(conn, folder_uuid))

    async def create_thread(
        self, *, thread: AssistantThreadSummary, user: UserIdentity
    ) -> AssistantThreadSummary:
        """Insert or update a thread in `assistant_threads`."""
        return await create_thread_sql(self._engine, thread=thread, user=user)

    async def get_thread(
        self, *, workspace_id: str, thread_id: str
    ) -> AssistantThreadSummary | None:
        """Fetch a single thread by `(workspace_id, thread_id)` from PG18."""
        return await get_thread_sql(self._engine, workspace_id=workspace_id, thread_id=thread_id)

    async def update_thread_turn(
        self,
        *,
        thread_id: str,
        workspace_id: str,
        thread_summary: str,
        turn_count: int,
        author: UserIdentity,
        passthrough_identity: str,
    ) -> AssistantThreadSummary:
        """Persist updated summary, turn_count, and last author on `assistant_threads`."""
        return await update_thread_turn_sql(
            self._engine,
            thread_id=thread_id,
            workspace_id=workspace_id,
            thread_summary=thread_summary,
            turn_count=turn_count,
            author=author,
            passthrough_identity=passthrough_identity,
        )

    async def configure_sharing(
        self,
        *,
        workspace_id: str,
        folder_id: str,
        visibility_mode: FolderVisibilityMode,
        shares: tuple[FolderShareGrant, ...],
    ) -> AssistantFolderRecord:
        """Update `visibility_mode` and replace `assistant_folder_shares` in PG18."""
        return await configure_sharing_sql(
            self._engine,
            workspace_id=workspace_id,
            folder_id=folder_id,
            visibility_mode=visibility_mode,
            shares=shares,
        )

    async def list_workspace_folders_and_threads(
        self, *, workspace_id: str
    ) -> tuple[tuple[AssistantFolderRecord, ...], tuple[AssistantThreadSummary, ...]]:
        """List all folders (with shares) and threads for `workspace_id` from PG18."""
        async with self._engine.connect() as conn:
            ws_uuid = await resolve_workspace_uuid(conn, workspace_id, required=False)
            if ws_uuid is None:
                return (), ()
            return await fetch_workspace_folders_and_threads(conn, ws_uuid)


__all__ = ["SqlAssistantFoldersRepository", "clear_assistant_folders_readiness_caches"]

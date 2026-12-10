"""Shared PG18 seeding and SQL assertion helpers for `tests/integration/resilience/`."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.ext.asyncio import AsyncEngine
from tests.integration._shared_pg18_seeds_fixture import seed_org_workspace_admin

from orcia_core.orchestration._internal.sql_repository import SqlOrchestrationRepository
from orcia_core.orchestration._internal.uow import DbosSqlAlchemyUnitOfWork
from orcia_core.orchestration.models import WorkflowRunStatus
from orcia_kernel.ids import new_uuid7_str

TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736"


async def seed_resilience_run(
    async_url: str,
    engine: AsyncEngine,
    *,
    slug_suffix: str,
    status: WorkflowRunStatus = "INITIALIZED",
    trigger_idempotency_key: str | None = None,
) -> tuple[str, str, str]:
    """Seed org, workspace, admin, workflow definition, and workflow run on PG18."""
    seeded = await seed_org_workspace_admin(
        async_url,
        org_slug=f"ent-res-{slug_suffix}",
        workspace_slug=f"ws-res-{slug_suffix}",
        admin_email=f"admin-res-{slug_suffix}@orcia.test",
    )
    wf_def_id, run_id = new_uuid7_str(), new_uuid7_str()
    async with engine.begin() as conn:
        await conn.execute(
            sa.text(
                "INSERT INTO workflow_definitions (id, workspace_id, uri, version, sha256) "
                "VALUES (CAST(:id AS uuid), CAST(:ws AS uuid), :uri, '1.0.0', :sha)"
            ),
            {
                "id": wf_def_id,
                "ws": seeded.workspace_id,
                "uri": f"orcia://res/{slug_suffix}",
                "sha": "b" * 64,
            },
        )
    uow = DbosSqlAlchemyUnitOfWork.from_engine(engine)
    await SqlOrchestrationRepository(uow).upsert_workflow_run(
        run_id=run_id,
        run_key=f"run-res-{slug_suffix}-{run_id[-6:]}",
        workspace_id=seeded.workspace_id,
        workflow_def_id=wf_def_id,
        parent_run_id=None,
        parent_step_execution_id=None,
        root_run_id=run_id,
        nesting_depth=0,
        execution_regime="INTERACTIVE_COACHING",
        criticality="STANDARD",
        trigger_id=None,
        trigger_idempotency_key=trigger_idempotency_key,
        status=status,
        initiated_by_user_id=seeded.admin_user_id,
        execution_identity_mode="passthrough",
        budget_max_usd=10.0,
    )
    return seeded.workspace_id, seeded.admin_user_id, run_id


async def scalar_count(engine: AsyncEngine, sql_text: str, **params: object) -> int:
    """Return a single integer `COUNT(*)` query result from PG18."""
    async with engine.connect() as conn:
        return int((await conn.execute(sa.text(sql_text), params)).scalar_one())


async def group_counts(engine: AsyncEngine, sql_text: str, **params: object) -> dict[str, int]:
    """Return a `{key: count}` mapping from a grouped PG18 query."""
    async with engine.connect() as conn:
        rows = (await conn.execute(sa.text(sql_text), params)).all()
        return {str(row[0]): int(row[1]) for row in rows}


async def fetch_outbox_states(engine: AsyncEngine, run_id: str) -> list[tuple[str, int]]:
    """Return `(status, attempts)` rows for `run_id` from `domain_events_outbox`."""
    async with engine.connect() as conn:
        rows = (
            await conn.execute(
                sa.text(
                    "SELECT status, attempts FROM domain_events_outbox "
                    "WHERE run_id = CAST(:rid AS uuid)"
                ),
                {"rid": run_id},
            )
        ).all()
        return [(str(r[0]), int(r[1])) for r in rows]

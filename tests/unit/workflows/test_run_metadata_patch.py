"""Unit tests for `PATCH /api/v1/runs/{run_id}/metadata` (ADR §2.2, §4.2, Story S5.5)."""

from __future__ import annotations

import httpx
import pytest
from fastapi import FastAPI

from orcia_connectors.bounded_workflow_models import (
    ProcessLaunchMetadataSpec,
    ProcessLaunchMilestoneSpec,
)
from orcia_core.workflows import SqlWorkflowV2RunsStore


@pytest.mark.asyncio
async def test_patch_run_metadata_matrix_and_guards(
    seeded_test_app: FastAPI, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify happy path, partial merge, audit trail, 409/422/404/403 RFC 9457 matrix."""
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("ORCIA_DISABLE_PG_BOOTSTRAP_SYNC", "1")
    store = SqlWorkflowV2RunsStore(session_maker=None)
    workspaces = seeded_test_app.state.auth_service.evaluator.workspaces
    ws_id = workspaces[0].id
    initial_meta = ProcessLaunchMetadataSpec(
        instance_title="Initial Title",
        context="Initial context",
        target_end_date="2026-12-20",
        ticket_url="https://jira.example/ORCIA-100",
        step_milestones=[
            ProcessLaunchMilestoneSpec(node_id="s1", step_title="S1", due_date="2026-12-15")
        ],
    )
    for rid, st, meta_dump in (
        ("run-meta-active", "WAITING_SUBSTEP_HITL", initial_meta.model_dump()),
        ("run-meta-cancelled", "CANCELLED", initial_meta.model_dump()),
    ):
        await store.upsert_run(
            run_id=rid,
            workspace_id=ws_id,
            workflow_id="wf-01",
            workflow_slug="wf-01",
            workflow_title="WF 01",
            actor_slug="assistant",
            status=st,
            reflexive_execution_id=None,
            state_payload={
                "run_id": rid,
                "workflow_id": "wf-01",
                "workflow_slug": "wf-01",
                "workflow_version": "2.0.0",
                "execution_mode": "native_orcia",
                "status": st,
                "workspace_id": ws_id,
                "launch_metadata": meta_dump,
                "audit_trail": [],
            },
        )
    seeded_test_app.state.workflows_v2_runs_sql_store = store
    seeded_test_app.state.workflow_v2_runs_store = {}

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=seeded_test_app), base_url="http://testserver"
    ) as client:
        # 404 unknown run
        missing = await client.patch(
            "/api/v1/runs/run-does-not-exist/metadata",
            json={"instance_title": "Ghost"},
        )
        assert missing.status_code == 404
        assert missing.json()["error_code"] == "ERR_RUN_NOT_FOUND"

        # 403 read-only observer
        observer = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            headers={"X-Orcia-Access-Mode": "READ_ONLY_OBSERVER"},
            json={"instance_title": "Blocked"},
        )
        assert observer.status_code == 403
        assert observer.json()["error_code"] == "ERR_OBSERVER_MODE_READ_ONLY"

        # 409 cancelled run immutable
        cancelled = await client.patch(
            "/api/v1/runs/run-meta-cancelled/metadata",
            json={"instance_title": "Mutate cancelled"},
        )
        assert cancelled.status_code == 409
        assert cancelled.json()["error_code"] == "ERR_RUN_CANCELLED_IMMUTABLE"

        # 422 URL allowlist enforcement
        bad_url = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            json={"ticket_url": "javascript:alert(1)"},
        )
        assert bad_url.status_code == 422
        assert bad_url.json()["error_code"] == "ERR_INVALID_METADATA_URL"

        bad_doc_url = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            json={"documentation_url": "ftp://files.example/spec.pdf"},
        )
        assert bad_doc_url.status_code == 422
        assert bad_doc_url.json()["error_code"] == "ERR_INVALID_METADATA_URL"

        # 422 milestone after target_end_date (merged against existing milestone 2026-12-15)
        bad_target = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            json={"target_end_date": "2026-12-10"},
        )
        assert bad_target.status_code == 422
        assert bad_target.json()["error_code"] == "ERR_MILESTONE_AFTER_TARGET_DATE"

        # 422 explicit milestone exceeding target_end_date
        bad_ms = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            json={
                "target_end_date": "2026-12-20",
                "step_milestones": [{"node_id": "s1", "due_date": "2026-12-25"}],
            },
        )
        assert bad_ms.status_code == 422
        assert bad_ms.json()["error_code"] == "ERR_MILESTONE_AFTER_TARGET_DATE"

        # 200 happy path partial merge + audit trail recorded
        ok = await client.patch(
            "/api/v1/runs/run-meta-active/metadata",
            json={
                "instance_title": "Updated Title",
                "documentation_url": "https://docs.example/prd-v2",
            },
        )
        assert ok.status_code == 200
        run_json = ok.json()["run"]
        meta_json = run_json["launch_metadata"]
        assert meta_json["instance_title"] == "Updated Title"
        assert meta_json["context"] == "Initial context"
        assert meta_json["ticket_url"] == "https://jira.example/ORCIA-100"
        assert meta_json["documentation_url"] == "https://docs.example/prd-v2"
        assert meta_json["target_end_date"] == "2026-12-20"
        assert len(meta_json["step_milestones"]) == 1
        meta_audits = [a for a in run_json["audit_trail"] if a["event"] == "RUN_METADATA_UPDATED"]
        assert len(meta_audits) == 1
        assert meta_audits[0]["updated_fields"] == ["documentation_url", "instance_title"]

        # Verify persisted in store across fresh read
        reloaded = await client.get("/api/v1/runs/run-meta-active")
        assert reloaded.status_code == 200
        assert reloaded.json()["run"]["launch_metadata"]["instance_title"] == "Updated Title"

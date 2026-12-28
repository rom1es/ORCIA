"""Unit tests verifying hot foreign-key indexes inside the squashed initial schema baseline."""

from __future__ import annotations

import ast
import importlib
import importlib.util
from pathlib import Path
from typing import Any

import pytest

MIGRATION_PATH = Path("infra/migrations/versions/0001_initial_schema.py")
BASELINE_DIR = Path("infra/migrations/baseline")

EXPECTED_INDEXES: tuple[tuple[str, str], ...] = (
    (
        "idx_assistant_threads_workspace_created_at",
        "ON public.assistant_threads USING btree (workspace_id, created_at)",
    ),
    (
        "idx_domain_events_outbox_run_created_at",
        "ON public.domain_events_outbox USING btree (run_id, created_at)",
    ),
    (
        "idx_kb_chunks_workspace_document",
        "ON public.kb_chunks USING btree (workspace_id, document_id)",
    ),
    (
        "idx_kb_chunks_parent_chunk_id",
        "ON public.kb_chunks USING btree (parent_chunk_id)",
    ),
    (
        "idx_workflow_runs_parent_run_id",
        "ON public.workflow_runs USING btree (parent_run_id)",
    ),
    (
        "idx_workflow_runs_workflow_def_id",
        "ON public.workflow_runs USING btree (workflow_def_id)",
    ),
    (
        "idx_task_notifications_run_id",
        "ON public.task_notifications USING btree (run_id)",
    ),
    (
        "idx_blackboard_snapshots_step_execution_id",
        "ON public.blackboard_snapshots USING btree (step_execution_id)",
    ),
    (
        "idx_rag_reindex_pending_ingestions_job_id",
        "ON public.rag_reindexing_pending_ingestions USING btree (job_id)",
    ),
)


class _RecordingOp:
    """Minimal stand-in for `alembic.op` recording executed DDL statements."""

    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, statement: object) -> None:
        self.statements.append(str(statement))


def test_alembic_migration_0001_hot_fk_indexes_and_no_orm_imports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify baseline revision metadata, zero ORM imports, all 9 FK indexes, and teardown."""
    py_files = [MIGRATION_PATH, *sorted(BASELINE_DIR.glob("*.py"))]
    imported_roots: set[str] = set()
    for py_file in py_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_roots.add(node.module.split(".")[0])
    assert not any(name.startswith("orcia_") for name in imported_roots)

    spec = importlib.util.spec_from_file_location("mig_0001_initial", MIGRATION_PATH)
    assert spec is not None and spec.loader is not None
    mig_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mig_mod)

    baseline_pkg: Any = importlib.import_module("baseline")

    assert mig_mod.revision == "0001_initial_schema"
    assert mig_mod.down_revision is None
    assert mig_mod.branch_labels is None
    assert mig_mod.depends_on is None
    assert len(EXPECTED_INDEXES) == 9
    assert tuple(name for name, _ in EXPECTED_INDEXES) == baseline_pkg.HOT_FK_INDEX_NAMES

    recorder = _RecordingOp()
    monkeypatch.setattr(baseline_pkg, "op", recorder)
    mig_mod.upgrade()
    assert len(recorder.statements) == len(baseline_pkg.UPGRADE_STATEMENTS)

    normalized_upgrade = [" ".join(sql.split()) for sql in recorder.statements]
    for idx_name, idx_target in EXPECTED_INDEXES:
        expected_fragment = f"CREATE INDEX {idx_name} {idx_target}"
        assert any(expected_fragment in stmt for stmt in normalized_upgrade), expected_fragment

    down_recorder = _RecordingOp()
    monkeypatch.setattr(baseline_pkg, "op", down_recorder)
    mig_mod.downgrade()
    assert len(down_recorder.statements) == len(baseline_pkg.TEARDOWN_STATEMENTS)

    normalized_downgrade = "\n".join(" ".join(sql.split()) for sql in down_recorder.statements)
    assert "DROP TRIGGER IF EXISTS prevent_audit_ledger_mutation" in normalized_downgrade
    assert "DROP FUNCTION IF EXISTS public.prevent_audit_ledger_mutation()" in normalized_downgrade
    assert "DROP EXTENSION IF EXISTS vector;" in normalized_downgrade
    for table_name in (
        "assistant_threads",
        "domain_events_outbox",
        "kb_chunks",
        "workflow_runs",
        "task_notifications",
        "blackboard_snapshots",
        "rag_reindexing_pending_ingestions",
    ):
        assert f"DROP TABLE IF EXISTS public.{table_name} CASCADE;" in normalized_downgrade

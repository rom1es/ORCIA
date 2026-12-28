"""Unit tests for additive `WorkflowCanvasGraphSpec` on `WorkflowDefinitionV2` (S5.2)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from orcia_core.workflows.schemas_v2 import (
    GateExecutionStrategy,
    WorkflowCanvasEdgeSpec,
    WorkflowCanvasGraphSpec,
    WorkflowCanvasLoopSpec,
    WorkflowCanvasNodeSpec,
    WorkflowDefinitionV2,
    fork_workflow_as_draft,
)


def _base_workflow() -> WorkflowDefinitionV2:
    return WorkflowDefinitionV2(
        id="wf-canvas-test",
        slug="canvas-test",
        title="Canvas Test Workflow",
        pack_id="orcia-pack-sdlc",
    )


def test_legacy_workflow_defaults_canvas_graph_to_none() -> None:
    wf = _base_workflow()
    assert wf.canvas_graph is None


def test_canvas_graph_round_trips_all_six_brick_kinds_and_ports() -> None:
    nodes = [
        WorkflowCanvasNodeSpec(id="n1", kind="fixed_action", x=10.0, y=20.0),
        WorkflowCanvasNodeSpec(id="n2", kind="ai_action", x=220.0, y=20.0, source_sub_step_id="s1"),
        WorkflowCanvasNodeSpec(
            id="n3", kind="fixed_rule", x=420.0, y=20.0, source_control_id="dg1"
        ),
        WorkflowCanvasNodeSpec(id="n4", kind="ai_judge", x=620.0, y=20.0, source_control_id="pg1"),
        WorkflowCanvasNodeSpec(id="n5", kind="human_action", x=820.0, y=20.0, label="Sign-off"),
        WorkflowCanvasNodeSpec(id="n6", kind="trial_zone", x=220.0, y=180.0),
    ]
    edges = [
        WorkflowCanvasEdgeSpec(id="e1", source_id="n1", source_port="out", target_id="n2"),
        WorkflowCanvasEdgeSpec(id="e2", source_id="n2", source_port="error", target_id="n5"),
        WorkflowCanvasEdgeSpec(id="e3", source_id="n3", source_port="pass", target_id="n4"),
        WorkflowCanvasEdgeSpec(id="e4", source_id="n3", source_port="fail", target_id="n5"),
        WorkflowCanvasEdgeSpec(id="e5", source_id="n6", source_port="loop_valid", target_id="n5"),
        WorkflowCanvasEdgeSpec(id="e6", source_id="n6", source_port="loop_limit", target_id="n5"),
    ]
    loops = [
        WorkflowCanvasLoopSpec(
            id="loop-1",
            node_id="n6",
            max_attempts=4,
            strategy=GateExecutionStrategy.AGGREGATED_AUDIT,
            remember_previous_rejections=True,
            member_ids=["s1", "dg1", "pg1"],
        )
    ]
    wf = _base_workflow().model_copy(
        update={
            "canvas_graph": WorkflowCanvasGraphSpec(
                nodes=nodes,
                edges=edges,
                loop_containers=loops,
            )
        }
    )

    reloaded = WorkflowDefinitionV2.model_validate_json(wf.model_dump_json())
    assert reloaded.canvas_graph is not None
    assert reloaded.canvas_graph.schema_version == 1
    assert [n.kind for n in reloaded.canvas_graph.nodes] == [
        "fixed_action",
        "ai_action",
        "fixed_rule",
        "ai_judge",
        "human_action",
        "trial_zone",
    ]
    assert [e.source_port for e in reloaded.canvas_graph.edges] == [
        "out",
        "error",
        "pass",
        "fail",
        "loop_valid",
        "loop_limit",
    ]
    assert reloaded.canvas_graph.loop_containers[0].max_attempts == 4
    assert (
        reloaded.canvas_graph.loop_containers[0].strategy == GateExecutionStrategy.AGGREGATED_AUDIT
    )


@pytest.mark.parametrize("bad_attempts", [0, -1, 11, 99])
def test_loop_container_rejects_attempts_outside_1_to_10(bad_attempts: int) -> None:
    with pytest.raises(ValidationError):
        WorkflowCanvasLoopSpec(id="loop-bad", node_id="n6", max_attempts=bad_attempts)


def test_invalid_brick_kind_or_port_rejected() -> None:
    with pytest.raises(ValidationError):
        WorkflowCanvasNodeSpec(id="bad", kind="UnknownBrick")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        WorkflowCanvasEdgeSpec(id="bad", source_id="n1", source_port="sideways", target_id="n2")  # type: ignore[arg-type]


def test_fork_workflow_as_draft_preserves_canvas_graph() -> None:
    from orcia_core.workflows.schemas_v2 import WorkflowLifecycleStatus

    wf = WorkflowDefinitionV2(
        id="wf-pub",
        slug="pub",
        title="Published",
        pack_id="orcia-pack-sdlc",
        version="1.2.0",
        status=WorkflowLifecycleStatus.PUBLISHED,
        canvas_graph=WorkflowCanvasGraphSpec(
            nodes=[WorkflowCanvasNodeSpec(id="n1", kind="fixed_action", x=100.0, y=50.0)]
        ),
    )
    forked = fork_workflow_as_draft(wf)
    assert forked.version == "1.3.0-draft"
    assert forked.status == WorkflowLifecycleStatus.DRAFT
    assert forked.canvas_graph == wf.canvas_graph

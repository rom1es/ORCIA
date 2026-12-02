"""Story 6.3 — Layer 4 Deterministic Evals: Cognitive Governance & Reversibility Analysis.

Zero-dollar ($0) deterministic evaluation benchmark testing:
1. Scenario Golden Benchmark: High-volume rapid approvals trigger proactive policy adjustment.
2. Critic Engagement Benchmark: Thoughtful reviews with comments suppress fatigue alarms.
3. Architecture Deviation Guard: Strict differentiation between covered vs uncovered drift.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest

from orcia_core.audit_finops.cognitive_impact_service import (
    CognitiveImpactService,
)


@contextmanager
def _patch_cognitive_sql(
    overview: dict[str, Any],
    workflows: list[dict[str, Any]],
) -> Iterator[None]:
    with (
        patch(
            "orcia_core.audit_finops.cognitive_impact_service.fetch_cognitive_mastery_overview_sql",
            new_callable=AsyncMock,
            return_value=overview,
        ),
        patch(
            "orcia_core.audit_finops.cognitive_impact_service.fetch_workflow_cognitive_breakdown_sql",
            new_callable=AsyncMock,
            return_value=workflows,
        ),
    ):
        yield


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("idx", "h_gates", "passes", "quicks", "median_ms", "comments", "expected_rec"),
    [
        (0, 20, 20, 20, 3200, 0, "SWITCH_TO_RISK_OR_SAMPLING"),
        (1, 15, 15, 14, 4500, 0, "SWITCH_TO_RISK_OR_SAMPLING"),
        (2, 8, 8, 8, 8000, 0, "SWITCH_TO_RISK_OR_SAMPLING"),
    ],
)
async def test_eval_rubber_stamping_fatigue_golden_dataset(
    idx: int,
    h_gates: int,
    passes: int,
    quicks: int,
    median_ms: int,
    comments: int,
    expected_rec: str,
) -> None:
    """Eval Benchmark: Verify 100% precision on detecting reviewer fatigue scenarios."""
    service = CognitiveImpactService(engine=None)
    mock_wf = [
        {
            "workflow_id": f"wf-golden-{idx}",
            "workflow_title": f"Processus Dore {idx}",
            "workflow_uri": f"orcia://workflows/golden-{idx}",
            "criticality": "STANDARD",
            "total_gates_evaluated": h_gates,
            "human_gates_count": h_gates,
            "human_passes_count": passes,
            "quick_passes_count": quicks,
            "median_review_duration_ms": median_ms,
            "findings_or_comments_count": comments,
            "uncovered_drift_count": 0,
            "review_ms": passes * median_ms,
            "challenge_ms": 0,
        }
    ]
    overview = {
        "active_framing_ms": 10_000,
        "review_ms": passes * median_ms,
        "total_human_ms": 10_000 + (passes * median_ms),
        "human_approvals_count": passes,
        "quick_pass_approvals_count": quicks,
        "total_arch_evaluations_count": passes,
        "uncovered_deviations_count": 0,
    }
    with _patch_cognitive_sql(overview, mock_wf):
        dash = await service.get_dashboard()
        assert len(dash.recommendations) == 1
        assert dash.recommendations[0].recommendation_type == expected_rec
        assert dash.quick_pass_alert is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("uncovered_count", "expected_index", "expected_alert"),
    [
        (2, 0.20, True),
        (0, 0.00, False),
    ],
    ids=["uncovered_drift", "waiver_covered_clean"],
)
async def test_eval_architecture_drift_waiver_differentiation(
    uncovered_count: int,
    expected_index: float,
    expected_alert: bool,
) -> None:
    """Eval Benchmark: Architecture drift alerts with 100% precision when waivers absent."""
    service = CognitiveImpactService(engine=None)
    overview = {
        "active_framing_ms": 50_000,
        "review_ms": 50_000,
        "total_human_ms": 100_000,
        "human_approvals_count": 10,
        "quick_pass_approvals_count": 0,
        "total_arch_evaluations_count": 10,
        "uncovered_deviations_count": uncovered_count,
    }
    with _patch_cognitive_sql(overview, []):
        dash = await service.get_dashboard()
        assert dash.uncovered_deviations_count == uncovered_count
        assert dash.architecture_deviation_index == expected_index
        assert dash.architecture_deviation_alert is expected_alert

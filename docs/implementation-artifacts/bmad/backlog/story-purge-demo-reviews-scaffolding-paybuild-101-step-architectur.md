---
id: 6
type: story
title: "Purge demo Reviews scaffolding (PAYBUILD-101 / step-architecture-gate) and wire human reviews to real workflow runs (ACTION_ITEM-33.2, completes ACTION_ITEM-24.2 UX24-06/UX24-07 on CAP-032)"
parent: backlog
covers: [CAP-032]
invariants: [AD-11, AD-14, AD-21, R-CORE-08, R-CORE-10]
after: []
hitl: false
risk: high
---

# Purge demo Reviews scaffolding (PAYBUILD-101 / step-architecture-gate) and wire human reviews to real workflow runs (ACTION_ITEM-33.2, completes ACTION_ITEM-24.2 UX24-06/UX24-07 on CAP-032)

## Description

User finding on `/spaces/<workspaceId>/reviews`: a pending human review (`step-architecture-gate`, `Jira PAYBUILD-101`, 2,680 words of repeated synthetic text) appears even when no workflow process has been started.

Root causes:
1. Unpurged Story 4.3 and Story 4.4 demo scaffolding (`gates-open-human-review-btn`, `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts`) persists synthetic evaluations and staged Jira actions into PG18 on click, reappearing on every visit via `GET /api/v1/gates/human/evaluations`.
2. Backend `ensure_gate_parents()` silently fabricates synthetic `workspaces`, `workflow_definitions` (`orcia://system/workflows/gate-evaluation-parent`), `workflow_runs`, and `step_executions` (`WAITING_FOR_HUMAN_GATE`) with hardcoded `run_id` `0195f000-0000-7000-8000-000000000701`, causing cross-space drift.
3. Real orchestration and worker HITL pauses (`WAITING_FOR_HUMAN_ANCHOR`, `WAITING_FOR_HUMAN_ARBITRATION`) never invoke `AdaptiveHumanGateService.evaluate_human_gate`, and `MultiProjectJiraStagedActionService` carries hardcoded `_SeededIssues` (`PAYBUILD-101`, `PAYSEC-204`).

Completes `ACTION_ITEM-24.2` (`UX24-06` and `UX24-07`) on `CAP-032`.

## Scope (4 Parts)

1. **Frontend & i18n (`apps/web/src/features/gates/`):**
   - Remove the unconditional demo button (`gates-open-human-review-btn`) from `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx`.
   - Delete synthetic payload module `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` (`PAYBUILD-101`, `step-architecture-gate`, hardcoded `runId` `0195f000-0000-7000-8000-000000000701`, 2,680-word repeated text) and associated `seed*` and demo CTA keys in `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts`, `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts`, and `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts`.
   - Replace naive last-item selection in `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` and `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` with a real `PENDING_HUMAN_REVIEW` queue keyed by `run_id` (and strict `run_id` Jira pairing).
   - Gate `gates-empty-state-panel` in `apps/web/src/features/gates/index.tsx` strictly on the true absence of pending reviews.

2. **API & PG18 Integrity:**
   - In `apps/api/src/orcia_api/routers/human_gates.py`, `apps/api/src/orcia_api/routers/gates.py`, and `apps/api/src/orcia_api/routers/_route_security_guards.py`, require an existing `workflow_runs` and `step_executions` belonging to the authorized `workspace_id` (`enforce_run_workspace_consistency`), rejecting unknown `run_id` or missing `step_execution_id` with HTTP 404 and cross-workspace mismatches with HTTP 403.
   - In `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py`, `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_human_queries.py`, `packages/orcia-core/src/orcia_core/gates/_internal/sql_gate_repository.py`, and `packages/orcia-core/src/orcia_core/gates/deterministic.py`, remove silent fabrication of fake parents (`ensure_gate_parents()` creating `orcia://system/workflows/gate-evaluation-parent` and `WAITING_FOR_HUMAN_GATE`) from runtime paths without masking sandbox exceptions.

3. **Real Orchestration & Connectors:**
   - Create `packages/orcia-core/src/orcia_core/orchestration/human_gate_bridge.py` (new) and export it via `packages/orcia-core/src/orcia_core/orchestration/_lazy_exports.py` and `packages/orcia-core/src/orcia_core/orchestration/__init__.py` to trigger `AdaptiveHumanGateService.evaluate_human_gate_async` idempotently from real process HITL steps (`WAITING_FOR_HUMAN_ANCHOR` and `WAITING_FOR_HUMAN_ARBITRATION`, aligned with Cockpit deep-link).
   - Wire the HITL gate bridge into `apps/api/src/orcia_api/routers/orchestration_sql_wiring.py`, `packages/orcia-core/src/orcia_core/orchestration/_internal/_dbos_workflow_defs.py`, and `apps/worker/src/orcia_worker/dbos_workflow_runner.py`.
   - Remove hardcoded Jira `_SeededIssues` (`PAYBUILD-101`, `PAYSEC-204`) from the runtime path of `packages/orcia-connectors/src/orcia_connectors/jira_actions.py` and `packages/orcia-connectors/src/orcia_connectors/_jira_sync_mixin.py`.

4. **Canonical Tests & E2E:**
   - Migrate Python unit, security, and PG18 integration suites (`tests/unit/test_story_4_3_adaptive_human_gates.py`, `tests/unit/test_story_4_4_jira_staged_actions_and_mcp.py`, `tests/security/test_orchestration_and_gates_security_guards.py`, `tests/integration/test_orchestration_anchors_challenges_gates_postgres18.py`).
   - Migrate Vitest suites (`apps/web/src/__tests__/story-33-2a-space-core-views-and-waivers.test.tsx`, `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx`, `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx`, `apps/web/src/__tests__/orchestration-rewind-modal-and-gates-view.test.tsx`, `apps/web/src/__tests__/shell-assistant-agents-and-processes.test.tsx`).
   - Migrate Playwright E2E specs (`apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`, `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts`) to create human reviews via a real workflow run instead of the removed demo UI button.

## Requirements

- Zero demo CTA or seed payloads in `apps/web/src/features/gates/`.
- `apps/api/src/orcia_api/routers/human_gates.py` and `packages/orcia-core/src/orcia_core/gates/_internal/_sql_gate_parents.py` reject unknown or cross-workspace `run_id` with HTTP 404 or HTTP 403 without creating fake parents.
- Real HITL pauses (`WAITING_FOR_HUMAN_ANCHOR`, `WAITING_FOR_HUMAN_ARBITRATION`) trigger `AdaptiveHumanGateService` in PG18.
- `MultiProjectJiraStagedActionService` has zero hardcoded `PAYBUILD-101` or `PAYSEC-204` in runtime.
- Scoped L1a, L1b, L2, L4, and L5 suites plus `AD-17`, `lint-imports`, and `diff-cover` >= 80% gates pass.

## References

- sprint-status — `docs/implementation-artifacts/sprint-status.yaml` (`ACTION_ITEM-33.2`)
- spine — `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`
- capabilities — `docs/product/capabilities-index.md` (`CAP-032`)

## Notes

- Phase 5B.1 Pilot (Full-Stack High Risk): 4-Lot Sequential Plan (Lot 1a Backend Integrity 7 files; Lot 1b Orchestration/Connectors/Tests 12 files; Lot 2a Frontend/i18n 8 files; Lot 2b Vitest/E2E 7 files — all <=12 files per worker).

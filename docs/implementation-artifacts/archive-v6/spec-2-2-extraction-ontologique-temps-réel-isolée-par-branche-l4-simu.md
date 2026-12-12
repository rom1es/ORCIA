---
title: 'Story 2.2: Branch-Isolated Real-Time Ontological Extraction (L4), What-If Simulator & Governed Promotion'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: 'd0230a1e8f92e15a7822e4f0e12d4a50b18c0e11' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-2-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** When a *Replay* rolls a Workflow Run back to an earlier step, `4_RUN_EPHEMERAL` concepts discovered in the abandoned branch must never pollute new Runs or be promoted. Furthermore, before modifying or promoting a term (`L4 -> L3 -> L2 -> L1`), the owner must visualize its *What-If* impact on linked concepts, *Artifact Templates*, *Workflows*, and active *Runs*.

**Approach:** Create Alembic revision `0007_story_2_2_l4_extraction_and_promotions.py` (`ontology_promotion_proposals`), implement `ImpactSimulatorService` (BFS traversal over `ontology_relations` + Templates/Workflows/Runs bindings + immutable axiom conflict detection) and `OntologyGovernanceService` (`extract_l4_concept`, `mark_snapshot_branch_superseded`, `promote_concept` with RBAC checks per target level and rejection of non-`PENDING_REVIEW` or `SUPERSEDED` proposals), and integrate the *What-If* drawer and promotion action into `OntologyAndKbExplorerPanel` (`@orcia/ui`).

## Boundaries & Constraints

**Always:**
- Attach every `4_RUN_EPHEMERAL` concept to `introduced_in_snapshot_id` and mark `snapshot_branch_status = "SUPERSEDED"` as soon as the snapshot branch is invalidated by a *Replay*.
- Verify in `promote_concept` that the proposal is `PENDING_REVIEW`, the source concept is not `SUPERSEDED`, no upstream immutable axiom is violated, and the approver holds the required role (`PLATFORM_ADMIN` for `1_ENTERPRISE`, `TEAM_LEAD` or `PLATFORM_ADMIN` for `2_DOMAIN`/`3_TEAM`/`3_WORKSPACE`).

**Never:**
- Never promote a concept from a `SUPERSEDED` branch or allow double promotion of an already `APPROVED` proposal (`HTTP 422 ERR_ONTOLOGY_CONFLICT`).

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0007_story_2_2_l4_extraction_and_promotions.py` — `ontology_promotion_proposals` table.
- `packages/orcia-core/src/orcia_core/ontology/impact_and_promotion.py` — `ImpactSimulatorService` & `OntologyGovernanceService`.
- `apps/api/src/orcia_api/routers/ontology_and_rag.py` — Endpoints `/api/v1/ontology-rag/ontology/what-if` and `/ontology/promote`.
- `packages/ui/src/shell/OntologyAndKbExplorerPanel.tsx` — `what-if-btn-*`, `promote-btn-*` buttons and `what-if-impact-drawer` drawer.
- `tests/unit/test_ontology_and_what_if.py` — L4 isolation (`SUPERSEDED`), What-If, and governed promotion tests.

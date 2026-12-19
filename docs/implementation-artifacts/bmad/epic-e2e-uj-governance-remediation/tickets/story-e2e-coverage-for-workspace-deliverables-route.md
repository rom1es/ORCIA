---
id: 3
type: story
title: "E2E Coverage for Workspace Deliverables Route"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-08]
okrs: [OKR-3]
invariants: [INV-1, INV-2, INV-4]
context:
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
  - apps/web/src/routes/SpaceRoutesTree.tsx
  - apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts
  - apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts
  - docs/product/capabilities.yaml
after: [2]
refined: true
hitl: false
risk: low
---

# E2E Coverage for Workspace Deliverables Route

## Description

Adds functional Playwright E2E coverage for the sole uncovered live frontend route `/spaces/$workspaceId/deliverables` (`SpaceDeliverablesRouteView` in `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`), verifying empty state, populated run-scoped `@v1` CAS URI items, cross-workspace isolation, cold F5 reload persistence, and smoke coverage in spec `11`.

## Requirements

- **REQ-08 (OKR-3) — Deliverables Route E2E Coverage:** Functional Playwright E2E tests shall verify `/spaces/$workspaceId/deliverables` empty state, populated run-scoped `@v1` CAS URI item, cross-workspace isolation, cold F5 reload, and smoke check in spec `11`.

## Invariants & Boundaries

- Binding invariants: `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity), `INV-4` (File Size, DAG & No-Padding Discipline).
- Must not change: Production rendering logic in `SpaceDeliverablesRouteView` (report any real bug before widening scope).
- Keep `07-spaces-org-and-workspace-persistence.spec.ts` `<= 400` lines (if exceeded, split cleanly into a new spec and update `capabilities.yaml` + `@uj`/`@cap` headers in lockstep).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-08a | Navigate to `/spaces/$wsA/deliverables` on a freshly created workspace | Renders `space-deliverables-route-view`, canonical header & badge, default URI `orcia://workspaces/<slug>/deliverables`, and empty state | Playwright E2E |
| REQ-08b | Instantiate a workflow run in Workspace A and another run in Workspace B | Workspace A shows its run deliverable with `@v1` CAS URI `orcia://workspaces/<slug>/artifacts/<slug>@v1` and status badge; Workspace B run does not leak | Playwright E2E |
| REQ-08c | Cold F5 reload on `/spaces/$wsA/deliverables` + smoke route in spec `11` | Hydrates identically from PG18 with zero console errors and zero HTTP 5xx | Playwright E2E + `11-screens-smoke-without-server-errors.spec.ts` |

Verify: Targeted Playwright runs on `07-spaces-org-and-workspace-persistence.spec.ts` (or split spec) and `11-screens-smoke-without-server-errors.spec.ts`, plus `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py -q`, pass with zero errors.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- route — `apps/web/src/routes/SpaceRoutesTree.tsx`, `spaceDeliverablesRoute`
- view — `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`, `SpaceDeliverablesRouteView`
- spec — `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` & `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts`

## Notes

- Header `@uj`/`@cap` remains aligned with `CAP-080` (`UJ-9`, `UJ-18`).

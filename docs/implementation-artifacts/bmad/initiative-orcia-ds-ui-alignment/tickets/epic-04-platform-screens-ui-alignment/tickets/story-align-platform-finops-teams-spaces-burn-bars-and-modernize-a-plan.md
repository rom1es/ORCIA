---
title: "Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI"
type: feature
ticket: "story-align-platform-finops-teams-spaces-burn-bars-and-modernize-a"
created: "2026-12-22"
status: done
risk: medium
baseline_revision: '001c605e89048e7d49ad0a52cdb9905ee5dd9759'  # pragma: allowlist secret
plan_conv_id: 'c49f8b70-6520-49d9-871c-49cef28c1f5e'
context:
  - apps/web/src/routes/finops.tsx
  - apps/web/src/features/finops/index.tsx
  - apps/web/src/features/finops/useFinopsDashboardController.ts
  - packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx
  - packages/ui/src/primitives/finops/FinopsDashboardTypes.ts
  - packages/ui/src/primitives/finops/FinopsTeamsAndSpacesTab.tsx
  - packages/ui/src/index.ts
  - apps/web/src/routes/activity.tsx
  - packages/ui/src/primitives/ActivityLogExplorerView.tsx
  - packages/ui/src/primitives/ActivityLogEventsList.tsx
  - packages/ui/src/primitives/activityLogHelpers.ts
  - apps/web/src/i18n/locales/finops_labels.ts
  - apps/web/src/i18n/locales/finops_labels_fr.ts
  - apps/web/src/i18n/locales/finops_labels_en.ts
  - apps/web/src/i18n/locales/activity_labels.ts
---

# S4.4 Plan — FinOps Burn Bars & Activity Audit Ledger Alignment

## Scope & Design Approach

Adapt existing ORCIA `FinOps` and `/activity` views toward `ORCIA-DS@42855a5` (`PlatformViews.tsx` `FinOpsView`) without copying reference code, introducing unapproved dependencies, or breaking existing backend/RBAC/E2E contracts.

1. **FinOps (`/finops`):**
   - Switch `FinopsGovernanceDashboardView` from `OrciaPageHeader` to `OrciaIntegratedPageHeader` (retaining `orcia-ds-page-header` base class, `finops-page`, `finops-page-title`, `finops-configure-budget-btn`, `finops-open-activity-link`, `finops-tab-strip`, scope pills, alert slot).
   - Add an attached search toolbar beneath the header (`bg-[var(--color-surface-base)] border-b border-[var(--color-border)]`) with clear button and displayed row count; clear search on tab switch.
   - Add `teams` (`Par équipe` / `By team`) and `spaces` (`Par espace` / `By space`) tabs alongside existing `processes` (kept default for test/E2E continuity), `tiers`, `externalServices`, and `cognitiveGovernance` tabs.
   - Create `packages/ui/src/primitives/finops/FinopsTeamsAndSpacesTab.tsx` rendering dense tables:
     - `teams`: billing org units with `StatusBadge` and horizontal burn bar using `--color-arbitration-amber` at `>= warningThresholdPct` (default `80%`) and `--color-primary-cobalt` below threshold.
     - `spaces`: non-personal workspaces with billing team, budget ceiling, estimated cost, and burn bar/badge when a workspace ceiling exists.
   - Wire real `orgUnits`, non-personal `workspaces`, and `dashboardData.scope_budgets` inside `useFinopsDashboardController.ts` and forward them through `apps/web/src/features/finops/index.tsx`.
   - Keep all 4 real KPIs (`FinopsKpiStrip`), scope pills, `FinopsBudgetPolicyModal`, `FinopsBudgetOverrideModal`, and `FinopsConnectorQuotaModal` intact.

2. **Activity Audit Ledger (`/activity`):**
   - Switch `ActivityLogExplorerView` from `OrciaPageHeader` to `OrciaIntegratedPageHeader` (`activity-page-header`), preserving observation scope banner/badge and reset CTA.
   - Replace floating `OrciaDataCard` filter container with an attached filter strip flush under the header (preserving `activity-filters-card` and `activity-results-counter`).
   - Modernize `ActivityLogEventsList` into a dense `<table>` (`activity-log-table`, `audit-event-row-${id}`) with icon-only action buttons (inspect provenance, JSON export, Markdown export) for rows with `runId`, while preserving row-click selection and `ActivityLogProvenanceExportBar` / `ActivityProvenanceModal`.

3. **i18n & Invariants:**
   - Externalize all new strings into `finops_labels.ts`, `finops_labels_fr.ts`, `finops_labels_en.ts`, and `activity_labels.ts` (zero hardcoded UI copy).
   - Zero raw hex/`rgba()`/`text-white` outside `packages/ui/src/styles/`; zero `lucide-react` imports; every touched file `<= 400` L; total touched files `<= 15`.
   - Preserve all testids and selectors referenced by Playwright specs `07, 11, 12, 13, 20` and existing Vitest suites.

## Touched Files Budget (15 files)

- Plan: this file
- UI (`packages/ui/src/`): `FinopsTeamsAndSpacesTab.tsx` (new), `FinopsDashboardTypes.ts`, `FinopsGovernanceDashboardView.tsx`, `index.ts`, `ActivityLogExplorerView.tsx`, `ActivityLogEventsList.tsx`, `activityLogHelpers.ts`
- Web (`apps/web/src/`): `useFinopsDashboardController.ts`, `features/finops/index.tsx`, `finops_labels.ts`, `finops_labels_fr.ts`, `finops_labels_en.ts`, `activity_labels.ts`
- Tests: `apps/web/src/__tests__/story-s4-4-finops-activity-alignment.test.tsx` (new)

## Verification

### AD-17 Test Delta

| Layer | Action | Target(s) | Justification / Invariant |
| --- | --- | --- | --- |
| L1a Unit (TS / Vitest) | `create` | `apps/web/src/__tests__/story-s4-4-finops-activity-alignment.test.tsx` | Verifies `79%` cobalt vs `85%` amber burn bars, `Par équipe`/`Par espace` search filtering, integrated header, 4 KPIs, budget modal continuity, `/activity` dense table, filters, and JSON/MD provenance export (`E04-REQ-06a`, `E04-REQ-06b`, `OKR-4`) |
| L1b Integration (PG18/Redis) | `n/a` | N/A | UI-only alignment; zero backend/API/schema changes |
| L2 Contract / OpenAPI | `n/a` | N/A | Zero API schema changes |
| L3 E2E (Playwright) | `n/a` | N/A (deferred to S4.6 Epic gate) | Existing testids preserved for specs `07, 11, 12, 13, 20` (`INV-4`, `INV-7`) |
| L4 LLM / Cassette | `n/a` | N/A | No LLM workflow changes |
| Security (RBAC / Audit) | `n/a` | N/A | Existing RBAC, scope pills, and provenance/audit invariants preserved without new auth surfaces |
| L5 Perf / Budget | `n/a` | N/A | Static client-side table rendering over existing dashboard/audit data; no new network calls or queries |

---
id: 4
type: story
title: "Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI"
parent: epic-04-platform-screens-ui-alignment
covers: [E04-REQ-06]
okrs: [OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
context: [apps/web/src/routes/finops.tsx, apps/web/src/features/finops/index.tsx, packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx, apps/web/src/routes/activity.tsx, packages/ui/src/primitives/ActivityLogExplorerView.tsx, packages/ui/src/primitives/ActivityLogFiltersBar.tsx, packages/ui/src/primitives/ActivityLogEventsList.tsx, apps/web/src/i18n/locales/fr.ts, apps/web/src/i18n/locales/en.ts]
after: []
refined: true
hitl: false
risk: medium
---

# Align Platform FinOps Teams-Spaces Burn Bars and Modernize Activity Audit Ledger UI

## Description

Aligns `FinOps` onto `OrciaIntegratedPageHeader` with search toolbar and `Par équipe` (visual consumption progress bars turning amber at `>=80%`) plus `Par espace` views while preserving 4 real KPIs, scopes, and budget/quota modals, and restyles `/activity` onto integrated header, attached filter strip, and dense audit table preserving PG18 provenance export.

## Requirements

- **E04-REQ-06 — FinOps Burn Bars & Activity Ledger Alignment:** `FinOps` shall add `Par équipe` (amber `>=80%` burn bars) and `Par espace` views with search toolbar while keeping 4 real KPIs and budget/quota modals; `/activity` shall adopt `OrciaIntegratedPageHeader`, attached filter strip, and dense audit table keeping PG18 provenance export.

## Invariants & Boundaries

- Binding invariants: `INV-1`, `INV-2`, `INV-3`, `INV-4`, `INV-5`.
- Must not change: `audit_ledger` PG18 API, `canObserveGlobalAuditScope`, `ActivityProvenanceModal`, JSON/Markdown export, or `FinopsBudgetPolicyModal`/`FinopsBudgetOverrideModal`/`FinopsConnectorQuotaModal`.
- Planned new file: `packages/ui/src/primitives/finops/FinopsTeamsAndSpacesTab.tsx`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| E04-REQ-06a | Render teams with `79%` and `85%` budget burn | Renders cobalt/neutral bar for `79%` and amber bar for `85%` | Vitest |
| E04-REQ-06b | Filter `/activity` ledger and trigger provenance export | Renders dense table with icon buttons; JSON/Markdown export stays wired | Vitest |

Verify: Unit tests confirm amber burn-bar threshold at `>=80%`, intact RBAC scopes and budget/quota modals on `FinOps`, and immutable ledger filters plus JSON/Markdown provenance export on `/activity`.

## References

- parent — `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/epic-04-platform-screens-ui-alignment.md`
- external-ui-ref — `../ORCIA-DS@42855a5`: [PlatformViews.tsx](https://github.com/rom1es/ORCIA-DS/blob/42855a5/src/components/views/PlatformViews.tsx) (`FinOpsView`)

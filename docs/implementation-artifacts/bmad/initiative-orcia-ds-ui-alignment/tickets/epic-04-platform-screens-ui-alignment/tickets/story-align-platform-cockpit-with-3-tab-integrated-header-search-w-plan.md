---
title: "Align Platform Cockpit with 3-Tab Integrated Header Search-Window Toolbar and 5-Column Tables"
type: feature
ticket: "docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-04-platform-screens-ui-alignment/tickets/story-align-platform-cockpit-with-3-tab-integrated-header-search-w.md"
created: "2026-12-22"
status: done
risk: medium
baseline_revision: '9a11635bf8a42e7826f2481af2b2ce313eeb9c10'  # pragma: allowlist secret
plan_conv_id: '4367237f-9f2d-4b71-8866-d2d92a1fa328'
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/components/ModuleWorkspaceView.tsx
  - apps/web/src/features/cockpit/index.tsx
  - apps/web/src/features/cockpit/CockpitHeaderAndToolbar.tsx
  - apps/web/src/features/cockpit/CockpitRunsSection.tsx
  - apps/web/src/features/cockpit/useCockpitDecisionHubData.ts
  - packages/ui/src/primitives/StreamlinedCockpitView.tsx
  - packages/ui/src/primitives/CockpitDecisionsCard.tsx
  - packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts
  - apps/web/src/__tests__/story-s4-2-cockpit-alignment.test.tsx
---

# Plan: S4.2 — Align Platform Cockpit with 3-Tab Integrated Header, Search/Window Toolbar & 5-Column Tables

## Approach

Align `/cockpit` to `ORCIA-DS@42855a5` (`CockpitView.tsx`) while strictly adapting existing ORCIA code and preserving every existing `data-testid`, governance workflow, scope filter, and RGAA/i18n/token invariant (`INV-1..INV-5`).

1. **Shell integrated layout opt-in:** Add `/cockpit` to `INTEGRATED_LAYOUT_ROUTE_RE` in `apps/web/src/routes/__root.tsx` and to `isFullCanvas` (with `gap-0`) in `apps/web/src/components/ModuleWorkspaceView.tsx`.
2. **Integrated Header, 3 Tabs & Unified Toolbar (`apps/web/src/features/cockpit/index.tsx`):**
   - Replace `OrciaPageHeader` with `OrciaIntegratedPageHeader` (`testId="cockpit-page-header"`) showing role badge (`StatusBadge` cobalt), secondary `/activity` navigation button (`cockpit-open-activity-log-btn`), and 3-tab underline `OrciaTabStrip` (`overview`, `reviews` with pending count, `activity` with runs count).
   - Attach unified search + `24h`/`7j` toolbar (`cockpit-toolbar`) directly under the header: search input filters both pending decisions and activity runs with clear button; `24h`/`7j` window toggle preserves `cockpit-activity-window-24h` / `cockpit-activity-window-7d` and `aria-pressed`; right-side tabular count summarizes active view.
   - Keep `cockpit-empty-first-panel`, `cockpit-block-accostage` (on `overview`), `cockpit-block-decisions`, `cockpit-challenge-error-banner`, `CockpitUpstreamChallengePanel`, and conditional `cockpit-block-governance` (`CockpitHumanLedGovernanceSection`).
3. **Compact `h-1` Onboarding Bar (`packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`):**
   - Add a `h-1` cobalt progress bar (`accostage-progress-bar`) directly below the banner header and a `copy` icon on the cross-role `copyRequestCta` button while preserving all existing pill/milestone/PII/compact-toggle/dismiss contracts.
4. **Clickable 5-Column Tables:**
   - `useCockpitDecisionHubData.ts`: attach `workspaceName` on `pendingDecisions` items.
   - `StreamlinedCockpitView.tsx` & `CockpitDecisionsCard.tsx`: render pending decisions as a clickable 5-column dense table (Review & Impact, Space, Type, Step, Action) preserving `cockpit-kpi-counters-grid`, `cockpit-decisions-filter-bar`, `cockpit-decision-card-<id>`, inline Tie-Break buttons/resolution, `OrciaTooltip` icon action (`cockpit-open-focus-review-btn-<id>`), and `CockpitFocusWorkshopPanel` Redis lock lease.
   - `CockpitRunsSection.tsx`: render activity runs as a clickable 5-column dense table (Process, Space, Status, Timestamp, Action) preserving `cockpit-run-card-<runId>`, `cockpit-activity-open-process-<runId>`, Day-0 empty state, and optional `showWindowToggle` prop (default `true` for standalone callers).
5. **Bilingual i18n (`feature_cockpit_gates_labels{,_fr,_en}.ts`):** Externalize all new tab, toolbar, table column, tooltip, empty-state, and `/activity` CTA strings in FR and EN.
6. **File Budget:** 14 touched files total (`<= 15`), every modified/created file `<= 400` lines (`index.tsx` split with `CockpitHeaderAndToolbar.tsx`).

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| `L1a` Unit / Component | `create` | `apps/web/src/__tests__/story-s4-2-cockpit-alignment.test.tsx`; existing `cockpit-decision-hub.test.tsx`, `story-33-4`, `story-25-3`, `story-25-1`, `wave0-lot2`, `story-29-6`, `shell-desktop-viewport-scroll-lock-audit` | Verifies integrated header + role badge, 3-tab navigation, unified search + `24h`/`7j` toolbar filtering, compact `h-1` onboarding bar with `aria-label` + cross-role copy request, clickable 5-col tables, inline Tie-Break, Focus Workshop Redis lock, Human-Led anchor, and `/activity` link (`E04-REQ-03`, `E04-REQ-04`). |
| `L1b` Contract / Snapshot | `n/a` | None | Zero API schema, OpenAPI, or capability catalog route changes (`/cockpit` route unchanged). |
| `L2` API / DB Integration | `n/a` | None | Zero backend, API, or PG18 migration changes; reuses existing `listProcessPendingRuns` and governance poll endpoints. |
| `L3` Service / Workflow Integration | `n/a` | None | Zero worker, Dramatiq, or DBOS workflow changes; UI-only alignment. |
| `L4` E2E (Playwright) | `n/a` | Preserved specs `01, 03, 05, 07, 10, 11, 19, 23` | Existing `data-testid`s (`cockpit-page-header`, `cockpit-block-accostage`, `cockpit-block-decisions`, `cockpit-calm-orientation-panel`, `cockpit-activity-feed-section`, `cockpit-activity-window-24h/7d`, `cockpit-run-card-*`, `cockpit-decision-card-*`, `accostage-blocked-copy-btn-*`) preserved; full Playwright gate runs post-Epic 4 (`INV-7`). |
| `Security` RBAC / Authz | `extend` | `story-33-4-cockpit-decision-hub-and-finops.test.tsx`, `wave0-lot2-banner-and-accostage-privacy.test.tsx` | Preserves non-admin PII stripping in onboarding banner and blocked prerequisite copy request (`INV-4`). |
| `L5` Perf / Visual / Static | `extend` | `agent_check.py gate --profile post-worker --auto-format --story-id S4.2` | Static checks, typecheck (`@orcia/ui`, `@orcia/web`), Vitest UI audits, zero raw hex/`rgba()`/`text-white`/`lucide-react`, file size `<= 400` L, and `i18n` parity pass (`9/9`). |

**N:N Requirement Links**
- `E04-REQ-03` → `story-s4-2-cockpit-alignment.test.tsx` (integrated header + role badge, 3 tabs, unified search & `24h`/`7j` toolbar, compact `h-1` bar with accessible label & cross-role copy button, clickable 5-col tables), `story-33-4-cockpit-decision-hub-and-finops.test.tsx`, `story-29-6-spaces-org-help-and-secondary-convergence.test.tsx`.
- `E04-REQ-04` → `story-s4-2-cockpit-alignment.test.tsx` (Human-Led anchor, `/activity` CTA button), `cockpit-decision-hub.test.tsx` (inline Tie-Break, Focus Workshop Redis lock lease), `story-25-3-cockpit-empty-vs-real-pending.test.tsx`, `story-25-1-personal-workspace-accostage-and-processes.test.tsx`, `wave0-lot2-banner-and-accostage-privacy.test.tsx`.

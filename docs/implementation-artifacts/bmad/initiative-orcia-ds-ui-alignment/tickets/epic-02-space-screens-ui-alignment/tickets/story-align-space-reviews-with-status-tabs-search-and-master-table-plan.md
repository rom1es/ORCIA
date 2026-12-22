---
title: "Align Space Reviews with Status Tabs Search and Master Table Fronting Adaptive Review"
type: feature
ticket: '7'
created: '2026-12-22'
status: done
baseline_revision: 'fce3b08ceb067dc7556e2650de3bbe14deb30348'  # pragma: allowlist secret
risk: high
context:
  - apps/web/src/routes/__root.tsx
  - apps/web/src/routes/SpaceReviewsRouteView.tsx
  - apps/web/src/features/gates/index.tsx
  - apps/web/src/features/gates/GatesReviewsMasterTable.tsx
  - apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx
  - apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx
  - apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts
  - apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts
---

# S2.7 — Align Space Reviews with Status Tabs Search and Master Table Fronting Adaptive Review

<frozen-after-approval>

## Intent
Align `/spaces/$workspaceId/reviews` (`SpaceReviewsRouteView` and `GatesFeaturePanel`) onto `OrciaIntegratedPageHeader` with `En attente`/`Traitées`/`Toutes` underline tabs, a flush search toolbar with clear button and live tabular count, and a 5-column master table (`GatesReviewsMasterTable`) replacing the legacy `<select>` queue dropdown to front the adaptive human review workflow (`CognitiveReviewBriefingGrid`, chunk-by-chunk validation with `Alt+Up/Down`, `<15s` / `>1000` words `ChunkValidationGuardModal`, staged Jira commit, `HumanLedAnchorCard`, and Upstream Challenge rewind modal). Strictly forbid 1-click row approval on pending gates (`E02-REQ-11`).

## Boundaries
- **In scope**:
  - Add `reviews` to `INTEGRATED_LAYOUT_ROUTE_RE` in `apps/web/src/routes/__root.tsx`.
  - Upgrade `apps/web/src/routes/SpaceReviewsRouteView.tsx` to `OrciaIntegratedPageHeader` with `scale` icon, `space-reviews-badge` context badge, `En attente`/`Traitées`/`Toutes` `OrciaTabStrip`, and conditional `alertSlot`.
  - Create `apps/web/src/features/gates/GatesReviewsMasterTable.tsx` with pure filtering/pairing/guard helpers, flush search toolbar, and 5-column master table (`data-testid="gates-pending-review-queue"`) featuring `32×32` `OrciaIcon name="eye"` inspect action only (zero 1-click row approval).
  - Update `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` to remove the `<select>` queue while preserving `gates-human-evaluation-status-badge` and `gates-staged-jira-status-badge`.
  - Expose `evaluations` and `stagedActions` from `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` and allow selecting a decided evaluation row even while pending evaluations exist.
  - Extract `GatesAdaptiveHumanReviewContent` in `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` so `GatesFeaturePanel` shares hook state with zero double-fetch while keeping `GatesAdaptiveHumanReviewSection`'s public API unchanged.
  - Upgrade `apps/web/src/features/gates/index.tsx` (`GatesFeaturePanel`) with `layoutMode?: "integrated" | "embedded"`, controlled/uncontrolled tab & search props, master table, adaptive review section, and intact `gates-dedicated-review-page`, `gates-active-scope-badge`, `gates-empty-state-panel`, and `gates-open-settings-btn`.
  - Add bilingual FR/EN labels in `apps/web/src/i18n/locales/feature_cockpit_gates_labels{,_fr,_en}.ts`.
  - Update `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` from `<select>` change events to master table row selection.
  - Add L1a Vitest suite `apps/web/src/__tests__/story-s2-7-space-reviews-alignment.test.tsx`.
- **Out of scope**:
  - Modifying `ChunkValidationCard.tsx`, `ChunkValidationGuardModal.tsx`, `CognitiveReviewBriefingGrid.tsx`, `HumanLedAnchorCard.tsx`, or `GatesChallengeModalSection.tsx`.
  - Changing backend APIs, DB schemas, or OpenAPI contracts.
  - Introducing `lucide-react`, raw hex/`rgba()`/`text-white`, or mutating `../ORCIA-DS` or `main`.
  - Running Epic-wide Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) inside this single-story unit turn (noted explicitly in `AD-17` L5 below; verify E2E availability/status in summary without fabricating runs).

## I/O & Contract Changes
| Input / Surface | Default / Legacy | Observable Output |
| --- | --- | --- |
| `apps/web/src/routes/__root.tsx` | `packs\|agents\|sources\|deliverables\|settings\|glossary` | Adds `reviews` to `INTEGRATED_LAYOUT_ROUTE_RE`. |
| `SpaceReviewsRouteView` | Floating `OrciaPageHeader` | Full-height integrated layout with `OrciaIntegratedPageHeader`, `space-reviews-badge`, 3-tab `OrciaTabStrip` (`space-reviews-tabs`, `space-reviews-tab-{pending,decided,all}`), and `alertSlot`. |
| `GatesReviewsMasterTable` | N/A (new, replaces `<select>`) | Flush search toolbar (`gates-reviews-search-input`, `gates-reviews-search-clear-btn`, `gates-reviews-count`) and 5-column table inside `gates-pending-review-queue` with `review-row-${id}` and `32×32` `review-row-inspect-btn-${id}`. Zero 1-click approve button on rows. |
| `GatesAdaptiveReviewHeaderCard` | Rendered `<select id="gates-pending-review-queue-select">` | Removes `<select>` dropdown; retains `gates-human-evaluation-status-badge`, `gates-staged-jira-status-badge`, and read-only indicator. |
| `useGatesAdaptiveHumanReview` | Only exposed `pendingQueue` | Also exposes `evaluations` and `stagedActions`; explicit `selection` can open decided evaluations even when pending evaluations exist. |
| `GatesFeaturePanel` | Always stacked with inline alert | Supports optional `layoutMode` (`"embedded" \| "integrated"`), tab/search props, `onCountsChange`, and `onFeedback`. Embedded mode renders inline tabs above the table and keeps inline `OrciaAlertBanner`. |

</frozen-after-approval>

## Code Map
- `apps/web/src/routes/__root.tsx`: add `reviews` to `INTEGRATED_LAYOUT_ROUTE_RE`.
- `apps/web/src/routes/SpaceReviewsRouteView.tsx`: integrated header, tabs, badge, and alert slot fronting `GatesFeaturePanel`.
- `apps/web/src/features/gates/GatesReviewsMasterTable.tsx` (new): pure filter/progress/pairing helpers, flush search toolbar, and 5-column master table without 1-click approval.
- `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts`: expose `evaluations`/`stagedActions`, resolve explicit decided selection, and reuse `resolvePairedStagedJira`.
- `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx`: drop `<select>` queue, retain status/Jira badges.
- `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx`: extract `GatesAdaptiveHumanReviewContent` while keeping `GatesAdaptiveHumanReviewSection` backwards-compatible.
- `apps/web/src/features/gates/index.tsx`: coordinate hook state, layout modes, search toolbar, master table, adaptive review content, and empty state.
- `apps/web/src/i18n/locales/feature_cockpit_gates_labels.ts`: type definitions for tabs, search, table columns, and anti-rubber-stamping hints.
- `apps/web/src/i18n/locales/feature_cockpit_gates_labels_fr.ts`: FR labels.
- `apps/web/src/i18n/locales/feature_cockpit_gates_labels_en.ts`: EN labels.
- `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx`: update `<select>` queue interactions to master table row clicks.
- `apps/web/src/__tests__/story-s2-7-space-reviews-alignment.test.tsx` (new): L1a Vitest coverage for `E02-REQ-10`, `E02-REQ-11`, `INV-2`, `INV-3`, `INV-4`.

## Tasks & Acceptance
1. Write failing TDD tests in `apps/web/src/__tests__/story-s2-7-space-reviews-alignment.test.tsx`.
2. Add FR/EN i18n labels in `apps/web/src/i18n/locales/feature_cockpit_gates_labels{,_fr,_en}.ts`.
3. Create `apps/web/src/features/gates/GatesReviewsMasterTable.tsx` and update `useGatesAdaptiveHumanReview.ts`, `GatesAdaptiveReviewHeaderCard.tsx`, `GatesAdaptiveHumanReviewSection.tsx`, `index.tsx`, `SpaceReviewsRouteView.tsx`, and `__root.tsx`.
4. Update `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` for master table row selection.
5. Run targeted Vitest tests, `agent_check.py static`, `stage-diff` + quick flash review lens, `tickets.py mark ... done`, `agent_check.py close-story`, and commit cleanly.

## Verification
Targeted Vitest suites passed (`story-s2-7-space-reviews-alignment.test.tsx`, `gates-human-review-mutations-and-panel.test.tsx`, `story-33-2a-space-core-views-and-waivers.test.tsx`, `story-24-1-gates-jira-and-vsm-v2-hydration.test.tsx`, `orchestration-rewind-modal-and-gates-view.test.tsx`, `shell-assistant-agents-and-processes.test.tsx`, `story-23-5-sobriety-and-citations-wiring.test.tsx`, `page-header-structure-and-visual-grammar-audit.test.tsx` — 8/8 files, 54/54 tests green). `agent_check.py static` passed (14 gates in 43.36s). Quick flash review lens returned `NO_BLOCKING_ISSUES`; applied both `SHOULD_FIX` and 3 code `NIT` items (`scope="col"` on table headers, `tabIndex={0}` + Enter/Space row activation, `aria-current` replacing invalid `aria-selected` on native `<tr>`, focusable `role="img"` shield tooltip wrapper, embedded tab/search reset on workspace switch, challenge modal reset on row switch, and unused `loading` prop removal). Re-verified 4/4 core Vitest suites (15/15 tests) green after review fixes. All production and new files are `<= 384` lines. Note: Epic-wide Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at the Epic 2 merge boundary (`INV-7`).

### AD-17 Test Delta
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s2-7-space-reviews-alignment.test.tsx`, `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` | Verifies `E02-REQ-10`, `E02-REQ-11`, `INV-2`, `INV-3`, `INV-4`: `OrciaIntegratedPageHeader`, `En attente`/`Traitées`/`Toutes` tabs, search/clear/count, 5-column master table replacing `<select>`, clicking pending/decided rows opens adaptive review panel, zero 1-click row approval, anti-rubber-stamping `<15s` / `>1000` words `ChunkValidationGuardModal`, uninspected hypotheses block, `READ_ONLY_OBSERVER` lock, and FR/EN i18n. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed; 1-click bypass prevention and `READ_ONLY_OBSERVER` gating verified in L1a. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`07, 11, 19, 29, 30, 31, 32, 33`) runs at Epic 2 merge boundary (`INV-7`); existing `space-reviews-*`, `gates-*`, and `review-*` `data-testid`s are preserved. |

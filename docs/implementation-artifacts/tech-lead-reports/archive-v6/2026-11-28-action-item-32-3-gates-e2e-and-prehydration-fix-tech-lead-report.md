---
date: 2026-11-28
story: "ACTION_ITEM-32.3"
domain: "gates-ui-prehydration-e2e (bugfix)"
summary: "Remove hardcoded fallback workspace UUID 404 before workspace hydration in useGatesAdaptiveHumanReview and re-select ws-gates-e2e after reloadColdFromPg in 06-gates E2E."
status: done
route: direct
baseline_commit: "b30aa3e"
---

# ACTION_ITEM-32.3 — Fix Pre-Hydration Fallback UUID `404` in `useGatesAdaptiveHumanReview.ts` & `06-gates` `reloadColdFromPg`

- **Date**: 2026-11-28
- **Story / Sprint Key**: `ACTION_ITEM-32.3` (`epic-32` / Post-ACTION_ITEM-32.1 Gates UI & E2E Reliability)
- **Capability(ies)**: `CAP-032`, `CAP-033` — classification: `bugfix`
- **Author / Context**: Eliminate the unguarded pre-hydration `404` triggered by hardcoded fallback workspace UUID `0192c4e0-0000-7000-8000-000000000201` in `useGatesAdaptiveHumanReview.ts`, and align `06-gates-review-and-anti-rubber-stamping.spec.ts` with intentional `scope-global` personal-workspace isolation after `reloadColdFromPg` (`AD-17`, `R-CORE-02`, `R-CORE-12`).
- **Associated Commits**: `b30aa3e` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem**:
  1. `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts:30` falls back to hardcoded demo UUID `0192c4e0-0000-7000-8000-000000000201` whenever `activeWorkspaceId` is `undefined` before `PlatformSetupProvider` finishes hydrating workspaces on mount. As a result, `useEffect` fires `GET /api/v1/gates/human/evaluations` and `GET /api/v1/jira/actions/staged` with that nonexistent UUID, producing `404` responses in API logs.
  2. In `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`, `reloadColdFromPg(page)` clears `localStorage` (`activeScopeId` resets to `scope-global`). Per `resolveEffectiveWorkspaceId` in `apps/web/src/components/shellUnifiedScope.ts`, `scope-global` resolves to the user's `PRIVATE_USER` personal workspace rather than `ws-gates-e2e`, so `/gates` queries the personal workspace (`200 {"evaluations": []}`) instead of `ws-gates-e2e`.
- **Architecture Decision (Case A — `route: direct`)**:
  - `resolveEffectiveWorkspaceId` behavior for `scope-global` is intentional across the application (Stories 24.5 / 25.1; also followed by `02-assistant-streaming-and-folders.spec.ts` and `22-assistant-tool-loop-approval-and-reattach.spec.ts`).
  - No changes to `shellUnifiedScope.ts` or backend `ScopeAccessGuard` are required; cross-workspace isolation remains strictly enforced.
  - Fix is localized to the `/gates` feature (`useGatesAdaptiveHumanReview.ts`, `GatesAdaptiveHumanReviewSection.tsx`, `GatesAdaptiveReviewHeaderCard.tsx`, `gates/index.tsx`), a dedicated Vitest test, and `06-gates-review-and-anti-rubber-stamping.spec.ts`.

### 1.2 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | While auth session or workspace setup hydration is in progress, or when `activeWorkspaceId` is empty/undefined, `useGatesAdaptiveHumanReview` issues zero network requests and never sends fallback UUID `0192c4e0-0000-7000-8000-000000000201`. |
| AC2 | Once auth and workspace hydration complete with a valid `activeWorkspaceId`, `useGatesAdaptiveHumanReview` loads persisted human gate evaluations and staged Jira actions for that workspace, clears stale state when unhydrated, and ignores out-of-order responses from previous workspaces. |
| AC3 | `06-gates-review-and-anti-rubber-stamping.spec.ts` selects `ws-gates-e2e` before opening review and re-selects `ws-gates-e2e` via `selectWorkspaceInSidebar` after `reloadColdFromPg`, verifying PG18 persistence with zero `404` on `0192c4e0-0000-7000-8000-000000000201`. |
| AC4 | Targeted Playwright E2E specs (`06`, `16`, `18`, `21` under `--project=desktop-cockpit`) pass `12/12`, Vitest + typecheck pass, and all static/impact/docs/lint gates pass with all modified/created files `<= 300` lines. |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

- [x] Guard `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` (`isWorkspaceHydrating`, empty `activeWorkspaceId`, cancellation token, `canOpenReview`, zero hardcoded fallback UUID) and wire `isWorkspaceHydrating` + `authEmail` through `gates/index.tsx`, `GatesAdaptiveHumanReviewSection.tsx`, and `GatesAdaptiveReviewHeaderCard.tsx`.
- [x] Add focused Vitest unit test `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` proving zero requests before hydration and proper fetching/switching once hydrated.
- [x] Update `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` to select `ws-gates-e2e` via `selectWorkspaceInSidebar` on `/gates` and after `reloadColdFromPg`, asserting zero `404` responses containing `0192c4e0-0000-7000-8000-000000000201`.
- [x] Run Vitest, typecheck, and targeted Playwright E2E (`06`, `16`, `18`, `21` on `--project=desktop-cockpit`, `12/12` pass, zero `404` on fallback UUID in API logs).
- [x] Mark `ACTION_ITEM-32.3` `done` and archive into `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`, run all verification gates, record telemetry in §3.4, and commit cleanly.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Concise Summary |
| :--- | :--- | :--- |
| `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` | Modified (`295` L `<= 300 L`) | Removed hardcoded fallback UUID `0192c4e0-0000-7000-8000-000000000201`; gated queries and all 4 mutation handlers on `canOperate` (`!isHydrating && isAuthenticated && !isWorkspaceHydrating && workspaceId.length > 0`); added `contextEpochRef` + `isMountedRef` + `busyRef` guards, synchronous context reset, `onFeedbackRef`, and partial Jira commit failure reporting. |
| `apps/web/src/features/gates/gatesHumanReviewSeedPayloads.ts` | Created (`64` L `<= 300 L`) | Extracted `buildLargeSectionText` and `buildOpenHumanReviewPayloads` to keep `useGatesAdaptiveHumanReview.ts` under `300 L`. |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` | Modified (`131` L `<= 300 L`) | Added `isWorkspaceHydrating` prop and forwarded `canOpenReview` to `GatesAdaptiveReviewHeaderCard`. |
| `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` | Modified (`93` L `<= 300 L`) | Disabled and dimmed (`opacity: 0.6`) `gates-open-human-review-btn` until `canOpenReview` is true. |
| `apps/web/src/features/gates/index.tsx` | Modified (`113` L `<= 300 L`) | Passed `authEmail` to `resolveEffectiveWorkspaceId`, removed `workspaces[0]` fallback, and wired `isWorkspaceHydrating={isInitialLoading}` from `usePlatformSetup()`. |
| `apps/web/src/i18n/locales/feature_cockpit_gates_labels{.ts,_en.ts,_fr.ts}` | Modified (`121`/`225`/`226` L) | Added bilingual `finalizeJiraCommitErrorTemplate` for partial Jira commit failure after gate `PASS`. |
| `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` | Created (`218` L `<= 300 L`) | Vitest hook test proving zero API requests while unauthenticated/hydrating/blank, token-rotation & inline-callback stability, immediate state clearing on switch/unhydration, and zero fallback-UUID usage. |
| `apps/web/src/__tests__/gates-human-review-mutations-and-panel.test.tsx` | Created (`238` L `<= 300 L`) | Vitest component & race suite covering disabled/dimmed CTA gating, duplicate-submit guard, workspace-switch stale POST discard, and partial Jira commit failure handling. |
| `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` | Modified (`185` L `<= 300 L`) | Added `watchUnexpectedPageAndApiErrors` (allowing only `/finalize` `422`), workspace-filtered Step 4 `apiGet`, personal-workspace isolation assertion after `reloadColdFromPg` before re-selecting `ws-gates-e2e`, and zero fallback-UUID `404` assertion. |
| `docs/implementation-artifacts/{sprint-status.yaml,archive/sprint-status-epics-01-32-archive.yaml}` & generated site docs | Modified | Marked `ACTION_ITEM-32.3` `done` and archived cleanly; logged follow-up `ACTION_ITEM-32.4` (`open`, `P3`) for `WorkflowFiveBlocksCanvas.tsx:37`; synced manifest/HTML via `pnpm site:sync`. |

### 3.2 Quantitative Metrics & Static Quality
- **Vitest (`pnpm --filter @orcia/web test`)**: **`105` test files / `380` tests passed** in `54.77s`.
- **TypeScript (`pnpm --filter @orcia/web typecheck`)**: **`tsc --noEmit` passed** (`0` errors).
- **Static & Hygiene Gates**:
  - `pnpm site:sync && pnpm site:check`: **PASS** (`265` reports, `29` routes, `134` UI primitives, `66/66` live capabilities).
  - `scripts/check_implementation_docs.py`: **PASS** (`265` TLRs compliant).
  - `scripts/check_agent_rules.py`: **PASS** (`AGENTS.md=3927 B <= 4096 B`).
  - `scripts/lint_tests.py`: **PASS** (`0` strict violations, ratio `0.59`).
  - `tests/unit/tooling/test_generate_capabilities_index.py`: **4 passed** (`0` live/archive overlaps).
  - `scripts/agent_check.py static`: **PASS** (`12` gates in `23.61s`).
  - `scripts/agent_check.py impact`: **PASS** (`5` py + `1` vitest pkg(s) in `63.25s`, baseline commit `6e4bfe8`).

### 3.3 Playwright E2E Results (`--project=desktop-cockpit`)
- **Command**: `pnpm --filter @orcia/web exec playwright test --project=desktop-cockpit e2e/06-gates-review-and-anti-rubber-stamping.spec.ts e2e/16-ai-models-reindex-connectors-and-broker.spec.ts e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts --reporter=list`
- **Outcome**: **`12/12` passed (`2.2m`)** across all 4 specs (`06`, `16`, `18`, `21`).
- **Fallback-UUID `404` Verification**: `grep -c "0192c4e0-0000-7000-8000-000000000201"` over the complete Playwright + API server log returned **`0`**, `fallbackUuid404s` asserted `[]`, and `unexpectedErrors` asserted `[]`.

### 3.4 Empirical Token Telemetry (`scripts/agent_token_report.py`)
- **Measured Run (`--conv f421d80b-4655-44cc-925e-812f92eb0e76`, post-remediation snapshot at turn 50)**:
  - Conversations: `1`, Turns: `50` (initial `19` turns + Winston Round 1 & Round 2 remediation)
  - Billed Input: `7,285,533` (fresh: `808,140`, cached: `6,477,393`, avg/turn: `145,711`)
  - Output: `76,337`
  - Duplicate `read_file`: **`3.7%` (`1/27`)**, `generated/` reads: `0`

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 14 | 2,316,614 |
| `other_tool` | 4 | 597,168 |
| `read_src` | 6 | 714,242 |
| `read_test` | 4 | 239,863 |
| `run_test_or_check` | 6 | 900,152 |
| `shell_explore` | 9 | 1,463,048 |
| `write_src` | 2 | 217,731 |
| `write_test` | 5 | 836,715 |

### 3.5 Architect Diff Review (`bmad-architect-worker`, `pro`)
- **Round 1 Verdict** (`6e4bfe8`): `CHANGES_REQUIRED` — 3 Majors (cross-workspace stale UI state & unguarded in-flight mutations, missing `isAuthenticated` & `isHydrating` gates, Vitest/E2E assertion gaps) + 5 Minors (`onFeedback` ref stability, `accessToken` dependency churn, partial Jira commit error UX, disabled button opacity, pre-switch `scope-global` isolation check) + logged `ACTION_ITEM-32.4` (`WorkflowFiveBlocksCanvas.tsx:37`).
- **Round 2 Verdict** (`6dbd4c1b-b4b8-4f87-90ce-aff0fa7eb431`): **`APPROVED`** — Confirmed all 3 Majors and Minors #1–#5 resolved cleanly, all modified/created files `<= 300 L`, monotonic test assertions, and `ACTION_ITEM-32.4` tracked in `sprint-status.yaml`.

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
| `apps/web/src/features/gates/useGatesAdaptiveHumanReview.ts` | Modified (`239` L `<= 300 L`) | Removed hardcoded fallback UUID `0192c4e0-0000-7000-8000-000000000201`; gated queries and `handleOpenHumanReview` on `isHydrating === false && !isWorkspaceHydrating && workspaceId.length > 0`; added cancellation guard and `canOpenReview`. |
| `apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx` | Modified (`131` L `<= 300 L`) | Added `isWorkspaceHydrating` prop and forwarded `canOpenReview` to `GatesAdaptiveReviewHeaderCard`. |
| `apps/web/src/features/gates/GatesAdaptiveReviewHeaderCard.tsx` | Modified (`92` L `<= 300 L`) | Disabled `gates-open-human-review-btn` until `canOpenReview` is true (default `true`). |
| `apps/web/src/features/gates/index.tsx` | Modified (`113` L `<= 300 L`) | Passed `authEmail` to `resolveEffectiveWorkspaceId`, removed `workspaces[0]` fallback, and wired `isWorkspaceHydrating={isInitialLoading}` from `usePlatformSetup()`. |
| `apps/web/src/__tests__/use-gates-adaptive-human-review-hydration.test.tsx` | Created (`206` L `<= 300 L`) | Vitest hook test proving zero API requests before auth/workspace hydration, zero fallback UUID usage, and stale-response cancellation on workspace switch. |
| `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` | Modified (`179` L `<= 300 L`) | Selected `ws-gates-e2e` on `/gates` and re-selected `ws-gates-e2e` via `selectWorkspaceInSidebar` after `reloadColdFromPg`; asserted zero `404` responses containing `0192c4e0-0000-7000-8000-000000000201`. |
| `docs/implementation-artifacts/{sprint-status.yaml,archive/sprint-status-epics-01-32-archive.yaml}` & generated site docs | Modified | Marked `ACTION_ITEM-32.3` `done` and archived it cleanly with zero overlap; synced manifest/HTML via `pnpm site:sync`. |

### 3.2 Quantitative Metrics & Static Quality
- **Vitest (`pnpm --filter @orcia/web test`)**: **`104` test files / `377` tests passed** in `60.14s`.
- **TypeScript (`pnpm --filter @orcia/web typecheck`)**: **`tsc --noEmit` passed** (`0` errors).
- **Static & Hygiene Gates**:
  - `pnpm site:sync && pnpm site:check`: **PASS** (`265` reports, `29` routes, `134` UI primitives, `66/66` live capabilities).
  - `scripts/check_implementation_docs.py`: **PASS** (`265` TLRs compliant).
  - `scripts/check_agent_rules.py`: **PASS** (`AGENTS.md=3927 B <= 4096 B`).
  - `scripts/lint_tests.py`: **PASS** (`0` strict violations, ratio `0.59`).
  - `tests/unit/tooling/test_generate_capabilities_index.py`: **4 passed** (`0` live/archive overlaps).
  - `scripts/agent_check.py static`: **PASS** (`12` gates in `41.28s`).
  - `scripts/agent_check.py impact`: **PASS** (`5` py + `1` vitest pkg(s) in `63.25s`).

### 3.3 Playwright E2E Results (`--project=desktop-cockpit`)
- **Command**: `pnpm --filter @orcia/web exec playwright test --project=desktop-cockpit e2e/06-gates-review-and-anti-rubber-stamping.spec.ts e2e/16-ai-models-reindex-connectors-and-broker.spec.ts e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts --reporter=list`
- **Outcome**: **`12/12` passed (`2.5m`)** across all 4 specs (`06`, `16`, `18`, `21`).
- **Fallback-UUID `404` Verification**: `grep -c "0192c4e0-0000-7000-8000-000000000201"` over the complete Playwright + API server log returned **`0`**, and `fallbackUuid404s` in `06-gates` asserted `[]`.

### 3.4 Empirical Token Telemetry (`scripts/agent_token_report.py`)
- **Measured Run (`--conv f421d80b-4655-44cc-925e-812f92eb0e76`, pre-closure snapshot at turn 19)**:
  - Conversations: `1`, Turns: `19` (`< 50` target)
  - Billed Input: `1,795,342` (fresh: `314,815`, cached: `1,480,527`, avg/turn: `94,492`)
  - Output: `34,629`
  - Duplicate `read_file`: **`0.0%` (`0/21`)**, `generated/` reads: `0`

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 3 | 349,679 |
| `other_tool` | 1 | 86,590 |
| `read_src` | 3 | 234,634 |
| `read_test` | 4 | 239,863 |
| `run_test_or_check` | 3 | 356,470 |
| `shell_explore` | 3 | 341,417 |
| `write_src` | 1 | 90,960 |
| `write_test` | 1 | 95,729 |

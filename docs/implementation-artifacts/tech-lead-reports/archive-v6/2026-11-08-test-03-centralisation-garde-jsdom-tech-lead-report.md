# 2026-11-08 — TEST-03: Removal of the `isJsdom` Blind Spot and Injectable HTTP/SSE Transport under Vitest

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-03-centralisation-garde-jsdom` (`Cross-Cutting Adjustment` — tests/refactoring, `Epic 13`, ticket `TEST-03`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`
- **Dedicated Branch**: `test/e2e-coverage-plan`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)
- 44 occurrences of `isJsdom` (11 files in `apps/web/src`) bypassed `@orcia/api-client` under Vitest: "F5 reload survival" tests only proved `localStorage` (guardrail #3 in `AGENTS.md`), and `useAssistantStreamingTurn.ts` fabricated a dummy response (`jsdomReply`) directly in production code.
- **2-step engineering decision**:
  - **Step 1**: centralize the 9 inline detections in `apps/web/src/lib/runtimeEnv.ts` and add the `runtime-env-guard-audit.test.ts` audit.
  - **Step 2 (`TEST-03` closure)**: remove all `if (isJsdom)` / `if (!isJsdom)` bypasses from the 10 production files in `apps/web/src/` (`ShellContainer.tsx`, `platformSetupStore.tsx`, `features/inbox/index.tsx`, `features/inbox/useAssistantStreamingTurn.ts`, `features/catalog/index.tsx`, `features/catalog/useManagedAgentsAndSkills.ts`, `features/gates/index.tsx`, `features/gates/OrciaDocumentationProcessCard.tsx`, `features/workspaces/index.tsx`, `routes/SettingsPacksSection.tsx`, `routes/SettingsAiModelsSection.tsx`) and install a mocked HTTP/SSE transport at the `fetch` level in `apps/web/src/__tests__/vitest.setup.ts` (`vitest.config.ts`).

## 2. Implementation Plan
- Create `apps/web/src/__tests__/vitest.setup.ts` intercepting `globalThis.fetch` for `/api/v1/*` endpoints (including the `ReadableStream` SSE stream `POST /api/v1/assistant/three-speed/stream` and persisted state `PUT/GET /api/v1/bootstrap/platform-setup-state`, `GET/POST /api/v1/agents-and-skills`, etc.).
- Remove all `isJsdom` / `jsdomReply` branches from the 10 production files in `apps/web/src/`.
- Harden `runtime-env-guard-audit.test.ts`: verify (1) that no file outside `__tests__/` and `lib/runtimeEnv.ts` imports or uses `isJsdomRuntime` / `/jsdom/i`, and (2) that a `mutation -> unmount -> localStorage.clear() -> render` cycle properly rehydrates state via `GET /api/v1/bootstrap/platform-setup-state` and that sending a turn to My Assistant goes through `POST /api/v1/assistant/three-speed/stream`.

## 3. Summary of Changes & Results (Post-Implementation)
- **Zero `isJsdom` bypasses in production**: removal of all `isJsdom` / `isJsdomRuntime()` branches and `jsdomReply` in `ShellContainer.tsx`, `platformSetupStore.tsx`, `features/inbox/index.tsx`, `features/inbox/useAssistantStreamingTurn.ts`, `features/catalog/index.tsx`, `features/catalog/useManagedAgentsAndSkills.ts`, `features/gates/index.tsx`, `features/gates/OrciaDocumentationProcessCard.tsx`, `features/workspaces/index.tsx`, `routes/SettingsPacksSection.tsx`, and `routes/SettingsAiModelsSection.tsx`.
- **Vitest HTTP/SSE Transport (`src/__tests__/vitest.setup.ts`)**: deterministic interception of `globalThis.fetch` for `/api/v1/*`, including the `ReadableStream` SSE stream `POST /api/v1/assistant/three-speed/stream` and configuration state (`GET/PUT /api/v1/bootstrap/platform-setup-state`, `GET/POST /api/v1/agents-and-skills`).
- **Validation**: `tsc --noEmit` and `check-feature-boundaries.mjs`: OK; Vitest `apps/web`: **6 files / 43 passing tests** (including 3 in `runtime-env-guard-audit.test.ts` proving the absence of `isJsdomRuntime` in production and HTTP rehydration after clearing local cache).

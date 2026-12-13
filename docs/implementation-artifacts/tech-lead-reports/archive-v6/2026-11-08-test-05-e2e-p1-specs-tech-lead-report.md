# 2026-11-08 — TEST-05: Playwright E2E P1 Specs (Gates, My Workspaces, Agents)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-05-e2e-p1-specs` (`Cross-Cutting Adjustment` — tests, `Epic 13`, ticket `TEST-05`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; covers in `runtime` CAP-050/051 (BU/team), CAP-080 (workspace), CAP-090 (agents)
- **Dedicated Branch**: `test/e2e-coverage-plan`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Continuation of `TEST-04`: cover P1 journeys (gates, My Workspaces/DNA/glossary, agents/skills/MCP) on the isolated E2E stack, without fixtures or mocking.
- Finding during exploration (cf. §3): some target journeys have **no mounted UI** or require an already-selected workspace; they are tracked rather than mocked.

### 1.2 Exploration, GitNexus Impact, Factoring & Debt
- **GitNexus**: Playwright specs only; no application symbols modified.
- **Factoring**: `e2e/support/orgAndWorkspace.ts` (`createBuAndTeamViaUi`, `createWorkspaceViaUi`) reused by specs 07/08; Playwright timeout raised to 90 s (input flow ≈ 20 s).
- **Observed pitfall**: `locator.click()` without a timeout waits until the test timeout → always bound probes.

---

## 2. Implementation Plan
- 2.4: `06-gates-review-and-anti-rubber-stamping`, `07-spaces-org-and-workspace-persistence`, `08-agents-skills-persistence`.

---

## 3. Summary of Changes & Results (Post-Implementation)

| Spec | Status | Capabilities / Defect |
| :--- | :--- | :--- |
| `06-gates-review-and-anti-rubber-stamping` | ⏸️ `test.fixme` — **BUG-E2E-05**: `CognitiveReviewBriefingGrid` / `ChunkValidationCard` not mounted in `apps/web` | CAP-032 (not covered) |
| `07-spaces-org-and-workspace-persistence` | ✅ BU + team + workspace created via UI → persisted (`platform-setup-state`) and displayed again after F5 without localStorage | CAP-050/051, CAP-080 |
| `08-agents-skills-persistence` | ✅ agent created (POST 2xx) → displayed again after F5 without localStorage | CAP-090 |

- **Not covered**: Starlark compilation / FIFO glossary (promotion) — the `DnaStarlarkCompilerAndGlossaryLifecycleView` view is not reachable without workspace selection (`workspace-tab-GLOSSARY_RULES` tab missing after creation, list "All (0)"); 4-step MCP test bench not exercised → to be picked up (`TEST-06`/`TEST-10`).
- No application code modified.

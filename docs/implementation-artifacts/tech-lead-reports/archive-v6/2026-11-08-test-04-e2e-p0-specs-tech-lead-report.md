# 2026-11-08 — TEST-04: Playwright E2E P0 Specs (Day 0 / F5, My Assistant, Human-Led, Multi-Actor, Mobile)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-04-e2e-p0-specs` (`Cross-Cutting Adjustment` — tests, `Epic 13`, ticket `TEST-04`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; promotes covered capabilities to `runtime` (see §3)
- **Dedicated Branch**: `test/e2e-coverage-plan`
- **Incremental Delivery**: one commit per passing spec (04a…04e).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Guardrail #3 in `AGENTS.md` (F5 reload survival) was not actually proven: Vitest tests are cut off from the network (`isJsdom`). A real browser against the E2E stack (TEST-01) proves the `UI → api-client → FastAPI → PostgreSQL 18` round-trip.
- Real screens are driven by data created through the UI (first administrator, etc.): the specs create their data via the UI, with no fixtures or mocking.

### 1.2 Exploration, GitNexus Impact, Refactoring & Debt
- **GitNexus**: Playwright specs only; if a spec reveals a product defect, it is logged (ticket) — no silent fix in this batch.
- **Factoring**: helpers `e2e/support/day0.ts` (reset) and `e2e/support/firstAdmin.ts` (first admin creation via the UI).
- **Product observation**: first-admin creation is "fire-and-forget" on the UI side (`platformSetupStore.createPlatformAdmin`, `.catch(() => undefined)` on fallback); persistence is asynchronous → specs poll (`expect.poll`) the `accostage-status` state.

---

## 2. Implementation Plan
- 2.4: `e2e/01-day0-boot-and-f5-persistence.spec.ts`, `02-assistant-streaming-and-folders.spec.ts`, `03-human-led-…`, `04-multi-actor-…`, `05-mobile-companion-…`; executed on the isolated stack, 2 viewports.

---

## 3. Summary of Changes & Results (Post-Implementation)

*Updated spec by spec.*

| Spec | Status | Capabilities Covered |
| :--- | :--- | :--- |
| `01-day0-boot-and-f5-persistence` | ✅ 4/4 (2 viewports) | CAP-004, CAP-005, CAP-061 |
| `02-assistant-streaming-and-folders` | ✅ LLM turn (cassette) 2 viewports; ⚠️ folder/F5 in `test.fail` → **BUG-E2E-01** | CAP-070..074 (partial) |
| `03-human-led-anchor-and-arbitration` | ⏸️ `test.fixme` — **BUG-E2E-02** (components not mounted in `apps/web`) | CAP-023 (not covered) |
| `04-multi-actor-claim-sse` | ✅ exclusive claim 200/409 + SSE replay; ⚠️ real-time push in `test.fail` → **BUG-E2E-03** | CAP-040 (partial) |
| `05-mobile-companion-and-rgaa` | ✅ `isDirty` guard (Escape → alertdialog) + zero mobile overflow | CAP-042, CAP-100 |

### Overall Results
- Suite `01..05`: passing specs; product defects **acknowledged and tracked** (`test.fail` / `test.fixme`) rather than masked.
- **Defects revealed by E2E tests** (`P0` tickets in `sprint-status.yaml`):
  - `BUG-E2E-01` Assistant folders not rehydrated from PostgreSQL after F5;
  - `BUG-E2E-02` `HumanLedAnchorCard` / `ArbitrationTieBreakCard` not mounted (Epic 3 unusable in the portal);
  - `BUG-E2E-03` `/api/v1/events/stream` = replay on connect, no push < 500 ms;
  - `BUG-E2E-04` default `marc` identity without token + dummy in-memory seed notifications (security / zero fake data).
- Spec 04: executed once (limited in-memory OPEN notifications stock, cf. BUG-E2E-04).
- Out of scope: `READ_ONLY_OBSERVER` observer (no observer persona available) → picked up by `TEST-09`.

# 2026-11-08 — TEST-06: Playwright E2E P2 Specs (pack-builder + ⓘ help, ⌘K, screens without 5xx)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-06-e2e-p2-specs` (`Cross-Cutting Adjustment` — tests, `Epic 13`, ticket `TEST-06`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; covers CAP-062, CAP-064, CAP-083 (partial), and error-free server loading for screens CAP-002/010/011/052-058/065/200
- **Dedicated Branch**: `test/e2e-coverage-plan`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Continuation of `TEST-04/05`: cross-auditing against `capabilities.yaml` showed capabilities without any E2E coverage (Configuration, Ontology, Catalog, Activity Log, Costs). A "screens without 5xx" spec protects them at low cost.

### 1.2 Exploration, GitNexus Impact, Factoring & Debt
- **GitNexus**: Playwright specs only; no application symbols modified.
- **Factoring**: `e2e/support/apiErrors.ts` (`watchApiServerErrors`) — collects `/api/*` responses ≥ 500.

---

## 2. Implementation Plan
- 2.4: `09-pack-builder-and-contextual-help`, `10-command-palette-search`, `11-screens-smoke-without-server-errors`.

---

## 3. Summary of Changes & Results (Post-Implementation)

| Spec | Status | Capabilities / Defect |
| :--- | :--- | :--- |
| `09-pack-builder-and-contextual-help` | ✅ Process screen (ORCIA pack) + toggleable contextual help column, zero 5xx | CAP-064, CAP-083 (partial) |
| `10-command-palette-search` | ✅ Ctrl+K / input / Escape; ⚠️ Speed 2 federated search in `test.fail` → **BUG-E2E-06** (422 + fabricated local result) | CAP-062 |
| `11-screens-smoke-without-server-errors` | ✅ 7 screens (cockpit, configuration, ontology, catalog, activity, costs, help) without 5xx | CAP-002/010/011/052-058/065/200 |

- **Not covered**: pack creation/validation via the studio (process 1→5) and replay after Permission Broker (UJ-7); `PermissionBrokerCard` to be searched in the portal (probably not mounted, to be qualified).
- No application code modified.

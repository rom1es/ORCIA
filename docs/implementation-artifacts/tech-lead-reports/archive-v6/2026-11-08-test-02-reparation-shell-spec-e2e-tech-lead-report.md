# 2026-11-08 — TEST-02: Rewriting `shell.spec.ts` on the Real 4-Zone Shell (Epic 12)

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-test-02-reparation-shell-spec-e2e` (`Cross-Cutting Adjustment` — tests, `Epic 13`, ticket `TEST-02`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification `hygiene`; covers in E2E `CAP-060` (4-zone shell) and `CAP-061` (Day 0 onboarding)
- **Dedicated branch**: `test/e2e-coverage-plan`
- **Associated commits**: to be filled in.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- `apps/web/e2e/shell.spec.ts` ($\approx 130$ lines) targeted the legacy Epics 1–2 shell: `sidebar-nav-item-*`, `global-sidebar`, `assistant-dock`, 8 "Cockpit & Chat…" labels, `?fixture=test` mode, simulation buttons (`simulate-permission-denied-confluence-btn`…).
- This is **not** a simple selector substitution: the real shell is `FourZoneDirectionCShell` (`eight-menu-item-*`, `four-zone-*`), the "fixture" mode and fake data were **purged** (2026-11-05 report, zero-mock-data policy), and the simulated Catalog/Ontology/Bootstrap/Gates journeys no longer exist in that form.
- Business journeys are taken over, against the real stack (`TEST-01`), by `TEST-04` to `TEST-06`; `TEST-02` therefore only covers the **shell structure** and the Day 0 state.

### 1.2 Exploration, GitNexus Impact, Factorization & Debt
- **GitNexus**: no application symbols modified (Playwright spec only) $\rightarrow$ zero impact.
- **Real selectors** (`FourZoneDirectionCShell.tsx`): `four-zone-direction-c-shell`, `four-zone-top-header-bar`, `four-zone-sidebar` (`data-rail-collapsed`), `four-zone-central-workspace`, `eight-menu-item-{cockpit,assistant,processes,agents,spaces,finops,configuration,help}` (`data-disabled-reason`, `aria-disabled` on Day 0), `sidebar-rail-toggle-btn`, shortcut `[`, `topbar-contextual-help-toggle` / `four-zone-contextual-help-column`.
- **Debt**: removal of an obsolete test whose functional assertions (catalog, ontology, bootstrap, gates) are to be rebuilt in `TEST-04..06`; recorded in those tickets' descriptions.

---

## 2. Implementation Plan
- 2.1 / 2.2 / 2.3: not applicable.
- 2.4: rewrite `apps/web/e2e/shell.spec.ts` (Day 0 reset via `resetDay0()`, first-admin modal, 4 zones, 8 entries without numeric prefixes, disabled Day 0 state, `[` shortcut, help column); run on `desktop-cockpit` and `mobile-companion` (viewport-adapted assertions).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files
| File | Kind | Description |
| :--- | :--- | :--- |
| `apps/web/e2e/shell.spec.ts` | Rewrite | Legacy fake journey ($\approx 130$ l., `sidebar-nav-item-*`, `?fixture=test`) replaced by 4 tests on the real stack: 4 zones + 8 entries without numeric prefix, disabled entries on Day 0 (`data-disabled-reason`), `[` shortcut, accessible Day 0 modal (`role=dialog`, `aria-modal`) blocking the shell |

### 3.2 Results
- `playwright test e2e/shell.spec.ts`: **7 passed, 1 skipped** (`[` shortcut: desktop only), 2 viewports, ~36s; `tsc --noEmit` executed.
- First attempt: a "collapse button" test failed because the Day 0 modal **intercepts** clicks — expected behavior; replaced with an explicit assertion of the blocking behavior.
- The functional journeys from the old spec (catalog, ontology, bootstrap, gates) are not ported here: they relied on purged fake data; they are to be rebuilt in `TEST-04..06`.
- No application code modified; `gitnexus_detect_changes` not applicable.

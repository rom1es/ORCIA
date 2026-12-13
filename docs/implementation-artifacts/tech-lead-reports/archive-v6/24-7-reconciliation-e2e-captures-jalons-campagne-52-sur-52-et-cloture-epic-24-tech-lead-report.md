# Tech Lead Report — Story 24.7: E2E Selector Reconciliation, Milestone Captures, Frozen `52/52` Campaign & Epic 24 Closure

- **Story:** `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` (Epic 24 — Wave 2 `P0` Validation & Closure)
- **Date:** 2026-11-20
- **Status:** Done (`done`) (initialized by `Story 23.8`, validated `Case A — Clôture Epic 24 sans Epic 25` via Sally × Winston counter-audit)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-11`, `REM24-12`, **`USER24-BUG-1..6`** | E2E Failures `18#1 #41`, `07 #16` + global `52/52` Desktop revalidation | Finding `UX23-17` (`P3`) + counter-audit `0 P0 / 0 P1` | Diagnostics `ARCH24-06`, `ARCH24-12`
- **Capability(ies) (`capabilities.yaml`):** `CAP-002`, `CAP-080` (`2` directly assigned capabilities + final promotion of the `25` Desktop capabilities to `runtime`; `CAP-042` retained under `ACTION_ITEM-23.6`)
- **Classification:** `feature` (strict E2E reconciliation, milestone visual proof & conditional closure)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
Once Waves `0` (`Stories 24.1..24.3`) and `1` (`Stories 24.4..24.6`) were delivered, two root causes residing strictly in the E2E harness plus the final proof requirement remained to be addressed before closing Epic 24:
1. **Ambiguous E2E selectors (`18#1 #41`, `07 #16` / `ARCH24-06`):**
   - In `apps/web/e2e/support/workspaceAndCatalogHelpers.ts:126-130` (`157` L), `openCatalogOrAgentsPage` waits for the `agents-and-skills-manager-view` selector even when opening `/catalog` (where `catalog-explorer-panel` is mounted), causing a systematic timeout on `18#1 #41`.
   - In `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts:42` (`59` L), the Playwright locator is not scoped to `page.getByRole("main")`, colliding with sidebar menu or breadcrumb labels (`07 #16`).
2. **Rich business-state captures & final `52/52` proof (`UX23-17`, `REM24-12`):**
   - Captures `00 #3/#4` and `04 #12` must await full stabilization of the established business surface, and milestone captures (`< 450 KB`) must visually prove the `11`-step VSM studio, HITL drawer, and tripartite/waivers view (`milestone-*.png`).
   - The final frozen campaign `--project=desktop-cockpit --retries=0 --max-failures=0` without `ORCIA_E2E_SEED_FIXTURES` must be archived in `docs/implementation-artifacts/e2e-campaign-epic-24/` with Sally × Winston counter-audit confirming **`52/52` PASS Desktop (`0 failed`, `0 timedOut`, `3 skipped` `mobile-only`, `0 flaky`)**, **`0 P0 / 0 P1`**, and effective visual resolution of the `6` user-reported issues `USER24-BUG-1..6`.

**Acceptance Criteria:** `100%` (`52/52`) Desktop scenarios PASS with zero retries or bypasses, `100%` of captures `< 450 KB` including new milestones, `0` `P0`/`P1` findings in Sally × Winston counter-audit, promotion of the `25` `failed_e2e` Desktop capabilities to `runtime` (`64/65` with `CAP-042` retained under `ACTION_ITEM-23.6`), and final closure of Epic 24 without an infinite Epic 25 loop.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `CatalogExplorerPanel` (`packages/ui/src/shell/CatalogExplorerPanel.tsx:49`, `310` L): `impactedCount: 261`, `risk: "CRITICAL"` — verifies presence of the expected `data-testid="catalog-explorer-panel"` on `/catalog`.
- Direct inspection of targeted E2E files: `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` (`157` L, `L126-130`), `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` (`59` L, `L42`), `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` (`179` L).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Centralized E2E↔UI synchronization:** verify that the `e2e-testids-sync-audit.test.ts` audit validates exact mapping between `catalog-explorer-panel` (`/catalog`) and `agents-and-skills-manager-view` (`/agents`) in `workspaceAndCatalogHelpers.ts`.
- **Shared `< 450 KB` milestone capture utility:** reuse the existing Playwright capture helper without duplicating resize/compression logic across specs `00`, `04`, `06`, `17`, `20`.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
- No new tables in `24.7`; mandatory execution of `pnpm db:reset` before the final campaign to guarantee Day 0 ground truth (`0` users, `0` hidden fixtures).

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
- No functional adjustments expected if `24.1..24.6` are compliant; final verification of `lint-imports` and Outbox events generated during the E2E campaign.

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
- Final verification of the `0-diff` OpenAPI gate, `/readyz` / `/healthz` availability, and `5xx`-free behavior across all `55` campaign scenarios.

### 2.4 Vite + TanStack Router SPA & E2E Tests (`apps/web/e2e`)
1. Fix `openCatalogOrAgentsPage` in `apps/web/e2e/support/workspaceAndCatalogHelpers.ts:126-130` (`157` L) to wait for `[data-testid="catalog-explorer-panel"]` on `/catalog` and `[data-testid="agents-and-skills-manager-view"]` on `/agents`.
2. Scope the selector in `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts:42` (`59` L) to `page.getByRole("main")`.
3. Stabilize `00 #3/#4` and `04 #12` captures after full business-surface rendering and add `milestone-*.png` captures (`< 450 KB`) for `11`-step VSM (`20`), HITL drawer (`06`), and tripartite/waivers (`17`).
4. Run the frozen campaign `--project=desktop-cockpit --retries=0 --max-failures=0` without `ORCIA_E2E_SEED_FIXTURES`, archive `playwright-results.json`, `manifest.jsonl`, `< 450 KB` PNG captures, report, and Sally × Winston counter-audit in `docs/implementation-artifacts/e2e-campaign-epic-24/` (verifying in particular visual resolution of all 6 user fixes `USER24-BUG-1..6`).

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** full `pytest --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90` + `lint-imports` + `capabilities.yaml` traceability tests.
- **Layer 2 (Real PG18 `testcontainers` Integration):** full PostgreSQL 18 + Redis + SeaweedFS integration suite.
- **Layer 3 (React Components):** `pnpm turbo run lint typecheck test` including `zero-dead-buttons-and-silent-catches-audit.test.tsx` and `e2e-testids-sync-audit.test.ts`.
- **Layer 4 (Full Campaign Playwright E2E):** **`52/52` PASS Desktop (`0 failed`, `0 timedOut`, `3 skipped` `mobile-only`, `0 flaky`)** and Sally × Winston visual counter-audit **`0 P0 / 0 P1`** across `100%` of captures.
- **Layer 5 (Registries, Docs & Security):** promotion of the `25` capabilities to `runtime` (`64/65` with `CAP-042` on `ACTION_ITEM-23.6`), `check_implementation_docs.py`, `pnpm site:sync && pnpm site:check` (`0` errors), `lint_spine.py`.

---

## 3. Summary of Changes & Results

### 3.1 Developed & Modified Files
| File / Component | Action Performed | Status |
|---|---|---|
| `apps/web/e2e/support/workspaceAndCatalogHelpers.ts` | Distinguished `/catalog` (`catalog-explorer-panel`) vs `/agents` (`agents-and-skills-manager-view`) in `openCatalogOrAgentsPage` (`L126-130`, `18#1 #41`, `ARCH24-06`) | `Done` |
| `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` | Scoped `L42` selector to `page.getByRole("main").getByText("Espace E2E Comptabilité").first()` (`07 #16`) | `Done` |
| `apps/web/e2e/support/e2eCaptureFixture.ts`, `00-stack-smoke.spec.ts`, `04-multi-actor-claim-sse.spec.ts` | Awaited disappearance of `auth-hydrating-loader` and prior UI authentication on `00 #3/#4` and `04 #12` (`UX23-17`) | `Done` |
| `apps/web/e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts` | Aligned `/catalog` PG18 SQL assertions on `catalog_items`, `connector_schemes`, and `declarative_pack_bundles` | `Done` |
| `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts`, `17-workspace-...`, `20-process-studio-...` | Added `3` milestone captures `milestone-gates-hitl-drawer.png`, `milestone-ontology-tripartite-waivers.png`, `milestone-vsm-11-steps.png` (`< 450 KB`) | `Done` |
| `docs/implementation-artifacts/e2e-campaign-epic-24/` | Frozen campaign `--project=desktop-cockpit --retries=0 --max-failures=0` without `ORCIA_E2E_SEED_FIXTURES`: `playwright-results.json`, `manifest.jsonl` (`55`), `61` PNGs `< 450 KB`, `bilan-execution-tests-e2e-epic-24.md`, `notes-audit-sally-ux.md`, `notes-audit-winston-architecture.md`, `synthese-remediation-sally-winston-epic-24.md` | `Done` |
| `tests/unit/test_hybrid_rag_and_tripartite.py` & `tests/unit/test_epic22_to_epic23_traceability.py` | Aligned `L305` (`"ws-claims-alpha"` $\rightarrow$ `"scope-global"`, following `484f90c` `Story 24.2`) and post-closure guard `epic-24 == "done"` (`64 runtime / 1 failed_e2e`) | `Done` |
| `infra/scripts/uj_e2e_coverage.py`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml`, `README.md` | Switched `PLAYWRIGHT_RESULTS_PATH` to `e2e-campaign-epic-24/`, promoted the `25` Desktop capabilities to `runtime` (`64/65` `runtime`, `CAP-042` kept `ACTION_ITEM-23.6`), opened `ACTION_ITEM-24.1` (`P2`) & `ACTION_ITEM-24.2` (`P3`), set `24-7` and `epic-24` to `done` | `Done` |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regenerated via `pnpm site:sync` (`65` capabilities, `64` `runtime`) | `Done` |

### 3.2 Metrics, Figures & Quality
- **Frozen Desktop E2E Campaign (`--project=desktop-cockpit`, `e2e-campaign-epic-24/`, `pnpm db:reset` Day 0, `0` `ORCIA_E2E_SEED_FIXTURES`, `--retries=0 --max-failures=0`, duration `719,690.61 ms` = `11.99 min`):**
  - **`52 passed / 0 failed / 0 timedOut / 3 skipped (mobile-only) / 0 flaky`** out of `55` scenarios (`24/24` specs `100% PASS`, **`+8`** progress vs Epic 23 `44/52`).
  - **`61 / 61` PNG captures `< 450 KB`** (`55` final states + `6` milestones including `milestone-gates-hitl-drawer.png` `265,728` B, `milestone-ontology-tripartite-waivers.png` `238,251` B, `milestone-vsm-11-steps.png` `253,262` B; max `274,576` B).
- **Sally × Winston Cross Counter-Audit (`bmad-architect-worker`):**
  - Verdict **`Case A — Clôture Epic 24 autorisée sans Epic 25`**: **`0 P0`, `0 P1`, `3 P2` (`UX24-01..03` $\rightarrow$ `ACTION_ITEM-24.1`), `4 P3` (`UX24-04..07` + Architecture P3 $\rightarrow$ `ACTION_ITEM-24.2`)**; `6/6` `USER24-BUG-1..6`, `17/17` `UX23-*`, and `12/12` `ARCH24-*` verified.
- **`docs/product/capabilities.yaml` Registry (`65` `live` capabilities):**
  - **`64 / 65` `verification: runtime`** (`61` `feature` + `3` `foundation` verified as of `2026-11-20`); **`1` `verification: failed_e2e`** (`CAP-042` Mobile Companion explicitly kept under `ACTION_ITEM-23.6`).

### 3.3 Full `AD-17` Validation & Closure Gates (Post-Final Edit)
- **Python Pyramid (`AD-17`):** `1039 passed, 0 failed` (`tests/unit`, `contract`, `conformance`, `evals`, `security`) + `92 passed, 0 failed` (`tests/integration` PG18 + Redis `testcontainers` without overrides); combined coverage **`packages/orcia-core` >= 90% (`92.17%`, `orcia_kernel/*` at `100.00%`)**.
- **JS/TS Suite (`pnpm turbo run lint typecheck test`):** `9/9` green tasks (`@orcia/api-client` `20` + `@orcia/ui` `135` + `@orcia/web` `242` = **`397` Vitest tests PASS**, including `e2e-testids-sync-audit.test.ts` & `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Static, Contract & Documentation Guards:** `ruff check .` & `ruff format --check .` (`1315` files), `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`574` files, `0` errors), `lint-imports` (`5/5` contracts across `617` files), `scripts/export_openapi.py --check` (`0-diff`), `lint_spine.py` (`0` findings), `scripts/check_implementation_docs.py` (`200/200` reports), `pnpm site:sync && pnpm site:check` (`0` errors, `65/65` capabilities, `20/20` UJs), and `pre-commit run detect-secrets` (`0` alerts).

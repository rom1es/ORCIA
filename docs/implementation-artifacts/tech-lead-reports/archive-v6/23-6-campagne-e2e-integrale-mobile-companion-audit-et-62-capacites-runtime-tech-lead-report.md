# Story 23.6 — Stabilizing Specs `04`–`21` & Mobile Companion (`390×844`) & `100 %` Effective PostgreSQL 18 SQL Assertions Audit (`55/55` E2E Blocks) *(Deferred to `ACTION_ITEM-23.6`)*

> **Governance Decision (`Step 2a Epic 23`, 2026-11-19 — RCA Epic 22)**:
> - **`Story 23.6` and the entire Mobile Companion scope (`--project=mobile-companion`, `390×844`, `CAP-042`, and mobile responsive assertions) are explicitly moved to `action_items:` (`ACTION_ITEM-23.6` in `docs/implementation-artifacts/sprint-status.yaml`) for later prioritization.**
> - The effective PG18 SQL audit (`55/55` `test(...)` blocks, zero `SELECT 1`, zero out-of-domain alibi tables) and anti-Goodhart hardening across the 5 layers are taken over on the critical path by the intercalary Story **`Story 23.6a`** ([`23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18-tech-lead-report.md`](./23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18-tech-lead-report.md)).
> - The Playwright E2E campaign for **`Story 23.7`** and closure in **`Story 23.8`** now cover **`--project=desktop-cockpit` exclusively** (`1440×900`, `24` specs / `55` Desktop scenarios of which `52` executed and `3` `mobile-only` skipped): [`23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md`](./23-7-campagne-e2e-integrale-captures-png-bilan-et-audit-croise-sally-winston-tech-lead-report.md) and [`23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24-tech-lead-report.md`](./23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24-tech-lead-report.md).
>
> *(Historical reminder `Step 0 Epic 23`: the former scope of `Story 23.6` had previously been split into three phases: `23.6` stabilization/audit, `23.7` frozen campaign, `23.8` closure & Epic 24.)*

- **Date**: 2026-11-19
- **Story / Sprint Key**: `23-6-campagne-e2e-integrale-mobile-companion-audit-et-62-capacites-runtime` *(Archived / Moved to `action_items:` $\rightarrow$ `ACTION_ITEM-23.6`)*
- **Capability(ies)**: `CAP-002`, `CAP-010`, `CAP-042`, `CAP-043`, `CAP-050`, `CAP-051`, `CAP-052`, `CAP-053`, `CAP-055`, `CAP-056`, `CAP-057`, `CAP-058`, `CAP-063`, `CAP-066`, `CAP-067`, `CAP-069`, `CAP-076`, `CAP-080`, `CAP-081`, `CAP-083`, `CAP-084`, `CAP-090`, `CAP-091`, `CAP-092`, `CAP-150`, `CAP-180`, `CAP-203` *(end-to-end preparation and stabilization of all `62` `feature` + `3` `foundation` capabilities prior to the frozen campaign in `Story 23.7`)* — classification: `feature` + `ux` (`REM23-13` / `ARCH23-10`, `P0-UX-2`)
- **Author / Context**: `22.10-impl` (Sally × Winston — Epic 23 pre-implementation), updated `23.0-impl` (2026-11-19). Stabilizes flows `04`–`21`, `shell.spec.ts`, and Mobile Companion (`390×844`) post-Waves 0 & 1 (`Stories 23.1`–`23.5`) without retries or hidden fixtures (`ORCIA_E2E_SEED_FIXTURES` absent), resolves any functional or responsive gap surfaced after unblocking `resetDay0()`, and performs the audit + enforcement of `100 %` effective PostgreSQL 18 SQL assertions across the `55` E2E `test(...)` blocks before freezing the campaign in `Story 23.7`.
- **Associated Commits**: `Pending implementation (initialized by Story 22.10, rescoped Step 0 Epic 23)`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Massive Blind Spot Observed in Epic 22 (`bilan-execution-tests-e2e-epic-22.md`, `P0-UX-2`, `ARCH23-10`)**:
  - Because of the cascading SQL failure of `resetDay0()` starting at scenario `#11`, **`20` full specs out of `24`** (`04-multi-actor-claim-sse.spec.ts` through `21-assistant-citations-v5-audit-help-showcase.spec.ts` and `shell.spec.ts`) as well as **100% of the `55` `mobile-companion` (`390×844`) scenarios** never reached the authenticated application DOM (`0 / 55` PASS on mobile).
  - **Critical Surfaces Remaining to Be Proven under `ORCIA_ENV="e2e"` without `ORCIA_E2E_SEED_FIXTURES`**:
    1. **Mobile Companion (`390×844`)**: 3-tab bottom bar (`mobile-bottom-tab-bar`), desktop-only banner on `/configuration` and `/organization`, zero horizontal overflow on `/assistant`, `/spaces`, `/processes`, `/finops` (`05`, `12`, `13`, `14`, `shell`) — e.g., [`#62` `02-assistant` mobile](../e2e-campaign-epic-22/screenshots/02-assistant-streaming-and-folders/mobile-companion--un-tour-d-assistant-traverse-le-navigateur-l-api-et-la-cassette-llm-0-et-affiche-une-rep--failed.png), [`#80` `12-finops` mobile](../e2e-campaign-epic-22/screenshots/12-finops-and-audit-provenance/mobile-companion--mobile-finops-et-activity-s-affichent-sans-debordement-horizontal-ni-erreur-serveur--failed.png), [`#99` `18-catalog` mobile](../e2e-campaign-epic-22/screenshots/18-catalog-packs-wizards-and-mcp-bench/mobile-companion--parcours-guide-d-initialisation-avec-retour-arriere-survit-a-f5-et-persiste-dans-wizard---failed.png), [`#107` `shell` mobile](../e2e-campaign-epic-22/screenshots/shell/mobile-companion--presente-les-4-zones-masque-parametres-tant-qu-aucun-platform-admin-n-est-connecte-et-l---failed.png), [`#110` Day 0 modal mobile](../e2e-campaign-epic-22/screenshots/shell/mobile-companion--la-modale-jour-0-est-un-dialogue-accessible-qui-bloque-le-shell--failed.png).
    2. **Full Business Flows `04`–`21`**: multi-actor SSE `/api/v1/events/stream` (`04`), Gates & anti-rubber-stamping (`06`), Workspaces/Org (`07`), 6-block Agents (`08`), Pack Builder (`09`), Command Palette `⌘K` (`10`), Screen smoke (`11`), `#L` reflexive trace / `/trace-stream` (`12-epic16`), FinOps/Audit (`12-finops`), Autonomy/Kill-Switch (`13`), Auth/2FA/My Account/Profile (`14`), IAM/SecOps/`READ_ONLY_OBSERVER` (`15`), AI Models/SSRF/Reindexing/Broker (`16`), Sources/CodeGraph/Starlark DNA/Ontology (`17`), Catalog/Packs/Wizards/MCP Bench (`18`), Orchestration/What-If/Replay (`19`), Studio V2/Log Sink (`20`), Citations v5/Help/`/showcase` (`21`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Blocking Topological Precondition (`REM23-13` / `synthese-remediation-sally-winston-epic-22.md`)**:
  - **Forbidden to launch this global campaign before complete closure of Wave 0 (`23.1`, `23.2`) and Wave 1 (`23.3`, `23.4`, `23.5`)**.
- **Registry & Scripts Governance Verified**:
  - `infra/scripts/uj_e2e_coverage.py` reads `PLAYWRIGHT_RESULTS_PATH` (currently `docs/implementation-artifacts/e2e-campaign-epic-22/playwright-results.json`) to cross-check `capabilities.yaml`. After the Epic 23 campaign, `PLAYWRIGHT_RESULTS_PATH` must point to `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`.
  - Every artifact file archived in `docs/implementation-artifacts/e2e-campaign-epic-23/` must stay strictly `< 450 KB` (`460,800` bytes) to comply with the `pre-commit` hook.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No migration planned a priori; should any residual SQL anomaly be uncovered when unblocking specs `04`–`21`, strictly follow the Alembic protocol (`Expand -> Backfill SQL -> Contract`).

### 2.2 Core Domain, Backend & API (`packages/orcia-core/`, `apps/api/`)
- Resolve without workarounds any functional regression or `< 35 s` timeout surfaced in specs `04`–`21` or `mobile-companion` after unblocking `resetDay0()`.
- Verify that the `e2e_stack.py` stack runs without `ORCIA_E2E_SEED_FIXTURES` against PostgreSQL 18 + `pgvector` and Redis 7.4 (`DeterministicCassetteLLM` `$0`).

### 2.3 Documentation Governance, Registry & Showcase (`infra/scripts/`, `docs/product/capabilities.yaml`)
1. **`infra/scripts/uj_e2e_coverage.py`**: switch `PLAYWRIGHT_RESULTS_PATH` to `docs/implementation-artifacts/e2e-campaign-epic-23/playwright-results.json`.
2. **`docs/product/capabilities.yaml`**:
   - Once `97 / 97` executed scenarios PASS (`0` failures, `0` timeouts, `13` expected viewport skips), promote all **`62 / 62` `feature` capabilities** to `verification: runtime` (`verified_at: "<YYYY-MM-DD>"`) and remove temporary `e2e_remediation_ref` keys.
3. **Showcase Synchronization**: run `pnpm site:sync && pnpm site:check` (`0` errors).

### 2.4 Full Playwright Campaign & Sally Visual Audit (`apps/web/e2e/`, `docs/implementation-artifacts/e2e-campaign-epic-23/`)
1. Run the full campaign:
   `CI=1 ORCIA_E2E_CAMPAIGN_DIR=docs/implementation-artifacts/e2e-campaign-epic-23 PLAYWRIGHT_JSON_OUTPUT_NAME=.../e2e-campaign-epic-23/playwright-results.json timeout --kill-after=30s 2400s pnpm --filter @orcia/web exec playwright test --retries=0 --max-failures=0 --timeout=35000 --reporter=list,json`.
2. Archive `playwright-results.json`, `manifest.jsonl`, `100 %` of PNG screenshots (`screenshots/`, file size `< 450 KB` per file), `bilan-execution-tests-e2e-epic-23.md`, and the final visual audits **Sally (`Mobile Companion` + screens `04`–`21` + `#10` captures) × Winston**.

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- Full execution of all **5 `AD-17` layers** before closure:
  - Layer 1a (`pytest --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90`) & Layer 1b (`pnpm turbo run lint typecheck test`);
  - Layer 2 (`tests/integration/` `testcontainers` PG18 + Redis + SeaweedFS without override);
  - Layer 3 (`openapi-typescript` `0-diff`, `Schemathesis`, `lint-imports`, `lint_spine.py`, `check_implementation_docs.py`, `site:check`);
  - Layer 4 (`tests/evals/` `DeterministicCassetteLLM`) & Security Layer (`tests/security/`);
  - Layer 5 (`110` Playwright scenarios: `97 / 97` executed PASS, `0` failed, `0` timedOut, `13` viewport skips).

---

## 3. Summary of Changes & Results (Post-Implementation)

> **[Status: Moved to `action_items:` (`ACTION_ITEM-23.6`, `status: open`, `priority: P2`) on 2026-11-19]**
> - **`Story 23.6`** and **Mobile Companion compatibility (`--project=mobile-companion`, `390×844`, `CAP-042`)** were removed from Epic 23's `development_status:` and moved to **`ACTION_ITEM-23.6`** in `docs/implementation-artifacts/sprint-status.yaml` for later prioritization.
> - Cross-cutting effective PG18 SQL hardening (`55/55` E2E blocks without `SELECT 1` or out-of-domain tables), OpenAPI `security` transport, AST audits, and Direction C Desktop geometry contracts are executed within Epic 23 via **`Story 23.6a`** (`23-6a-durcissement-anti-goodhart-gardes-openapi-ast-geometrie-et-reset-pg18`).
> - Desktop E2E verification (`--project=desktop-cockpit`, `1440×900`, `24` specs / `55` Desktop scenarios, `52` executed + `3` `mobile-only` skipped) is carried by **`Story 23.7`**.

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/sprint-status.yaml` | Archive / Deferral | `Story 23.6` moved to `action_items:` (`ACTION_ITEM-23.6`); Mobile scope deprioritized off the Epic 23 critical path. |
| `docs/implementation-artifacts/tech-lead-reports/23-6a-...-tech-lead-report.md` | Epic 23 Handoff | Takes over domain PG18 SQL enforcement (`55/55` blocks) and anti-Goodhart guards prior to `Story 23.7`. |

### 3.2 Metrics, Quantitative Results & Quality
- **Epic 23 Status**: **Deferred to `ACTION_ITEM-23.6`** (`story_ref: 23-6-campagne-e2e-integrale-mobile-companion-audit-et-62-capacites-runtime`, `CAP-042` kept `failed_e2e` pending Mobile Companion resumption).
- **Active Handoff**: `Story 23.6a` (`CAP-100`, `hygiene`) followed by `Story 23.7` (`--project=desktop-cockpit`).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- Deferred under `ACTION_ITEM-23.6` for the Mobile Companion portion (`390×844` / `CAP-042`); Desktop `52/52` PASS coverage taken over by `Story 23.6a` + `Story 23.7`.

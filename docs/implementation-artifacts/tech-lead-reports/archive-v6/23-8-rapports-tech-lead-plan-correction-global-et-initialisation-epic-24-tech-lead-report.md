# Story 23.8 — Epic 23 Closure, Conditional Summary (`52/52` Desktop PASS & `0` `P0`/`P1` $\rightarrow$ Without Empty Epic 24) & Conditional Epic 24 Initialization

> **File Naming Convention (Mandatory — create BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{story-key}-tech-lead-report.md`

- **Date**: 2026-11-20 *(initialized 2026-11-19)*
- **Story / Sprint Key**: `23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24` (`Epic 23` — Conditional `Case B` Closure & `Epic 24` Initialization)
- **Capability(ies)**: `none (documentation governance & Epic 23 closure — attaches CAP-042 to ACTION_ITEM-23.6 and transfers the 25 Desktop failed_e2e capabilities to Epic 24)` — classification: `doc`
- **Author / Context**: `23.0-impl` (Step 0), `23.6a-doc-init` (RCA rescoping), **`23.8-impl` / Winston & `23.8-test`** (2026-11-20 — **`Case B`** triggered on `a1cca38` / `dd2d382`: `44 passed / 7 failed / 1 timedOut / 3 skipped` = `8` Desktop failures/timeouts, `1 P0` + `9 P1` Sally).
- **Associated Commits**: `feat/epic-23-remediation-pg18-sse-direction-c` (`Story 23.8` closure after `a1cca38`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Rigorous Exploitation of `Story 23.7` Findings Without Bureaucratic Artifacts**:
  - Once the frozen full Desktop campaign `e2e-campaign-epic-23/` (`--project=desktop-cockpit`) and the **Sally × Winston** cross-audit are complete (`Story 23.7`), the closure decision follows a clear binary rule:
    1. **Closure condition without Epic 24 (`52/52` Desktop PASS and `0` `P0`/`P1` gaps)**: if all `52` executed Desktop scenarios pass `100 %` and Sally × Winston find zero `P0`/`P1` gaps, Epic 23 is cleanly closed (`epic-23: done`) **without initializing an artificial empty Epic 24** (`CAP-042` / Mobile Companion remaining tracked under `ACTION_ITEM-23.6` in `sprint-status.yaml`).
    2. **Epic 24 initialization condition (if Desktop failures `> 0` or `P0`/`P1` gaps `> 0`)**: every remaining item is converted into `K` coherent batches (`Story 24.1`..`Story 24.K`) with individual pre-implementation Tech Lead reports compliant with `TECH-LEAD-REPORT-TEMPLATE.md`, backed by GitNexus (`repo: "/home/romain/Documents/Projects/ORCIA"`), a global master plan, and the `tests/unit/test_epic23_to_epic24_traceability.py` suite.
- **Tech Lead Protocol Obligations (`GEMINI.md`)**:
  - In either case, no `failed_e2e` capability other than `CAP-042` (`e2e_remediation_ref: "ACTION_ITEM-23.6"`) may retain an obsolete `23-*` reference once Epic 23 is closed.
  - All static and documentation checks (`check_implementation_docs.py`, `pnpm site:sync && pnpm site:check`, `test_epic22_to_epic23_traceability.py`, `AD-17` pyramid) must pass with `0` errors.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Planned Post-`23.7` GitNexus Impact Analysis Scope**:
  - Refresh the index (`npx gitnexus analyze`) after `23.1`–`23.6` edits before running `gitnexus_query`, `gitnexus_context`, and `gitnexus_impact({direction: "upstream", repo: "/home/romain/Documents/Projects/ORCIA"})` on all symbols touched by the `synthese-remediation-sally-winston-epic-23.md` findings.
- **Structural Reference Model**:
  - Build on the proven model of `Story 22.10` ([`22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23-tech-lead-report.md`](./22-10-rapports-tech-lead-plan-correction-global-et-initialisation-epic-23-tech-lead-report.md)) and `tests/unit/test_epic22_to_epic23_traceability.py`.
- **File Size Control & Refactoring**:
  - Identify from the scoping of Stories `24.1`..`24.K` any file approaching or exceeding `300–400` lines as well as cross-cutting `DRY` opportunities (`@orcia/ui`, `packages/api-client`, `packages/orcia-core`).
- **Automated Traceability Lock**:
  - Create `tests/unit/test_epic23_to_epic24_traceability.py` guaranteeing `100 %` coverage of `e2e-campaign-epic-23/` deliverables, Sally × Winston items (`synthese-remediation-sally-winston-epic-23.md`), any `CAP-*` in `failed_e2e`, and consistency across `epics.md` ↔ `sprint-status.yaml` ↔ `tech-lead-reports/README.md`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No Alembic migration applied directly in `Story 23.8` (`doc` + traceability suite only). Any migration need arising from `23.7` is specified in Section 2.1 of the `24-1`..`24-K` Tech Lead reports.

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- No application code edits in `Story 23.8`. Backend/domain evolutions or fixes identified in `23.7` are specified with their `AD-1`..`AD-24` hexagonal contracts in the `24-k-*` reports.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No endpoint modifications in `Story 23.8`. API/OpenAPI 3.1 adjustments required for Epic 24 are detailed in the `24-k-*` reports.

### 2.4 Planning Documentation, Epic 23 Closure & Conditional Epic 24 Initialization (`docs/`)
1. **Evaluating the `23.7` Exit Criterion (`52/52` Desktop PASS & `0` `P0`/`P1` gaps)**:
   - **If `52/52` Desktop PASS and `0` `P0`/`P1` gaps**: transition `23-8-...: done` and `epic-23: done` in `sprint-status.yaml`, verify `CAP-042` points to `ACTION_ITEM-23.6`, **do not create an artificial empty Epic 24**, and document the final closure summary in this report.
   - **Otherwise (Desktop backlog or `P0`/`P1` gaps > 0)**:
     - Author `K` individual Tech Lead reports (`24-1-...`..`24-K-...`) compliant with `TECH-LEAD-REPORT-TEMPLATE.md` and index them in `docs/implementation-artifacts/tech-lead-reports/README.md`.
     - Author `docs/planning-artifacts/sprint-change-proposal-2026-11-19-epic-24-remediation-plan.md`, initialize `Epic 24` in `epics.md`, `sprint-status.yaml` (`epic-24: backlog`), and `capabilities.yaml`, then create `tests/unit/test_epic23_to_epic24_traceability.py`.

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (`pytest`)**: final adaptation of `tests/unit/test_epic22_to_epic23_traceability.py` (`23-7: done` + `23-8: done`) and, only if an Epic 24 is needed (`Desktop failure > 0` or `P0/P1 gap > 0`), creation of `tests/unit/test_epic23_to_epic24_traceability.py`.
- **Documentation Governance & Showcase**: `.venv/bin/python scripts/check_implementation_docs.py`, `pnpm site:sync && pnpm site:check`, `.venv/bin/ruff check/format`, `.venv/bin/lint-imports`, `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `docs/planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md` | Creation (`23.8-impl`) | Post-`23.7` `Case B` master plan (`3` waves, Mermaid diagram, matrices `8/8` failures/timeouts, `12/12` `REM24-*`, `17/17` `UX23-*`, `12/12` `ARCH24-*`, `25` Desktop `CAP-*` + `CAP-042` under `ACTION_ITEM-23.6`) |
| `docs/implementation-artifacts/tech-lead-reports/24-{1..7}-*-tech-lead-report.md` | Creation (`23.8-impl`) | `7` individual pre-implementation Tech Lead reports (`24-1`..`24-7`, Sections 1 & 2, GitNexus impact analysis & `< 350` L splitting) |
| `docs/planning-artifacts/epics.md` | Modification (`23.8-impl`) | Added `Epic 24` (`Stories 24.1`..`24.7` `Given/When/Then`) and updated `Epic List` / `CAP-*` coverage |
| `docs/implementation-artifacts/sprint-status.yaml` | Modification (`23.8-impl`) | Closed `epic-23: done` + `23-8-...: done` and initialized `epic-24: backlog` + `24-1..24-7: backlog` (`epic-24-retrospective: optional`) |
| `docs/product/capabilities.yaml` | Modification (`23.8-impl`) | Reassigned the `25` Desktop `failed_e2e` capabilities to `24-1..24-7` (`0` `23-*` remainder), kept `CAP-042 -> ACTION_ITEM-23.6` (`39 runtime + 26 failed_e2e = 65`) |
| `tests/unit/test_epic23_to_epic24_traceability.py` | Creation (`23.8-test`) | Automated suite (`252` L, `4/4` tests) verifying `e2e-campaign-epic-23/`, `8/8` failures, `17/17` `UX23-*`, `12/12` `ARCH24-*`, `12/12` `REM24-*`, `25/25` `CAP-* -> 24-*`, `CAP-042 -> ACTION_ITEM-23.6`, `24-1..24-7`, `epics.md`, & `README.md` |
| `tests/unit/test_epic22_to_epic23_traceability.py`, `tests/unit/test_epic21_to_epic22_traceability.py` | Modification (`23.8-test`) | Post-closure lock `epic-23: done` / `23-8: done` (zero `23-*` remainder, acceptance of `24-*` keys in `capabilities.yaml`) |
| `docs/implementation-artifacts/tech-lead-reports/{23-8-...,README}.md` | Modification (`23.8-test`) | Authored closure Section 3 (`23.8`) and indexed the `7` `24-1..24-7` reports + updated `Story 23.8` (`Closure (done)`) in `README.md` (`200` reports) |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regeneration (`pnpm site:sync`) | Synchronized the product showcase (`200` reports, `28` routes, `136` UI primitives, `65/65` capabilities, `39` `runtime`, `20/20` UJs) |

### 3.2 Metrics, Quantitative Results & Quality
- **Epic 23 Exit Verdict (`Case B -> Epic 24`) & Traceability (`100 %`)**:
  - `e2e-campaign-epic-23/` campaign (`dd2d382`): `44 passed / 7 failed / 1 timedOut / 3 skipped / 0 flaky` (`55` `manifest.jsonl` entries, `58` PNGs `< 450 KB`).
  - `100 %` coverage toward Epic 24: `8/8` failures/timeouts (`06 #15`, `07 #16`, `17#3 #40`, `18#1 #41`, `18#5 #45`, `19#2 #47`, `20#1 #48`, `20#2 #49`), `17/17` `UX23-01..UX23-17`, `12/12` `ARCH24-01..ARCH24-12`, `12/12` `REM24-01..REM24-12`, `25/25` Desktop `failed_e2e` `CAP-*` toward `24-1..24-7` (`0` `23-*` remainder), `CAP-042` kept on `ACTION_ITEM-23.6`.
- **Static Quality, Architecture & TypeScript (`0` errors)**:
  - `pnpm site:sync && pnpm site:check`: **OK** (`200` reports, `28` routes, `136` UI primitives, `65/65` live capabilities, `62/62` functional E2E, `20/20` UJs, `39` `runtime`).
  - `.venv/bin/python scripts/check_implementation_docs.py`: **OK** (`200 / 200` compliant and indexed reports).
  - `.venv/bin/ruff check packages/ apps/ tests/ infra/ scripts/` & `ruff format --check`: **`0` errors** (`865` formatted files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` (`553` files) & `MYPYPATH=infra/scripts/e2e:infra/scripts/maintenance .venv/bin/mypy --strict` (`3` Day 0 reset files): **`0` errors**.
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`599` files, `4,302` dependencies).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **`0 findings`**.
  - `pnpm turbo run lint typecheck test --force --concurrency=2`: **`9 / 9` tasks green** (`@orcia/api-client`: `20/20` on `3` files, `@orcia/ui`: `124/124` on `30` files, `@orcia/web`: `218/218` on `55` files = **`362 / 362` JS/TS tests**).
  - File size check on created/modified files: all new files (`24-1..24-7`, master plan, `test_epic23_to_epic24_traceability.py`, `orciaSiteManifest.ts`, `docs/site-catalog/index.html` `362.4 KB`) are `< 450 KB` (existing `epics.md` `510.6 KB` on disk from `487.2 KB` on `HEAD`).

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Python Pyramid (`AD-17`)**:
  - `.venv/bin/pytest tests/unit/ tests/security/ tests/conformance/ tests/contract/ -q`: **`961 passed`** (`0` failures, `0` skips).
  - `.venv/bin/pytest tests/integration/test_e2e_reset_day0_postgres18_and_redis.py tests/integration/test_contextual_help_and_accostage_postgres18.py tests/integration/api/test_story_23_5_federated_search_postgres18.py -q`: **`4 passed`** on real PostgreSQL 18 + Redis 7.4 containers.
  - Unit coverage measurement `.venv/bin/pytest tests/unit/ --cov=packages/orcia-core/src/orcia_core -q`: **`843 passed`** without excluding `test_alembic_0021`, unit-only coverage on `packages/orcia-core/src/orcia_core` = **`84 %`** (`23,467` statements, `3,135` missed mainly in `_internal/sql_*.py` exercised by `tests/integration/`).
  - `.venv/bin/pytest tests/unit/test_epic21_to_epic22_traceability.py tests/unit/test_epic22_to_epic23_traceability.py tests/unit/test_epic23_to_epic24_traceability.py -v`: **`16 passed`** (`0` failures).
- **Campaign Integrity & GitNexus**:
  - `docs/implementation-artifacts/e2e-campaign-epic-21/`, `e2e-campaign-epic-22/`, and `e2e-campaign-epic-23/` strictly untouched; zero application code edits (`packages/`, `apps/` excluding `site:sync` regeneration).
  - GitNexus index refreshed (`npx gitnexus analyze`) and Git state clean after atomic `Story 23.8` commit.

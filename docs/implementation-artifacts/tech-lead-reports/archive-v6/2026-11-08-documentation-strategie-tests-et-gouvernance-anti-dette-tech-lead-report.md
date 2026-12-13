# Tech Lead Analysis & Implementation Report — `2026-11-08-documentation-strategie-tests-et-gouvernance-anti-dette`

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-documentation-strategie-tests-et-gouvernance-anti-dette` (`Cross-Cutting Adjustment` — Architecture & Quality Documentation, `Epic 13`)
- **Capability(ies)**: `none (hygiene/NFR/UX)` — classification `doc`
- **Summary Objective**: Thoroughly, systematically, and durably document in the ORCIA repository the 5-layer + Security test strategy (`AD-17`) as well as the 10 automated and organizational mechanisms put in place to structurally prevent test debt from emerging.
- **Status**: `done`
- **Author**: ORCIA Tech Lead / Senior Dev Agent

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
Following the full implementation of the test pyramid (`TEST-01` to `TEST-10`, `TEST-01b`), the CI-verified capability registry (`CAP-ACT-1` to `CAP-ACT-5` in [`docs/product/capabilities.yaml`](file:///home/romain/Documents/Projects/ORCIA/docs/product/capabilities.yaml)), and systematic review guardrails in [`AGENTS.md`](file:///home/romain/Documents/Projects/ORCIA/AGENTS.md) / [`CLAUDE.md`](file:///home/romain/Documents/Projects/ORCIA/CLAUDE.md), knowledge of the test strategy and anti-test-debt mechanisms was scattered across `ARCHITECTURE-SPINE.md` (`AD-17`), `AGENTS.md`, several scripts (`infra/scripts/capabilities_registry.py`, `infra/scripts/e2e/`), and various Tech Lead reports.

A **single, complete, and operational reference document** was missing in `docs/` explaining:
1. **The complete ORCIA test pyramid architecture** (`AD-17` Layers 1 to 5 + cross-cutting Security layer), its actual tooling, targets, and execution commands.
2. **The 10 automated, blocking mechanisms** that prevent any test debt from creeping in across Epics and ad-hoc adjustments (`capabilities.yaml` $\leftrightarrow$ `tests:` contract verified by `pnpm site:check`, AST audit of anti-patterns, zero dead buttons / zero `.catch(() => undefined)` audit, centralized `isJsdomTestEnv` guard, `F5` reload survival, dual-server E2E isolation refusing to touch the dev database, etc.).
3. **Functional test naming conventions** (with no Epic or User Story traces) and the systematic review protocol for every change.

### 1.2 GitNexus Impact Analysis & Hexagonal Architecture (`AD-19`)
- **Affected modules**: Documentation (`docs/testing-strategy.md`, `README.md`, `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md`, `AGENTS.md`, `CLAUDE.md`).
- **Application code impact**: None (`0` Python/TypeScript application symbols modified).

### 1.3 Exploration & Key Figures
- **Active pyramid in the monorepo**:
  - **Layer 1 (Unit & UI Components)**: `50` Python files in `tests/unit/`, `10` Vitest files in `packages/ui/src/__tests__/`, `1` file in `packages/api-client/src/__tests__/`, `13` files in `apps/web/src/__tests__/` ($\ge 90\%$ coverage required on `orcia-kernel` and `orcia-core`).
  - **Layer 2 (Containerized Vertical Integration)**: `17` files in `tests/integration/*_postgres18*.py` on PostgreSQL 18 + `pgvector`, Redis 7.4, and SeaweedFS S3 via `testcontainers-python`.
  - **Layer 3 (OpenAPI 3.1 Contract & Conformance)**: `tests/contract/test_openapi_and_rfc9457_contract.py` + `tests/conformance/test_connector_conformance.py`.
  - **Layer 4 (`$0` Cognitive & Ontological Evaluations)**: `3` suites in `tests/evals/` + `2` golden datasets (`tests/evals/golden/citations.jsonl`, `tests/evals/golden/assistant_and_ontology.jsonl`).
  - **Layer 5 (Isolated Dual-Server E2E `@playwright/test`)**: `12` specs `apps/web/e2e/00..11-*.spec.ts` on an isolated ephemeral stack (`infra/scripts/e2e/`, ephemeral `testcontainers` containers, API `:8100`, web `:3101`, CI workflow `.github/workflows/e2e.yml`).
  - **Cross-Cutting Security & RBAC Layer**: `tests/security/test_api_security_baseline.py` (`21` tests covering SSRF, `READ_ONLY_OBSERVER`, RBAC privilege escalation, `CONFIDENTIAL_RESTRICTED` masking, `DEC-SEC-01` canary secrets, RFC 9457).

### 1.4 Factorization Opportunities & Identified Technical Debt
- Centralize the entire testing doctrine in [`docs/testing-strategy.md`](file:///home/romain/Documents/Projects/ORCIA/docs/testing-strategy.md) and reference this single document from `README.md`, `architecture.md`, `AGENTS.md`, and `CLAUDE.md` to prevent any duplication or documentation drift.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/`)
- `N/A` (documentation and governance change).

### 2.2 Hexagonal Core, Algorithms & Workers (`packages/orcia-core/`, `apps/worker/`)
- `N/A`.

### 2.3 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- `N/A`.

### 2.4 Reference Documentation & Governance (`docs/`, `README.md`, `AGENTS.md`, `CLAUDE.md`)
1. Create [`docs/testing-strategy.md`](file:///home/romain/Documents/Projects/ORCIA/docs/testing-strategy.md) detailing:
   - The "Zero Test Debt, Zero Mock Persistence, Zero Dead UI" philosophy.
   - The 5 `AD-17` layers + cross-cutting Security layer (Mermaid diagram, scope, tooling, SLAs, concrete examples).
   - The **10 automated anti-test-debt mechanisms** (with links to each audit test and CI check script).
   - The modification lifecycle (pre-coding impact matrix Section `2.5` $\rightarrow$ TDD `Red-Green-Refactor` $\rightarrow$ post-coding validation Section `3.3` up to E2E $\rightarrow$ `capabilities.yaml` + `pnpm site:check`).
   - Functional test naming rules (zero Epic/Story references) and the execution command guide.
2. Update [`README.md`](file:///home/romain/Documents/Projects/ORCIA/README.md) (Sections 6 and 7), [`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md) (Section 7 `AD-17`), [`AGENTS.md`](file:///home/romain/Documents/Projects/ORCIA/AGENTS.md), and [`CLAUDE.md`](file:///home/romain/Documents/Projects/ORCIA/CLAUDE.md) to point to `docs/testing-strategy.md`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, MANDATORY)

| `AD-17` Layer | Scope & Tooling | Impacted Test Files (Created / Modified / Executed) | Relevance & Justification |
| :--- | :--- | :--- | :--- |
| **Layer 1 — Unit & UI Components** | `pytest` ($\ge 90\%$) | `tests/unit/test_capabilities_registry.py`, `tests/unit/test_codebase_architectural_anti_patterns_audit.py` | Verify that documentation checks and the registry remain 100% green. |
| **Layer 2 — Containerized Vertical Integration** | `testcontainers` PG18 | Not impacted (no SQL/API changes) | Documented in detail in `docs/testing-strategy.md`. |
| **Layer 3 — OpenAPI 3.1 Contract & Conformance** | `tests/contract/` | Not impacted | Documented in `docs/testing-strategy.md`. |
| **Layer 4 — Cognitive & Ontological Evaluations (`$0`)** | `tests/evals/` | `tests/evals/test_assistant_and_ontology_evals.py`, `tests/evals/test_citations_golden_dataset.py` | Documented in `docs/testing-strategy.md`. |
| **Layer 5 — End-to-End Playwright (`apps/web/e2e/`)** | `@playwright/test` | Not impacted | Isolated dual-server architecture documented in `docs/testing-strategy.md`. |
| **Cross-Cutting — Security & RBAC (`tests/security/`)** | `tests/security/` | `tests/security/test_api_security_baseline.py` | Documented in `docs/testing-strategy.md`. |
| **Registry — `capabilities.yaml` Traceability** | `pnpm site:check` | `docs/product/capabilities.yaml` | Documentation consistency check and synchronization of the `/showcase` catalog via `pnpm site:sync` + `pnpm site:check`. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Kind | Summary of Changes |
| :--- | :--- | :--- |
| [`docs/testing-strategy.md`](file:///home/romain/Documents/Projects/ORCIA/docs/testing-strategy.md) | Created | Complete reference of the `AD-17` test strategy (5 layers + cross-cutting Security, Mermaid diagram, operational detail per layer) and of the **10 automated anti-test-debt mechanisms**, the mandatory 4-step cycle, functional naming conventions, and execution commands. |
| [`README.md`](file:///home/romain/Documents/Projects/ORCIA/README.md) | Modified | Enriched Section 6 (*Code quality and test pyramid execution*) with commands for the 5 layers + Security + `pnpm site:check` and added the link to `docs/testing-strategy.md` in Section 7. |
| [`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md) | Modified | Updated subsection `7.5` (isolated E2E dual-server stack) and added subsection `7.6. Cross-Cutting Security Layer & 10 Automated Anti-Test-Debt Mechanisms` pointing to `docs/testing-strategy.md`. |
| [`AGENTS.md`](file:///home/romain/Documents/Projects/ORCIA/AGENTS.md) / [`CLAUDE.md`](file:///home/romain/Documents/Projects/ORCIA/CLAUDE.md) | Modified | Referenced `docs/testing-strategy.md` in `Where things are` and at the top of Section 6. |
| [`docs/implementation-artifacts/tech-lead-reports/README.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/tech-lead-reports/README.md) | Modified | Indexed this Tech Lead report. |

### 3.2 Quantitative Results & Metrics
- **Documented layers**: `5` `AD-17` layers + `1` cross-cutting Security layer (`93` active test files).
- **Documented and referenced anti-debt mechanisms**: `10` automated and organizational locks.

### 3.3 Validation of the 5 Test Layers (`AD-17`) + Security (Up to Playwright E2E)
- **Layer 1 (Unit & Audits)**: `.venv/bin/pytest tests/unit/test_capabilities_registry.py tests/unit/test_codebase_architectural_anti_patterns_audit.py -q` $\rightarrow$ **GREEN**.
- **Layer 4 (`$0` Evals)**: `.venv/bin/pytest tests/evals -q` $\rightarrow$ **16 passed**.
- **Security Layer**: `.venv/bin/pytest tests/security -q` $\rightarrow$ **21 passed**.
- **`/showcase` Synchronization**: `pnpm site:sync` executed successfully.

---
date: 2026-12-19
story: "epic-e2e-uj-governance-remediation/story-2"
domain: "PRD, Capabilities & User Journey Alignment (Epics 23, 31, GitHub/SSH & Source Code RAG)"
summary: "Add `UJ-21` and `FR-37`–`FR-40` to `prd.md`, update `EXPERIENCE.md` §9, bump `EXPECTED_UJ_NUMBERS`/`EXPECTED_FR_IDS` in `test_uj_prd_experience_consistency.py`, register `CAP-230`/`CAP-310` (`runtime…"
status: done
route: dispatch
baseline_commit: "82c9abf191c69b97951fe6b4200e08c8fd014448" # pragma: allowlist secret
review_loop_iteration: 1
---

# epic-e2e-uj-governance-remediation/story-2 — PRD Capabilities and User Journey Alignment for Epics 23 31 Git and RAG

- **Date**: 2026-12-19
- **Story / Sprint Key**: `epic-e2e-uj-governance-remediation/story-2`
- **Capability(ies)**: `REQ-04`, `REQ-05`, `REQ-06`, `REQ-07`
- **Author / Context**: Add `UJ-21` and `FR-37`–`FR-40` to `prd.md`, update `EXPERIENCE.md` §9, bump `EXPECTED_UJ_NUMBERS`/`EXPECTED_FR_IDS` in `test_uj_prd_experience_consistency.py`, register `CAP-230`/`CAP-310` (`runtime`) and `CAP-320`/`CAP-330` (Option A: `docs` + `e2e_remediation_ref`), and sync spec headers `23`, `29`, and `31`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-04, REQ-05, REQ-06, REQ-07, OKR-2, INV-2, INV-3, INV-4

**Problem:** Four delivered ORCIA capability areas (Bilingual FR/EN i18n + RFC 9457, Declarative APM Pack Composer/ZIP/Slots/`@`/`#`/409 Unlink, Native GitHub Connector + Ed25519 SSH Deploy Keys + Guided Git Sources UX, and Source Code RAG + Workspace URI Authorization + Governed CodeGraph Sidecar) lack dedicated `capabilities.yaml` entries, PRD `FR-*` definitions, and a dedicated Epic 31 `UJ-21` journey in `prd.md` and `EXPERIENCE.md` §9.

**Approach:** Add `UJ-21` and `FR-37`–`FR-40` (enriching `UJ-13`, `UJ-15`, `UJ-16`, `UJ-17`, `UJ-18`, `UJ-20`) in `prd.md`, add matching `Flow 12` in `EXPERIENCE.md` §9, register `CAP-230` & `CAP-310` (`verification: runtime`) and `CAP-320` & `CAP-330` (Option A: `verification: docs` + `e2e_remediation_ref`) in `docs/product/capabilities.yaml`, sync line-1 headers on E2E specs `23`, `29`, and `31`, update consistency/registry/gate unit tests, regenerate `capabilities-index.md`, and run `pnpm site:sync`, `pnpm site:check`, quick review, `agent_check.py gate --profile pre-merge`, and `close-story`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline); preserve `UJ-1`–`UJ-20` and `FR-1`–`FR-36` numbering verbatim; line-1 metadata header edits only in E2E specs; avoid forbidden implementation terms and raw hex literals in `capabilities.yaml` titles/notes rendered in Macro/Features HTML pillars.

**Never:** Modify production application logic, weaken `uj_e2e_coverage.py` or `capabilities_registry.py`, leave `status: live` capabilities with empty `tests:`, or invent unverified file/table names.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`, `pnpm site:check`, and `agent_check.py gate --profile pre-merge` pass with `UJ-1`–`UJ-21`, `FR-1`–`FR-40`, and `CAP-230`/`CAP-310`/`CAP-320`/`CAP-330`.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-04 | `UJ-21` & `EXPERIENCE.md` §9 Flow 12 | Inspect `prd.md` & `EXPERIENCE.md` §9 | `#### UJ-21.` and matching `### Flow 12` present and cross-referenced | Checked by `test_uj_prd_experience_consistency.py` |
| REQ-05 | `FR-37`–`FR-40` & enriched UJs | Inspect `prd.md` §2.3 and §4.10 | `FR-1`..`FR-40` ordered with space before `:`; valid `UJ-*` refs | Checked by `test_uj_prd_experience_consistency.py` |
| REQ-06 | Register `CAP-230`/`310`/`320`/`330` | Inspect `capabilities.yaml` & `capabilities-index.md` | `CAP-230`/`310` `runtime`; `CAP-320`/`330` `docs` + `e2e_remediation_ref`; `70` total (`70` live, `68` runtime) | Checked by `capabilities_registry.py` & `uj_e2e_coverage.py` |
| REQ-07 | Spec headers, test constants & site sync | Specs `23`/`29`/`31` + unit tests + site sync | `0` parity errors, `0` consistency errors, `pnpm site:check` & `gate --profile pre-merge` exit `0` | Verified via pytest & CLI gates |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_uj_prd_experience_consistency.py`, `tests/unit/test_capabilities_registry.py`, `tests/unit/test_uj_e2e_coverage_gate.py` | Bumps `UJ-21`/`FR-40`/`70` cap expectations and asserts Option A (`verification: docs` + `e2e_remediation_ref`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI code changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: governance docs, registry metadata, and unit tests only. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: governance alignment only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes. |
| **L5 — Playwright E2E** | N/A | `apps/web/e2e/{23,29,31}-*.spec.ts` | N/A: line-1 `@uj`/`@cap` metadata header alignment only; zero test assertions or runtime behavior modified. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `PASS` (exit `0`)

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.72 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 10.08 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.30 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.98 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `site-check` | `PASS` | 0 | 1.87 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.45 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.15 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 3.15 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.24 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `implementation-docs` | `PASS` | 0 | 0.37 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_implementa…` |
| `openapi-check` | `PASS` | 0 | 12.21 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`)**:
  - `REQ-04` (`UJ-21` + `EXPERIENCE.md` §9 `Flow 12`): **PASS**.
  - `REQ-05` (`FR-37`–`FR-40` + `UJ-13`/`15`/`16`/`17`/`18`/`20` enrichments): **PASS**.
  - `REQ-06` (`CAP-230`/`310` `runtime`, `CAP-320`/`330` Option A `docs` + `e2e_remediation_ref`, zero forbidden terms/hex literals, `70`/`70`/`68` index parity): **PASS**.
  - `REQ-07` / `INV-2` / `INV-4` (line-1-only E2E headers on specs `23`/`29`/`31`, Python file sizes/line lengths): **PASS**.
  - `low` (`deferred` optional nit): `tests/unit/test_uj_prd_experience_consistency.py:108` asserts `len(flow_headings) >= 11` (still passes with 12 flows; `UJ-21` coverage is already enforced at lines 110–119).

---
date: 2026-12-19
story: "4"
domain: "General (feature)"
summary: "Create `32-github-connector-ssh-keys-and-git-sources.spec.ts` covering native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, write-only secret), SSRF/probe check, gu…"
status: done
route: dispatch
baseline_commit: "74071f5674610b7f3f0f003fb4498ef8df4f7538" # pragma: allowlist secret
review_loop_iteration: 1
---

# 4 — E2E Coverage for GitHub Connector SSH Deploy Keys and Guided Git Sources

- **Date**: 2026-12-19
- **Story / Sprint Key**: `4`
- **Capability(ies)**: `REQ-09`
- **Author / Context**: Create `32-github-connector-ssh-keys-and-git-sources.spec.ts` covering native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, write-only secret), SSRF/probe check, guided Git repo onboarding in Workspace Sources, PG18 persistence across F5, and promote `CAP-320` to `verification: runtime`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
**Traces:** REQ-09 (REQ-09a..d), OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `CAP-320` (native `GITHUB` connector, Ed25519 SSH deploy keys, SSRF/probe guard, and guided Git sources onboarding) is tracked as `verification: docs` with `e2e_remediation_ref: epic-e2e-uj-governance-remediation/story-4` and lacks a dedicated deterministic Playwright E2E spec.

**Approach:** Add a `$0` loopback Git Smart HTTP v1 stub (`apps/web/e2e/support/localGitStubServer.ts`) and dedicated E2E spec (`apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts`) covering native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, zero private-key leakage), SSRF/scheme-downgrade rejection, deterministic Git probe with Basic auth header assertion, guided Git repository onboarding (`PLATFORM_CONNECTOR` and `SSH_DEPLOY_KEY` modes, URI guard, auto-detect, unified health badge), cold F5 reload persistence, and PG18 assertions. Link spec `32` across `CAP-054`, `CAP-180`, and `CAP-320`, promote `CAP-320` to `verification: runtime`, regenerate `capabilities-index.md`, and run `pnpm site:sync && pnpm site:check`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-1` (Deterministic `$0` Hermetic E2E Execution), `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline).

**Never:** Depend on live GitHub.com connectivity or real SSH credentials; expose private keys or plaintext PATs in DOM, API responses, or PG18 columns; edit `tech-lead-reports/README.md` manually; modify unrelated production code.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Targeted Playwright run on spec `32` passes deterministically at `$0` with zero secret leakage, and `CAP-320` reaches `verification: runtime` with `uj_e2e_coverage.py` passing.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-09a | Native `GITHUB` connector + Ed25519 deploy key | Create `SSH_DEPLOY_KEY` connector, click generate key, cold F5 reload | Public `ssh-ed25519 ...` & `SHA256:...` shown; zero `PRIVATE KEY` in API/DOM; PG18 stores encrypted key | `assertNoPrivateKeyLeak` + `expectDbRowExists` |
| REQ-09b | SSRF, scheme downgrade & local Smart HTTP probe | `169.254.169.254` on create/probe; `http://github.com/...` downgrade; `127.0.0.1:<port>` Git stub probe | Metadata host & downgrade return `422` + banner; stub probe returns `200`, `OK`, matching `head_sha`, Basic auth observed | `assertVisibleErrorBannerOnHttpError` + `queryDbRows` (`length === 0`) |
| REQ-09c | Guided Git sources onboarding | Flag-injection & metadata URI guards; HTTPS GitHub URL (`PLATFORM_CONNECTOR`); SCP `git@github.com:` URL (`SSH_DEPLOY_KEY`); cold F5 | Guard disables save; provider/alias auto-detected; single access selector; datasource SSH key public-only; unified health badge; PG18 persisted | `watchUnexpectedPageAndApiErrors` (`[]`) + `expectDbRowExists` |
| REQ-09d | Promote `CAP-320` & sync artifacts | Link spec `32` in `CAP-054`/`CAP-180`/`CAP-320`; `verification: runtime`; remove `e2e_remediation_ref` | `capabilities-index.md` shows 69 runtime; `pnpm site:check` & parity gate pass | `test_uj_e2e_coverage_gate.py` + `pnpm site:check` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Update `tests/unit/test_e2e_sql_coverage_audit.py` with `SPEC_ALLOWED_DOMAIN_TABLES` entry for spec `32`.
- [x] Update `docs/product/capabilities.yaml` (`CAP-054`, `CAP-180`, `CAP-320` promoted to `verification: runtime`), regenerate `capabilities-index.md`, and run `pnpm site:sync && pnpm site:check`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] Create `apps/web/e2e/support/localGitStubServer.ts` (`117` L) with deterministic pkt-line Smart HTTP v1 stub and helper utilities.
- [x] Create `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts` (`354` L) covering `REQ-09a`, `REQ-09b`, and `REQ-09c`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_e2e_sql_coverage_audit.py` | Registers spec `32` domain tables (`enterprise_connectors`, `workspace_datasources`, `audit_ledger`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI component code changed. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no backend or schema changes (real PG18 exercised via L5 Playwright). |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM prompts or agent flows changed. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes (SSRF & zero-leakage asserted in L5 Playwright). |
| **L5 — Playwright E2E** | Create | `apps/web/e2e/32-github-connector-ssh-keys-and-git-sources.spec.ts`, `apps/web/e2e/support/localGitStubServer.ts` | Dedicated deterministic `$0` E2E coverage for `REQ-09a..c` promoting `CAP-320` to `verification: runtime`. |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.67 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 8.12 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.13 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.12 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `site-check` | `PASS` | 0 | 1.52 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.38 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.25 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `implementation-docs` | `PASS` | 0 | 0.26 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_implementa…` |
| `openapi-check` | `PASS` | 0 | 12.00 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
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
- Extracted `assertNoPrivateKeyLeak` and `registerGithubConnectorViaUi` into `localGitStubServer.ts` to keep `32-github-connector-ssh-keys-and-git-sources.spec.ts` at `354` L (`<= 400` L ceiling).
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`)**: Verdict **PASS** — `high: 0` | `medium: 0` | `low: 2` | `false: 0`.
  - `REQ-09a/b/c/d` & `OKR-2`/`OKR-3`: **PASS**.
  - `INV-1`, `INV-2`, `INV-3`, `INV-4`, detect-secrets, and SQL audit hygiene: **PASS**.
  - Low 1 (`spec:453` redundant `page.goto` before `reloadColdFromPg`): deferred (matches `17-workspace-sources-codegraph-dna-and-ontology.spec.ts:142-143` convention).
  - Low 2 (`source-unified-health-badge-${id}` checks visibility only): deferred (single `StatusBadge` component renders unified status; avoids churn after green Playwright run).

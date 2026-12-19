---
date: 2026-12-19
story: "7"
domain: "General (feature)"
summary: "Expand `16-ai-models-reindex-connectors-and-broker.spec.ts` (`UJ-15`) to cover `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` write-only secret persistence alongside GitHub (`32`), and audit/harden `19-orches…"
status: done
route: dispatch
baseline_commit: "62309c5c5e834a88e06cc699206a713ab578be72" # pragma: allowlist secret
review_loop_iteration: 0
---

# 7 — E2E Depth Hardening for Single Spec User Journeys UJ2 and UJ15

- **Date**: 2026-12-19
- **Story / Sprint Key**: `7`
- **Capability(ies)**: `REQ-13`, `REQ-14`
- **Author / Context**: Expand `16-ai-models-reindex-connectors-and-broker.spec.ts` (`UJ-15`) to cover `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` write-only secret persistence alongside GitHub (`32`), and audit/harden `19-orchestration-whatif-replay-and-gates.spec.ts` (`UJ-2`) for full UI-driven What-If challenge and targeted step-N replay. | Risk: Standard (`low`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`low`)
**Traces:** REQ-13, REQ-14, OKR-4, INV-1, INV-2, INV-4

**Problem:** Two single-spec User Journeys required depth hardening: (1) `UJ-15` in spec `16` covered `GITLAB` only (plus `GITHUB` in spec `32`), leaving `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` persistence and write-only secret masking uncovered in E2E; (2) `UJ-2` in spec `19` needed an audit to confirm whether What-If challenge creation, impact artifact persistence, and targeted step-N replay are genuinely exercised through the UI without API-only shortcuts.

**Approach:**
1. Add typed `registerEnterpriseConnectorViaUi` helper to `apps/web/e2e/support/localLlmCassetteServer.ts` (keeping `registerGitLabConnectorAndAssertBadge` untouched).
2. Extend spec `16` with one concise test covering `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` creation via UI, cold F5 reload, API/DOM write-only secret masking, and PG18 `enterprise_connectors` ciphertext-at-rest verification (`<= 400 L`).
3. **UJ-2 Audit Verdict (`19-orchestration-whatif-replay-and-gates.spec.ts`):** Test #1 already drives Human Anchor signing, What-If challenge input/submit, and step-N replay through real Cockpit UI components (`CockpitHumanLedGovernanceSection`, `CockpitUpstreamChallengePanel` / `UpstreamChallengeRewindModal`); only test fixture run instantiation uses `POST /api/v1/orchestration/runs/instantiate`. **Do NOT duplicate spec `19`** (`[R-CORE-02]`, `INV-4`). Fix 3 confirmed assertion/race gaps in-place: (a) wait for live `POST .../challenge/preview` and verify server-computed summary & non-empty invalidated steps/sections, (b) serialize `POST .../challenge` submit + feedback before clicking replay + verify `POST .../replay` and feedback, and (c) assert `blackboard_snapshots` active step and `upstream_challenges` `status='REPLAYED'`, `translated_summary`, and non-empty `invalidated_steps_jsonb`/`invalidated_sections_jsonb`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

- **Always:** `INV-1` (`$0` deterministic hermetic E2E), `INV-2` (strict line-1 `@uj`/`@cap` header parity, write-only secret masking), `INV-4` (`<= 400 L` per file, zero redundant spec duplication).
- **Never:** External network calls, production code edits, new SQL tables, or committing before user review.

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Targeted Playwright runs on specs `16` and `19` pass cleanly; `UJ-15` spans specs `16` and `32` with multi-provider masking verified, and `UJ-2` UI-driven replay is confirmed without redundant padding.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / Condition | Expected Output / Behavior |
| --- | --- | --- | --- |
| REQ-13 | Multi-provider connectors (`UJ-15`) | Register `JIRA`, `CONFLUENCE`, `SMTP_MAIL` via UI; cold F5 reload | `201`, `SMTP_MAIL` auth locked to `SERVICE_SECRET` (1 option), secrets cleared & never returned in DOM/API/plaintext DB, fingerprints & rows survive cold F5 in PG18 `enterprise_connectors` |
| REQ-14 | What-If challenge & replay UI (`UJ-2`) | Fill reason, submit challenge, trigger step-N replay via Cockpit UI; cold F5 | Live `POST .../challenge/preview` updates summary & invalidated sets, sequential `challenge` -> `replay` (`200`), stale banner shown, PG18 `upstream_challenges` has `status='REPLAYED'` with persisted impact JSONB and `blackboard_snapshots` `ACTIVE` |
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
| --- | --- | --- | --- |
| **L1a — Python Unit** | N/A | — | No Python production or unit test code changed; existing parity/SQL audits (`test_e2e_sql_coverage_audit.py`, `test_uj_e2e_coverage_gate.py`, `test_uj_prd_experience_consistency.py`) passed (`15 passed`). |
| **L1b — TS/Vitest** | N/A | — | No frontend runtime source code changed; Story 7 hardens E2E specs and E2E support helpers only. |
| **L2 — PG18/Redis/S3** | N/A | — | Persistence for `enterprise_connectors`, `blackboard_snapshots`, and `upstream_challenges` is exercised directly against real ephemeral PG18 in L5 specs `16` and `19`. |
| **L3 — Contract** | N/A | — | No OpenAPI schema or backend contract changes; existing `/api/v1/settings/connectors` and `/api/v1/orchestration/runs/*/challenge*`/`replay` contracts are verified live. |
| **L4 — Evals ($0)** | N/A | — | No LLM prompts or eval datasets modified; specs remain `$0` deterministic. |
| **Security/Red-Team** | N/A | — | Write-only secret masking (DOM, API response, cleared input, ciphertext-at-rest without plaintext substring in PG18) is verified for `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` in spec `16`. |
| **L5 — Playwright E2E** | Extend | `apps/web/e2e/16-ai-models-reindex-connectors-and-broker.spec.ts`, `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts`, `apps/web/e2e/support/localLlmCassetteServer.ts` | Covers `REQ-13` (`JIRA`, `CONFLUENCE`, `SMTP_MAIL` cold-F5 & write-only secret masking) and `REQ-14` (`UJ-2` live What-If preview, serialized submit->replay, PG18 `REPLAYED` & impact JSONB assertions); `7 passed (1.5m)`. |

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
| `mypy` | `PASS` | 0 | 0.64 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 6.86 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 12.14 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.67 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `site-check` | `PASS` | 0 | 1.33 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 2.25 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `implementation-docs` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_implementa…` |
| `openapi-check` | `PASS` | 0 | 9.32 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Cache Hit / Duplicate `read_file` Rate | — (ORCIA_TRANSCRIPTS_DIR unset) |
| `R-READ-02` Full Reads / Matched Convs | — (ORCIA_TRANSCRIPTS_DIR unset) |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`quick`, `flash`) — `0` P0/P1/P2 findings (`3` non-blocking P3 observations):**
  - `low` (deferred): `res.url().endsWith("/challenge")` in spec `19` is safe today (no query string appended by `CockpitUpstreamChallengePanel`), though `new URL(res.url()).pathname.endsWith("/challenge")` would be query-string-safe if params are added later.
  - `low` (deferred): Mount `useEffect` fires an initial `POST .../challenge/preview`; `toContainText(challengeReason)` already guards against matching the initial preview response.
  - `low` (deferred): Spec `16` sits at `399 L` (`<= 400 L` satisfied); future additions should consolidate or extract helpers.
  - `verified clean`: `INV-1` (`$0` `.e2e.internal` hermetic), `INV-2` (line-1 `@uj`/`@cap` parity, `pragma: allowlist secret` on all 3 literals, DOM/API/input/PG18 write-only masking), `INV-4` (no duplicate specs, parameterized SQL on allowed domain tables).

---
date: 2026-12-19
story: "epic-e2e-uj-governance-remediation/story-1"
domain: "General (feature)"
summary: "Enforce bidirectional `@uj`/`@cap` header <-> `capabilities.yaml` parity in `infra/scripts/uj_e2e_coverage.py`, add the missing `@uj` header on spec `22`, realign all 9 drifted E2E spec headers, and…"
status: done
route: dispatch
baseline_commit: "2ebf2f073494d36af90e956dc052b80e83cda8a3" # pragma: allowlist secret
review_loop_iteration: 1
---

# epic-e2e-uj-governance-remediation/story-1 — E2E Header and Capabilities Registry Parity Gate

- **Date**: 2026-12-19
- **Story / Sprint Key**: `epic-e2e-uj-governance-remediation/story-1`
- **Capability(ies)**: `REQ-01`, `REQ-02`, `REQ-03`
- **Author / Context**: Enforce bidirectional `@uj`/`@cap` header <-> `capabilities.yaml` parity in `infra/scripts/uj_e2e_coverage.py`, add the missing `@uj` header on spec `22`, realign all 9 drifted E2E spec headers, and extend `test_uj_e2e_coverage_gate.py`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-01, REQ-02, REQ-03, OKR-1, INV-2, INV-4

**Problem:** `infra/scripts/uj_e2e_coverage.py` discards `parse_e2e_spec_headers(e2e_dir)` without checking parity, allowing 9 drifted E2E spec headers (including a missing `@uj` header on spec `22`) and unverified mismatches between `apps/web/e2e/*.spec.ts` and `docs/product/capabilities.yaml`.

**Approach:** Implement `_check_e2e_header_parity` inside `infra/scripts/uj_e2e_coverage.py` (keeping it `< 350` lines), expand unit tests in `tests/unit/test_uj_e2e_coverage_gate.py` (`<= 400` lines), reconcile line-1 metadata headers on 6 E2E specs and `tests:` entries in `docs/product/capabilities.yaml` for the remaining drifted specs (`00`, `15`, `21`, `31`), regenerate `capabilities-index.md`, and run `pnpm site:sync`, `pnpm site:check`, and `close-story`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-4` (File Size, DAG & No-Padding Discipline); keep `infra/scripts/uj_e2e_coverage.py < 350` lines and `tests/unit/test_uj_e2e_coverage_gate.py <= 400` lines; metadata header edits only inside E2E specs (no assertion changes).

**Never:** Touch foundation capability exemptions (`CAP-006`, `CAP-100`, `CAP-202`), modify application logic, or start Story 2 artifacts (`prd.md`, `EXPERIENCE.md`, `CAP-230`–`CAP-330`).

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm the gate catches missing headers and drift, all 29 existing specs show 0 header<->YAML mismatches, and `capabilities-index.md` plus `pnpm site:check` pass.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-01a | Missing `@uj` or `@cap` header | Spec lacks `@cap`, or lacks `@uj` while not foundation-only | Blocking error naming the spec file | Returned in error list |
| REQ-01b | Header↔YAML mismatch | `@cap` only in header, or spec only in `capabilities.yaml` `tests:` | Blocking mismatch error naming spec and cap(s) | Returned in error list |
| REQ-01c | Unknown tokens | Unknown `@uj` or `@cap` in spec header | Blocking error naming spec and token | Returned in error list |
| REQ-01d | Foundation-capability tolerance | Spec references `kind: foundation` with `uj: []` (mixed or foundation-only) | Accepted with `0` errors | No error emitted |
| REQ-02 | Full repo parity | All 29 `apps/web/e2e/*.spec.ts` vs `capabilities.yaml` | `0` errors and `0` header↔YAML mismatches (spec `22` has `@uj UJ-1, UJ-17`) | Verified via `test_uj_e2e_coverage_gate.py` & `pnpm site:check` |
| REQ-03 | Index & showcase sync | Regenerate index & sync site | `capabilities-index.md` updated; `pnpm site:sync` & `pnpm site:check` exit `0` | Verified via CLI & `close-story` |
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
| **L1a — Python Unit** | Extend | `tests/unit/test_uj_e2e_coverage_gate.py` | Adds bidirectional E2E header↔YAML parity tests (missing `@uj`/`@cap`, header-only `@cap`, YAML-only `tests:`, unknown `@uj`/`@cap`, foundation-capability tolerance) and updates temp fixtures. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI code changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no database, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: governance tooling and metadata parity only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF changes. |
| **L5 — Playwright E2E** | N/A | `apps/web/e2e/{11,12-epic16,22,29,30,31}-*.spec.ts` | N/A: line-1 `@uj`/`@cap` metadata header alignment only; zero test assertions or runtime behavior modified. |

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
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.54 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/mypy --strict apps/api apps/wor…` |
| `lint-tests` | `PASS` | 0 | 6.52 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 11.02 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.18 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python -m pytest tests/unit/tes…` |
| `site-check` | `PASS` | 0 | 1.23 | `/home/romain/.nvm/versions/node/v25.9.0/bin/pnpm site:check` |
| `lint-imports` | `PASS` | 0 | 0.30 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_spine.py --…` |
| `rules-lint` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_agent_rule…` |
| `governance-lint` | `PASS` | 0 | 1.86 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/lint_agent_gover…` |
| `fixture-index` | `PASS` | 0 | 0.13 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_test_fi…` |
| `implementation-docs` | `PASS` | 0 | 0.20 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/check_implementa…` |
| `openapi-check` | `PASS` | 0 | 8.02 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/export_openapi.p…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation/.venv/bin/python scripts/generate_vitest_…` |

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
  - `medium` (`patch`, gate-blocking `E501`): `infra/scripts/uj_e2e_coverage.py:234` and `tests/unit/test_uj_e2e_coverage_gate.py:155,285` exceeded 100 chars (101 chars). **Fixed** by wrapping all 3 lines to `<= 100` chars.
  - `REQ-01..03`, `INV-2`, `INV-4`: PASS (`CAP-200` clean, line limits `< 350` / `<= 400`, foundation exemptions untouched, `mypy` 0 issues).

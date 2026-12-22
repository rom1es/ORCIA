---
date: 2026-12-21
story: "S1-5"
domain: "UI Foundation & Shell"
summary: "Migrate `CreateWorkspaceModal` to `RgaaModalDialog` with unsaved-changes guard while preserving auto-slug, 0-team alert, and RFC 9457 handling, and wrap `ShellFederatedSearchModal` in `OrciaDialog` s…"
status: done
route: dispatch
baseline_commit: "838653e12642184223568bd51653e63eff05e2ab" # pragma: allowlist secret
review_loop_iteration: 0
---

# S1-5 — Upgrade CreateWorkspaceModal to RgaaModalDialog and Enrich Command Palette Speed 1

- **Date**: 2026-12-21
- **Story / Sprint Key**: `S1-5`
- **Capability(ies)**: `E01-REQ-10`, `E01-REQ-11`
- **Author / Context**: Migrate `CreateWorkspaceModal` to `RgaaModalDialog` with unsaved-changes guard while preserving auto-slug, 0-team alert, and RFC 9457 handling, and wrap `ShellFederatedSearchModal` in `OrciaDialog` styling with Platform/Agent/Studio Speed 1 quick-jumps alongside Speed 2. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Migrate `CreateWorkspaceModal` to `RgaaModalDialog` with unsaved-changes guard (preserving auto-slug, 0-team alert, RFC 9457 errors, empty-name validation, and anti-password-manager attributes), replace the raw `rgba()` backdrop in `RgaaModalDialog` with `var(--color-modal-backdrop)`, align `TopHeaderSearchCommand` with `OrciaDialog` design tokens (`orcia-ds-dialog-content`, `orcia-ds-dialog-overlay`, `orcia-ds-header`, single close/cancel button), and enrich `ShellFederatedSearchModal` Speed 1 quick-jumps with RBAC-gated Platform routes, Agents, Processes, and Process Studio shortcuts filtered client-side above live Speed 2 `searchFederated` results.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm RGAA unsaved-changes guard on dirty space modal and verify Speed 1 quick-jumps coexist with Speed 2 `searchFederated`, `Tab` scopes, and `⌘↵` preview.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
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
| Layer | Status | Targets | Rationale |
| --- | --- | --- | --- |
| L1a | N/A | None | No Python kernel/domain/backend code modified in this UI-only story. |
| L1b | Extend | `packages/ui/src/__tests__/story-s1-5-dialog-search-alignment.test.tsx`, `apps/web/src/__tests__/story-s1-5-create-workspace-and-speed1-search.test.tsx` | Verifies `E01-REQ-10` (`RgaaModalDialog` token backdrop, `isSubmitting`, dirty `Escape`/Cancel unsaved guard, stay/discard, auto-slug, 0-team alert, empty-name error, RFC 9457 banner, anti-password-manager attrs) and `E01-REQ-11` (`OrciaDialog` styling, single close/cancel button, Speed 1 Platform/Agent/Process/Studio shortcuts, `isPlatformAdmin` RBAC, coexistence with Speed 2 `searchFederated`, `Tab` scopes, `⌘↵` preview). |
| L2 | N/A | None | No HTTP route, DB schema, or SQLAlchemy repository changes; existing `/api/v1/search` and workspace creation endpoints are reused unchanged. |
| L3 | N/A | None | No DBOS workflow, Dramatiq actor, or Redis stream changes. |
| L4 | N/A | None | No LLM prompt, tool, or deterministic cassette changes. |
| Security | N/A | None | No auth/OIDC/secret handling changes; `Administration` (`/admin`) Speed 1 shortcut is gated by real `auth.roles.includes("PLATFORM_ADMIN")` RBAC and anti-password-manager attributes stay intact. |
| L5 | N/A | None | Playwright E2E specs (`00, 10, 11, 23, 29, 30`) are executed at Epic 1 closure (`INV-7`, `E01-REQ-12`); all existing `data-testid`s and single-cancel-button invariant are preserved. |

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
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.58 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 8.68 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.41 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.73 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.56 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.44 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.49 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `10,616,977` / `3,307,787` |
| Weighted Cost / Pro Share | `2,151,725.10` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.4%` / `3.7%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `33478073-fb63-4d08-ad81-1342d1f84efd, 9fd5d45f-0dc5-4704-b471-8adda8238a02` |
| Always-On Rule Bytes | `AGENTS.md=3886 B`, `always-on=3897 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 24 | 1,384,623 | 92.6% | 14,250 | 288,228.00 | 13.4% |
| `gemini-helium-high` | 65 | 9,232,354 | 91.3% | 53,600 | 1,863,497.10 | 86.6% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 12 | 1,915,903 |
| `other_tool` | 2 | 241,002 |
| `read_docs` | 2 | 45,386 |
| `read_src` | 31 | 2,544,200 |
| `read_test` | 6 | 694,597 |
| `run_test_or_check` | 9 | 1,493,968 |
| `shell_explore` | 16 | 1,994,832 |
| `write_docs` | 2 | 283,098 |
| `write_src` | 2 | 284,769 |
| `write_test` | 7 | 1,119,222 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._

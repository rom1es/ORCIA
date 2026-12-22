---
date: 2026-12-22
story: "S3.1"
domain: "ui"
summary: "Refactor `InboxFeaturePanel` into a flush full-height split with a `240px` collapsible `AssistantHistoryDrawer` (hover trash icon with tooltip), `OrciaIntegratedPageHeader compact`, `max-w-3xl` strea…"
status: done
route: dispatch
baseline_commit: "d479d7a3eaaaa23f4c06e01a07f008a4d0fba44f" # pragma: allowlist secret
review_loop_iteration: 0
---

# S3.1 — Refactor Mon Assistant Full-Height Split Compact Header History Drawer and 2x2 Empty State

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S3.1`
- **Capability(ies)**: `E03-REQ-01`, `E03-REQ-02`, `E03-REQ-03`
- **Author / Context**: Refactor `InboxFeaturePanel` into a flush full-height split with a `240px` collapsible `AssistantHistoryDrawer` (hover trash icon with tooltip), `OrciaIntegratedPageHeader compact`, `max-w-3xl` stream centering, and actionable 2x2 `@agent` starter cards plus 0-pack onboarding banner. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
Refactor `/spaces/$workspaceId/assistant` (`InboxFeaturePanel`, `AssistantTopToolbar`, `AssistantHistoryDrawer`, and `AssistantSpeedSelectorAndStreamView`) into a flush full-height split layout with a `240px` collapsible History Drawer (Cobalt active tint, `nav.collapse` icon, hover-revealed crimson `trash` icon with `OrciaTooltip`), a compact `OrciaIntegratedPageHeader` right pane without nested card borders, `max-w-3xl mx-auto` feed/composer centering, and an actionable empty state showing either a role-aware 0-pack onboarding banner or a 2x2 `@agent` starter prompt grid that prefills the composer.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm full-height split without nested card borders, hover delete icon wired to server deletion, 0-pack role-aware banner, and `@agent` starter prompt prefill.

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
| Layer | Status | Targets | Justification / Invariant |
| --- | --- | --- | --- |
| L1a | create | `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx` | Verifies `E03-REQ-01..03`, `INV-2..4`: flush full-height split without nested card borders, compact `OrciaIntegratedPageHeader`, History Drawer Cobalt tint + `nav.collapse` + tooltip trash deletion, `max-w-3xl` centering, 0-pack role-aware banner, and 2x2 `@agent` starter card prefill. |
| L1b | N/A | None | Pure UI layout and i18n changes; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods touched. |
| L3 | N/A | None | No PG18, Redis, SeaweedFS, or worker integration code touched. |
| L4 | N/A | None | No LLM, prompt, or cassette workflows modified. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`02, 12, 21, 22, 29, 30`) runs at Epic 3 completion (`INV-7`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-s3-1-mon-assistant-split-header-empty-state.test.tsx` | Created | `+363 / -0` |
| `apps/web/src/components/ModuleWorkspaceView.tsx` | Modified | `+6 / -1` |
| `apps/web/src/features/inbox/AssistantEmptyStateCards.tsx` | Created | `+182 / -0` |
| `apps/web/src/features/inbox/AssistantTopToolbar.tsx` | Modified | `+9 / -4` |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Modified | `+28 / -21` |
| `apps/web/src/features/inbox/index.tsx` | Modified | `+73 / -23` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels.ts` | Modified | `+12 / -0` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels_en.ts` | Modified | `+18 / -1` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels_fr.ts` | Modified | `+18 / -1` |
| `apps/web/src/routes/__root.tsx` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/tickets/story-refactor-mon-assistant-full-height-split-compact-header-hist-plan.md` | Created | `+93 / -0` |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | `+8 / -5` |
| `packages/ui/src/primitives/AssistantSpeedSelectorTypes.ts` | Modified | `+1 / -0` |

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
| `mypy` | `PASS` | 0 | 0.73 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.65 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.79 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.88 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.48 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.39 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.22 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `10,479,017` / `2,558,772` |
| Weighted Cost / Pro Share | `1,815,040.50` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `94.3%` / `0.0%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `1cb24ffa-c449-41a2-ad95-a9981ef1fa3b, 980b4c3e-a89d-467e-988e-0f7d29567185` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 43 | 2,181,310 | 93.6% | 14,273 | 401,150.10 | 22.1% |
| `gemini-helium-high` | 55 | 8,297,707 | 94.5% | 43,895 | 1,413,890.40 | 77.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 10 | 1,747,207 |
| `other_tool` | 2 | 259,408 |
| `read_docs` | 1 | 17,901 |
| `read_src` | 40 | 2,552,863 |
| `read_test` | 3 | 424,646 |
| `run_test_or_check` | 9 | 1,646,698 |
| `shell_explore` | 25 | 2,471,014 |
| `write_docs` | 2 | 390,500 |
| `write_src` | 3 | 481,352 |
| `write_test` | 3 | 487,428 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._

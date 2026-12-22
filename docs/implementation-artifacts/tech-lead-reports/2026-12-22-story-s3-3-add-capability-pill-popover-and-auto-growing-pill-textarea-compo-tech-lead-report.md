---
date: 2026-12-22
story: "S3.3"
domain: "ui"
summary: "Upgrade `InboxDisabledBanner` to an interactive capability pill popover and convert `AssistantStickyPromptFooter` to a `rounded-full` auto-growing `<textarea>` (`Enter` send, `Shift+Enter` newline) w…"
status: done
route: dispatch
baseline_commit: "8ecb8a2dfcf38adc396f8396219d9641be4ccf57" # pragma: allowlist secret
review_loop_iteration: 0
---

# S3.3 — Add Capability Pill Popover and Auto-Growing Pill Textarea Composer

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S3.3`
- **Capability(ies)**: `E03-REQ-07`, `E03-REQ-08`, `E03-REQ-09`, `E03-REQ-10`
- **Author / Context**: Upgrade `InboxDisabledBanner` to an interactive capability pill popover and convert `AssistantStickyPromptFooter` to a `rounded-full` auto-growing `<textarea>` (`Enter` send, `Shift+Enter` newline) while preserving attachments, `@`/`/` autocomplete, model/effort popover, and Mode A governance. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
Upgrade `InboxDisabledBanner` into an interactive clickable capability pill opening an upward breakdown popover (active model, tool-calling state, RAG indexing status + source count, reindex state/error, and role-appropriate Admin vs Copy Request CTA), convert `AssistantStickyPromptFooter` from a single-line `<input>` into a `rounded-full` auto-growing `<textarea>` (`Enter` sends, `Shift+Enter` inserts newline), remove the remaining `text-white` utility on the send button in favor of `--color-primary-foreground`, and preserve 100% of existing attachments, `@`/`/` autocomplete, model/effort popover, `data-testid` contracts, and full Mode A `AssistantGovernanceModalAndStudio`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm popover breakdown, multiline `Shift+Enter` vs `Enter` submit, intact attachments and Mode A governance modal, and Epic 3 passes `gate --profile pre-merge` plus Playwright specs `02, 12, 21, 22, 29, 30`.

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
| L1a | create | `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx` | Covers `E03-REQ-07..09`, `INV-2..4`, focus restoration, live-region ARIA placement, `Shift+Enter` vs `Enter`, `rounded-full` pill composer, and Mode A governance continuity. |
| L1b | N/A | None | Pure UI alignment and i18n; no Python domain/DB logic modified. |
| L2 | N/A | None | No FastAPI routes, OpenAPI schemas, or API client methods modified. |
| L3 | N/A | None | No PG18/Redis/SeaweedFS integration changes. |
| L4 | N/A | None | No LLM/prompt/cassette logic changed. |
| Security | N/A | None | No auth, RBAC, CSRF, secret, or tenant-isolation logic changed. |
| L5 | N/A | None | Epic-level Playwright E2E gate (`02, 12, 21, 22, 29, 30`) runs at Epic 3 completion (`INV-7`). |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `apps/web/src/__tests__/story-s3-3-capability-pill-popover-and-pill-composer.test.tsx` | Created | `+282 / -0` |
| `apps/web/src/features/inbox/InboxDisabledBanner.tsx` | Modified | `+254 / -47` |
| `apps/web/src/features/inbox/index.tsx` | Modified | `+1 / -0` |
| `apps/web/src/i18n/locales/assistant_labels.ts` | Modified | `+11 / -0` |
| `apps/web/src/i18n/locales/assistant_labels_en.ts` | Modified | `+12 / -0` |
| `apps/web/src/i18n/locales/assistant_labels_fr.ts` | Modified | `+12 / -0` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/tickets/story-add-capability-pill-popover-and-auto-growing-pill-textarea-c-plan.md` | Created | `+86 / -0` |
| `packages/ui/src/components/RgaaModalDialog.tsx` | Modified | `+8 / -4` |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | `+3 / -3` |
| `packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx` | Modified | `+1 / -1` |
| `packages/ui/src/primitives/AssistantStickyPromptFooter.tsx` | Modified | `+31 / -14` |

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
| `mypy` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 10.06 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.03 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.97 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.53 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.49 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 11.31 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `9,275,520` / `3,596,471` |
| Weighted Cost / Pro Share | `1,470,802.00` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `96.2%` / `1.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `925845d4-c669-47ef-9da3-7f57f086f728, da8ee43d-47ef-434c-bc4e-aa264a483487` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 21 | 946,749 | 90.6% | 11,880 | 221,857.50 | 15.1% |
| `gemini-helium-high` | 61 | 8,328,771 | 96.9% | 45,070 | 1,248,944.50 | 84.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 11 | 1,689,293 |
| `other_tool` | 2 | 206,081 |
| `read_docs` | 2 | 60,771 |
| `read_src` | 19 | 1,333,617 |
| `read_test` | 10 | 943,691 |
| `run_test_or_check` | 13 | 2,023,995 |
| `shell_explore` | 16 | 1,697,567 |
| `write_docs` | 3 | 506,670 |
| `write_src` | 1 | 185,050 |
| `write_test` | 5 | 628,785 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._

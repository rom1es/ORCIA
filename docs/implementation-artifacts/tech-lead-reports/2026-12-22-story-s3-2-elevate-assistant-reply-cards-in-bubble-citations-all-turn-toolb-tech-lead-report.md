---
date: 2026-12-22
story: "S3.2"
domain: "ui"
summary: "Render assistant replies on `--color-surface-card` with `@agentSlug`, move collapsible citation cards into the bubble footer wired to `SourceLineInspectorDrawer`, show `28x28` action toolbar on every…"
status: done
route: dispatch
baseline_commit: "4d654dcfa52cc47d061749a39543a97f7fbc0814" # pragma: allowlist secret
review_loop_iteration: 0
---

# S3.2 — Elevate Assistant Reply Cards In-Bubble Citations All-Turn Toolbar and Process Picker

- **Date**: 2026-12-22
- **Story / Sprint Key**: `S3.2`
- **Capability(ies)**: `E03-REQ-04`, `E03-REQ-05`, `E03-REQ-06`
- **Author / Context**: Render assistant replies on `--color-surface-card` with `@agentSlug`, move collapsible citation cards into the bubble footer wired to `SourceLineInspectorDrawer`, show `28x28` action toolbar on every assistant turn, and open an active-process picker modal on `Poursuivre dans un Processus`. | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
Elevate assistant reply cards to `--color-surface-card` with optional Cobalt `@agentSlug` badge, move collapsible structured source/glossary/tool citation cards inside the reply bubble footer wired to `SourceLineInspectorDrawer`, render the compact `28x28` action toolbar on every assistant turn (with `OrciaTooltip` and Cobalt `Poursuivre dans un Processus` pill), and open a new `AssistantProcessHandoffModal` listing active space workflows when clicking `Poursuivre dans un Processus`, while preserving 100% of SSE streaming, approval cards, `PermissionBrokerCard`, MathML/Mermaid/MCP App Webview plugins, and Mode A governance.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
_See story verify contract._

- **Ticket `verify`**: Unit tests confirm in-bubble citations open `SourceLineInspectorDrawer`, all turns display feedback/copy/save/deepen actions, process picker lists active processes, and SSE/MathML/Mermaid/MCP App Webview plugins remain intact.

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
| L1a | create | `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx` | Covers `E03-REQ-04..06`, `INV-2..4`. |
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
| `apps/web/src/__tests__/assistant-space-canvas-and-ux-fixes.test.tsx` | Modified | `+4 / -4` |
| `apps/web/src/__tests__/story-s3-2-reply-cards-citations-toolbar-process-picker.test.tsx` | Created | `+397 / -0` |
| `apps/web/src/features/inbox/AssistantProcessHandoffModal.tsx` | Created | `+214 / -0` |
| `apps/web/src/features/inbox/InboxActiveTraceAndTurns.tsx` | Modified | `+10 / -1` |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Modified | `+35 / -21` |
| `apps/web/src/features/inbox/inboxCitationHelpers.ts` | Modified | `+19 / -2` |
| `apps/web/src/features/inbox/index.tsx` | Modified | `+41 / -9` |
| `apps/web/src/generated/orciaSiteManifest.ts` | Modified | `+3 / -1` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels.ts` | Modified | `+11 / -0` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels_en.ts` | Modified | `+14 / -0` |
| `apps/web/src/i18n/locales/feature_inbox_assistant_labels_fr.ts` | Modified | `+14 / -0` |
| `docs/implementation-artifacts/bmad/initiative-orcia-ds-ui-alignment/tickets/epic-03-mon-assistant-ui-alignment/tickets/story-elevate-assistant-reply-cards-in-bubble-citations-all-turn-t-plan.md` | Created | `+98 / -0` |
| `docs/site-catalog/index.html` | Modified | `+1 / -1` |
| `packages/ui/src/index.ts` | Modified | `+7 / -0` |
| `packages/ui/src/primitives/AssistantActiveStreamContent.tsx` | Modified | `+16 / -1` |
| `packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx` | Modified | `+168 / -5` |
| `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx` | Modified | `+27 / -13` |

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
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.61 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/mypy --strict apps/api apps/worker packages/o…` |
| `lint-tests` | `PASS` | 0 | 9.15 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.01 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_i18n_backend…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.48 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python -m pytest tests/unit/test_integration_…` |
| `lint-imports` | `PASS` | 0 | 0.41 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_spine.py --workspace docs…` |
| `rules-lint` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.46 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_test_fixture_index.py…` |
| `openapi-check` | `PASS` | 0 | 10.58 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.18 | `/home/romain/Documents/Projects/ORCIA-wt-ds-alignment/.venv/bin/python scripts/generate_vitest_openapi_mocks.…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `18,140,495` / `5,903,430` |
| Weighted Cost / Pro Share | `3,193,548.55` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `95.4%` / `3.6%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `1fbd0e30-6832-4b78-8ebf-42abca35cb20, ab7001d5-81d3-45ec-be5f-c6efcab07590, f0977496-b72e-4cb8-9777-5250e3fc695f` |
| Always-On Rule Bytes | `AGENTS.md=3920 B`, `always-on=3931 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 19 | 1,182,396 | 91.3% | 14,958 | 270,974.10 | 8.5% |
| `gemini-4-neon-high` | 17 | 1,026,656 | 84.5% | 24,884 | 517,821.45 | 16.2% |
| `gemini-helium-high` | 95 | 15,931,443 | 96.4% | 74,962 | 2,404,753.00 | 75.3% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 14 | 2,370,194 |
| `other_tool` | 6 | 744,374 |
| `read_docs` | 7 | 553,036 |
| `read_src` | 33 | 2,958,938 |
| `read_test` | 13 | 1,846,615 |
| `run_test_or_check` | 14 | 2,596,740 |
| `shell_explore` | 27 | 4,145,599 |
| `write_docs` | 4 | 774,606 |
| `write_src` | 5 | 690,318 |
| `write_test` | 8 | 1,460,075 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
_None._

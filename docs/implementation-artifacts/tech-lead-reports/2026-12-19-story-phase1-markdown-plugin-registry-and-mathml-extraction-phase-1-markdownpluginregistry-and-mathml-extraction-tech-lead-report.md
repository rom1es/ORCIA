---
date: 2026-12-19
story: "story-phase1-markdown-plugin-registry-and-mathml-extraction"
domain: "General (feature)"
summary: "Introduce Tier 1 `MarkdownPluginRegistry` (`FencedBlockPlugin`, `InlineSyntaxPlugin`) in `@orcia/ui`, propagate `isStreaming` from `AssistantActiveStreamContent.tsx`, extract commit `e1a36a34`'s LaTe…"
status: done
route: dispatch
baseline_commit: "b038ef19ce0019664a471126a6642872b0166709" # pragma: allowlist secret
review_loop_iteration: 0
---

# story-phase1-markdown-plugin-registry-and-mathml-extraction — Phase 1 MarkdownPluginRegistry and MathML Extraction

- **Date**: 2026-12-19
- **Story / Sprint Key**: `story-phase1-markdown-plugin-registry-and-mathml-extraction`
- **Capability(ies)**: `REQ-07`, `REQ-08`, `REQ-09`
- **Author / Context**: Introduce Tier 1 `MarkdownPluginRegistry` (`FencedBlockPlugin`, `InlineSyntaxPlugin`) in `@orcia/ui`, propagate `isStreaming` from `AssistantActiveStreamContent.tsx`, extract commit `e1a36a34`'s LaTeX MathML renderer into the first built-in Tier 1 plugin, and shrink `FormattedMarkdownContent.tsx` to `<= 250` lines with zero `dangerouslySetInnerHTML`. | Risk: Standard (`medium`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-19T09:13:30Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase1-markdown-plugin-registry-and-mathml-extraction.md`
- **Story ID**: `story-phase1-markdown-plugin-registry-and-mathml-extraction`
- **Targets**: `7` | **Query tokens**: `and, extraction, markdownpluginregistry, mathml, phase, req`
- **Scope Ceiling**: `7/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `docs/architecture/adr/AD-26-assistant-plugins-webview-governance.md` (`91` L, compact): *(no top-level exported symbols)*
- `packages/ui/src/__tests__/formatted-markdown-math.test.tsx` (`135` L, compact): *(no top-level exported symbols)*
- `packages/ui/src/components/FormattedMarkdownContent.tsx` (`349` L, bounded-read required (>200 L)): 3 symbol(s)
- `packages/ui/src/components/latexMathRenderer.ts` (`386` L, bounded-read required (>200 L)): 1 symbol(s)
- `packages/ui/src/components/markdownBlockParser.ts` (`233` L, bounded-read required (>200 L)): 2 symbol(s)
- `packages/ui/src/index.ts` (`836` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `packages/ui/src/primitives/AssistantActiveStreamContent.tsx` (`205` L, bounded-read required (>200 L)): 3 symbol(s)

##### Symbol & Line-Range Manifest
| Slice (`path:start-end`) | Symbol |
| :--- | :--- |
| `packages/ui/src/components/FormattedMarkdownContent.tsx:8-14` | `export FormattedMarkdownContentProps` |
| `packages/ui/src/components/FormattedMarkdownContent.tsx:84-212` | `export renderInlineMarkdownNodes` |
| `packages/ui/src/components/FormattedMarkdownContent.tsx:214-349` | `export FormattedMarkdownContent` |
| `packages/ui/src/components/latexMathRenderer.ts:367-386` | `export renderLatexMath` |
| `packages/ui/src/components/markdownBlockParser.ts:1-7` | `export ParsedMarkdownBlock` |
| `packages/ui/src/components/markdownBlockParser.ts:118-233` | `export parseMarkdownBlocks` |
| `packages/ui/src/primitives/AssistantActiveStreamContent.tsx:19-25` | `export AssistantActiveStreamLabels` |
| `packages/ui/src/primitives/AssistantActiveStreamContent.tsx:27-58` | `export AssistantActiveStreamContentProps` |
| `packages/ui/src/primitives/AssistantActiveStreamContent.tsx:60-205` | `export AssistantActiveStreamContent` |

#### 1b. Transitive Blast Radius (1-hop)
- Source: `ast_fallback` (`521.7ms`) | Callers: `0` | Callees: `121` | Fallback: `endpoint_unset`
##### Callees (`121`)
- `packages/ui/src/components/AgentDetailAndSandboxModal.tsx`
- `packages/ui/src/components/AgentExecutionTrace.tsx`
- `packages/ui/src/components/AgentExecutionTraceTypes.ts`
- `packages/ui/src/components/AgentGovernanceTypesAndDefaults.ts`
- `packages/ui/src/components/AgentStudioCardItem.tsx`
- `packages/ui/src/components/AgentsAndSkillsManagerView.tsx`
- `packages/ui/src/components/ContextualInfoTriggerButton.tsx`
- `packages/ui/src/components/DisabledButtonAlertIndicator.tsx`
- `packages/ui/src/components/RgaaModalDialog.tsx`
- `packages/ui/src/components/SkillDetailAndSandboxModal.tsx`
- `packages/ui/src/components/SkillStudioCardItem.tsx`
- `packages/ui/src/components/SourceLineInspectorDrawer.tsx`
- `packages/ui/src/components/WorkspaceAssistantPinnedCard.tsx`
- `packages/ui/src/components/icons/index.ts`
- `packages/ui/src/hooks/useResponsiveBreakpoint.ts`
- `packages/ui/src/primitives/ActivityLogExplorerView.tsx`
- `packages/ui/src/primitives/ActivityLogFiltersBar.tsx`
- `packages/ui/src/primitives/ActivityLogProvenanceExportBar.tsx`
- `packages/ui/src/primitives/ActivityProvenanceModal.tsx`
- `packages/ui/src/primitives/AdminMcpTestBenchCard.tsx`
- *(+101 more)*

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
##### Unit (`tests/unit/`)
- `tests/unit/test_ad26_phase0a_csp_and_pii_port.py` [canonical] *(via query-match)*
- `tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py` [canonical] *(via query-match)*
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit)*
- `tests/unit/tooling/test_finops_phase0_and_fmt_check.py` [canonical] *(via query-match)*
##### Frontend (`Vitest` / `Playwright`)
- Vitest related `packages/ui`: `src/__tests__/formatted-markdown-math.test.tsx`, `src/components/FormattedMarkdownContent.tsx`, `src/components/latexMathRenderer.ts`, `src/components/markdownBlockParser.ts`, `src/index.ts`, `src/primitives/AssistantActiveStreamContent.tsx`
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-081` | DNA chain and glossary ('to validate' business rules, extraction) | feature | live | runtime | UJ-5, UJ-18 | 1 |
| `CAP-002` | Multi-source federated catalog (db/git/nexus/confluence/jira) and 4-l… | feature | live | runtime | UJ-9, UJ-19 | 1 |
| `CAP-003` | Passthrough / service principal execution and Permission Broker (pre-… | feature | live | runtime | UJ-7, UJ-16 | 1 |
| `CAP-004` | Day-0 bootstrap system workflows and team onboarding | feature | live | runtime | UJ-13 | 1 |
| `CAP-005` | Day-0 admin persistence and database reset (pnpm db:reset) | feature | live | runtime | UJ-13 | 1 |
| `CAP-011` | Incremental differentiated indexing and tripartite Confluence↔Jira↔Gi… | feature | live | runtime | UJ-3, UJ-18 | 1 |
| `CAP-020` | Workflow-as-code YAML/JSON and multi-audience artifact templates | feature | live | runtime | UJ-1, UJ-10 | 1 |
| `CAP-023` | Mandatory human anchors and arbitration / tie-break | feature | live | runtime | UJ-5 | 1 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |
| `apps/web/src/__tests__/setup/autonomyTriggersAndWorkflowsV2Handlers.ts` | Vitest setup/mock helper module. | `handleAutonomyTriggersAndWorkflowsV2Route` |
| `apps/web/src/__tests__/setup/dnaMechanismsMockHandlers.ts` | Vitest setup/mock helper module. | `handleDnaMechanismsMockRoute` |

### 1.3 Acceptance Criteria
- `REQ-07`: Custom `FencedBlockPlugin` and `InlineSyntaxPlugin` execute in deterministic priority order; unregistered languages, `null` returns, and throwing plugins safely fall back to copyable raw code blocks / plain text.
- `REQ-08`: `isStreaming` and `isIncomplete` propagate from `AssistantActiveStreamContent` (`isGenerating`) into `FormattedMarkdownContent` and fenced/inline plugin contexts without throwing or flicker.
- `REQ-09`: `mathPlugin` is registered by default in `MarkdownPluginRegistry`, `formatted-markdown-math.test.tsx` passes with zero regression, `FormattedMarkdownContent.tsx <= 250` lines, and zero `dangerouslySetInnerHTML` exists across all markdown/plugin modules.

- **Ticket `verify`**: Vitest confirms `formatted-markdown-math.test.tsx` passes with zero regression, new registry and `isStreaming` tests pass, `FormattedMarkdownContent.tsx <= 250` lines, and zero `dangerouslySetInnerHTML` exists across all markdown/plugin modules.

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
- [x] `packages/ui/src/components/markdownPluginRegistry.ts`: Create typed `MarkdownPluginRegistry` (`FencedBlockPlugin`, `InlineSyntaxPlugin`, `MarkdownPluginBundle`, priority ordering, idempotent registration, `clone`/`unregister`, safe `canHandle` guard) plus `createDefaultMarkdownPluginRegistry` and `defaultMarkdownPluginRegistry`.
- [x] `packages/ui/src/components/plugins/mathPlugin.tsx`: Extract `findInlineMathEnd`, `mathFencedBlockPlugin` (`math`/`latex`), `mathInlineSyntaxPlugin` (`\$`, `$$...$$`, `\[...\]`, `\(...\)`, `$...$`), and `mathPlugin` bundle reusing existing `latexMathRenderer.ts` in place.
- [x] `packages/ui/src/components/markdownBlockParser.ts`: Add optional `isIncomplete?: boolean` to `ParsedMarkdownBlock` and detect trailing unclosed fenced blocks without applying Python reindent/prose regexes to incomplete fence bodies.
- [x] `packages/ui/src/components/FormattedMarkdownContent.tsx`: Refactor to delegate fenced blocks (including `math`) and inline syntax to `MarkdownPluginRegistry`, propagate `isStreaming` and `pluginRegistry`, add non-silent try/catch raw fallback, and shrink file to `<= 250` lines with zero `dangerouslySetInnerHTML`.
- [x] `packages/ui/src/primitives/AssistantActiveStreamContent.tsx`: Add optional `pluginRegistry` prop and pass `isStreaming={isGenerating}` and `pluginRegistry={pluginRegistry}` into `FormattedMarkdownContent`.
- [x] `packages/ui/src/index.ts`: Export `InlineMarkdownRenderOptions`, `ParsedMarkdownBlock`, `MarkdownPluginRegistry`, default registry helpers/types, and `mathPlugin` exports.
- [x] `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx`: Add Vitest coverage for custom fenced/inline plugins, priority/order/idempotency/unregister, throwing/null fallbacks, `isStreaming` + incomplete SSE fence propagation, `mathPlugin` extraction, `FormattedMarkdownContent.tsx <= 250` lines, and zero `dangerouslySetInnerHTML`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | N/A | N/A | Pure `@orcia/ui` frontend refactor; no Python core/domain/API changes. |
| L1b | Create | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx` (extend runs of `formatted-markdown-math.test.tsx`, `assistant-workspace-core.test.tsx`, `story-23-2-assistant-error-banner.test.tsx`) | Verifies `REQ-07`, `REQ-08`, `REQ-09` registry contract, priority ordering, incomplete SSE fence streaming propagation, and `mathPlugin` extraction. |
| L2 | N/A | N/A | No database, Redis, SeaweedFS, or HTTP integration surface touched. |
| L3 | N/A | N/A | No backend API contract or OpenAPI schema changes. |
| L4 | N/A | N/A | No LLM prompt, tool catalog, or evaluation pipeline changes. |
| Security | Extend | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx`, `packages/ui/src/__tests__/ui-isolation.test.ts` | Asserts zero `dangerouslySetInnerHTML` across all markdown/plugin modules, safe exception fallback, and `@orcia/ui` import/token isolation (`INV-2`, `INV-3`, `INV-5`). |
| L5 | N/A | N/A | No Playwright E2E flow or routing changes; UI behavior covered deterministically by `@orcia/ui` Vitest suite and `@orcia/web` typecheck. |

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
| `ruff-check` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.03 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.14 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/mypy --strict apps/api apps/worker pac…` |
| `lint-tests` | `PASS` | 0 | 7.36 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 13.32 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_i18n_…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.76 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_integ…` |
| `lint-imports` | `PASS` | 0 | 0.39 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.08 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_spine.py --workspa…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.15 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.12 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_test_fixture_i…` |
| `openapi-check` | `PASS` | 0 | 10.11 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/export_openapi.py --che…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_vitest_openapi…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `13,346,392` / `3,747,858` |
| Weighted Cost / Pro Share | `3,303,524.40` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `90.4%` / `3.8%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `335272c9-1bb4-4776-9900-7055e8bcc2ec, d0fc5ff4-c571-4ad9-8dfe-a8ab1a1425e4` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 9 | 335,154 | 82.5% | 13,200 | 139,145.40 | 4.2% |
| `gemini-4-neon-high` | 36 | 4,472,410 | 91.2% | 38,825 | 1,434,993.30 | 43.4% |
| `gemini-helium-high` | 59 | 8,538,828 | 90.3% | 32,823 | 1,729,385.70 | 52.4% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 13 | 1,866,216 |
| `other_tool` | 9 | 1,296,545 |
| `read_docs` | 1 | 23,782 |
| `read_src` | 21 | 2,041,632 |
| `read_test` | 12 | 1,694,785 |
| `run_test_or_check` | 8 | 1,182,658 |
| `shell_explore` | 28 | 3,605,800 |
| `write_docs` | 2 | 309,472 |
| `write_src` | 4 | 455,087 |
| `write_test` | 6 | 870,415 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
Quick flash review lens (`research` / `flash` on `.agent_check/tmp/diff-b038ef19ce00.diff`) returned **`NO_BLOCKERS`** with 3 minor observations — all addressed in-place:

| Severity | Location | Finding | Resolution |
| :--- | :--- | :--- | :--- |
| minor | `packages/ui/src/components/FormattedMarkdownContent.tsx` | Third-party `InlineSyntaxPlugin` returning an unkeyed React element could trigger a missing-`key` warning | Fixed: wrap `rendered` in `<React.Fragment key={inlineKey}>` when `React.isValidElement(rendered) && rendered.key == null` |
| minor | `packages/ui/src/components/markdownBlockParser.ts` | Incomplete fence regex matched `\n` but not `\r\n` (CRLF) | Fixed: changed `[ \t]*\n` to `[ \t]*\r?\n` |
| minor | `packages/ui/src/__tests__/markdown-plugin-registry.test.tsx` | Clone isolation assertion ran before `unregister`; `findInlineEmphasisEnd` plugin-skip branch wasn't directly tested with `*` inside math | Fixed: assert `defaultMarkdownPluginRegistry.has(mathPlugin.id)` after `withoutMath.unregister(...)` and added `*calc $a * b$ end*` case |

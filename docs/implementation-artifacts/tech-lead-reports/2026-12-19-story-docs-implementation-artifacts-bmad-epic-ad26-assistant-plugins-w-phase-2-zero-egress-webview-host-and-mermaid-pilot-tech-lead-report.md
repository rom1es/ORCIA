---
date: 2026-12-19
story: "docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase2-zero-egress-webview-host-and-mermaid-pilot.md"
domain: "General (feature)"
summary: "Hard-blocked by Phase 0 and Phase 1 (`after = [1, 2, 3]`). Build `<PluginWebviewFrame />` (`sandbox="allow-scripts"`, opaque origin, zero-egress CSP without `navigate-to 'none'`, typed `postMessage`…"
status: done
route: dispatch
baseline_commit: "dfc89202da6c112de304bd1bcd7788eb6877adbb" # pragma: allowlist secret
review_loop_iteration: 0
---

# docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase2-zero-egress-webview-host-and-mermaid-pilot.md — Phase 2 Zero-Egress Webview Host and Mermaid Pilot

- **Date**: 2026-12-19
- **Story / Sprint Key**: `docs/implementation-artifacts/bmad/epic-ad26-assistant-plugins-webview/tickets/story-phase2-zero-egress-webview-host-and-mermaid-pilot.md`
- **Capability(ies)**: `REQ-10`, `REQ-11`, `REQ-12`
- **Author / Context**: Hard-blocked by Phase 0 and Phase 1 (`after = [1, 2, 3]`). Build `<PluginWebviewFrame />` (`sandbox="allow-scripts"`, opaque origin, zero-egress CSP without `navigate-to 'none'`, typed `postMessage` JSON-RPC bridge, `5,000 ms` watchdog, `256 KB` cap), pin `mermaid` in `ARCHITECTURE-SPINE.md` `## Stack` (`R-CORE-06`), and ship the lazy-loaded Mermaid plugin (Preview/Source toggle, Zoom/Fullscreen, host-proxied Copy/Export SVG, streaming and syntax-error fallback, Layer 2/4 prompt capability snippet, and optional read-only syntax validation tool). | Risk: Tier-1 (`high`)
- **Associated Commits**: `uncommitted / local`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Tier-1 (`high`)
_No intent section recorded._

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

### 1.3 Acceptance Criteria
- `REQ-10`: `<PluginWebviewFrame />` emits opaque-origin `sandbox="allow-scripts"` zero-egress CSP (no `navigate-to 'none'`, no `'unsafe-eval'`, no `allow-same-origin`), enforces `event.source` + `manifest.declaredTools`, unmounts after `5,000 ms` timeout, and blocks `> 256 KB` payloads.
- `REQ-11`: `mermaid` `13.0.0` is pinned in `ARCHITECTURE-SPINE.md` (`lint_spine.py = 0`, `pnpm site:check = 0`), bundled as a lazy Vite chunk (`0 KB` cost without diagrams), streams raw preview safely, renders SVG strictly inside the iframe with Preview/Source/Zoom/Fullscreen/Copy/Export/Theme sync, and falls back cleanly on syntax error.
- `REQ-12`: `<plugin_formatting_capabilities>` snippet for Mermaid is `<= 800` chars with Layer 2/4 SHA-256 parity between runtime and preview; `mermaid.validate` is read-only and obeys Steps A–E through `GovernedAssistantToolRouter`.

- **Ticket `verify`**: Vitest and Playwright confirm opaque-origin iframe isolation, blocked `fetch`/`XHR`/external image egress, `5s` timeout fallback, Mermaid rendering/export/fallback, and `lint_spine.py = 0` with `mermaid` pinned.

### 1.4 I/O, Edge Cases & Design Notes
_No I/O matrix recorded in plan._
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] `packages/orcia-core/src/orcia_core/orchestration/_plugin_prompt_capabilities.py` & `assistant_turn_engine.py`: Add `MERMAID_PLUGIN_ID`, `MERMAID_PROMPT_CAPABILITY_SNIPPET` (`<= 800` chars), `build_mermaid_prompt_capability()`, and forward `plugin_capabilities` through `AssistantTurnEngine.n2_plan_and_assemble_async`.
- [x] `packages/orcia-core/src/orcia_core/ports/assistant_tool_executor_port.py`, `packages/orcia-core/src/orcia_core/agents/_assistant_mermaid_validator.py`, `_assistant_tool_catalog.py`, `_assistant_tool_execution.py`: Add `"plugin_validator"` category, `mermaid_validator_enabled` flag, read-only `mermaid.validate` descriptor & syntax validator routed via `GovernedAssistantToolRouter`.
- [x] Add unit + Playwright security specs covering `REQ-10`, `REQ-11`, `REQ-12`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- [x] Pin exact `"mermaid": "13.0.0"` in `packages/ui/package.json` (`pnpm install`) and `docs/architecture/ARCHITECTURE-SPINE.md` `## Stack` (`lint_spine.py = 0`, `pnpm site:sync` + `pnpm site:check`).
- [x] `packages/ui/src/components/pluginWebviewProtocol.ts` & `packages/ui/src/components/PluginWebviewFrame.tsx`: Opaque-origin `<iframe sandbox="allow-scripts" referrerpolicy="no-referrer">`, restrictive `allow`, zero-egress nonce CSP, `event.source` + `manifest.declaredTools` JSON-RPC bridge, `5,000 ms` watchdog, `256 KB` payload cap, host-proxied Copy/Export SVG.
- [x] `packages/ui/src/types/rawAssets.d.ts`, `packages/ui/src/components/plugins/mermaidRuntimeLoader.ts`, `packages/ui/src/components/plugins/mermaidPlugin.tsx`: Lazy `mermaid/dist/mermaid.min.js?raw` loader, `securityLevel: "strict"` inside iframe, Preview/Source toggle, Zoom, Fullscreen modal, host-proxied Copy/Export SVG, light/dark `.orcia-ds-*` theme sync, streaming-safe raw preview, syntax-error fallback; register in `markdownPluginRegistry.ts` and export from `packages/ui/src/index.ts`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Targets | Rationale / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Create | `tests/unit/test_ad26_phase2_mermaid_prompt_and_validator.py` (re-run `tests/unit/test_ad26_phase0b_rbac_tool_bridge_and_prompt_parity.py`) | Verifies `REQ-12` Mermaid prompt capability cap, Layer 2/4 SHA-256 parity, catalog gating, and read-only `mermaid.validate` Steps A–E execution & PII scrubbing. |
| L1b | Create | `packages/ui/src/__tests__/plugin-webview-frame.test.tsx`, `packages/ui/src/__tests__/mermaid-plugin.test.tsx` | Verifies `REQ-10` & `REQ-11` CSP, sandbox/allow attrs, `256 KB` cap, `5,000 ms` watchdog, JSON-RPC bridge, streaming safety, controls, theme sync, and fallback. |
| L2 | N/A | N/A | No DB/Redis/SeaweedFS schema or adapter changes. |
| L3 | N/A | N/A | No HTTP route or OpenAPI schema changes. |
| L4 | N/A | N/A | No live LLM invocation; prompt parity checked deterministically in L1a. |
| Security | Extend | `plugin-webview-frame.test.tsx`, `34-ad26-webview-zero-egress-and-mermaid.spec.ts`, `test_ad26_phase2_mermaid_prompt_and_validator.py` | Verifies zero egress, opaque origin, no `dangerouslySetInnerHTML`, no `navigate-to 'none'`, no `'unsafe-eval'`, undeclared `callTool` block, and observer denial. |
| L5 | Create | `apps/web/e2e/34-ad26-webview-zero-egress-and-mermaid.spec.ts` | Proves real Chromium zero-egress CSP enforcement, lazy chunk loading, opaque iframe origin, interactive controls, 5s timeout unmount, and `> 256 KB` fallback. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| — | No committed diff from baseline | — |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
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
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.86 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/mypy --strict apps/api apps/worker pac…` |
| `lint-tests` | `PASS` | 0 | 8.66 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.58 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_i18n_…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 4.44 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m pytest tests/unit/test_integ…` |
| `lint-imports` | `PASS` | 0 | 0.37 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.06 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_spine.py --workspa…` |
| `rules-lint` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.63 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.14 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_test_fixture_i…` |
| `openapi-check` | `PASS` | 0 | 11.15 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/export_openapi.py --che…` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.11 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/generate_vitest_openapi…` |
| `coverage-gate` | `PASS` | 0 | 0.44 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python scripts/agent_check_lib/coverag…` |
| `diff-cover` | `PASS` | 0 | 0.57 | `/home/romain/Documents/Projects/ORCIA-ad26-assistant-plugins/.venv/bin/python -m diff_cover.diff_cover_tool /…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `31,066,059` / `11,135,361` |
| Weighted Cost / Pro Share | `6,942,488.55` units / `12.9%` |
| Cache Hit / Duplicate `read_file` Rate | `92.5%` / `1.9%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `2e1b8ff4-72e3-403c-ba8f-5c643bfce8c2, dea271d4-a6c9-437a-b32c-bb28db6727d4, ff929d99-664e-4983-be07-dbebd54a66b4` |
| Always-On Rule Bytes | `AGENTS.md=3719 B`, `always-on=3730 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-tiered-high` | 12 | 619,149 | 85.6% | 16,457 | 207,882.50 | 3.0% |
| `gemini-4-neon-high` | 25 | 3,790,376 | 90.1% | 38,097 | 1,303,667.85 | 18.8% |
| `gemini-helium-high` | 96 | 25,735,658 | 93.2% | 98,360 | 4,533,967.90 | 65.3% |
| `gemini-helium-tiered-xhigh` | 12 | 920,876 | 86.8% | 24,450 | 896,970.30 | 12.9% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 14 | 3,940,563 |
| `other_tool` | 10 | 2,466,927 |
| `read_docs` | 2 | 43,685 |
| `read_src` | 30 | 2,648,188 |
| `read_test` | 13 | 2,947,291 |
| `run_test_or_check` | 21 | 5,482,364 |
| `shell_explore` | 28 | 6,993,551 |
| `write_src` | 17 | 3,837,784 |
| `write_test` | 10 | 2,705,706 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `none`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
Parallel read-only reviews ran on `.agent_check/tmp/diff-dfc89202da6c.diff` (`quick` flash lens + `arch-orcia` pro security reviewer per T-D3 `risk: high` / security / spine). All blocking and valid findings were resolved in one batched pass and re-verified:

| Source | Severity | Location | Finding | Resolution |
| --- | --- | --- | --- | --- |
| `arch-orcia` | High (Blocker) | `PluginWebviewFrame.tsx`, `mermaidPlugin.tsx` | Unsolicited/unsanitized `orcia.copy`/`orcia.exportSvg` proxy lacked size cap, user-activation gate, SVG check, and filename sanitization | Fixed: added `hasUserActivation()`, `maxPayloadBytes`, `isValidSvgMarkup()`, `sanitizeSvgExportFilename()`; removed iframe-initiated `onCopyText`/`onExportSvg` wiring from `mermaidPlugin.tsx` (host toolbar owns Copy/Export) |
| `arch-orcia` | Medium | `mermaidPlugin.tsx` | Undefined `.orcia-ds-badge` / `.orcia-ds-badge-warning` classes | Fixed: reused existing `<StatusBadge tone="amber" ... />` DS primitive |
| `arch-orcia` | Medium | `PluginWebviewFrame.tsx` | Missing `key={nonce}`, uncanceled `onCallTool` async settlement across reloads, inline `manifest.declaredTools` resetting watchdog | Fixed: added `key={nonce}`, effect-local `cancelled` flag, and `declaredToolsRef` outside effect deps; extracted helpers to `pluginWebviewProtocol.ts` (`374` L / `338` L) |
| `quick` | Medium | `_assistant_mermaid_validator.py` | Fence stripping before `.strip()`; false positives on multi-line `%%{init:...}%%` and flowchart asymmetric `id>label]` nodes | Fixed: `source.strip()` before fence check, raw byte cap before splitting, multi-line directive tracking, asymmetric node support, extended unsafe markup regex |
| `arch-orcia` / `quick` | Low | `pluginWebviewProtocol.ts`, `mermaidRuntimeLoader.ts`, `mermaidPlugin.tsx`, `_assistant_tool_execution.py` | `Math.random()` nonce fallback, missing `event.source === window.parent` in iframe, permanent rejected import cache, `zoom²` CSS width, copy timer cleanup, `source` mode zoom disable, `runtimeLoadError` `testIdSuffix`, non-string `source` coercion | Fixed all; added CSP3 `<meta>` `sandbox` note preserving `AD-26` Rule 3 verbatim contract |
| `quick` | Low (Tests) | UI & core unit tests | Missing cases for invalid/traversal `exportSvg`, `resize` clamp, `onCallTool` error mapping, `runtimeLoader` rejection, multi-line directive, `javascript:`/`<foreignObject>`, unexpected `end` | Fixed: expanded all three test suites (`198/198` `@orcia/ui`, `25/25` `pytest`) |

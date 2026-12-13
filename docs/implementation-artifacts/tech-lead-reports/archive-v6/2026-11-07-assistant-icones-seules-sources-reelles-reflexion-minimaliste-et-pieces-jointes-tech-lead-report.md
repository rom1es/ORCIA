# 2026-11-07 — My Assistant: Icon-Only Actions, Real Sources Only, Prefix/Tag Cleanup, Minimalist Thinking (`›`), Inline Attachments & AI Model Deduplication

> **File Naming Convention (Mandatory — create BEFORE any code change)**:
> - Adjustment, fix, or out-of-story evolution request: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-assistant-icones-seules-sources-reelles-reflexion-minimaliste-et-pieces-jointes` (`Epic 10` / `Epic 12` — UX/UI Adjustment `💬 My Assistant`)
- **Author / Context**: Complete UX/UI and functional refinement of the `💬 My Assistant` screen (`/assistant`) following user visual feedback:
  1. Response action bar reduced to **icons only** (`👍`, `👎`, `📋`/`✓`, `🔄`, `📄`/`✓`, `☍`) with accessible `title` and `aria-label` attributes + new `⋯` icon (`assistant-action-details-btn`) opening the response details popover (`Model: ... · Thinking level: ...`).
  2. Removal of dummy fallback to `DEFAULT_ORCIA_DOCUMENT_OPTIONS` in `ragCitations`: `Sources consulted:` is displayed **only** if a source was actually attached (`attachedFiles`) or used (`filterUsedRagSourcesForTurn`).
  3. Systematic cleanup (`sanitizeAssistantDisplayReply`) of technical prefixes `[⚡ Vitesse 1 · Casquette PLATFORM_ADMIN]`, fallback Redis cache mentions, and trailing markers ` [S1] [G1].` / `[S1] [O1]`.
  4. **Ultra-minimalist** display of thinking steps (`AssistantThinkingSubWindow`) inspired by `Worked for Xs ›`: simple frameless, backgroundless line (`Thinking in progress · Xs ›` / `Thought for Xs ›`) and clean vertical list with a thin side border when expanded.
  5. Direct integration of attached file pills (`assistant-attached-files-bar`) **inside** the rounded prompt bar, clean borderless `×` button, **immediate clearing** (`setAttachedFiles([])`) upon send, display of submitted attachments below the blue user question bubble, removal of the superfluous `"🧑 You"` / model line above the question bubble, and round send/stop button reduced to icon-only (`▶` / `■`).
  6. Well-spaced positioning of the search slider indicator (streamlined `AssistantThinkingSliderIndicator` without heavy border + `AssistantThinkingSubWindow`) in the middle of the response area between the top-right question bubble and the bottom prompt bar, and deduplication of AI models in `buildAssistantModelOptions` when only one model is configured.
- **Associated Commits**: `feat(assistant): icon-only actions, real RAG sources only, minimalist thinking & inline attachments`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Issue 1 (Verbose action bar & poorly placed model details)**: Action buttons below the response displayed both the icon and full text (`👍 Like`, `👎 Dislike`, `📋 Copy`, `🔄 Regenerate`, `📄 Save as draft`, `☍ Continue in a Process`), while `"Versatile (gemma4:12b) · Low Thinking 🧑 You"` cluttered the top of the question bubble. The user wants icons only in the response footer, zero `"🧑 You"` label above their question, and a `⋯` icon at the end of the action bar to inspect the model and thinking level used.
- **Issue 2 (Fake consulted sources on general questions)**: `buildAssistantAutocompleteAndRagOptions` systematically fell back to `DEFAULT_ORCIA_DOCUMENT_OPTIONS` for `ragCitations` even when no source was connected or used (e.g., question `write the factorial function in python`).
- **Issue 3 (Leaked internal prefixes and markers)**: Prefixes `[⚡ Vitesse 1 · Casquette PLATFORM_ADMIN]` and suffixes `» [S1] [G1].` appeared in the text displayed to the user, violating Rule 3.1 (*Zero ORCIA internal implementation plumbing or jargon in the UI*).
- **Issue 4 (Overly heavy thinking sub-window)**: `AssistantThinkingSubWindow` wrapped the header and every step in bordered gray frames, whereas the expected UX reference is an ultra-minimalist `Thought for Xs ›` line.
- **Issue 5 (Attachment outside the prompt bar, not cleared on send & verbose Send button)**: `assistant-attached-files-bar` was rendered above the prompt bar and `attachedFiles` was not cleared in `triggerSendTurn()`. In addition, the send button displayed `"▶ Send to My Assistant"` instead of a compact round button containing only the `▶` or `■` icon.
- **Issue 6 (Search slider positioning & triplicate AI model)**: During `isGenerating && !streamedText`, the search indicator and thinking line must occupy a spacious response zone between the user bubble and the prompt bar. Moreover, when a single AI model (`gemma4:12b`) is configured in `llmTiers`, the selector must not display 3 fake choices pointing to that same model.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **Impact Analysis (`packages/ui` & `apps/web`)**:
  - `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx` (379 lines `< 400`): `sanitizeAssistantDisplayReply`, streamlined `AssistantUserQuestionBubble` without `"🧑 You"` header, frameless `AssistantThinkingSliderIndicator`, `AssistantResponseFooterActionsAndCitations` with icon-only buttons + `⋯` button (`assistant-action-details-btn`) and `assistant-response-details-popover`.
  - `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` (206 lines `< 400`): ultra-minimalist line `Thinking in progress · Xs ›` / `Thought for Xs ›` and vertical list `pl-3 border-l`.
  - `packages/ui/src/primitives/AssistantPromptPlusAndAutocomplete.tsx` (310 lines `< 400`): `AssistantAttachedFilesInlineBar` component integrated inside the prompt bar with borderless `×` button.
  - `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx` (271 lines `< 400`): support for `hiddenDuplicate` to display only genuinely distinct models.
  - `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` (398 lines `< 400`): clearing of `attachedFiles` on send (`lastSubmittedFiles`), round icon-only button `▶` / `■`, spacious central research zone (`assistant-active-research-zone`).
  - `apps/web/src/features/inbox/savedConversationsStore.ts` (396 lines `< 400`): `ragCitations: []` by default with no dummy fallback, `filterUsedRagSourcesForTurn`, model deduplication in `buildAssistantModelOptions`, per-turn persistence of `attachedFiles` and `usedSources`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- No impact on `packages/orcia-core`: Python unit tests (`test_epic_10_story_10_2_three_speed_router.py`, `test_epic_10_story_10_3_citations_and_v5_guard.py`) remain 100% intact.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No OpenAPI contract change (`0-diff` preserved).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
- Full implementation in `packages/ui/src/primitives/` and `apps/web/src/features/inbox/` respecting the strict `< 400`-line limit per file and the 11 fundamental UX/UI rules.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx` | Modification (`379` lines) | Icon-only action buttons (`👍`, `👎`, `📋`/`✓`, `🔄`, `📄`/`✓`, `☍`), `⋯` button (`assistant-action-details-btn`) + `assistant-response-details-popover` (`Model: ... · Thinking level: ...`), removed `"🧑 You"` above `AssistantUserQuestionBubble`, displayed attachments below the blue bubble, streamlined `AssistantThinkingSliderIndicator`, and `sanitizeAssistantDisplayReply`. |
| `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` | Modification (`206` lines) | Ultra-minimalist frameless and borderless display (`Thinking in progress · Xs ›` / `Thought for Xs ›`) and clean vertical list (`pl-3 border-l`). |
| `packages/ui/src/primitives/AssistantPromptPlusAndAutocomplete.tsx` | Modification (`310` lines) | Extracted `AssistantAttachedFilesInlineBar` integrated inside the prompt bar with borderless `×` button. |
| `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx` | Modification (`271` lines) | Hid duplicate tiers (`hiddenDuplicate`) when only one AI model is configured. |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modification (`398` lines) | Integrated `AssistantAttachedFilesInlineBar` inside the prompt container, immediately cleared `attachedFiles` on send, added spacious central research zone (`assistant-active-research-zone`), and round icon-only send/stop button (`▶` / `■`). |
| `packages/ui/src/index.ts` | Modification | Exported `sanitizeAssistantDisplayReply` and `AssistantAttachedFilesInlineBar`. |
| `packages/ui/src/__tests__/assistant-workspace.test.tsx` | Modification | Updated and enriched assertions (`Story 10.2d`: icon-only buttons, `⋯` details button, adding and immediately clearing an ORCIA document on send). |
| `apps/web/src/features/inbox/savedConversationsStore.ts` | Modification (`396` lines) | Removed dummy fallback to `DEFAULT_ORCIA_DOCUMENT_OPTIONS` in `ragCitations`, added `filterUsedRagSourcesForTurn`, model deduplication in `buildAssistantModelOptions`, and per-turn saving of `attachedFiles` / `usedSources`. |
| `apps/web/src/features/inbox/useAssistantStreamingTurn.ts` | Modification (`361` lines) | Systematic sanitization via `sanitizeAssistantDisplayReply` and propagation of `attachedFiles`. |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Modification (`278` lines) | Displayed per-turn actually used sources (`turn.usedSources`), attachments (`turn.attachedFiles`), and passed `modelLabel` / `effortLabel` to the response footer. |
| `apps/web/src/features/inbox/index.tsx` | Modification (`351` lines) | Computed `usedSources` via `filterUsedRagSourcesForTurn` at the end of each turn. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript Tests (`pnpm turbo run lint typecheck test`)**: `9/9 tasks successful` (`packages/ui` and `apps/web` `37/37` Vitest tests passed).
- **Static Quality & Python Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `All checks passed! (541 files already formatted)`
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`
  - File-size compliance: 100% of modified files are strictly `< 400 lines`.

### 3.3 Validation & Testing Procedure (5 Layers `AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1 — Unit Tests (`Vitest` `@orcia/ui` & `apps/web`)**: Validated icon-only action buttons, `⋯` details popover, absence of default fake sources, cleanup of internal prefixes/tags, minimalist `Thought for Xs ›` display, and immediate clearing of attachments upon send.
- **Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: `PASS` (all callbacks and model/thinking selectors work and survive `F5` reload).

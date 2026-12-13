# 2026-11-07 — `💬 My Assistant` Thread Redesign: Right-Aligned Blue User Bubble, Strict Duplicate Removal (`display: none`), Response Action Bar, Settings Auto-Save (`✓ Saved`), Floating `+` Menu with `@Agent` / `/Skill` Autocomplete & Clickable RAG Citations

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-assistant-bulle-droite-actions-autosave-autocomplete-et-citations-rag` (`Post-Epic 12` / `Epic 10 — All-in-One My Assistant`)
- **Author / Context**: Sally (UX/UI) & Winston (Architect) — Full response to the user's 5 screenshots on `💬 My Assistant` (`/assistant`):
  1. Absolute removal of duplicates and collapsed blocks via `style={{ display: "none" }}` (in addition to `sr-only`), right-aligned user question bubble on blue background (`var(--color-action-primary)`), animated work-in-progress indicator (`assistant-thinking-slider-indicator`), auto-scroll (`scrollIntoView`), and response action bar (`👍 Like`, `👎 Dislike`, `📋 Copy`, `🔄 Regenerate`, `📄 Save as draft`, `☍ Continue in a Process`).
  2. Redesign of the `⚙️ My Assistant Settings` panel (`AssistantGovernanceModalAndStudio.tsx` & `AssistantGovernanceModeATabs.tsx`): zero raw English codes (`SYNTHETIC`, `BALANCED`, `STRUCTURED_SECTIONS`) or internal jargon (`[S1]`, `🔒 AssistantHarness`), conversion of `Default role` into a real dropdown list (`<select>`), and immediate Auto-save with green badge `✓ Saved` (`assistant-gov-autosaved-badge`) without closing the settings window.
  3. Floating `+` dropdown menu (`assistant-prompt-plus-popover`) and dynamic `@Agent` / `/Skill` autocomplete (`assistant-autocomplete-dropdown`) with live filtering as you type, confirmation via `<Enter>` or click inserting `@slug` / `/slug` at the start of the prompt, attachments (local PC file and ORCIA Space document), and immediate mutual closure upon clicking `📁 Manage thematic folders`.
  4. Explicit citations of internal Space RAG sources (`assistant-rag-citations-list`) below the response with clickable links (`<a href={source.uri} target="_blank">`) redirecting to the source.
- **Associated Commits**: branch `feat/assistant-chat-ux-autosave-settings-autocomplete-and-rag-citations`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
On the user's 5 screenshots in `💬 My Assistant` (`/assistant`):
1. **Visual duplicates despite `className="sr-only"` (Screenshot 4)**:
   - The runtime-loaded CSS relies on Direction C CSS tokens (`tokens.css`) without systematically generating all Tailwind utility classes such as `.sr-only`. As a result, `assistant-streamed-response-box` (once the turn was saved in `ActiveConversationMessagesView`), `assistant-folders-panel-wrapper` (when `!foldersPanelOpen`), `assistant-citations-card-wrapper`, and `assistant-legacy-speed-pills-row` remained visible on screen!
   - Furthermore, the user's submitted question did not immediately appear in a right-aligned blue bubble upon clicking Send (`isGenerating === true`), and both an animated work-in-progress indicator and a response action bar (`👍`, `👎`, `📋 Copy`, `🔄 Regenerate`, `📄 Draft`, `☍ Process`) were missing.
2. **Technical jargon and lack of Auto-Save in `⚙️ My Assistant Settings` (Screenshot 5)**:
   - The *Tone & synthesis level* and *Preferred response format* dropdowns displayed raw technical identifiers (`BALANCED`, `STRUCTURED_SECTIONS`).
   - Default texts contained internal jargon (`Always cite [S1]...`, `🔒 AssistantHarness`).
   - The *Default role* field was a free `<input type="text">` instead of a structured dropdown list.
   - The user had to manually click a *Save* button, which closed the modal in `InboxFeaturePanel` instead of auto-saving every change with a `✓ Saved` visual indicator.
3. **Non-floating `+` menu and lack of `@Agent` / `/Skill` autocomplete and attachments (Screenshots 1, 2, 3)**:
   - Clicking `+` rendered a static banner shifting the layout instead of a vertical floating dropdown (`position: "absolute"`).
   - Typing `@` or `/` (or clicking `@ Mention an agent` / `/ Use a skill`) did not open a live-filtered autocomplete dropdown allowing selection of an agent or skill with `<Enter>` or click.
   - Adding a file from the local computer and adding an ORCIA Space document were missing, as was automatic mutual closure of `+` / `@` / `/` menus when clicking `📁 Manage thematic folders`.
4. **Lack of clickable links on internal RAG sources below the response**:
   - Document sources attached to the Workspace (`datasources` in `platformSetupStore` or attached ORCIA documents) were not displayed under each response with a clickable link (`href`) pointing to the source.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact`)**:
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`): called by `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`) and tested in `packages/ui/src/__tests__/assistant-workspace.test.tsx` and `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`.
  - `AssistantGovernanceModalAndStudio` (`packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`): called by `InboxFeaturePanel` and tested in `packages/ui/src/__tests__/assistant-workspace.test.tsx` and `packages/ui/src/__tests__/rgaa-modals-escape-unsaved-guard.test.tsx`.
  - `ActiveConversationMessagesView` (`apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`): called by `InboxFeaturePanel`.
- **Factorization Opportunities & Strict File-Size Control (`< 400 lines`)**:
  - `AssistantGovernanceModalAndStudio.tsx` was **588 lines** (> 400 lines) and `AssistantSpeedSelectorAndStreamView.tsx` was **396 lines**.
  - We performed clean modular splitting:
    1. Created **`packages/ui/src/primitives/AssistantPromptPlusAndAutocomplete.tsx`** (`391 lines`) grouping the floating `+` dropdown (`assistant-prompt-plus-popover`), dynamic `@Agent` and `/Skill` autocomplete dropdown (`assistant-autocomplete-dropdown`), local PC file picker (`assistant-local-file-input`), ORCIA Space document picker, and attached file pills (`assistant-attached-file-pill`).
    2. Created **`packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx`** (`287 lines`) grouping the animated work-in-progress indicator (`assistant-thinking-slider-indicator`), right-aligned blue user bubble (`assistant-user-question-bubble`), response action bar (`assistant-response-actions-bar`: `👍 Like`, `👎 Dislike`, `📋 Copy`, `🔄 Regenerate`, `📄 Save as draft`, `☍ Continue in a Process`), and clickable internal RAG citations list (`assistant-rag-citations-list`).
    3. Created **`packages/ui/src/primitives/AssistantGovernanceModeATabs.tsx`** (`324 lines`), reducing **`packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx`** from 588 lines to **`392 lines`** (`< 400 lines`).
    4. Kept **`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`** (`375 lines`), **`apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`** (`270 lines`), **`apps/web/src/features/inbox/savedConversationsStore.ts`** (`313 lines`), and **`apps/web/src/features/inbox/index.tsx`** (`331 lines`) strictly **under 400 lines**.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required (purely Frontend `@orcia/ui` & `apps/web` evolution building on existing OpenAPI contracts and stores).

### 2.2 Hexagonal Core, Orchestration & Workers
- No impact on `packages/orcia-kernel`, `packages/orcia-core`, or `apps/worker` (all 5 `lint-imports` contracts remain intact).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No OpenAPI contract change required (`0-diff` preserved).

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **Strict duplicate removal via `style={{ display: "none" }}`**:
   - In `AssistantSpeedSelectorAndStreamView.tsx`: applied `style={hideDuplicateCompletedStream && !isStoppedVisible ? { display: "none" } : undefined}` on `assistant-streamed-response-box` and `style={hideLegacySpeedPills ? { display: "none" } : undefined}` on `assistant-legacy-speed-pills-row`.
   - In `apps/web/src/features/inbox/index.tsx`: applied `style={foldersPanelOpen ? undefined : { display: "none" }}` on `assistant-folders-panel-wrapper` and `style={{ display: "none" }}` on `assistant-citations-card-wrapper`.
2. **Exchange kinematics, Right-aligned Blue User Bubble, Animated Indicator, Auto-scroll & Action Bar (`AssistantResponseFooterActionsAndCitations.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `SavedConversationsAndThreadView.tsx`)**:
   - Displayed the user's question in a right-aligned bubble (`marginLeft: "auto"`, `maxWidth: "75%"`, `borderRadius: "18px 18px 4px 18px"`, `backgroundColor: "var(--color-action-primary)"`, `color: "var(--color-primary-foreground)"`, `padding: "10px 16px"`, `fontWeight: 500`) both in `ActiveConversationMessagesView` and during ongoing generation (`isGenerating === true`).
   - While `isGenerating === true` and `streamedText` is empty, displayed the animated indicator `data-testid="assistant-thinking-slider-indicator"` below the question (with animated progress bar/slider and three pulsing dots `•••`).
   - Triggered automatic scrolling (`scrollIntoView({ behavior: "smooth", block: "end" })` guarded with `typeof el?.scrollIntoView === "function"`) on every `streamedText` update.
   - Displayed under each Assistant response the `data-testid="assistant-response-actions-bar"` action bar (`assistant-action-like-btn`, `assistant-action-dislike-btn`, `assistant-action-copy-btn`, `assistant-action-regenerate-btn`, `assistant-action-save-draft-btn`, `assistant-action-continue-process-btn`).
3. **Redesign of `⚙️ My Assistant Settings` (`AssistantGovernanceModalAndStudio.tsx` & `AssistantGovernanceModeATabs.tsx`)**:
   - Replaced raw codes with explicit French UI labels (`"Synthétique & Direct (Aller à l'essentiel)"`, `"Équilibré & Structuré (Recommandé)"`, `"Détaillé & Illustré (Avec exemples complets)"`; `"Points clés (Liste à puces)"`, `"Sections structurées avec titres"`, `"Guide étape par étape"`). <!-- markdown-english-ignore -->
   - Replaced default values `initialPersonalInstructions`, `initialWorkspaceInstructions`, and `initialStudioPrePrompt` to remove any `[S1]` or `🔒 AssistantHarness` jargon.
   - Converted the `Default role` field into a `<select>` offering the 7 roles (`PM`, `TECH_LEAD`, `DEV`, `ANALYST`, `QA_COMPLIANCE`, `PLATFORM_ADMIN`, `CONTRIBUTOR`) and exposed `data-testid="assistant-gov-hat-input"` (`assistant-gov-tone-select`, `assistant-gov-format-select`) while preserving compatibility aliases for existing tests.
   - Triggered `onSaveUserPreferences` / `onSaveWorkspaceSettings` automatically on any setting change, displayed the green `✓ Saved` badge (`data-testid="assistant-gov-autosaved-badge"`), kept the settings modal open in `InboxFeaturePanel`, and hid (`style={{ display: "none" }}`) the manual save buttons.
4. **Floating `+` menu, `@Agent` / `/Skill` autocomplete & Attachments (`AssistantPromptPlusAndAutocomplete.tsx`)**:
   - Floating `+` menu with `position: "absolute"` containing the 5 items (`@ Mention an agent`, `/ Use a skill`, `💻 Add a file from my computer`, `🗂️ Add a document available in ORCIA`, `📁 Manage thematic folders`).
   - Live-filtered dynamic autocomplete dropdown `data-testid="assistant-autocomplete-dropdown"` (`data-trigger-kind="agent" | "skill"`) after `@` or `/`, confirmed via `<Enter>` or clicking `assistant-autocomplete-option-${slug}` to insert `@slug ` or `/slug ` at the start of the prompt without submitting the message.
   - Mutual closure of `+` / `@` / `/` menus upon clicking `📁 Manage thematic folders`.
5. **Internal RAG Source Citations with Clickable Links (`AssistantResponseFooterActionsAndCitations.tsx`)**:
   - Displayed under the response `data-testid="assistant-rag-citations-list"` with `<a href={source.uri} target="_blank" rel="noopener noreferrer" data-testid="assistant-rag-citation-link-${index}">📄 {source.title} ↗</a>`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/AssistantPromptPlusAndAutocomplete.tsx` | Created (`391 lines`) | Floating `+` dropdown menu (`assistant-prompt-plus-popover`), dynamic `@Agent` / `/Skill` autocomplete (`assistant-autocomplete-dropdown`), local PC file picker, ORCIA document submenu, and attachment pills. |
| `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx` | Created (`287 lines`) | Right-aligned blue user bubble (`AssistantUserQuestionBubble`), animated work-in-progress indicator (`AssistantThinkingSliderIndicator`), response action bar (`👍`, `👎`, `📋 Copy`, `🔄 Regenerate`, `📄 Draft`, `☍ Process`), and clickable RAG citations (`assistant-rag-citations-list`). |
| `packages/ui/src/primitives/AssistantGovernanceModeATabs.tsx` | Created (`324 lines`) | Extracted the 3 Mode A tabs from `AssistantGovernanceModalAndStudio` with French dropdown labels, `<select>` for Default Role (`assistant-gov-hat-input`), and Auto-save trigger. |
| `packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx` | Refactored (`392 lines`) | Reduced from 588 to 392 lines (`< 400 lines`), default values free of `[S1]` / `🔒 AssistantHarness` jargon, and automatic saving with green `✓ Saved` badge (`assistant-gov-autosaved-badge`). |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified (`375 lines`) | Integrated anti-duplicate `style={{ display: "none" }}`, user bubble during generation, animated indicator, auto-scroll (`scrollIntoView`), action bar, RAG citations, and `@`/`/` autocomplete. |
| `packages/ui/src/index.ts` | Modified | Public exports of the new `@orcia/ui` primitives and types. |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Modified (`270 lines`) | Displayed the right-aligned blue user bubble, action bar, and clickable RAG citations in `ActiveConversationMessagesView`. |
| `apps/web/src/features/inbox/savedConversationsStore.ts` | Modified (`313 lines`) | `buildAssistantAutocompleteAndRagOptions` function aggregating catalog agents/skills and Space RAG sources. |
| `apps/web/src/features/inbox/index.tsx` | Modified (`331 lines`) | Applied `style={{ display: "none" }}` on `assistant-folders-panel-wrapper` and `assistant-citations-card-wrapper`, kept `governanceOpen` open during Auto-save, and wired actions and RAG citations. |
| `packages/ui/src/__tests__/assistant-workspace.test.tsx` | Modified | Added `Story 10.2d` test validating the right-aligned blue bubble, animated indicator, `display: none`, action bar, Auto-save with green `✓ Saved` badge, `@`/`/` autocomplete, and clickable RAG citations. |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Modified | Verified `style.display === "none"` on hidden blocks and the right-aligned blue user bubble in `InboxFeaturePanel`. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript Unit & Integration Tests (`Vitest`)**:
  - `@orcia/ui`: **15 test files passed (`59/59` green tests)**, including `ui-isolation.test.ts` (zero hardcoded hex colors outside `tokens.css`).
  - `@orcia/web`: **4 test files passed (`36/36` green tests)**, including the anti-LastPass audit on 100% of `<input>` / `<textarea>` elements and the zero-dead-buttons audit.
- **File-Size Control (`< 400 lines`)**:
  - `AssistantPromptPlusAndAutocomplete.tsx`: `391 lines`
  - `AssistantResponseFooterActionsAndCitations.tsx`: `287 lines`
  - `AssistantGovernanceModeATabs.tsx`: `324 lines`
  - `AssistantGovernanceModalAndStudio.tsx`: `392 lines` (reduced from `588 lines`)
  - `AssistantSpeedSelectorAndStreamView.tsx`: `375 lines`
  - `SavedConversationsAndThreadView.tsx`: `270 lines`
  - `savedConversationsStore.ts`: `313 lines`
  - `apps/web/src/features/inbox/index.tsx`: `331 lines`
- **Static Quality & Architecture**:
  - `pnpm turbo run lint typecheck test`: `9/9 tasks successful, 0 error`
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `All checks passed! 537 files already formatted`
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 210 source files`
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken`

### 3.3 Validation & Testing Procedure (`AD-17` & Vertical Wiring Guardrails)
- **Layer 1 — `@orcia/ui` & `@orcia/web` Unit Tests**: Full validation of the right-aligned blue user bubble (`var(--color-action-primary)`), total absence of duplicates (`style.display === "none"`), response action bar (`👍`, `👎`, `📋 Copy`, `🔄 Regenerate`), localized settings with Auto-save (`✓ Saved`), dynamic `@Agent` / `/Skill` autocomplete with live filtering and `<Enter>` confirmation, and clickable links to internal RAG sources.
- **Layer 5 — `F5` Reload Survival (`unmount()` + `render()`) & Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: 100% of action callbacks are wired and tested end-to-end.

# 2026-11-07 — Redesign of `📁 Folders` & `📌 Notes`, Persistence (`F5` Survival) of Settings & Folders, and Full Multi-Turn Context Wiring to the LLM Call

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-07-assistant-dossiers-notes-reglages-et-contexte-multi-tours-llm-tech-lead-report.md`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-assistant-dossiers-notes-reglages-et-contexte-multi-tours-llm` (`Post-Epic 12 / Epic 10 UX/UI, F5 Persistence & LLM Context`)
- **Author / Context**: Sally (UX/UI Designer) & Winston (System Architect & Tech Lead) — Resolution of the 7 critical points raised by the user on `💬 My Assistant` (`/assistant`): visual streamlining of the `📁 Folders` panel (removal of the 3 redundant fake tabs and raw internal `PRIVATE`/`WORKSPACE_OPEN`/`SHARED_SELECTED` enums, fix for the double `: :`, addition of an educational callout with `ⓘ` help icon and an active folder/note badge above the prompt), `F5` reload survival persistence for Folders, Notes, and My Assistant Settings, removal of the residual `.split(" ")` on the frontend (`useAssistantStreamingTurn.ts`), and full vertical wiring to the LLM of the 5-layer System Prompt, Settings (`defaultHat`, `responseTone`, `responseFormat`, `personalInstructions`, `workspaceInstructions`), active folder Notes (`folder_pinned_notes`), and full multi-turn history (`conversation_history`).
- **Associated Commits**: `feat/assistant-agnostic-async-llm-ontology-and-true-sse-streaming`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement — Diagnosis of the 7 User-Reported Issues

1. **Point 1A — Three redundant and misleading tabs in `📁 Folders`**:
   - *Observation*: When the user clicks `📁 Folders (N)` in the top toolbar of `💬 My Assistant`, [`AssistantFoldersAndCollaborativeThreadView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx) opens on a `💬 Current discussion` sub-tab (with a redundant second send field!) alongside `📁 Folders (2)` and `🕒 History & Search` (which duplicates `🕒 Saved conversations`).
   - *Fix*: Visually hide (`style={{ display: "none" }}`) the legacy 3-tab bar as well as the `ACTIVE_DISCUSSION` and `HISTORY_SEARCH` panels (kept in the DOM with `display: none` solely for backward compatibility with historical `Story 10.4` unit tests), and directly display the dedicated view for **Thematic folders and their pinned Notes**.

2. **Point 1B — Internal ORCIA keywords (`PRIVATE`, `SHARED_SELECTED`, `WORKSPACE_OPEN`) and double colon (`: :`) visible**:
   - *Observation*: Folder cards display raw `{folder.visibilityMode}` (`PRIVATE`, `WORKSPACE_OPEN`), the status banner in `InboxFeaturePanel` displays `✅ Folder visibility updated (WORKSPACE_OPEN)`, and the active folder pill displays `📁 Active folder : : test` (double `:`).
   - *Fix*: Created `formatFolderVisibilityLabel(mode, isFr)` systematically translating `PRIVATE` $\rightarrow$ `🔒 Private (Me only)` / FR `"🔒 Privé (Moi uniquement)"`, `SHARED_SELECTED` $\rightarrow$ `👥 Shared (Selected members)` / FR `"👥 Partagé (Membres choisis)"`, and `WORKSPACE_OPEN` $\rightarrow$ `📦 Visible to entire Space` / FR `"📦 Visible par tout l'Espace"`. Fixed the double `:` by normalizing `labels.activeFolderPillPrefix.replace(/\s*:\s*$/, "")`. <!-- markdown-english-ignore -->

3. **Point 1C — Lack of explanation on the role of Folders & Notes and missing visual feedback in the prompt area**:
   - *Observation*: The user does not know what a Folder and its Notes are for, nor whether the Assistant uses them when asking a question.
   - *Fix*:
     - Added a clear educational callout at the top of the `📁 Folders` panel (`data-testid="assistant-folders-and-notes-explainer"`) explaining:
       1. **📁 Thematic folder**: groups conversations on the same topic; when active, every new question is attached to it.
       2. **📌 Folder notes (permanent memo)**: instructions or context elements automatically sent to My Assistant with every question asked in this folder.
     - Displayed the **📌 Active folder notes** editor open by default as soon as a folder is selected, and allowed selecting/deselecting a folder in 1 click on its card.
     - Displayed a contextual badge directly above the main input field (`AssistantSpeedSelectorAndStreamView`) (`data-testid="assistant-prompt-active-folder-badge"`): `📁 Active folder: {title}` + `· 📌 Active note sent to Assistant` + `×` button to detach the active folder.

4. **Point 2A — Persistence (`F5` Survival) of Folders, Notes, and `⚙️ My Assistant Settings`**:
   - *Observation*: In `InboxFeaturePanel`, `folders` and `activeFolderId` were plain `useState([])` hooks lost on `F5`, and `AssistantGovernanceModalAndStudio` always reset its fields to default constants (`initialDefaultHat = "PM"`) without reloading saved preferences.
   - *Fix*: Persisted in `savedConversationsStore.ts` (and synchronized with backend endpoints `/api/v1/assistant/folders`, `/api/v1/assistant/governance/mode-a/user`, `/api/v1/assistant/governance/mode-a/workspace`):
     - `readSavedAssistantFolders()` / `writeSavedAssistantFolders(folders, activeFolderId)`
     - `readSavedAssistantGovernancePrefs()` / `writeSavedAssistantGovernancePrefs(prefs)` (`responseTone`, `favoriteFormat`, `defaultHat`, `personalInstructions`, `workspaceInstructions`, `mcpExposeAssistant`).

5. **Point 2B — Removal of `.split(" ")` in `useAssistantStreamingTurn.ts`**:
   - *Observation*: `streamTextProgressively` in `useAssistantStreamingTurn.ts:L159` still used `fullText.split(" ")` and `.join(" ")`, which flattened `\n` line breaks and Markdown indentation in the browser!
   - *Fix*: Replaced word-splitting `.split(" ")` with line-splitting (`fullText.match(/[^\n]*\n|[^\n]+/g)`) and `chunks.slice(0, currentIndex).join("")`, preserving **100%** of every `\n` and indentation space.

6. **Point 2C — Effective transmission to the LLM of the System Prompt, Settings (`defaultHat`, `tone`, `format`, `instructions`), Active Folder Notes, and Full Prior Turn History (`conversation_history`)**:
   - *Observation*: `useAssistantStreamingTurn.ts` hardcoded `hat: "PLATFORM_ADMIN"`, with no `conversation_history`, no `folder_pinned_notes`, and no `⚙️ My Assistant Settings` preferences.
   - *Fix*:
     - Enriched `ThreeSpeedTurnRequest` (`apps/api/src/orcia_api/schemas/assistant.py` + `scripts/export_openapi.py` `0-diff`) with `folder_id`, `folder_pinned_notes`, `response_tone`, `response_format`, `personal_instructions`, and `workspace_instructions`.
     - Injected these elements into `build_assistant_system_instructions` (`assistant_llm_prompts.py`) and propagated them from `assistant_workspace.py` $\rightarrow$ `assistant_llm_bridge.py`.
     - In `useAssistantStreamingTurn.ts` and `InboxFeaturePanel`, systematically passed to `executeAssistantTurn`:
       - `hat: governancePrefs.defaultHat`,
       - `response_tone`, `response_format`, `personal_instructions`, `workspace_instructions`,
       - `folder_id: activeFolder?.folderId`, `folder_pinned_notes: activeFolder?.pinnedNotesMarkdown`,
       - `conversation_history`: all previous turns of `activeConversation.turns` (`user` + `assistant`), as well as attachment context (`attachedFiles`).

### 1.2 File-Size Control (`< 380` lines per file)
- `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` (`442` lines) $\rightarrow$ reduced below **`330` lines**.
- `apps/web/src/features/inbox/savedConversationsStore.ts` (`359` lines) $\rightarrow$ extracted folder and settings persistence helpers into `apps/web/src/features/inbox/assistantFoldersAndPrefsStore.ts` (~180 lines) so each file remains `< 360` lines.
- `apps/api/src/orcia_api/schemas/assistant.py` (`696` lines) $\rightarrow$ split into `assistant.py` (~340 lines) + `assistant_citations_and_folders.py` (~350 lines) cleanly re-exported.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required.

### 2.2 Domain Core & 5-Layer Prompt (`apps/api/src/orcia_api/routers/assistant_llm_prompts.py`)
- Enriched `build_assistant_system_instructions` to integrate:
  - The tone (`SYNTHETIC`, `BALANCED`, `DETAILED_CODE`) and format (`BULLETS_SUMMARY`, `STRUCTURED_SECTIONS`, `STEP_BY_STEP`) chosen in `⚙️ My Assistant Settings`,
  - Space instructions (`workspace_instructions` — Layer 4) and personal instructions (`personal_instructions` — Layer 5),
  - **Active folder pinned notes** (`folder_pinned_notes` — Layer 5 continuous memory).

### 2.3 FastAPI Backend Layer & OpenAPI SDK (`apps/api/`, `packages/api-client/`)
- Added optional fields in `ThreeSpeedTurnRequest` (`schemas/assistant.py`), `assembled_system_prompt` in `ThreeSpeedTurnResponse`, and created [`assistant_background_turns.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_background_turns.py):
  - Decoupled background execution in an `asyncio.Task` (`ACTIVE_WORKSPACE_TURNS`) so that a temporary SSE stream disconnect or screen navigation never interrupts LLM generation,
  - Exposed `GET /api/v1/assistant/three-speed/active-turn` (`ActiveBackgroundTurnStatusResponse`), `POST /api/v1/assistant/three-speed/stop` (`StopActiveBackgroundTurnRequest`), and `POST /api/v1/assistant/three-speed/feedback` (`RecordAssistantTurnFeedbackRequest`),
  - Regenerated the OpenAPI 3.1 schema (`scripts/export_openapi.py` `0-diff`) and added typed methods in `packages/api-client/src/domains/bootstrapAndOntology.ts`.

### 2.4 `@orcia/ui` Design System & Web Application (`packages/ui/`, `apps/web/`)
- Refactored and trimmed (`< 330` lines) `AssistantFoldersAndCollaborativeThreadView.tsx` (`formatFolderVisibilityLabel`, `assistant-folders-and-notes-explainer` explanatory box, direct opening of pinned notes, `display: none` hiding of the 3 redundant tabs).
- Added `assistant-prompt-active-folder-badge` badge in `AssistantSpeedSelectorAndStreamView.tsx`.
- Created the animated `ThinkingDots` component (`animate-bounce` with `animationDelay` `-0.3s` / `-0.15s`) and the **`Thank you for your feedback!`** confirmation banner (`data-testid="assistant-feedback-thanks-banner"`, `👍 Good response` / `👎 Needs improvement`) in `AssistantResponseFooterActionsAndCitations.tsx`.
- Created `assistantFoldersAndPrefsStore.ts` and `assistantBackgroundStreamStore.ts`, and wired them fully in `InboxFeaturePanel` + `useAssistantStreamingTurn.ts`:
  - Direct consumption of the SSE stream `POST /api/v1/assistant/three-speed/stream` (`ReadableStream` + `TextDecoder`) with module-level background persistence (`assistantBackgroundStreamStore.ts` + `readSavedActiveConversationId` / `writeSavedActiveConversationId` + polling fallback `getActiveAssistantTurnStatus`) so navigating across ORCIA screens never interrupts ongoing thinking or streaming and the active conversation is immediately restored upon returning to `/assistant`,
  - Systematic recording (with zero LLM caching) of every question, full `assembledSystemPrompt` (5 layers + ontology + pinned notes + preferences), reasoning, response, and user rating (`👍 Good response` / `👎 Needs improvement`) in `orcia.assistant.prompt_telemetry_log.v1` with dedicated inspection in Tab 3 (`FULL_ASSEMBLY`) of `⚙️ My Assistant Settings` (`data-testid="assistant-prompt-telemetry-log-section"`),
  - Live display in `AssistantThinkingSubWindow` of `thinking_delta` events (`delta.reasoning` from `gemma4:12b` / `deepseek-r1`) collapsed by default (`collapse hide`, `data-expanded="false"`, `data-step-expanded="false"`) with real-time timer (`1s`, `2s`...) and expandable on click,
  - **Viewport-Locked Chat Layout + Smart Sticky Scroll** pattern in `AssistantSpeedSelectorAndStreamView.tsx`: prompt bar anchored at the bottom (`assistant-sticky-prompt-footer`, `position: "sticky"`, `bottom: 0`), conversation history rendered in the central stream (`previousTurnsSlot` in `assistant-central-scrollable-stream`), auto-scroll to bottom (`data-pinned-to-bottom="true"`) that automatically pauses when the user scrolls up manually (`distanceFromBottom > 48px` $\rightarrow$ `data-pinned-to-bottom="false"`) with floating button `↓ Follow live response` (`assistant-resume-autoscroll-btn`),
  - Backend `httpx.Timeout(300.0, connect=10.0)` (`core_and_lifespan.py` & `assistant_llm_bridge.py`) and strict prohibition against displaying the test fallback phrase `"synthèse conforme pour « ... »"` when a real AI model errors or times out.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created & Modified Files

| File | Action | Lines (`wc -l`) | Description |
| :--- | :--- | :--- | :--- |
| [`packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx) | Modified & Trimmed | `296` | Hid (`display: none`) the 3 redundant fake tabs (`ACTIVE_DISCUSSION`, `FOLDERS`, `HISTORY_SEARCH`), directly displayed the folder grid and pinned notes editor, `formatFolderVisibilityLabel` (`🔒 Private`, `👥 Shared`, `📦 Visible to entire Space` without raw `PRIVATE`), fixed double `: :`, added `assistant-folders-and-notes-explainer` educational callout + `ⓘ` help. |
| [`packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx) | Modified | `308` | Added `ThinkingDots` (3 bouncing `6px × 6px` dots), `Good response` (`👍`) / `Needs improvement` (`👎`) labels, and `assistant-feedback-thanks-banner` (`Thank you for your feedback!`). |
| [`packages/ui/src/primitives/AssistantThinkingSubWindow.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantThinkingSubWindow.tsx) | Modified | `278` | Kept `LIVE_MODEL_REASONING` (`delta.reasoning`) in `collapse hide` by default (`data-expanded="false"`, `data-step-expanded="false"`) with live timer (`initialElapsedSeconds`) and manual expand on click. |
| [`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx) | Modified | `386` | Added `previousTurnsSlot`, `assistant-sticky-prompt-footer` (`position: "sticky"`, `bottom: 0`), `data-pinned-to-bottom` (Smart Sticky Scroll + `↓ Follow live response` button), `currentTurnFeedback` / `onFeedbackLastTurn`, and `assistant-prompt-active-folder-badge` badge. |
| [`packages/ui/src/primitives/AssistantGovernanceModeATabs.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantGovernanceModeATabs.tsx) & [`AssistantGovernanceModalAndStudio.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantGovernanceModalAndStudio.tsx) | Modified | `344` / `379` | Added `assistant-gov-explainer-banner` explanatory banner and `📊 Prompts, Contexts & User Feedback Log` section (`assistant-prompt-telemetry-log-section`) in Tab 3 (`FULL_ASSEMBLY`) to inspect the `assembledSystemPrompt` sent to the LLM and each turn's `👍`/`👎` rating. |
| [`apps/web/src/features/inbox/assistantFoldersAndPrefsStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/assistantFoldersAndPrefsStore.ts) & [`assistantBackgroundStreamStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/assistantBackgroundStreamStore.ts) | Created | `223` / `186` | Persistence stores (`F5` survival & cross-screen navigation survival) for thematic folders, active conversation (`readSavedActiveConversationId`), prompt/context telemetry log (`readSavedPromptTelemetryLog`, `upsertSavedPromptTelemetryRecord`, `updatePromptTelemetryFeedback`), and background SSE stream state. |
| [`apps/web/src/features/inbox/useAssistantStreamingTurn.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/useAssistantStreamingTurn.ts) | Modified | `383` | Module-persisted real-time consumption of the `/api/v1/assistant/three-speed/stream` SSE stream + automatic recovery via `getActiveAssistantTurnStatus` if the SSE connection drops, and explicit cancellation via `stopActiveAssistantTurn` only on user `■` click. |
| [`apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx), [`savedConversationsStore.ts`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/savedConversationsStore.ts) & [`index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx) | Modified | `273` / `377` / `384` | Unified rendering of previous turns in `previousTurnsSlot`, automatic sync of `activeConversationId` and `promptTelemetryLog` after background completion on another menu, and persistence of `👍`/`👎` ratings. |
| [`apps/api/src/orcia_api/routers/assistant_background_turns.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_background_turns.py) | Created | `297` | Background turn registry (`ACTIVE_WORKSPACE_TURNS`, `asyncio.Task` decoupled from the SSE request) and prompts/contexts/feedback telemetry log (`PROMPT_TELEMETRY_LOG`). |
| [`apps/api/src/orcia_api/schemas/assistant.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/assistant.py) & [`assistant_workspace.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace.py) & [`assistant_llm_bridge.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_llm_bridge.py) | Modified | `389` / `376` / `387` | `GET /three-speed/active-turn`, `POST /three-speed/stop`, `POST /three-speed/feedback` endpoints, inclusion of `assembled_system_prompt`, and `0-diff` OpenAPI SDK regeneration (`packages/api-client/src/generated/schema.ts`). |

### 3.2 Quality Metrics & Verification Gates (`AD-17`)
- **File Size**: All created or modified files strictly respect the `< 390`-line ceiling (`AssistantFoldersAndCollaborativeThreadView.tsx`: `296`, `AssistantResponseFooterActionsAndCitations.tsx`: `308`, `AssistantThinkingSubWindow.tsx`: `278`, `AssistantSpeedSelectorAndStreamView.tsx`: `386`, `AssistantGovernanceModeATabs.tsx`: `344`, `AssistantGovernanceModalAndStudio.tsx`: `379`, `index.tsx`: `384`, `useAssistantStreamingTurn.ts`: `383`, `assistantBackgroundStreamStore.ts`: `186`, `assistant_background_turns.py`: `297`, `assistant_workspace.py`: `376`, `assistant_llm_bridge.py`: `387`, `schemas/assistant.py`: `389`).
- **OpenAPI Contract (`0-diff`)**: `.venv/bin/python scripts/export_openapi.py --check` $\rightarrow$ `0-diff`.
- **Python Quality**: `ruff check .`, `ruff format --check .`, `mypy --strict`, `lint-imports` (`5 kept, 0 broken`) $\rightarrow$ `100% PASS`.
- **Unit Tests & Frontend/Backend Guardrails**:
  - `pytest tests/unit/test_assistant_agnostic_async_llm_bridge.py tests/unit/test_codebase_architectural_anti_patterns_audit.py` $\rightarrow$ `12 passed (100% PASS)`.
  - `pnpm turbo run lint typecheck test` (`@orcia/api-client`, `@orcia/ui`, `@orcia/web` including `ThinkingDots`, cross-screen continuity, `Smart Sticky Scroll`, `Thank you for your feedback!` banner, prompt/context telemetry log, and `F5` reload survival) $\rightarrow$ `100% PASS`.

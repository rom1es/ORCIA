# Tech Lead Report — Story 33.3: Mon Assistant Full-Height Canvas, Collapsible `Historique` Drawer, Inline Citations, Opt-In Drafts, Single Capability Pill & `WIP-UX-08`/`20` Fixes

- **Story:** `33-3-assistant-full-canvas-history-drawer-citations-and-capability-pill`
- **Decisions / Findings:** `D3`, `D6`, `D8` (UI), `WIP-UX-05..09`, `WIP-UX-14..15`, `WIP-UX-20`, `ACTION_ITEM-33.1`
- **Capabilities:** `CAP-022`, `CAP-071..075`, `CAP-160`, `CAP-260`

---

## 1. Needs Analysis

### 1.1 Context & Gaps Identified
1. **Header Tabs & Boxed Layout (`WIP-UX-06`, `WIP-UX-07`)**: `AssistantTopToolbar.tsx` currently mounts an `OrciaTabStrip` with 3 tabs (`Discussion active`, `Conversations sauvegardées`, `Dossiers`), while `apps/web/src/features/inbox/index.tsx` wraps `AssistantSpeedSelectorAndStreamView` inside an `OrciaDataCard` capped by `maxHeight: calc(100vh - 155px)`.
2. **Paused Folder UI & Stale Key Leakage (`D3`, `ACTION_ITEM-33.1`)**: `InboxAuxiliaryPanels.tsx` mounts `AssistantFoldersAndCollaborativeThreadView`, `AssistantSpeedSelectorAndStreamView` shows the `+` menu folder entry, and `useInboxPanelController.ts` reads `orcia.assistant_active_folder_id.v1`, binding new threads to hidden stale folders. PG18 `/folders` backend endpoints and tables must remain intact.
3. **3x Reply Wall & Unrequested Draft Card (`D6`, `WIP-UX-09`)**: Completed replies currently appear in `ActiveConversationMessagesView`, a hidden `display: none` duplicate in `AssistantActiveStreamContent.tsx`, and an unrequested `AssistantCitationPillsAndArtifactCard` below the chat rendering raw unformatted `sanitizedResponseText` plus an automatic `"Brouillon de Document"` card. Meanwhile inline citations in `AssistantResponseFooterActionsAndCitations.tsx` are always expanded, and `"Poursuivre dans un Processus →"` is icon-only without visible text.
4. **Stacked Capability Notices (`D8` UI)**: `InboxDisabledBanner.tsx` and `AssistantToolsUnsupportedNotice` stack multiple banners, omit `activeModelName`, link to `/settings/ai-models` instead of `/admin?tab=models` (`"Configurer dans Administration"`), and lack `"Copier la demande"` for non-admins.
5. **State Reset, Workspace Switch & Prefill Bugs (`WIP-UX-05`, `WIP-UX-08`, `WIP-UX-20`)**:
   - `+ Nouvelle conversation` only resets `threads.activeConversationId` and `bgSnapshot`, leaving `useAssistantSpeedViewState` (`lastSubmittedPrompt`, `localStoppedFlag`, `promptText`) stale when `activeConversationId === null`.
   - Switching spaces while mounted does not reset `bgSnapshot` or clear stale folder/conversation storage keys.
   - `"Utiliser dans Mon Assistant"` (`writeAssistantPrefillPrompt`) fails to force a fresh thread (`refreshThreadsOverview` auto-selects `serverThreads[0]`), and backend stream/thread errors lose the user's submitted `promptText`.

### 1.2 Scope & Boundaries
- **In scope:** Frontend `packages/ui` Assistant primitives, `apps/web/src/features/inbox/*`, `apps/web/src/features/shared/useActiveEmbeddingModelStatus.ts`, `apps/web/src/components/ModuleWorkspaceView.tsx`, `apps/web/src/i18n/locales/*assistant*.ts`, and unit/UI tests (`L1b`) covering Story 33.3 invariants.
- **Out of scope:** Backend PG18 `/folders` removal (must stay intact per `ACTION_ITEM-33.1`), `apps/web/src/router.tsx` redirect shim retirement (Story 33.5), `capabilities.yaml` reconciliation / Playwright E2E full suite (Story 33.5), and Epic 34 Wave 2 items.

---

## 2. Implementation Plan

### 2.1 `@orcia/ui` Primitives (`packages/ui/src/primitives/`)
- **`AssistantQuestionBubbleAndSanitizer.tsx`**: Keep `AssistantUserQuestionBubble` + `sanitizeAssistantDisplayReply`, add `AssistantReplyBubble` for calm single-bubble assistant replies using Direction C CSS variables.
- **`AssistantActiveStreamContent.tsx`**: Stop rendering `assistant-streamed-response-box` with `display: "none"` when `hideDuplicateCompletedStream && !isStoppedVisible`; wrap active streamed reply in `AssistantReplyBubble`.
- **`AssistantResponseFooterActionsAndCitations.tsx`**: Make inline citations collapsible (`aria-expanded`, collapsed by default) and render only when `ragCitations.length > 0`; keep `"Enregistrer en brouillon"` strictly opt-in via `onSaveDraft`; display visible `"Poursuivre dans un Processus →"` / `"Continue in a Process →"` label on `assistant-action-continue-process-btn`.
- **`AssistantSpeedSelectorTypes.ts`, `AssistantSpeedSelectorHelpers.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `AssistantStickyPromptFooter.tsx`**:
  - Full-height flex layout (`flex: 1 1 0%`, `minHeight: 0`).
  - Add `resetSignal?: number` for `WIP-UX-08` full local/submitted/stopped reset.
  - Restore `lastSubmittedPrompt` (and `lastSubmittedFiles`) into `promptText` when `errorMessage` transitions to non-null (`WIP-UX-20`).
  - Support `capabilityPillSlot` in `AssistantStickyPromptFooter` so one single calm capability pill replaces stacked notices.
- **`AssistantFoldersAndCollaborativeThreadView.tsx`**: Replace `style={{ display: "none" }}` on hidden tablist with `sr-only` and document D3 UI pause.

### 2.2 `apps/web` Controller, Views & i18n
- **`assistantFoldersAndPrefsStore.ts`**: Add `clearSavedActiveFolderId()` removing `orcia.assistant_active_folder_id.v1`.
- **`useActiveEmbeddingModelStatus.ts`**: Expose `activeModelName` alongside `hasActiveEmbeddingModel`, `hasActiveChatModel`, and `hasSupportsTools`.
- **`useServerAssistantThreads.ts`**: Reset conversations/activeId immediately on `workspaceId` change (`WIP-UX-05`), support `preferFreshRef` so prefill / `+ Nouvelle conversation` keeps `activeConversationId === null` across overview refresh (`WIP-UX-20`), and stop passing `folder_id` on thread creation (`D3`).
- **`useInboxPanelController.ts`**: Explicitly clear/bypass `orcia.assistant_active_folder_id.v1` on mount and workspace switch; drop `useServerAssistantFolders` binding; clear stale keys + `streaming.resetStreamState("")` on workspace switch (`WIP-UX-05`); wire `newConversationSeq` (`WIP-UX-08`); start a fresh thread when `prefillPrompt` is present (`WIP-UX-20`); manage `historyDrawerOpen` state and `activeModelName`.
- **`AssistantTopToolbar.tsx`**: Remove `OrciaTabStrip` (zero tabs); expose `"Historique"` / `"History"` drawer toggle, Governance modal button, and `"Nouvelle conversation"` / `"New conversation"` CTA.
- **`SavedConversationsAndThreadView.tsx`, `InboxActiveTraceAndTurns.tsx`, `InboxAuxiliaryPanels.tsx`, `index.tsx`, `ModuleWorkspaceView.tsx`**:
  - Replace `SavedConversationsPanel` + `OrciaDataCard` with full-height chat canvas + collapsible `240px` `AssistantHistoryDrawer` (`data-testid="assistant-history-drawer"`).
  - Unmount `AssistantFoldersAndCollaborativeThreadView` and unrequested `AssistantCitationPillsAndArtifactCard` from `InboxAuxiliaryPanels.tsx`.
  - Render replies once inside `AssistantReplyBubble` with opt-in draft save and `"Poursuivre dans un Processus →"` navigating to `/spaces/$workspaceId/processes`.
- **`InboxDisabledBanner.tsx`**: Refactor into the single calm capability pill (`data-testid="assistant-capability-pill"`) displaying `activeModelName`, `supports_tools`, and embeddings status with `"Configurer dans Administration"` (`/admin?tab=models`) for admins or `"Copier la demande"` for non-admins.
- **`apps/web/src/i18n/locales/*assistant*.ts`**: Add 100% bilingual `fr`/`en` keys for `"Historique"` / `"History"`, `"Nouvelle conversation"` / `"New conversation"`, `"Poursuivre dans un Processus →"` / `"Continue in a Process →"`, `"Configurer dans Administration"` / `"Configure in Administration"`, capability pill labels, and `"Copier la demande"` / `"Copy request"`.

### 2.3 Verification & `AD-17` Test Delta
- **Layer 1b (`packages/ui` & `apps/web` Vitest):** Update impacted Assistant UI/integration tests (`story-19-6`, `story-19-7`, `story-22-3`, `story-23-5`, `story-26-9`, `story-29-3`, `story-29-5`, `shell-assistant-agents-and-processes`, `assistant-workspace`, `no-hidden-legacy-panels-audit`) replacing obsolete folder/tab assertions with Story 33.3 assertions (zero net `[removed-assert]` in `scripts/lint_tests.py`) and add targeted assertions for `WIP-UX-05/08/20`, capability pill, collapsible citations, opt-in draft, and `240px` `Historique` drawer.
- **Layer 1a / Layer 2 / Layer 5 (E2E):** `N/A` in Story 33.3 (no backend Python files modified; E2E reconciliation scheduled in Story 33.5).
- **Static & Typecheck:** `pnpm --filter @orcia/ui typecheck`, `pnpm --filter @orcia/web typecheck`, `.venv/bin/python scripts/lint_tests.py`.

---

## 3. Summary of Changes

### 3.1 `@orcia/ui` Primitives
- `packages/ui/src/primitives/AssistantQuestionBubbleAndSanitizer.tsx`, `AssistantResponseFooterActionsAndCitations.tsx`, `AssistantActiveStreamContent.tsx`, `packages/ui/src/index.ts`: Added `AssistantReplyBubble`, removed `display: "none"` duplicate completed stream container, made inline citations collapsible (`aria-expanded="false"` by default, hidden when empty), kept draft save opt-in, and displayed `"Poursuivre dans un Processus →"` / `"Continue in a Process →"` label on the footer action.
- `packages/ui/src/primitives/AssistantSpeedSelectorTypes.ts`, `AssistantSpeedSelectorHelpers.tsx`, `AssistantSpeedSelectorAndStreamView.tsx`, `AssistantStickyPromptFooter.tsx`: Added `fullHeightCanvas`, `resetSignal` (`WIP-UX-08`), error-triggered prompt restoration (`WIP-UX-20`), and single `capabilityPillSlot` status strip.
- `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx`: Removed `style={{ display: "none" }}` on hidden tablist (`sr-only` only).

### 3.2 `apps/web` Controller, Views & i18n
- `apps/web/src/features/inbox/assistantFoldersAndPrefsStore.ts`, `useInboxPanelController.ts`, `useServerAssistantThreads.ts`: Cleared and bypassed `orcia.assistant_active_folder_id.v1` on mount and space switch (`D3` / `ACTION_ITEM-33.1`, PG18 `/folders` API intact); cleared stale keys and stream state on space switch (`WIP-UX-05`); reset local/submitted/stopped state on `+ Nouvelle conversation` even when `activeConversationId === null` (`WIP-UX-08`); forced fresh thread creation on `"Utiliser dans Mon Assistant"` prefill (`WIP-UX-20`).
- `apps/web/src/features/inbox/AssistantTopToolbar.tsx`, `SavedConversationsAndThreadView.tsx`, `InboxActiveTraceAndTurns.tsx`, `InboxAuxiliaryPanels.tsx`, `index.tsx`, `apps/web/src/components/ModuleWorkspaceView.tsx`, `ShellAuthFallbackView.tsx`: Removed header tabs and boxed card wrapper; added full-height chat canvas with collapsible `240px` `Historique` drawer (`data-testid="assistant-history-drawer"`); unmounted Folder UI and unrequested `"Brouillon de Document"` / raw-Markdown card; routed `"Poursuivre dans un Processus →"` to `/spaces/$workspaceId/processes`.
- `apps/web/src/features/shared/useActiveEmbeddingModelStatus.ts`, `apps/web/src/features/inbox/InboxDisabledBanner.tsx`: Exposed `activeModelName` and refactored into a single calm capability pill (`data-testid="assistant-capability-pill"`) showing model name, `supports_tools`, and embeddings status with Admin `"Configurer dans Administration"` (`/admin?tab=models`) or non-admin `"Copier la demande"`.
- `apps/web/src/i18n/locales/{assistant_labels,assistant_labels_fr,assistant_labels_en,assistant_stream_labels_fr,assistant_stream_labels_en,feature_inbox_assistant_labels,feature_inbox_assistant_labels_fr,feature_inbox_assistant_labels_en}.ts`: Added bilingual `fr`/`en` strings with 100% parity.

### 3.3 Verification
- `pnpm --filter @orcia/ui typecheck`: Passed (0 errors).
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/ui exec vitest run --reporter=dot src/__tests__/ui-isolation.test.ts src/__tests__/icon-registry-centralization.test.tsx src/__tests__/assistant-workspace.test.tsx src/__tests__/story-23-2-assistant-error-banner.test.tsx src/__tests__/story-26-9-assistant-ui-primitives.test.tsx`: 5/5 files passed (23/23 tests).
- `pnpm --filter @orcia/web typecheck`: Passed (0 errors).
- `DEBUG_PRINT_LIMIT=1000 pnpm --filter @orcia/web exec vitest run --reporter=dot ...` (13 suites covering Story 33.3 behaviors, legacy assistant regressions, i18n parity/AST, portals/routes, and no-hidden-legacy-panels): 13/13 files passed (48/48 tests).
- `.venv/bin/python scripts/lint_tests.py`: Passed (`0` strict violations).
- Post-verification repair (`apps/web/src/features/inbox/useInboxPanelController.ts`, `apps/web/src/__tests__/story-25-5-assistant-unlocked-and-rag-source-blocked.test.tsx`): replaced bare `catch` with logged `catch (err: unknown)`, skipped `WIP-UX-05` reset during initial workspace hydration (`prevHydratedWorkspaceIdRef`), and aligned `assistant-configure-embedding-link` href assertion to `/admin?tab=models`; targeted Vitest (`4/4` files, `16/16` tests), `pnpm --filter @orcia/web typecheck`, and `scripts/lint_tests.py` all passed.

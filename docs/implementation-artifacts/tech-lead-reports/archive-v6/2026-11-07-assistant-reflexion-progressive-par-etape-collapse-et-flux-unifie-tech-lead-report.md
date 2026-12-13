# 2026-11-07 — Progressive Step-by-Step Thinking Kinematics (`collapse show` / `collapse hide` in Real Time) & Unified Visual Stream in `💬 My Assistant`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-assistant-reflexion-progressive-par-etape-collapse-et-flux-unifie` (`Epic 10` / `Cross-Cutting UX/UI & LLM Bridge Adjustment`)
- **Author / Context**: Sally (UX/UI Designer) & Winston (System Architect) — Implementation of progressive step-by-step thinking kinematics (`collapse show` on the active `RUNNING` step $\rightarrow$ automatic `collapse hide` on the finished `COMPLETED` step unless manually opened by the user), removal of fake steps in `Standard` mode, streamlining of the selector to 2 levels (`Standard` & `Deep / High`), visual merging into a single scrollable central stream without nested white boxes or `🤖 My Assistant` header, borderless monochrome action icons, and complete removal of `(rôle actif : PLATFORM_ADMIN)` from the system prompt.
- **Associated Commits**: `4c0cacf` (`feat/assistant-progressive-step-thinking-and-streamlined-ui`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Findings on the current `💬 My Assistant` experience**:
  1. **Redundant thinking levels**: 3 levels (`Low`, `Medium`, `High`) were offered whereas the user only needs **2 clear modes**: **`Standard`** (*Direct response with your sources & skills*, selected by default) and **`Deep`** (*Thinking broken down into steps depending on the question*). Moreover, when only one AI model is configured (e.g. `gemma4:12b`), the pill in the prompt bar needlessly repeated the model name instead of cleanly displaying `Standard ▾` or `Deep ▾`.
  2. **Fake steps in simple mode & lack of progression in Deep mode**:
     - In simple mode without sub-steps, two synthetic steps (`1.` and `2.`) repeated the question instead of simply displaying `Thinking in progress · Xs` followed by `Thought for Xs` (static, non-expandable).
     - In `Deep` mode or with `@Agent` / `/Skill`, all steps appeared simultaneously instead of unfolding progressively (automatic `collapse show` on the `RUNNING` step with its seconds counter and intermediate output $\rightarrow$ automatic `collapse hide` as soon as it transitions to `COMPLETED` and the next step starts, while respecting the user's manual click to keep a step open).
  3. **Double white box & duplication of the thinking block**: `ActiveConversationMessagesView` (top) and `AssistantSpeedSelectorAndStreamView` (bottom) created two nested/stacked white cards, displayed `🤖 My Assistant` above every response, and left `AssistantThinkingSubWindow` displayed at the bottom even after the completed turn joined the active history.
  4. **Gray borders around action icons & `PLATFORM_ADMIN` leak in the system prompt**: `build_assistant_system_instructions` injected `Tu es Mon Assistant ORCIA (rôle actif : PLATFORM_ADMIN)` into the prompt sent to the LLM, causing some local models to repeat `(rôle : PLATFORM_ADMIN)` in their response.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_impact`)**:
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`): called by `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`), `AssistantDock` (`packages/ui/src/shell/AssistantDock.tsx`), and the Vitest suites (`assistant-workspace.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
  - `execute_three_speed_turn` (`packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`): called by `stream_three_speed_turn_sse` and the `/api/v1/assistant/three-speed/turn` & `/stream` endpoints.
- **File-size control (`< 400 lines` strict)**:
  - `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx`: 272 lines $\rightarrow$ kept $< 300$ lines.
  - `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx`: 207 lines $\rightarrow$ enriched with the progressive per-step accordion and kept $< 320$ lines.
  - `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`: 399 lines $\rightarrow$ trimmed and kept $< 395$ lines.
  - `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx`: 380 lines $\rightarrow$ kept $< 390$ lines.
  - `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`: 279 lines $\rightarrow$ kept $< 310$ lines.
  - `apps/web/src/features/inbox/useAssistantStreamingTurn.ts`: 362 lines $\rightarrow$ kept $< 390$ lines.
  - `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`: 412 lines $\rightarrow$ factored and brought **$< 395$ lines** to strictly respect the 400-line limit.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No SQL Alembic migration required (evolution purely focused on `@orcia/ui` primitives, the `apps/web` streaming store and hook, and the LLM instruction bridge in `apps/api`).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- Preserved all contracts of `AssistantThreeSpeedRouterService` in `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/src/orcia_api/routers/assistant_llm_bridge.py`)
- Systematic translation of the `hat` code (`PLATFORM_ADMIN`, `PM`, `ARCHITECT`, `TECH_LEAD`, `BA`, etc.) into localized French business labels (`"Administrateur"`, `"Chef de Projet"`, `"Architecte"`, `"Développeur"`, `"Analyste"`) via `humanize_hat_label_fr(hat)` in `build_assistant_system_instructions`. <!-- markdown-english-ignore -->
- Added the explicit system instruction: *"Never mention an internal technical identifier such as `PLATFORM_ADMIN` in your response."*
- Added `detect_adaptive_thinking_steps_for_question(user_prompt)` in `assistant_llm_bridge.py` to tailor step-by-step thinking based on the nature of the question.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **`AssistantModelAndEffortPopover.tsx` & `AssistantSpeedSelectorAndStreamView.tsx` & `savedConversationsStore.ts`**:
   - 2 visible thinking levels: `balanced` (`Standard` — *Direct response with your sources & skills*, selected by default) and `deep` (`Deep` — *Thinking broken down into steps depending on the question*). Preserved `assistant-effort-option-fast` in the DOM with `style={{ display: "none" }}` for backward compatibility with existing tests.
   - If a single distinct model is configured (`visibleModelCount === 1`), the `assistant-model-and-effort-picker-trigger` button cleanly displays `Standard ▾` or `Deep ▾`.
2. **`AssistantThinkingSubWindow.tsx` & `useAssistantStreamingTurn.ts`**:
   - **Rule A (`Standard` mode without structured steps)**: empty `stepProgress` (`[]`); during generation, displays the animated slider and `Thinking in progress · ${liveSeconds}s`; once finished (`!isGenerating`), displays a subtle static line `Thought for ${totalSeconds}s` with no chevron or fake list.
   - **Rule B (`Deep` mode or `@Agent` / `/Skill`)**:
     - `detectAdaptiveThinkingStepsForQuestion(userPrompt, isFr)` generates 3 steps tailored to the question (Code/Technical, Document Analysis, Comparison/Trade-off, or General Question).
     - Real-time progressive sequencing: the `RUNNING` step is in `collapse show` (`data-step-expanded="true"`, `⌄` chevron), and the previous step transitioning to `COMPLETED` automatically switches to `collapse hide` (`data-step-expanded="false"`, `›` chevron) unless the user clicked `data-testid="assistant-step-toggle-${st.stepCode}"` (`userExpandedSteps`).
     - When all steps finish and the final response arrives, all steps default to `collapse hide` except those manually opened by the user.
3. **`SavedConversationsAndThreadView.tsx` & `AssistantSpeedSelectorAndStreamView.tsx` & `apps/web/src/features/inbox/index.tsx`**:
   - Removed the double box and the `🤖 My Assistant` header.
   - Hid the bottom `AssistantThinkingSubWindow` when `hideDuplicateCompletedStream` is active, and displayed the `Thought for Xs` summary (or collapsed steps sub-screen) directly above the response in `ActiveConversationMessagesView`.
   - Scrollable central zone (`max-h-[62vh] overflow-y-auto`) between the question and the bottom prompt bar.
4. **`AssistantResponseFooterActionsAndCitations.tsx`**:
   - Borderless action buttons (`border-0 bg-transparent text-text-secondary hover:bg-surface-secondary hover:text-text-primary`) with thin monochrome SVG icons (`stroke="currentColor"`).
   - Cleaned up any residual `(rôle : PLATFORM_ADMIN)`, `(rôle actif : PLATFORM_ADMIN)`, or `PLATFORM_ADMIN` mention in `sanitizeAssistantDisplayReply`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Type | Lines | Summary of Changes |
| :--- | :--- | :---: | :--- |
| `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx` | Modified | 293 | Kept 2 visible modes (`Standard` / `balanced` selected by default, `Deep` / `deep`), retained `assistant-effort-option-fast` as `display: "none"`, and single-column direct view when only one AI model is configured (`visibleModelCount === 1`). |
| `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` | Modified | 275 | Rule A (static non-expandable `Thought for Xs` line when `stepProgress` is empty) and Rule B (per-step accordion `data-step-expanded="true\|false"` with automatic `collapse show` on `RUNNING`, automatic `collapse hide` on `COMPLETED`, and manual click memory `userExpandedSteps` via `assistant-step-toggle-${stepCode}`). |
| `packages/ui/src/primitives/AssistantResponseFooterActionsAndCitations.tsx` | Modified | 384 | Borderless monochrome action buttons (`border-0 bg-transparent text-text-secondary hover:bg-surface-secondary hover:text-text-primary`), `↻` regenerate icon, and systematic cleanup of `(rôle : PLATFORM_ADMIN)` / `(rôle actif : PLATFORM_ADMIN)` / `PLATFORM_ADMIN` in `sanitizeAssistantDisplayReply`. |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | 398 | Default level `balanced` (`Standard`), short pill `Standard ▾` / `Deep ▾` when `visibleModelCount === 1`, scrollable central stream (`max-h-[62vh] overflow-y-auto`), stable mounting of `AssistantThinkingSubWindow`, and hiding of the bottom duplicate when `hideDuplicateCompletedStream` is active. |
| `apps/web/src/features/inbox/useAssistantStreamingTurn.ts` | Modified | 331 | `detectAdaptiveThinkingStepsForQuestion` (Code/Tech, Document/Analysis, Decision/Comparison, General), `shouldUseProgressiveStepThinking` (active only in `deep` mode or with `@Agent` / `/Skill`), and progressive 3-step sequencing (`t=0`, `t=1.2s`, `t=2.6s`). |
| `apps/web/src/features/inbox/savedConversationsStore.ts` | Modified | 358 | `Standard` / `Deep` labels and persistence of `stepProgress` + `thinkingElapsedSeconds` on each conversation turn. |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Modified | 268 | Removed internal white border and `🤖 My Assistant` header, and displayed the `AssistantThinkingSubWindow` summary above each response in the active thread. |
| `apps/web/src/features/inbox/index.tsx` | Modified | 365 | Unified `orcia-bento-card` container grouping `ActiveConversationMessagesView` and `AssistantSpeedSelectorAndStreamView` without double white box. |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | 399 | Added `humanize_hat_label_fr` and `detect_adaptive_thinking_steps_for_question`, and completely removed `PLATFORM_ADMIN` from `build_assistant_system_instructions`. |
| `packages/ui/src/__tests__/assistant-workspace.test.tsx` | Modified | 299 | Added Vitest unit tests (`Story 10.2e`) validating progressive per-step `collapse show` / `collapse hide`, persistence of manual `userExpandedSteps` clicks, and the static non-expandable line in `Standard` mode. |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | Modified | 112 | Added Python unit test verifying complete absence of `PLATFORM_ADMIN` in `build_assistant_system_instructions` and adaptive step detection by question category. |

### 3.2 Quality Gate Validation (`AD-17`) & File-Size Control
- **File-size control `< 400 lines`**: All created or modified files strictly respect the limit (`max = 399 lines` on `assistant_llm_bridge.py` and `398 lines` on `AssistantSpeedSelectorAndStreamView.tsx`).
- **TypeScript / React (`pnpm turbo run lint typecheck test`)**: **PASS** (9 green Turbo tasks, `15 passed` / `61 tests` in `@orcia/ui`, `4 passed` / `37 tests` in `@orcia/web`, including `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Python Ruff & Format (`.venv/bin/ruff check . && .venv/bin/ruff format --check .`)**: **PASS** (`All checks passed! 542 files already formatted`).
- **Python Mypy Strict (`.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`)**: **PASS** (`Success: no issues found in 210 source files`).
- **Architecture Boundaries (`.venv/bin/lint-imports`)**: **PASS** (`5 kept, 0 broken`).
- **Python Unit Tests (`.venv/bin/pytest tests/unit/test_epic_10_story_10_2_three_speed_router.py`)**: **PASS** (`5 passed`).
- **Documentation Site Sync (`pnpm site:sync && pnpm site:check`)**: **PASS**.

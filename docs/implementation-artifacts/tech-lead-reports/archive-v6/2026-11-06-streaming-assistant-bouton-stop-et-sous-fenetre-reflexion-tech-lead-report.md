# 2026-11-06 — Progressive Streaming of `💬 My Assistant`, Play/Stop Toggle Button (`▶` / `■`) & Thinking Sub-Window with Real-Time Counter

- **Date**: 2026-11-06
- **Story / Sprint Key**: `2026-11-06-streaming-assistant-bouton-stop-et-sous-fenetre-reflexion` (`Post-Epic 12 / Epic 10 UX & LLM Streaming`)
- **Author / Context**: Tech Lead Dialogue Sally (UX/UI) & Winston (Architect) — End-to-end implementation of progressive streaming in `💬 My Assistant` (`/assistant`), the single toggle action button Triangle (`▶`) $\leftrightarrow$ Solid Square (`■`) with immediate interruption (`Stop`), and the collapsible/expandable intermediate thinking sub-window with a real-time seconds counter (`0s` $\rightarrow$ `1s` $\rightarrow$ `2s`…) and intermediate prompt outputs (`intermediateOutput`).
- **Associated Commits**: Branch `feat/assistant-live-streaming-stop-button-and-thinking-subwindow`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Observed issues**:
  1. When a question was sent to `💬 My Assistant`, the send button became `disabled` (`⏳ ...`) with no way to interrupt ongoing generation.
  2. Thinking steps appeared only once the full HTTP call finished, with no real-time seconds counter and no display of intermediate prompt outputs or the model's reasoning (`thinking`).
  3. The main response text appeared all at once at the end instead of rendering progressively in real time (streaming).
- **Expected behavior (validated with the user)**:
  1. **Single Toggle Action Button Triangle (`▶`) $\leftrightarrow$ Solid Square (`■`)**:
     - When stopped (`!isGenerating`): displays a triangle `▶` (`data-testid="assistant-send-play-icon"`) + send label; clicking launches the call.
     - During thinking/generation (`isGenerating === true`): the button **remains active (not `disabled`)**, displays a solid square `■` (`data-testid="assistant-stop-square-icon"`, `aria-label="Arrêter la réflexion de Mon Assistant"`), allows immediate interruption of generation (`AbortController.abort()` + stopping timers), keeps the already-displayed steps and partial response on screen with the subtle badge **`⏹ Generation interrupted by user`** (`data-testid="assistant-generation-stopped-badge"`), and returns focus to the input field (`assistant-three-speed-input`).
  2. **Collapsible/Expandable Thinking Sub-Window (`AssistantThinkingSubWindow`) with Real-Time Seconds Counter & Intermediate Outputs**:
     - Placed directly above the main response box (`assistant-streamed-response-box`).
     - **Automatically expanded** (`data-expanded="true"`) as soon as the question is launched (`isGenerating === true`), then **automatically collapsed** (`data-expanded="false"`) once the final response starts streaming (or finishes), while remaining expandable/collapsible at any time by clicking its header (`data-testid="assistant-thinking-subwindow-toggle"`).
     - Displays a real-time seconds counter (`0s` $\rightarrow$ `1s` $\rightarrow$ `2s`…) in the header (`Thinking in progress · Xs`) and on each running step (`data-testid="assistant-step-live-timer-${stepCode}"`), then freezes the duration once the step completes.
     - Displays a readable box below each step (`data-testid="assistant-step-intermediate-output-${stepCode}"`) containing the intermediate prompt output / model `thinking` stream.
  3. **Progressive Real-Time Streaming**:
     - Backend (`assistant_llm_bridge.py`, `assistant_workspace.py`, `schemas/assistant.py`, `assistant_three_speed_router.py`): enriched `ThreeSpeedStepProgressItem` / `ThreeSpeedStepProgressSchemaItem` with `intermediate_output: str | None = None`, extraction of intermediate reasoning (Ollama `thinking` / structured framing), and streaming generator `stream_configured_llm_for_assistant_turn(...)` on `POST /api/v1/assistant/three-speed/stream` emitting `step_progress`, `thinking_delta`, `token_delta` / `token`, and `turn_completed` / `done`.
     - Frontend (`useAssistantStreamingTurn.ts`, `InboxFeaturePanel`, `AssistantSpeedSelectorAndStreamView.tsx`): real-time step progression in the sub-window, progressive text rendering in `assistant-streamed-response-box`, automatic collapse of the thinking sub-window, and immediate stop support via `AbortController`.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`): called in `apps/web/src/features/inbox/index.tsx` and tested in `packages/ui/src/__tests__/assistant-workspace.test.tsx` + `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`.
  - `invoke_configured_llm_for_assistant_turn` (`apps/api/src/orcia_api/routers/assistant_llm_bridge.py`): called in `apps/api/src/orcia_api/routers/assistant_workspace.py` (`execute_three_speed_turn_endpoint`, `stream_three_speed_turn_endpoint`) and tested in `tests/unit/test_epic_10_story_10_2_three_speed_router.py`.
- **Factorization Opportunities & File-Size Control (`< 400 lines`)**:
  - `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` was `452 lines`: extracted the thinking sub-window into `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` (`163 lines`), reducing `AssistantSpeedSelectorAndStreamView.tsx` to `376 lines`.
  - `apps/web/src/features/inbox/index.tsx` was `469 lines`: extracted execution and streaming logic with `AbortController` into `apps/web/src/features/inbox/useAssistantStreamingTurn.ts` (`318 lines`), reducing `apps/web/src/features/inbox/index.tsx` to `388 lines`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No SQL Alembic migration required.

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`)
- Added optional `intermediate_output: str | None = None` field on `ThreeSpeedStepProgressItem`.
- Enriched `SPEED_1_FAST`, `SPEED_2_AGENT_TOOLS`, and `SPEED_3_DEEP_AUDIT` steps with explicit, structured intermediate outputs (`intermediate_output`), as well as support for `llm_thinking_override: str | None = None` from the LLM bridge.
- Updated `stream_three_speed_turn_sse` to include `intermediate_output` in every `step_progress` event.

### 2.3 Backend API Layer & OpenAPI SDK (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/assistant.py`: added `intermediate_output: str | None = None` on `ThreeSpeedStepProgressSchemaItem`.
- `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`:
  - Enriched `LiveLlmTurnOutcome` with `thinking_text: str | None = None`.
  - Extracted `thinking` / `reasoning` field when provided by Ollama or an OpenAI-compatible endpoint, or synthesized structured intermediate framing.
  - Added `stream_configured_llm_for_assistant_turn(...)` which emits SSE events in real time (`thinking_delta`, `token_delta`, `turn_completed`).
- `apps/api/src/orcia_api/routers/assistant_workspace.py`: propagated `intermediate_output` in `execute_three_speed_turn_endpoint` and enriched `stream_three_speed_turn_endpoint`.
- Regenerated the OpenAPI 3.1 SDK via `.venv/bin/python scripts/export_openapi.py` (`0-diff`).

### 2.4 `@orcia/ui` Design System & `apps/web` Interface
- Created `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` (`163 lines`):
  - Accordion sub-window (`data-testid="assistant-thinking-subwindow"`, `data-expanded="true|false"`), header button (`data-testid="assistant-thinking-subwindow-toggle"`), real-time seconds counter (`0s` $\rightarrow$ `1s` $\rightarrow$ `2s`…) while `isGenerating === true` and frozen per-step durations (`data-testid="assistant-step-live-timer-${stepCode}"`), and display of `intermediateOutput` (`data-testid="assistant-step-intermediate-output-${stepCode}"`).
  - Automatically collapses as soon as the main text arrives or generation ends, while remaining reopenable on click.
- Updated `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` (`376 lines`):
  - Single toggle button Triangle (`▶`, `data-testid="assistant-send-play-icon"`) when `!isGenerating` $\leftrightarrow$ Solid Square (`■`, `data-testid="assistant-stop-square-icon"`) active (not `disabled`) when `isGenerating === true`.
  - On clicking `■`, calls `onStopGeneration?.()` and immediately restores focus to `assistant-three-speed-input`.
  - Subtle badge `⏹ Generation interrupted by user` (`data-testid="assistant-generation-stopped-badge"`) when `generationStopped === true`.
- Created `apps/web/src/features/inbox/useAssistantStreamingTurn.ts` (`318 lines`) and integrated into `apps/web/src/features/inbox/index.tsx` (`388 lines`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/ui/src/primitives/AssistantThinkingSubWindow.tsx` | Created (`163` lines) | Intermediate thinking accordion sub-window with real-time seconds counter (`0s` $\rightarrow$ `1s`…), auto-open on launch, auto-collapse on response arrival, and `intermediateOutput` boxes. |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified (`376` lines) | Single toggle button Triangle `▶` (`assistant-send-play-icon`) $\leftrightarrow$ Solid Square `■` (`assistant-stop-square-icon`, not `disabled`), integration of `AssistantThinkingSubWindow`, `⏹ Generation interrupted by user` badge, and focus restoration to the input field. |
| `packages/ui/src/index.ts` | Modified | Public exports of `AssistantThinkingSubWindow`, `formatStepDurationSeconds`, and `AssistantThinkingSubWindowProps`. |
| `apps/web/src/features/inbox/useAssistantStreamingTurn.ts` | Created (`318` lines) | Dedicated hook managing `AbortController`, real-time timer for running steps, progressive response text streaming, and immediate interruption (`stopGeneration`). |
| `apps/web/src/features/inbox/index.tsx` | Refactored (`388` lines) | Integrated `useAssistantStreamingTurn` and wired `onStopGeneration` + `generationStopped` on `AssistantSpeedSelectorAndStreamView`. |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py` | Modified | Added `intermediate_output` on `ThreeSpeedStepProgressItem`, `llm_thinking_override` on `execute_three_speed_turn` / `stream_three_speed_turn_sse`. |
| `apps/api/src/orcia_api/schemas/assistant.py` | Modified | Added `intermediate_output: str \| None = None` on `ThreeSpeedStepProgressSchemaItem`. |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | Extracted `thinking_text` on `LiveLlmTurnOutcome` and added `stream_configured_llm_for_assistant_turn` generator (`thinking_delta`, `token_delta`, `turn_completed`). |
| `apps/api/src/orcia_api/routers/assistant_workspace.py` | Modified | Propagated `intermediate_output` and emitted `thinking_delta`, `token_delta`, and `turn_completed` SSE events. |
| `packages/api-client/src/generated/schema.ts` | Regenerated (`0-diff`) | OpenAPI 3.1 sync including `intermediate_output` on `ThreeSpeedStepProgressSchemaItem`. |
| `packages/ui/src/__tests__/assistant-workspace.test.tsx` | Modified | Added `Story 10.2b` unit test validating `▶` / `■` toggle, `assistant-thinking-subwindow`, seconds counter, auto-collapse, and interruption badge. |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Modified | Added `onStopGeneration` to required callbacks verified on `AssistantSpeedSelectorAndStreamView`. |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | Modified | Verified `intermediate_output` and `thinking_delta`, `token_delta`, `turn_completed` SSE events. |

### 3.2 Quantitative Results, Metrics & Quality
- **TypeScript Tests (`pnpm turbo run lint typecheck test`)**: `9/9 tasks successful` (`@orcia/ui`, `@orcia/api-client`, `@orcia/web` — `100%` green).
- **Python Tests (`pytest tests/unit/test_epic_10_story_10_2_three_speed_router.py`)**: `5 passed` (`100%` green).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `0 warning`, `535 files already formatted`
  - `mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 210 source files`
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `scripts/export_openapi.py --check`: `0-diff`

### 3.3 Validation & Testing Procedure (5 Layers `AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1 — Unit Tests (`pytest`, `Vitest`)**: `▶` $\leftrightarrow$ `■` toggle, clicking `■` triggers `onStopGeneration` and displays `⏹ Generation interrupted by user`, `assistant-thinking-subwindow` opens during thinking then auto-collapses when main text arrives, real-time seconds counter (`Xs`), and `intermediateOutput` boxes.
- **Layer 3 — OpenAPI Contract (`0-diff`)**: `ThreeSpeedStepProgressSchemaItem.intermediate_output` synchronized in `packages/api-client/src/generated/schema.ts`.
- **Guardrail #5 (`zero-dead-buttons-and-silent-catches-audit.test.tsx`)**: Both `onSendTurn` and `onStopGeneration` required and wired on `<AssistantSpeedSelectorAndStreamView />`, zero `.catch(() => undefined)`.

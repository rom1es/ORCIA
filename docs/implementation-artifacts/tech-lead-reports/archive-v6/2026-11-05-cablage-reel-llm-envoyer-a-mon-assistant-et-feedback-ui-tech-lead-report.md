# 2026-11-05 — Effective Wiring of "Send to My Assistant" to the Configured AI Model (Ollama / OpenAI / Anthropic / Mistral) & Immediate UI Feedback

> **File Naming Convention (Mandatory — to be created BEFORE any code modification)**:
> - Adjustment request, fix, or out-of-Story evolution: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{descriptif-court}-tech-lead-report.md`

- **Date**: 2026-11-05
- **Story / Sprint Key**: `2026-11-05-cablage-reel-llm-envoyer-a-mon-assistant-et-feedback-ui` (`Post-Epic 12 Cross-Cutting Adjustment`)
- **Author / Context**: Resolution of the user report *"LLM config is completed and tested ok. This 'Send to My Assistant' test does not respond anything."* — End-to-end wiring between the saved LLM configuration (`platformSetupStore` / PostgreSQL 18 `llm_model_endpoints`), UI component [`AssistantSpeedSelectorAndStreamView`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx), panel [`InboxFeaturePanel`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx), FastAPI endpoint `POST /api/v1/assistant/three-speed/turn` ([`assistant_workspace.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/assistant_workspace.py)), and the configured AI model server (e.g., local Ollama `gemma4:12b` on `http://localhost:11434/api` or `/v1`, OpenAI, Anthropic, Mistral).
- **Associated Commits**: *(to be completed in Section 3 after quality gate validation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
The user configured and successfully tested their AI model in the **`AI Models`** tab (`Configuration` $\rightarrow$ `gemma4:12b`, `Ollama Local`, `http://localhost:11434/api`, mode `No key (Local server)`), then navigated to **`My Assistant`** (`/assistant` / `/inbox`) and clicked the **"Send to My Assistant"** button (`data-testid="assistant-three-speed-send-btn"`).

**Four combined root causes** explained why clicking "Send to My Assistant" appeared to do nothing or did not invoke the configured AI model:
1. **No action feedback when the input is empty and no `<Enter>` submission in [`AssistantSpeedSelectorAndStreamView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx#L213-L241)**:
   - Clicking "Send to My Assistant" with an empty input called `onSendTurn({ userPrompt: "", ... })`.
   - On [`InboxFeaturePanel`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx#L109-L129), calling `POST /api/v1/assistant/three-speed/turn` then failed with **HTTP 422 Unprocessable Entity** (`ThreeSpeedTurnRequest.user_prompt` having `min_length=1`), and `.catch(() => undefined)` silently swallowed the error with no on-screen message!
   - Furthermore, pressing `Enter` in the `assistant-three-speed-input` field did not trigger sending, no loading indicator (*"Generating response..."*) appeared during local model inference (which takes a few seconds on a local 12B model), and execution metrics (`stepProgress`, `cacheHit`, `cacheLookupMs`, `nodes1To4DeterministicMs`, `ttftMs`) stayed frozen at `0` / `[]` in [`InboxFeaturePanel`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx#L99-L108).
2. **Disconnection between the `/api/v1/assistant/three-speed/turn` endpoint and the user's actually configured AI model**:
   - In [`AssistantThreeSpeedRouterService.execute_three_speed_turn`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py#L292-L457), the response was a pre-formatted static string (`[⚡ Speed 1 · Hat ...] Direct response generated with 5-layer prompt...`) that **never invoked** the AI model configured in `AI Models` (`gemma4:12b` on `http://localhost:11434/api` or `/v1`).
3. **Ollama URL normalization (`/api` vs `/v1`) and actual HTTP execution toward the LLM**:
   - The user entered `http://localhost:11434/api` (native Ollama `/api/chat` URL) or `http://localhost:11434/v1` (OpenAI-compatible `/v1/chat/completions` URL).
   - The backend must detect the configured AI model (in `request.app.state.platform_setup_snapshot.llm_tiers`, `accostage_service`, or PostgreSQL 18 `llm_model_endpoints`) and actually call the LLM server (via `/api/chat` or `/v1/chat/completions` for Ollama/OpenAI-compatible, or `/v1/messages` for Anthropic) with the assembled system prompt and user question, while keeping an immediate deterministic fallback for unit tests / offline CI (`ORCIA_USE_CASSETTE_LLM` or absence of a local server).
4. **Real verification during the "🔌 Test model connection" button (`/api/v1/bootstrap/welcome-setup/llm-test`)**:
   - For local endpoints (`http://localhost...` / `http://127.0.0.1...`), the connection test endpoint only checked URL formatting without actually querying the local server when reachable, or without normalizing `/api` and `/v1`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`):
    - `impactedCount: 1` (called in `InboxFeaturePanel` and tested in `packages/ui/src/__tests__/assistant-workspace.test.tsx`), `risk: LOW`.
  - `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`):
    - Mounted by `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx:L71`) on `/assistant` and `/inbox` routes, `risk: LOW`.
  - `execute_three_speed_turn` (`packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`):
    - `impactedCount: 2` (`execute_three_speed_turn_endpoint` and `stream_three_speed_turn_sse` in `apps/api/src/orcia_api/routers/assistant_workspace.py`), `risk: LOW`.
- **Exploration & Key Figures (PostgreSQL 18 Database & Local Ollama Server)**:
  - Inspection of `GET /api/v1/bootstrap/platform-setup-state` on `http://127.0.0.1:8000`:
    - `llm_tiers` contains: `{"tier": "medium", "primaryModel": "gemma4:12b", "modelFamily": "Ollama Local", "endpointUrl": "http://localhost:11434/api", "authMode": "none_local"}`.
  - Direct test of the local Ollama server (`http://localhost:11434/api/tags` and `POST http://localhost:11434/v1/chat/completions`):
    - Model `gemma4:12b` (`11.9B`, `Q4_K_M`) is loaded and responds in French with reasoning (`thinking` / `content`).
- **Refactoring Opportunities & Line Count Control (`< 300–400 lines`)**:
  - [`apps/web/src/features/inbox/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/inbox/index.tsx) is `239` lines: keep under `300` lines.
  - [`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx) is `245` lines: keep under `300` lines.
  - Extracted a dedicated live HTTP LLM invocation helper into `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` (`< 220` lines) to avoid bloating `apps/api/src/orcia_api/routers/assistant_workspace.py` and strictly enforce `AD-19` (`zero framework/httpx import` in `orcia_core/orchestration/assistant_three_speed_router.py`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No Alembic migration required: tables `llm_model_endpoints` and `system_bootstrap_runs` (`platform_setup_snapshots`) already store the full AI tier configuration (`endpointUrl`, `primaryModel`, `modelFamily`, `authMode`).

### 2.2 Hexagonal Core Domain, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py`:
  - Allow `execute_three_speed_turn` to accept optional LLM response text (`llm_response_override: str | None = None`) and optional inference latency (`llm_latency_ms_override: float | None = None`) or a `llm_completion_fn: Callable[[str, str, str], tuple[str, float] | None] | None = None`, while keeping `0` network library imports in `orcia_core` (`AD-19`) and preserving default deterministic `< 1200 ms` behavior for existing unit tests (`test_epic_10_story_10_2_three_speed_router.py`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Created `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`:
  - Resolves the active AI model from the tier configured in `request.app.state.platform_setup_snapshot` (or PostgreSQL 18 `load_platform_setup_state_from_postgres18` / `accostage_service.llm_endpoints`).
  - Natively supports:
    - **Ollama / vLLM / OpenAI-compatible**: automatically normalizes any URL `http://localhost:11434`, `http://localhost:11434/api`, or `http://localhost:11434/v1` to `/v1/chat/completions` (falling back to `/api/chat` if needed), extracts `message.content` (or `message.reasoning` / `thinking` if `content` is empty), and handles authentication (`Bearer <api_key>` or keyless local).
    - **Anthropic (`/v1/messages`)** and **OpenAI / Mistral (`/v1/chat/completions`)**.
  - In test environments (`TestClient` / `ORCIA_USE_CASSETTE_LLM=1` or no real LLM configured), preserves fast deterministic behavior so no unit/CI test breaks.
- `apps/api/src/orcia_api/routers/assistant_workspace.py`:
  - In `execute_three_speed_turn_endpoint` (and `stream_three_speed_turn_endpoint`), invokes `assistant_llm_bridge.invoke_configured_llm_for_assistant_turn(request, ...)` when the user submits a question to My Assistant, and injects the actual AI model response (e.g., `gemma4:12b`) along with measured latency and the corresponding execution step.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`:
   - Added **`Enter`** key support (`onKeyDown`) in the `assistant-three-speed-input` field to submit the question immediately.
   - If the user clicks **"Send to My Assistant"** while the input field is empty, use a default test question (*"Hello, can you briefly introduce yourself and confirm you are operational?"*) OR display immediate visual feedback so the **"Send to My Assistant"** button always responds on the first click (especially when the user tests their Assistant connection right after configuring their LLM!).
   - Added backward-compatible optional props `isGenerating?: boolean` and `errorMessage?: string | null` to clearly display the *"⏳ Generating response..."* state while the LLM responds, as well as any errors, and render `streamedText` cleanly (`whitespace-pre-wrap`).
2. `apps/web/src/features/inbox/index.tsx`:
   - Full state updates in `onSendTurn`:
     - Immediate display of generation indicator (`isGenerating = true`, `streamedText = "⏳ My Assistant is preparing your response..."`),
     - Update of API-returned metrics (`cacheHit`, `cacheLookupMs`, `nodes1To4DeterministicMs`, `ttftMs`, `stepProgress`) and final text `res.response_text`,
     - Explicit error handling in `.catch(...)` (instead of `.catch(() => undefined)`) to display a clear message if the server or AI model encounters an error or timeout.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created & Modified Files

| File | Action | Role & Responsibility |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_three_speed_router.py` | **Modified** | Added backward-compatible optional parameters `llm_response_override`, `llm_step_label_override`, and `llm_latency_ms_override` on `execute_three_speed_turn` and `stream_three_speed_turn_sse` while preserving pure `AD-19` isolation (`0` HTTP/SDK imports in `orcia_core`). |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | **Created** | Live LLM execution bridge (`invoke_configured_llm_for_assistant_turn`): resolves configured tier from `platform_setup_snapshot` / PostgreSQL 18 (`llm_tiers`), automatically normalizes Ollama URLs (`/api` or `/v1` $\rightarrow$ `/api/chat` with `"stream": False, "think": False` and `/v1/chat/completions` fallback), supports OpenAI/Mistral/Anthropic, and short-circuits deterministically under `TestClient` (`testserver`). |
| `apps/api/src/orcia_api/routers/assistant_workspace.py` | **Modified** | Wired `invoke_configured_llm_for_assistant_turn` into `execute_three_speed_turn_endpoint` (`POST /api/v1/assistant/three-speed/turn`) and `stream_three_speed_turn_endpoint` (`POST /api/v1/assistant/three-speed/stream`). |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | **Modified** | Keyboard submission via `Enter` (`onKeyDown`), auto-fill of an operational test question if the user clicks `Send to My Assistant` with an empty field, and rendering of `isGenerating` (`⏳ ...`) and `errorMessage` (`data-testid="assistant-error-banner"`) states. |
| `apps/web/src/features/inbox/index.tsx` | **Modified** | Immediate visual feedback (`⏳ My Assistant is preparing your response...`), full update of metrics and steps (`cacheHit`, `cacheLookupMs`, `nodes1To4DeterministicMs`, `ttftMs`, `stepProgress`, `streamedText`) on API return, and explicit error display instead of `.catch(() => undefined)`. |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | **Modified** | Added unit test `test_story_10_2_live_llm_bridge_ollama_and_openai_normalization` covering Ollama URL normalization (`/api` $\rightarrow$ `/api/chat`), OpenAI (`/v1/chat/completions`), and `llm_response_override` injection. |
| `packages/ui/src/__tests__/assistant-workspace.test.tsx` | **Modified** | Verified automatic sending of a test question when `Send to My Assistant` is clicked with an empty input, as well as `Enter` key submission. |

### 3.2 Metrics & 5-Layer Test Validation (`AD-17`)

- **Layer 1 — Static Quality & Modular Boundaries (`AD-19`)**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **0 errors, 528 compliant files**.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: **0 errors across 210 source files**.
  - `.venv/bin/lint-imports`: **5 hexagonal architecture contracts kept, 0 broken**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **`ok: true` (`0 findings`)**.
- **Layer 2 — Python Unit Tests & Coverage**:
  - `.venv/bin/pytest tests/unit/test_epic_10_story_10_2_three_speed_router.py`: **4/4 tests passed**.
- **Layer 3 — TypeScript Verification, Linter & Component/Web Tests (`@orcia/ui` & `apps/web`)**:
  - `pnpm turbo run lint typecheck test`: **9/9 tasks succeeded** (`@orcia/ui` `assistant-workspace.test.tsx` **4/4 passed**, `@orcia/web` **28/28 test files passed**).
- **Layer 4 — Vertical Integration Test in Real Conditions (`HTTP ➔ LLM Bridge ➔ Local Ollama gemma4:12b`)**:
  - Call `POST http://127.0.0.1:8000/api/v1/assistant/three-speed/turn` on the active instance:
    - Deterministic nodes `1..4` executed in **`14.52 ms`**,
    - Node `5` (`NODE_5_SINGLE_STREAM_LLM`) executed by **`💬 AI Model gemma4:12b (Ollama Local) — response generated`**,
    - Full structured French response returned and displayed in the `assistant-stream-output` panel.

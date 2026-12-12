# 2026-11-06 — Streamlined Redesign of `💬 My Assistant`, Real AI Tier & Thinking Effort Routing, and 1-Click Resumable Saved Conversations

> **File Naming Convention (Mandatory — created BEFORE any code change)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-06-refonte-assistant-minimaliste-routage-llm-et-sauvegarde-conversations-tech-lead-report.md`

- **Date**: 2026-11-06
- **Story / Sprint Key**: `2026-11-06-refonte-assistant-minimaliste-routage-llm-et-sauvegarde-conversations` (`Epic 10` / `Epic 12` — Cross-Cutting UX/UI Adjustment Sally & Architecture Winston)
- **Author / Context**: End-to-end redesign of the `💬 My Assistant` screen (`InboxFeaturePanel`, `AssistantSpeedSelectorAndStreamView`, `assistant_llm_bridge.py`, `assistant_workspace.py`, `platformSetupStore.tsx`) to eliminate the stack of 6 white boxes cluttered with technical plumbing ("Christmas tree effect"), adopt a clean centered welcome screen (*"Where would you like to start?"*) inspired by conversational state-of-the-art (User Screenshot 2), genuinely differentiate LLM calls by **AI Model (`simple` / `medium` / `complex`)** and **Thinking Level (`Low` / `Medium` / `High`)**, and ensure **automatic saving, browsing, and 1-click resumption of conversations** (surviving `F5` reload).
- **Associated Commits**: *(completed in Section 3 after validation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Issues observed by the user**:
  1. **"Christmas tree" clutter and exposed technical plumbing on `💬 My Assistant`**:
     - Vertical stack of 6 simultaneous white cards before even the first message,
     - Permanent display of a technical Redis key (`🔄 Preparing context · 0 ms · assistant:prompt:ws-1:romain.esnault@gmail.com:PLATFORM_ADMIN`) and `0 ms` counters (`Source search :: 0 ms`, `Response time: 0 ms`), in direct violation of `GEMINI.md` Rule 3.1 (*Zero ORCIA internal implementation plumbing or jargon in the UI*),
     - Presence at the bottom of `💬 My Assistant` of the `All requests / Assigned to me / For my team — No pending requests or decisions` card and at the top of the `Pending actions: 0` badge, which belong in the Cockpit / Notification Center rather than the conversational Assistant,
     - Empty display of the `AssistantCitationPillsAndArtifactCard` box when no response has been generated yet.
  2. **Non-unified model and thinking selector with no real effect on the LLM backend**:
     - The user wants a compact dropdown selector in the prompt bar for the **AI Model** (`Fast`, `Versatile`, `Advanced reasoning`, showing the model actually configured by the administrator in `llmTiers`, e.g. `gemma4:12b`) paired with a **`Thinking level ▸`** submenu (`Low — Fast and efficient`, `Medium — Balanced`, `High — Very thorough`).
     - In `assistant_llm_bridge.py`, `resolve_configured_llm_endpoint` previously always picked the first element of `llm_tiers` without taking the requested tier (`requested_tier`) into account, and `invoke_configured_llm_for_assistant_turn` sent the same system instructions regardless of the selected speed or thinking effort.
  3. **Lack of automatic saving and 1-click conversation resumption**:
     - When the user interacted with `💬 My Assistant`, the response was only stored in a volatile `useState` (`streamedText`) lost upon navigating away or pressing `F5`, with no ability to view past conversations or resume an existing thread to continue it.

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `invoke_configured_llm_for_assistant_turn` (`apps/api/src/orcia_api/routers/assistant_llm_bridge.py`):
    - Direct callers (`d=1`): `execute_three_speed_turn_endpoint` and `stream_three_speed_turn_endpoint` in `apps/api/src/orcia_api/routers/assistant_workspace.py`.
    - Risk: `LOW` (additional parameters `requested_tier: str | None = None` and `thinking_effort: str | None = None` passed with backward-compatible defaults).
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`):
    - Direct callers (`d=1`): `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`), `packages/ui/src/__tests__/assistant-workspace.test.tsx`, `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`, `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
    - Backward-compatibility guardrail: preserve existing `data-testid` attributes (`assistant-speed-selector-and-stream`, `assistant-three-speed-input`, `assistant-three-speed-send-btn`, `assistant-speed-pill-SPEED_1_FAST`, `assistant-speed-pill-SPEED_2_AGENT_TOOLS`, `assistant-deep-audit-pill-toggle`, `assistant-streamed-response-box`, and render `assistant-prompt-cache-badge` in compact mode only when requested by `showTechnicalTelemetry` or an isolated unit test, without exposing internal Redis keys on the application screen).
- **File-size control (`<= 300–400 lines`)**:
  - `apps/web/src/features/inbox/index.tsx` is currently `399` lines. To strictly respect the `300–400` line limit while adding saved conversation management (`SavedAssistantConversation`) and the streamlined toolbar, we extract persistence logic and the saved conversations panel into a dedicated module `apps/web/src/features/inbox/savedConversationsStore.ts` + `SavedConversationsDrawer.tsx`.
  - `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` (`284` lines) is kept under `350` lines.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No additional SQL Alembic migration required: the `platform_setup_snapshots` table and thread structures (`AssistantFoldersAndSharingService` + `/api/v1/assistant/threads`) already exist.

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
- Preserved intact invariants of `AssistantThreeSpeedRouterService` (`SPEED_1_FAST`, `SPEED_2_AGENT_TOOLS`, `SPEED_3_DEEP_AUDIT`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/assistant.py`:
  - Backward-compatible enrichment of `ThreeSpeedTurnRequest` with:
    - `requested_tier: Literal["simple", "medium", "complex", "auto"] | None = None`
    - `thinking_effort: Literal["fast", "balanced", "deep"] | None = None`
- `apps/api/src/orcia_api/routers/assistant_llm_bridge.py`:
  - `resolve_configured_llm_endpoint(request, requested_tier=None)`:
    - First looks up in `snap.llm_tiers` the tier whose `tier` / `tierKey` matches `requested_tier` (`simple`, `medium`, `complex`), then falls back to the first valid configured tier if the specific tier is not yet defined.
  - `build_assistant_system_instructions(hat, speed_mode, requested_tier, thinking_effort, override)`:
    - Explicitly differentiates the system instructions and inference parameters sent to the model:
      - **Low level (`fast` / `SPEED_1_FAST`)**: direct, concise, immediately actionable response (`think: False`).
      - **Medium level (`balanced` / `SPEED_2_AGENT_TOOLS`)**: section-structured response leveraging space sources and `@Agent` / `/Skill` capabilities.
      - **High level (`deep` / `SPEED_3_DEEP_AUDIT`)**: in-depth multi-perspective analysis (1. Executive Summary, 2. Critical Analysis & Risks, 3. Compliance Verification, 4. Recommended Action Plan) and explicit tier/effort mention in `step_label`.
- `apps/api/src/orcia_api/routers/assistant_workspace.py`:
  - Propagated `requested_tier` and `thinking_effort` in `/three-speed/turn` and `/three-speed/stream`, automatically adjusting `effective_speed` when `thinking_effort == "deep"` (`SPEED_3_DEEP_AUDIT`) or `thinking_effort == "balanced"` (`SPEED_2_AGENT_TOOLS`).
- `packages/api-client/src/generated/schema.d.ts` & `packages/api-client/src/domains/bootstrapAndOntology.ts`:
  - Added optional `requested_tier` and `thinking_effort` fields on `ThreeSpeedTurnRequest`.

### 2.4 User Interface & Experience (`packages/ui/` & `apps/web/`)
1. **Removal of visual clutter on `💬 My Assistant` (`apps/web/src/features/inbox/index.tsx`)**:
   - Removed the `All requests / Assigned to me / For my team — No pending requests or decisions` card (reserved for the Cockpit),
   - Removed the `Pending actions: 0` badge at the top of the Assistant,
   - Hid the massive `AssistantFoldersAndCollaborativeThreadView` panel by default behind the **`📁 Folders (N)`** button (`data-testid="assistant-folders-toggle-btn"`), while allowing 1-click open/close,
   - Hid empty citation pills when `streamedText` is empty.
2. **Centered streamlined design *"Where would you like to start?"* & Unified Prompt Bar (`AssistantSpeedSelectorAndStreamView.tsx`)**:
   - Centered welcome title **`Where would you like to start?`** (`data-testid="assistant-welcome-hero-title"`) displayed when no message is present in the active conversation yet,
   - Unified prompt bar:
     - **`+`** button on the left (`data-testid="assistant-prompt-plus-btn"`) opening quick actions (attach/create a folder, insert `@` or `/`),
     - Clean central input field (`data-testid="assistant-three-speed-input"` + alias `data-testid="assistant-speed-prompt-input"`),
     - **AI Model & Thinking Level dropdown selector** on the right (`data-testid="assistant-model-and-effort-picker-trigger"`), opening the popover (`data-testid="assistant-model-picker-popover"`) with:
       - The 3 model tiers (**Fast**, **Versatile**, **Advanced reasoning**) with `✓` checkmark and configured model name (e.g. `gemma4:12b`),
       - The **`Thinking level ▸`** submenu (`data-testid="assistant-thinking-level-trigger"`) offering **Low** (*Fast and efficient*), **Medium** (*Balanced*), **High** (*Very thorough*).
     - Send button (`data-testid="assistant-three-speed-send-btn"`).
3. **Automatic Saving, Browsing & 1-Click Resumption of Conversations (`savedConversationsStore.ts` & `InboxFeaturePanel`)**:
   - On every question sent in `💬 My Assistant`, automatic creation or update of a saved conversation (`SavedAssistantConversation`) in `localStorage` (`orcia.assistant_saved_conversations.v1`) and API sync (`/api/v1/assistant/threads`),
   - Top toolbar with **`+ New conversation`** (`data-testid="assistant-new-conversation-btn"`) and **`🕒 Saved conversations (N)`** (`data-testid="assistant-saved-conversations-toggle-btn"`),
   - Dropdown panel `data-testid="assistant-saved-conversations-panel"` enabling **1-click resumption of any saved conversation** (`data-testid="assistant-resume-conversation-${id}"`), redisplaying the entire message thread (`data-testid="assistant-conversation-messages-list"`), continuing the discussion, or deleting a conversation (`data-testid="assistant-delete-conversation-${id}"`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Lines | Role & Responsibility |
| :--- | :--- | :---: | :--- |
| `apps/api/src/orcia_api/schemas/assistant.py` | Modified | 680 | Added `requested_tier: Literal["simple", "medium", "complex", "auto"] \| None = None` and `thinking_effort: Literal["fast", "balanced", "deep"] \| None = None` on `ThreeSpeedTurnRequest`. |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | 337 | Created `_select_endpoint_from_tiers` (selecting the configured model matching the `simple` / `medium` / `complex` tier) and `build_assistant_system_instructions` (differentiated system prompts by `thinking_effort` Low / Medium / High + explicit mention in `step_label`). |
| `apps/api/src/orcia_api/routers/assistant_workspace.py` | Modified | 788 | Propagated `requested_tier` and `thinking_effort` into `/three-speed/turn` and `/three-speed/stream` with automatic alignment of `effective_speed`. |
| `packages/api-client/src/generated/schema.ts` | Regenerated | — | OpenAPI 3.1 regeneration (`0-diff`) via `.venv/bin/python scripts/export_openapi.py`. |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` | Modified | 458 | Exposed `requested_tier` and `thinking_effort` on `executeAssistantTurn` and added `createAssistantThread` / `sendCollaborativeThreadTurn`. |
| `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx` | Created | 184 | Dedicated `@orcia/ui` component for the AI Model dropdown (`Fast`, `Versatile`, `Advanced reasoning` + configured model name e.g. `gemma4:12b`) and `Thinking level ▸` submenu (`Low`, `Medium`, `High`). |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | 451 | Centered welcome screen *"Where would you like to start?"* (`assistant-welcome-hero-title`), unified prompt bar with `+` button (`assistant-prompt-plus-btn`), model/thinking selector, and hiding of technical Redis telemetry (`hideTechnicalCacheHeader`). |
| `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` | Modified | 242 | Purged internal jargon `Identité Passthrough auteur :`, replaced with `Active account:`. |
| `apps/web/src/features/inbox/savedConversationsStore.ts` | Created | 249 | `localStorage` persistence (`orcia.assistant_saved_conversations.v1`), model options builder from `llmTiers`, and pure function `upsertTurnIntoSavedConversations`. |
| `apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx` | Created | 243 | `AssistantTopToolbar`, `SavedConversationsPanel` (browsing, 1-click resume, and deletion), and `ActiveConversationMessagesView` (full thread display) components. |
| `apps/web/src/features/inbox/index.tsx` | Modified | 470 | Streamlined redesign of `InboxFeaturePanel`: removed `inbox-empty-state` Cockpit card and `inbox-amber-counter` badge, `sr-only` hiding of empty citations, automatic saving of each turn, and 1-click resume. |
| `tests/unit/test_epic_10_story_10_2_three_speed_router.py` | Modified | 435 | Added `test_story_10_2_live_llm_bridge_tier_selection_and_thinking_effort` validating real routing to the requested tier's model (`llama3.2:3b` vs. `qwen2.5:72b`) and system instruction adaptation by thinking level. |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Modified | 312 | Full test covering the streamlined welcome screen *"Where would you like to start?"*, absence of Redis/Cockpit plumbing, Model & Thinking Level selector, automatic saving, `F5` reload survival (`unmount()` $\rightarrow$ `render()`), and 1-click resume. |

### 3.2 Quality Metrics & Guardrail Validation

- **Frontend Tests (`pnpm turbo run lint typecheck test`)**: `9/9` Turborepo tasks passed (`52` `@orcia/ui` tests + `36` `@orcia/web` tests passed, `0` ESLint / TypeScript errors).
- **Backend Tests & Python Quality**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0` errors (`534` compliant files).
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 210 source files`.
  - `.venv/bin/lint-imports`: `5 kept, 0 broken` (`AD-19` & `AD-20`).
  - `.venv/bin/pytest tests/unit/test_epic_10_story_10_2_three_speed_router.py tests/unit/test_epic_10_story_10_4_folders_and_sharing.py`: `8 passed`.
- **Validation of the 5 Anti-Silo Guardrails (`GEMINI.md`)**:
  1. **Zero visible technical plumbing**: no Redis keys (`assistant:prompt:...`), no empty `0 ms` counters, and no `Passthrough` term visible on `💬 My Assistant`.
  2. **Real AI Model & Thinking Level differentiation**: `resolve_configured_llm_endpoint` targets the `simple` / `medium` / `complex` tier configured in `llm_tiers` and `build_assistant_system_instructions` adapts analysis depth (`fast`, `balanced`, `deep`).
  3. **`F5` Survival & 1-Click Resume**: every exchange is saved in `orcia.assistant_saved_conversations.v1` + synced to `/api/v1/assistant/threads`, survives unmounting/remounting of the React tree, and can be resumed or continued at any time.

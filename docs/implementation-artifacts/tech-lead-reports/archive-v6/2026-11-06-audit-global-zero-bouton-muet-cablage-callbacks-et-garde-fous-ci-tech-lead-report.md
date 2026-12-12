# Tech Lead Analysis & Implementation Report — Global Audit of Silent Action Anomalies, Vertical Callback Wiring & Anti-Regression CI Guardrails

- **Date**: 2026-11-06
- **Scope**: Cross-cutting audit of the entire codebase (`packages/ui`, `apps/web`, `packages/api-client`, `apps/api`, `packages/orcia-core`, `tests/`, `GEMINI.md` / `CLAUDE.md`)
- **Authors**: Tech Lead / Senior Dev (Winston — Architect & Sally — UX/UI)
- **Status**: Validated & Deployed (`AD-17` / `AD-19` / Guardrail #5)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Why was the "Send to My Assistant does not respond" anomaly not caught by CI?

Post-mortem analysis reveals **4 structural blind spots** in our tests and wiring across Epics 9, 10, 11, and 12:

1. **Blind spot #1 — Isolated `@orcia/ui` component tests (`packages/ui/src/__tests__/`) vs. real mounting in `apps/web/src/`**:
   - `@orcia/ui` primitives were developed and unit-tested in `packages/ui/src/__tests__/` by passing mock callbacks (`onSendTurn={vi.fn()}`, `onCreateBusinessPack={vi.fn()}`, `onRunTestBench={vi.fn()}`) and pre-filled props.
   - However, when `Story 12.1`, `12.2`, and `12.3` mounted these primitives in `apps/web/src/features/*` and `apps/web/src/components/ShellContainer.tsx`, `apps/web` tests verified the **visual presence** of components (`getByTestId(...)`) and **`F5` reload survival** of `platformSetupStore`, **without clicking every secondary action button** or verifying that every optional callback prop (`onRunTestBench?: () => void`, `onCreateBusinessPack?: ...`, `onCompileFromNorm?: ...`, `onTriggerSpeed2Now?: ...`) was actually wired by the parent container in `apps/web`.
2. **Blind spot #2 — `if (isJsdom)` short-circuit in `apps/web` masking HTTP contract errors (`422` / `.catch(() => undefined)`)**:
   - In `apps/web/src/features/inbox/index.tsx` and `apps/web/src/features/catalog/index.tsx`, an `if (isJsdom) { ... return; }` block short-circuited the `@orcia/api-client` call during Vitest/JSDOM tests and updated simulated local state (`setStreamedText("[SPEED_1_FAST] ...")`).
   - Consequence: in Vitest tests, clicking appeared to succeed, whereas in a real browser (`!isJsdom`), the call went to FastAPI, failed with `422 Unprocessable Entity` if the field was empty, and fell into `.catch(() => undefined)` which silently swallowed the error.
3. **Blind spot #3 — Optional callback props (`?:`) in `@orcia/ui` allowing omitted wiring without TypeScript (`mypy` / `tsc`) errors**:
   - In several `@orcia/ui` primitives (`PackBuilderProcessesStudioView`, `HelpArticleGeneratorAndValidatorView`, `RemoteServiceTestBenchAndMcpExposureView`, `DnaStarlarkCompilerAndGlossaryLifecycleView`, `WorkspaceFiveTabsAndExternalRebaseView`, `AssistantGovernanceModalAndStudio`, `TopHeaderSearchCommand`), action callbacks were declared optional (`onCreateBusinessPack?: ...`).
   - TypeScript (`pnpm turbo run typecheck`) therefore reported no errors when `GatesFeaturePanel`, `WorkspacesFeaturePanel`, `CatalogFeaturePanel`, `InboxFeaturePanel`, or `ShellContainer` omitted these callbacks.
4. **Blind spot #4 — Orchestration services using the default LLM port instead of the hot-configured LLM bridge in `Settings -> AI Models`**:
   - The `invoke_configured_llm_for_assistant_turn` bridge (`assistant_llm_bridge.py`) was wired to `My Assistant` (`/api/v1/assistant/three-speed/turn`), but **`POST /api/v1/agents-and-skills/agents/{agent_id}/execute`** and **`POST /api/v1/agents-and-skills/skills/{skill_id}/execute`** in `apps/api/src/orcia_api/routers/agents_and_skills.py` did not yet use this hot LLM bridge when a real model (such as `gemma4:12b` on Ollama) is configured by the user.

---

### 1.2 Exhaustive Audit of the Entire Codebase — Mapping of Identified Anomalies

We audited **all 20 routes / screens in `apps/web`**, the **46 primitives in `packages/ui/src/primitives/`**, and the **24 FastAPI routers in `apps/api/src/orcia_api/routers/`**. Below is the exhaustive list of similar anomalies detected in the codebase:

| # | Screen / File (`apps/web` & `@orcia/ui`) | Button / User Action | Anomaly Detected During Audit | Planned Fix |
| :- | :--- | :--- | :--- | :--- |
| **A1** | **`🤖 My Agents` (`/agents`, `/catalog`)**<br>`apps/web/src/features/catalog/index.tsx`<br>`apps/api/src/orcia_api/routers/agents_and_skills.py`<br>`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` | **1.** Test an Agent (`🤖 Run agent`) or Skill (`🛠️ Run`)<br>**2.** MCP/A2A test bench (`🔌 Run test & discover`, `Activate connector`, `Expose as MCP`) | **1.** `execute_agent_endpoint` and `execute_skill_endpoint` did not call the configured LLM bridge (`gemma4:12b` / Ollama) and `catalog/index.tsx` swallowed errors (`.catch(() => undefined)`).<br>**2.** `RemoteServiceTestBenchAndMcpExposureView` was mounted on lines `455–464` **without** `onRunTestBench` (the `Run test & discover` button did not even appear!) and **without** `onActivateService` (clicking `Activate connector` did nothing). | **1.** Wire `invoke_configured_llm_for_assistant_turn` into `agents_and_skills.py` (`execute_agent` + enriched `execute_skill`) and display loading/error state in `catalog/index.tsx`.<br>**2.** Wire `onRunTestBench`, `onActivateService`, and `onToggleMcpExposure` to `@orcia/api-client` (`runRemoteServiceTestBench` + activation + immediate visual feedback). |
| **A2** | **`☍ My Processes` (`/processes`, `/gates`)**<br>`apps/web/src/features/gates/index.tsx`<br>`PackBuilderProcessesStudioView.tsx`<br>`HelpArticleGeneratorAndValidatorView.tsx` | **1.** `PackBuilderProcessesStudioView`: `Create Business Pack` button (`process1-create-pack-btn`) and `Promote to Pack` (`process4-promote-btn`)<br>**2.** `HelpArticleGeneratorAndValidatorView`: `Generate and attach help article` button (`generate-and-attach-help-btn`) | **1.** In `GatesFeaturePanel` (`gates/index.tsx:75-81`), `PackBuilderProcessesStudioView` was mounted **without** `onCreateBusinessPack` or `onPromoteAssetToPack`: entering an intent of `>= 30` characters and clicking `Create Business Pack` had no effect!<br>**2.** `HelpArticleGeneratorAndValidatorView` (`gates/index.tsx:84-114`) was mounted with hardcoded `passed: false` and **without** `onGenerateAndAttach`: the button remained permanently disabled (`disabled={!allValid}`) or had no effect. | Wire `onCreateBusinessPack`, `onPromoteAssetToPack`, and `onGenerateAndAttach` (as well as a help-article validation/generation action in `GatesFeaturePanel`) to `@orcia/api-client` and `usePlatformSetup().registerPack`, with immediate creation/validation visual feedback. |
| **A3** | **`🗂️ My Spaces` (`/spaces`, `/workspaces`)**<br>`apps/web/src/features/workspaces/index.tsx`<br>`WorkspaceFiveTabsAndExternalRebaseView.tsx`<br>`DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` | **1.** `DnaStarlarkCompilerAndGlossaryLifecycleView`: compile a business rule (`generateStarlarkCta`), sign/activate (`signAndActivateCta`), promote glossary terms (`promoteSelectedCta`, `rejectCandidateCta`)<br>**2.** `WorkspaceFiveTabsAndExternalRebaseView`: `onRegisterWaiver`<br>**3.** `CommandPaletteModal`: select an entry | **1.** In `WorkspacesFeaturePanel` (`workspaces/index.tsx:309-314`), `DnaStarlarkCompilerAndGlossaryLifecycleView` was mounted with hardcoded `mechanism={null}` and **no callbacks** (`onCompileFromNorm`, `onSignAndActivate`, `onPromoteInFlow`, `onRejectCandidate` all missing).<br>**2.** `WorkspaceFiveTabsAndExternalRebaseView` lacked `onRegisterWaiver`.<br>**3.** `CommandPaletteModal` did not have `onSelectItem` wired to `navigateToRoute`. | Add an action button in `DnaStarlarkCompilerAndGlossaryLifecycleView` allowing a business rule to be compiled from the initial state, and wire in `WorkspacesFeaturePanel`: `onCompileFromNorm` (`client.compileDnaStarlark`), `onSignAndActivate`, `onPromoteInFlow` (`addOntologyConcept`), `onRejectCandidate`, `onRegisterWaiver`, and `onSelectItem` on `CommandPaletteModal`. |
| **A4** | **`💬 My Assistant` (`/assistant`, `/inbox`)**<br>`apps/web/src/features/inbox/index.tsx`<br>`AssistantGovernanceModalAndStudio.tsx`<br>`AssistantFoldersAndCollaborativeThreadView.tsx`<br>`AssistantCitationPillsAndArtifactCard.tsx` | **1.** `My Assistant Settings` modal: `Save my preferences`, `Save Space settings`, `Save Studio customization`, `Reset` buttons<br>**2.** `Thematic folders 📁`: create a first folder when the list is empty and send a collaborative message<br>**3.** `AssistantCitationPillsAndArtifactCard`: `Save as draft` (`onSaveDraft`) | **1.** `AssistantGovernanceModalAndStudio` (`inbox/index.tsx:73-81`) was mounted without `onSaveUserPreferences`, `onSaveWorkspaceSettings`, `onSaveStudioOverride`, `onResetStudioOverride`, and did not close/confirm saving.<br>**2.** `AssistantFoldersAndCollaborativeThreadView` started with `folders={[]}` without a `+ New folder` button to create a folder (`client.createAssistantFolder`) and without `onSendCollaborativeMessage`.<br>**3.** `AssistantCitationPillsAndArtifactCard` did not have `onSaveDraft` wired. | **1.** Wire `AssistantGovernanceModalAndStudio` callbacks to `@orcia/api-client` + visual confirmation.<br>**2.** Allow creating a thematic folder (`+ New folder` $\rightarrow$ `client.createAssistantFolder`) and wire `onSendCollaborativeMessage` in `InboxFeaturePanel`.<br>**3.** Wire `onSaveDraft` with visual confirmation. |
| **A5** | **`ShellContainer` — `⌘K` Search (`TopHeaderSearchCommand`) & Space Switcher**<br>`apps/web/src/components/ShellContainer.tsx` | **1.** `✨ Speed 2 (450 ms)` button (`cmdk-trigger-speed2-btn`) and input in `⌘K`<br>**2.** Space switcher button (`onOpenWorkspaceSwitcher`) | **1.** In `ShellContainer.tsx:530-592`, `TopHeaderSearchCommand` was mounted **without** `onQueryChange` or `onTriggerSpeed2Now`: clicking `✨ Speed 2 (450 ms)` in `⌘K` triggered no search (`client.searchFederated`). | Wire `onQueryChange` and `onTriggerSpeed2Now` in `ShellContainer.tsx` to `client.searchFederated` and feed `speed2Hits` / `speed2Loading` with immediate visual feedback. |

---

### 1.3 GitNexus Impact Analysis (Pre-Edit)

- `AgentsAndSkillsManagementService` (`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py`): `risk: LOW`, `impactedCount: 2` (`__init__.py`, `sql_agents_and_skills.py`) + `apps/api/src/orcia_api/routers/agents_and_skills.py`.
- `RemoteServiceTestBenchAndGovernedMcpService` (`remote_test_bench_and_mcp_exposure.py`): used by `apps/api/src/orcia_api/routers/mcp_and_test_bench.py`.
- `PackBuilderSystemService` (`pack_builder_processes.py`): used by `apps/api/src/orcia_api/routers/pack_builder.py`.
- `DnaStarlarkAndGlossaryLifecycleService` (`dna_starlark_and_glossary_lifecycle.py`): used by `apps/api/src/orcia_api/routers/dna_and_glossary.py`.

---

## 2. Implementation Plan & New Systemic Guardrails

### 2.1 Persistence Layer & SQL Migrations (`infra/migrations/` & `packages/orcia-core/`)
- No new Alembic migration required (`catalog_items`, `assistant_folders`, `workspace_exception_waivers`, `system_bootstrap_runs` tables already exist).
- In `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py`:
  - Add a backward-compatible optional parameter `llm_response_override: str | None = None` on `execute_agent` and `execute_skill` (matching `AssistantThreeSpeedRouterService`), so `apps/api` can inject the real response from the user-configured AI model (`gemma4:12b` / Ollama / OpenAI / Anthropic) while respecting `AD-19` (`0` network imports in `orcia_core`).

### 2.2 Backend API & SDK Layer (`apps/api/`, `packages/api-client/`)
- In `apps/api/src/orcia_api/routers/agents_and_skills.py`:
  - In `execute_agent_endpoint` and `execute_skill_endpoint`, invoke `invoke_configured_llm_for_assistant_turn` (`assistant_llm_bridge.py`) with the Agent's instructions (and attached skills) or the Skill's instructions as `system_instructions_override`, and pass the result to `svc.execute_agent(..., llm_response_override=...)` / `svc.execute_skill(..., llm_response_override=...)`.
  - If the user clicks "Execute" in `My Agents` / `Skills` with an empty test input field, automatically pre-fill an operational test prompt on the UI side and accept a clean default value.

### 2.3 User Interface Layer (`packages/ui/` & `apps/web/`)
1. **Fix for A1 (`apps/web/src/features/catalog/index.tsx` & `packages/ui/src/components/AgentsAndSkillsManagerView.tsx`)**:
   - Allow clicking `Run agent` / `Test skill` even if the test input field is empty (auto-fill a default test input + `Enter` key submission), display a `⏳ Running with your AI model...` state, and surface any errors instead of `.catch(() => undefined)`.
   - Wire `RemoteServiceTestBenchAndMcpExposureView` in `CatalogFeaturePanel` with `onRunTestBench` (calling `client.runRemoteServiceTestBench` + updating `steps`, `discoveredCapabilities`, `canActivate`), `onActivateService` (activation confirmation banner), and `onToggleMcpExposure`.
2. **Fix for A2 (`apps/web/src/features/gates/index.tsx` & `PackBuilderProcessesStudioView.tsx` & `HelpArticleGeneratorAndValidatorView.tsx`)**:
   - Wire `onCreateBusinessPack` and `onPromoteAssetToPack` in `GatesFeaturePanel`: creates and activates the Business Pack in `usePlatformSetup().registerPack(...)`, updates impact simulations and certifications, and displays an immediate confirmation banner.
   - In `HelpArticleGeneratorAndValidatorView` and `GatesFeaturePanel`: enable the validate/attach button (`onGenerateAndAttach`) even from an initial state to launch deterministic validation (`client.validateHelpArticle`) and display the result (`passed: true`) + live attachment confirmation.
3. **Fix for A3 (`apps/web/src/features/workspaces/index.tsx` & `DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` & `CommandPaletteModal.tsx`)**:
   - In `DnaStarlarkCompilerAndGlossaryLifecycleView.tsx`: display the `Compile a business rule` button even when `mechanism === null` so the user can trigger compilation from the initial state.
   - In `WorkspacesFeaturePanel`: wire `onCompileFromNorm` (`client.compileDnaStarlark` + `mechanism` update), `onSignAndActivate`, `onPromoteInFlow` (`addOntologyConcept`), `onRejectCandidate`, `onRegisterWaiver`, and `onSelectItem` on `CommandPaletteModal`.
4. **Fix for A4 (`apps/web/src/features/inbox/index.tsx`, `AssistantGovernanceModalAndStudio.tsx`, `AssistantFoldersAndCollaborativeThreadView.tsx`)**:
   - In `AssistantFoldersAndCollaborativeThreadView.tsx`: add a `+ New folder` button in the header / `📁 Folders` tab allowing creation of a thematic folder from the initial state (`onCreateFolder`).
   - In `InboxFeaturePanel`: wire `onCreateFolder` (`client.createAssistantFolder`), `onSendCollaborativeMessage`, `onSaveDraft`, as well as `onSaveUserPreferences`, `onSaveWorkspaceSettings`, `onSaveStudioOverride`, and `onResetStudioOverride` on `AssistantGovernanceModalAndStudio` with an immediate confirmation banner.
5. **Fix for A5 (`apps/web/src/components/ShellContainer.tsx`)**:
   - Wire `onQueryChange` and `onTriggerSpeed2Now` on `TopHeaderSearchCommand` (`⌘K`) to call `client.searchFederated` and display `speed2Hits` semantic results (or immediate feedback).

### 2.4 How to Ensure This Never Happens Again (Double CI Barrier + `GEMINI.md` / `CLAUDE.md` Governance)
1. **Creation of an automated CI-blocking audit test suite (`apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`)**:
   - **Static AST/Source Test #1 (Zero `.catch(() => undefined)` on user actions)**: Scans all files in `apps/web/src/features/` and `apps/web/src/routes/` to forbid any `.catch(() => undefined)` on a user-triggered action.
   - **Static Test #2 (Zero `@orcia/ui` Primitive mounted without its action callbacks in `apps/web`)**: Verifies that every interactive primitive mounted in `apps/web` (`AssistantSpeedSelectorAndStreamView`, `AssistantGovernanceModalAndStudio`, `AssistantFoldersAndCollaborativeThreadView`, `AssistantCitationPillsAndArtifactCard`, `RemoteServiceTestBenchAndMcpExposureView`, `PackBuilderProcessesStudioView`, `HelpArticleGeneratorAndValidatorView`, `DnaStarlarkCompilerAndGlossaryLifecycleView`, `WorkspaceFiveTabsAndExternalRebaseView`, `TopHeaderSearchCommand`, `CommandPaletteModal`) receives its action handlers (`onSendTurn`, `onRunTestBench`, `onCreateBusinessPack`, `onGenerateAndAttach`, `onCompileFromNorm`, `onTriggerSpeed2Now`, `onSelectItem`, etc.).
   - **Dynamic Button-by-Button Interaction Test**: Mounts each screen in `apps/web`, clicks action buttons, and verifies that every click produces a visible DOM state change (never a silent click).
2. **Addition of Guardrail #5 in `GEMINI.md`**:
   - Record the rule **"Guardrail #5: Zero Dead Buttons, Zero Forgotten Optional Callbacks & Zero `.catch(() => undefined)` on User Actions"** in `GEMINI.md`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created / Modified Files

| File | Type | Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_manager.py` | Modified | Added `llm_response_override: str \| None = None` on `execute_agent` and `execute_skill` (pure `AD-19`, `0` external imports). |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | Added `system_instructions_override: str \| None = None` on `invoke_configured_llm_for_assistant_turn` to customize system instructions when executing an Agent or Skill. |
| `apps/api/src/orcia_api/routers/agents_and_skills.py` | Modified | Wired `invoke_configured_llm_for_assistant_turn` in `execute_agent_endpoint` and `execute_skill_endpoint`. |
| `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` | Modified | Auto-filled a default test instruction when the test field is empty upon clicking `Run` + submission via `Enter` key. |
| `packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` | Modified | Added `compile-starlark-btn` button in the empty state (`dna-starlark-empty-state`) when `onCompileFromNorm` is provided. |
| `packages/ui/src/primitives/HelpArticleGeneratorAndValidatorView.tsx` | Modified | Enabled `generate-and-attach-help-btn` whenever `onGenerateAndAttach` is provided. |
| `packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx` | Modified | Added `onCreateFolder` prop and quick form (`assistant-new-folder-title-input` + `assistant-create-folder-btn`) in the `FOLDERS` tab. |
| `apps/web/src/features/catalog/index.tsx` | Modified | Full wiring of `onRunTestBench`, `onActivateService`, `onToggleMcpExposure`, and removal of all 6 `.catch(() => undefined)` blocks in favor of `catalog-action-feedback-banner`. |
| `apps/web/src/features/gates/index.tsx` | Modified | Wired `onCreateBusinessPack`, `onPromoteAssetToPack`, and `onGenerateAndAttach` with `gates-action-feedback-banner` visual feedback. |
| `apps/web/src/features/workspaces/index.tsx` | Modified | Wired `onSelectItem`, `onRegisterWaiver`, `onCompileFromNorm`, `onSignAndActivate`, `onPromoteInFlow`, and `onRejectCandidate` with `workspaces-action-feedback-banner`. |
| `apps/web/src/features/inbox/index.tsx` | Modified | Wired `onSaveUserPreferences`, `onSaveWorkspaceSettings`, `onSaveStudioOverride`, `onResetStudioOverride`, `onCreateFolder`, `onSendCollaborativeMessage`, and `onSaveDraft` with `assistant-governance-feedback-banner`. |
| `apps/web/src/components/ShellContainer.tsx` | Modified | Wired `speed2Hits`, `speed2Loading`, `onQueryChange`, and `onTriggerSpeed2Now` on `TopHeaderSearchCommand` (`⌘K`). |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Created | **Permanent CI Guardrail (6 tests)**: static audit banning `.catch(() => undefined)`, static audit of `@orcia/ui` callback wiring, and dynamic click tests across all business panels. |
| `GEMINI.md` | Modified | Added **Guardrail #5** to the Tech Lead Protocol. |

### 3.2 Verification Gate Results (`AD-17` & `AD-19`)

- **Ruff Check & Format**: `.venv/bin/ruff check . && .venv/bin/ruff format --check .` $\rightarrow$ **0 errors (`529 files already formatted`)**.
- **Mypy Strict**: `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` $\rightarrow$ **0 errors (`Success: no issues found in 210 source files`)**.
- **Hexagonal Boundaries (`lint-imports`)**: `.venv/bin/lint-imports` $\rightarrow$ **5 contracts kept, 0 broken**.
- **Python Unit Tests (`pytest`)**: `.venv/bin/pytest tests/unit/test_agents_and_skills_router_and_service.py tests/unit/test_epic_10_story_10_2_three_speed_router.py` $\rightarrow$ **8 passed**.
- **TypeScript (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/api-client`: `8 passed`
  - `@orcia/ui`: `15 test files, 55 passed`
  - `@orcia/web`: `4 test files, 34 passed` (including the **6 new tests in `zero-dead-buttons-and-silent-catches-audit.test.tsx`**).

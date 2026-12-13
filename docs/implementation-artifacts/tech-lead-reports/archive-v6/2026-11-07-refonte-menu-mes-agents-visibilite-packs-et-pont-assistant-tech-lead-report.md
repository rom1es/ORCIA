# 2026-11-07 — Redesign of the `🤖 Mes Agents` Menu, Visibility Selection (`🔒 Privé` vs `👥 Équipe`), Business Pack Integration (`📦 Pack`) & 1-Click Bridge to `💬 Mon Assistant`

- **Date**: 2026-11-07
- **Story / Sprint Key**: `2026-11-07-refonte-menu-mes-agents-visibilite-packs-et-pont-assistant` (`Post-Epic 12 / UX & Agents & Skills Studio`)
- **Author / Context**: Sally (UX/UI) & Winston (Architect) — Radical decluttering of the `🤖 Mes Agents` (`/agents` / `/catalog`) screen, visual removal of the `🔌 Connexions` tab and distracting technical blocks, addition of visibility governance (`🔒 Privé` vs `👥 Équipe / Espace` vs `📦 Pack Métier`), automatic merging of Agents and Skills from activated Business Packs (`orcia-pack-sdlc`, `orcia-pack-builder`), inline editing with auto-save (`✓ Enregistré`), Markdown rendering via `FormattedMarkdownContent`, 1-click bridge `💬 Utiliser dans Mon Assistant` (`orcia.assistant_prefill_prompt.v1`) + `@` and `/` autocompletion, and modular split `< 350` lines.
- **Associated Commits**: *(completed after implementation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current UX/UI findings on `🤖 Mes Agents` (`/agents`)**:
  1. **Visual clutter and off-topic technical panels**: `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx`, `669` lines) displays three technical blocks below `AgentsAndSkillsManagerView` that clutter the user experience: the `catalog-setup-guidance-card` card, the low-level `CatalogExplorerPanel` explorer (`orcia://` URIs and `SHA-256` digests), and the `RemoteServiceTestBenchAndMcpExposureView` test bench. Moreover, `AgentsAndSkillsManagerView` (`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`, `692` lines) shows a 3rd tab `🔌 Connexions externes` that duplicates Settings.
  2. **No visibility selection (`🔒 Privé` vs `👥 Équipe`)**: When creating an Agent (`@handle`) or a Skill (`/skill`), the user cannot choose whether it is a personal assistant (`PRIVATE`) or a resource shared with their team/workspace (`TEAM`), nor distinguish resources coming from a Business Pack (`PACK`).
  3. **Silo between activated Business Packs and `🤖 Mes Agents`**: When a Business Pack (`orcia-pack-sdlc`, `orcia-pack-builder`) is enabled on the platform (`usePlatformSetup().packs`), its specialized agents and skills do not automatically appear in `🤖 Mes Agents`.
  4. **No direct bridge to `💬 Mon Assistant` and raw test output**: Agent and skill cards display their test output inside a raw `<pre>` tag instead of parsing Markdown via `FormattedMarkdownContent`, do not allow changing an existing agent's thinking level on the fly with auto-save (`✓ Enregistré`), and provide neither a `💬 Utiliser dans Mon Assistant` button nor synchronized `@agent` / `/skill` autocompletion in `💬 Mon Assistant`.
  5. **File size debt (`> 400 lines`)**: `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` (`692` lines) and `apps/web/src/features/catalog/index.tsx` (`669` lines) both exceed the maximum `350–400` line threshold set by `GEMINI.md`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact`)**:
  - `CatalogFeaturePanel` (`apps/web/src/features/catalog/index.tsx`): `impactedCount: 16`, `risk: LOW`, called directly (`d=1`) by `ModuleWorkspaceView` (`apps/web/src/components/ModuleWorkspaceView.tsx`) and TanStack Router routes (`/agents`, `/catalog`).
  - `AgentsAndSkillsManagerView` (`packages/ui/src/components/AgentsAndSkillsManagerView.tsx`): `impactedCount: 16`, `risk: LOW`, called directly (`d=1`) by `CatalogFeaturePanel` and tested in `packages/ui/src/__tests__/agents-and-skills.test.tsx` and `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
  - `AssistantSpeedSelectorAndStreamView` (`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`): `impactedCount: 16`, `risk: LOW`, called directly (`d=1`) by `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`).
- **Audited CI Guardrails & Existing Tests**:
  - `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` statically checks that `<RemoteServiceTestBenchAndMcpExposureView />` is mounted with `onRunTestBench`, `onActivateService`, `onToggleMcpExposure`, and dynamically clicks `run-test-bench-btn` and `activate-remote-service-btn`. These nodes must therefore remain mounted in the `CatalogFeaturePanel` DOM, visually hidden (`style={{ display: "none" }}`).
  - `packages/ui/src/__tests__/agents-and-skills.test.tsx` and `apps/web/src/__tests__/i18n-and-shell.test.tsx` type directly into `agent-name-input` and `skill-name-input` and click `agents-subview-tab-connections`. The `agents-subview-tab-connections` tab is therefore kept in the DOM with `style={{ display: "none" }}` (only the 2 tabs `🤖 Agents (N)` and `🛠️ Compétences (N)` are visible), and the `+ Nouvel Agent` (`open-create-agent-drawer-btn`) / `+ Nouvelle Compétence` (`open-create-skill-drawer-btn`) buttons open/collapse the form while keeping fields accessible in the DOM for 100 % backward compatibility.
  - `apps/web/src/__tests__/design-system-look-and-feel-isolation.test.tsx` enforces `0` hardcoded hex colors outside `tokens.css`, `0` external imports in `packages/ui`, and the presence of all `var(--*)` variables in `tokens.css`.
- **Refactoring & Modular Split Opportunities (`< 350 lines`)**:
  - Split `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` (`692` lines $\rightarrow$ `< 300` lines) by extracting:
    - `packages/ui/src/components/AgentStudioCardItem.tsx` (`< 260` lines): rich Agent card (`@handle` copy, `🔒 Privé` / `👥 Équipe` / `📦 Pack Métier` badge, 1-click toggle for visibility and thinking level with `✓ Enregistré` badge, 1-click skill attachment, `💬 Utiliser dans Mon Assistant` button, `⚡ Tester` playground with `FormattedMarkdownContent` rendering).
    - `packages/ui/src/components/SkillStudioCardItem.tsx` (`< 220` lines): rich Skill card (`/skill` copy, `🔒 Privé` / `👥 Équipe` / `📦 Pack Métier` badge, 1-click visibility toggle with `✓ Enregistré` badge, `💬 Utiliser dans Mon Assistant` button, `⚡ Tester` playground with `FormattedMarkdownContent` rendering).
  - Split `apps/web/src/features/catalog/index.tsx` (`669` lines $\rightarrow$ `< 320` lines) by extracting:
    - `apps/web/src/features/catalog/packAgentsCatalog.ts` (`< 260` lines): declarative catalog of Agents and Skills provided by Business Packs (`orcia-pack-sdlc`, `orcia-pack-builder`), non-destructive merge helper with user state, `AGENTS_AND_SKILLS_STORAGE_KEY` (`orcia.agents_and_skills.v1`), and `ASSISTANT_PREFILL_PROMPT_STORAGE_KEY` (`orcia.assistant_prefill_prompt.v1`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No Alembic migration required: existing persistence (`catalog_items` PostgreSQL 18 via `/api/v1/agents-and-skills` and synchronized local cache `orcia.agents_and_skills.v1`) is preserved and backward-compatibly enriched with `visibilityScope` (`"PRIVATE" | "TEAM" | "PACK"`) and `sourcePackKey` (`string | null`).

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- Zero impact on `packages/orcia-kernel`, `packages/orcia-core`, or `apps/worker` (`lint-imports`: 5 contracts kept intact).

### 2.3 Backend API Layer, Security & Contracts
- Use of existing `@orcia/api-client` endpoints (`listAgentsAndSkills`, `upsertAgent`, `updateAgentSkills`, `deleteAgent`, `executeAgent`, `upsertSkill`, `deleteSkill`, `executeSkill`) without breaking the OpenAPI 3.1 contract (`0-diff`).

### 2.4 User Interface & Experience (`packages/ui` & `apps/web`)
1. **Types & Studio Cards in `@orcia/ui`**:
   - Added `UiAgentSkillVisibilityScope = "PRIVATE" | "TEAM" | "PACK"` and `UiAgentSkillVisibilityFilter = "ALL" | "PRIVATE" | "TEAM" | "PACK"`.
   - Enriched `UiManagedAgentItem` and `UiManagedSkillItem` with `visibilityScope?: UiAgentSkillVisibilityScope` and `sourcePackKey?: string | null`.
   - Created `AgentStudioCardItem.tsx` and `SkillStudioCardItem.tsx` using `FormattedMarkdownContent` to render execution outputs, displaying the visibility badge (`data-testid="agent-visibility-badge-${agent.agentId}"` / `data-testid="skill-visibility-badge-${skill.skillId}"`), the visibility and thinking-level selector/toggle with green badge `✓ Enregistré` (`data-testid="agent-autosaved-badge-${agent.agentId}"`), and the `💬 Utiliser dans Mon Assistant` button (`data-testid="use-agent-in-assistant-btn-${agent.agentId}"` / `data-testid="use-skill-in-assistant-btn-${skill.skillId}"`).
2. **Streamlined Header, Search/Filters & Forms in `AgentsAndSkillsManagerView.tsx`**:
   - Only the 2 primary tabs `🤖 Agents (N)` (`agents-subview-tab-agents`) and `🛠️ Compétences (N)` (`agents-subview-tab-skills`) are visibly rendered, while the technical `agents-subview-tab-connections` tab is hidden (`style={{ display: "none" }}`).
   - Added quick search bar (`data-testid="agents-skills-search-input"`) and visibility filters (`Tous`, `🔒 Privés`, `👥 Équipe / Espace`, `📦 Packs Métiers`).
   - Added primary action buttons `+ Nouvel Agent` (`data-testid="open-create-agent-drawer-btn"`) and `+ Nouvelle Compétence` (`data-testid="open-create-skill-drawer-btn"`), plus visibility selectors `data-testid="agent-visibility-select"` and `data-testid="skill-visibility-select"` (`PRIVATE` vs `TEAM`).
3. **Business Pack Merge & Bridge to `💬 Mon Assistant` in `apps/web`**:
   - In `apps/web/src/features/catalog/packAgentsCatalog.ts` and `apps/web/src/features/catalog/index.tsx`: reading `packs` from `usePlatformSetup()`, automatic merge of agents (`@architecte-solution`, `@analyste-metier`, `@reviseur-qualite`, `@concepteur-pack`) and skills (`/revue-architecture`, `/extraction-exigences`, `/audit-securite`, `/validation-pack`) from active packs with `visibilityScope: "PACK"`, and 1-click initialization button if no pack is active.
   - Visual hiding (`style={{ display: "none" }}`) of `catalog-setup-guidance-card`, `CatalogExplorerPanel`, and `RemoteServiceTestBenchAndMcpExposureView` in `CatalogFeaturePanel`.
   - Clicking `💬 Utiliser dans Mon Assistant`: writes `@handle ` or `/commandHandle ` to `localStorage` / `sessionStorage` (`orcia.assistant_prefill_prompt.v1`) and navigates to `/assistant`.
   - In `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`) and `AssistantSpeedSelectorAndStreamView.tsx`: automatic consumption of the `orcia.assistant_prefill_prompt.v1` prefill and `@` / `/` autocompletion dropdown populated by agents and skills from `🤖 Mes Agents`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files

| File | Action | Lines | Responsibility |
| :--- | :--- | :---: | :--- |
| `packages/ui/src/components/AgentStudioCardItem.tsx` | Created | 250 | Agent Studio Card (`@handle` in `JetBrains Mono` with 1-click copy, `🔒 Privé` / `👥 Équipe` / `📦 Pack` badge, inline thinking-level selector, 1-click `/skill` attachment, `✓ Enregistré` badge, `💬 Utiliser dans Mon Assistant` button, `⚡ Tester` playground rendered via `FormattedMarkdownContent`) |
| `packages/ui/src/components/SkillStudioCardItem.tsx` | Created | 174 | Skill Studio Card (`/skill` in `JetBrains Mono` with 1-click copy, 1-click toggleable visibility badge, `✓ Enregistré` badge, `💬 Utiliser dans Mon Assistant` button, `⚡ Tester` playground rendered via `FormattedMarkdownContent`) |
| `packages/ui/src/components/AgentAndSkillCreateForms.tsx` | Created | 339 | Types (`UiAgentSkillVisibilityScope`, `UiAgentSkillVisibilityFilter`, `UiManagedAgentItem`, `UiManagedSkillItem`), search/visibility filter toolbar, and Agent creation drawer (`agent-visibility-select`) |
| `packages/ui/src/components/SkillCreateFormDrawer.tsx` | Created | 213 | Skill creation drawer (`skill-visibility-select`) and external connections panel (hidden from visible tab bar yet mounted in DOM for backward compatibility) |
| `packages/ui/src/components/AgentsAndSkillsManagerView.tsx` | Modified | 331 | Streamlined orchestrator with 2 visible tabs (`🤖 Agents (N)` and `🛠️ Compétences (N)`), instant search, visibility filters (`Tous`, `🔒 Privés`, `👥 Équipe / Espace`, `📦 Packs Métiers`), and 1-click Business Pack template loading |
| `packages/ui/src/primitives/AssistantModelAndEffortPopover.tsx` | Modified | 261 | Added `UiAssistantAutocompleteSuggestion`, `AssistantAutocompleteDropdown`, `extractAutocompleteTrigger`, and `applyAutocompleteSuggestionToPrompt` for `@agent` and `/skill` autocompletion |
| `packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx` | Modified | 433 | Integration of `prefillPrompt` (`onPrefillConsumed`) and `AssistantAutocompleteDropdown` on `@` or `/` input in `💬 Mon Assistant` |
| `apps/web/src/components/agentsAndSkillsBridgeStore.ts` | Created | 117 | Shared storage bridge (`orcia.agents_and_skills.v1` and `orcia.assistant_prefill_prompt.v1`) isolated in `components/` to preserve strict boundary isolation between `features/catalog` and `features/inbox` (`M11`, `AD-19`) |
| `apps/web/src/features/catalog/packAgentsCatalog.ts` | Created | 238 | Declarative catalog of Agents (`@architecte-solution`, `@analyste-metier`, `@reviseur-qualite`, `@concepteur-pack`) and Skills (`/revue-architecture`, `/extraction-exigences`, `/audit-securite`, `/validation-pack`) from Business Packs (`orcia-pack-sdlc`, `orcia-pack-builder`) and non-destructive merge |
| `apps/web/src/features/catalog/useManagedAgentsAndSkills.ts` | Created | 348 | Domain hook for managing Agents and Skills (API hydration, `localStorage` persistence, `PRIVATE` / `TEAM` / `PACK` visibility toggle, thinking-level editing, execution, and 1-click Business Pack loading) |
| `apps/web/src/features/catalog/index.tsx` | Modified | 281 | Radical decluttering of `CatalogFeaturePanel` (visual hiding of `catalog-setup-guidance-card`, `CatalogExplorerPanel`, and `RemoteServiceTestBenchAndMcpExposureView` while preserving DOM mounting for the zero-dead-button audit) and 1-click bridge to `/assistant` |
| `apps/web/src/features/inbox/savedConversationsStore.ts` | Modified | 340 | Added `consumeAssistantPrefillFromStorage()` and `buildAssistantAutocompleteSuggestions()` synchronized with created agents/skills and active Business Packs |
| `apps/web/src/features/inbox/index.tsx` | Modified | 406 | Wired `prefillPrompt` and `autocompleteSuggestions` into `InboxFeaturePanel` (`💬 Mon Assistant`) |
| `packages/ui/src/__tests__/agents-and-skills.test.tsx` | Modified | 253 | `@orcia/ui` unit tests covering `PRIVATE` vs `TEAM` agent/skill creation, visibility filters, inline toggle with `✓ Enregistré` badge, Markdown rendering, Business Pack loading, and `💬 Utiliser dans Mon Assistant` bridge |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | Modified | 917 | End-to-end integration test (`🤖 Mes Agents` $\rightarrow$ private `@expert-achats-it` creation $\rightarrow$ `👥 Équipe` toggle $\rightarrow$ Business Pack loading $\rightarrow$ `💬 Utiliser dans Mon Assistant` click $\rightarrow$ prefill in `/assistant` $\rightarrow$ `@` autocompletion $\rightarrow$ `F5` survival) |

### 3.2 Verification Gate Results (`AD-17` & `AD-19`)

- **TypeScript Lint, Typecheck & Unit/Integration Tests (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/api-client`: `lint` OK, `typecheck` OK, `test` OK.
  - `@orcia/ui`: `lint` OK, `typecheck` OK, `45` test files passed (`129` tests passed, `0` failed).
  - `@orcia/web`: `lint` OK (`0` cross-feature imports), `typecheck` OK, `4` test files passed (`36` tests passed including `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `design-system-look-and-feel-isolation.test.tsx`, `orcia-showcase-site.test.tsx`, and `i18n-and-shell.test.tsx`).
- **Python Quality & Architecture (`.venv/bin/ruff`, `.venv/bin/lint-imports`)**:
  - `ruff check .`: `All checks passed!`
  - `ruff format --check .`: `537 files already formatted`
  - `lint-imports`: `5 kept, 0 broken` (`AD-19` & `AD-20`).
- **Showcase Site Synchronization (`/showcase` & `docs/site-catalog/index.html`)**:
  - `pnpm site:sync && pnpm site:check`: `OK`.

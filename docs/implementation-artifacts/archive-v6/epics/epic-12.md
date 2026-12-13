## Epic 12: End-to-End Integration of the SPA Portal (`apps/web`) — Switchover to Direction C 4-Zone Shell (8 Fixed Entries), Streamlined Cockpit, `Mon Assistant` (Epic 10), 5-Tab `Mes Espaces` & `orcia-pack-builder` Studio (Epic 11)

Execute the complete visual and functional switchover of the `apps/web` SPA to the **Epics 9, 10, and 11** redesign crafted by **Sally (`bmad-agent-ux-designer`)** and **Winston (`bmad-agent-architect`)**: replace the old 3-zone `<AppShell />` (and its permanent right dock + mobile bottom bar) with the **Direction C 4-Zone Shell (`FourZoneDirectionCShell`)** featuring its **8 fixed entries** (`1. Cockpit`, `2. Mon Assistant`, `3. Mes Espaces`, `4. Mes Agents`, `5. Mes Processus`, `6. Centre de Contrôle`, `7. Paramètres`, `8. Aide`), unify CSS semantic tokens and utility classes in `@orcia/ui/styles/tokens.css`, streamline the Cockpit (`StreamlinedCockpitView` + `ProgressiveDay0AccostageBanner` without old redundant blocks), and mount inside `apps/web` the full **`Mon Assistant` (Epic 10)** and **5-sub-tab `Mes Espaces` / DNA Starlark Chain / MCP Test Bench `🔌` / `orcia-pack-builder` Studio (Epic 11)** screens.

### Story 12.1: Switchover of `apps/web` to Direction C 4-Zone Shell (`FourZoneDirectionCShell`), 8-Entry Fixed Navigation, CSS Unification (`tokens.css`) & Streamlined Cockpit (Epic 9)

As an ORCIA User (Contributor, Team Lead, Architect, or Administrator),
I want the `apps/web` portal to boot directly into the new **Direction C 4-Zone Shell** (`FourZoneDirectionCShell`) with the `52px` top bar (Space selector, `⌘K` global search `TopHeaderSearchCommand`, `❓` button, and Avatar menu `UserAccountDropdownAndSettingsModal`), the 8-fixed-entry left rail, the `❓` contextual help column (`340px` `ContextualHelpColumnAndCenter`), and the **streamlined Cockpit** (`StreamlinedCockpitView` + `ProgressiveDay0AccostageBanner`), without the old right dock, old redundant blocks, or any unstyled HTML button,
So that the real visual experience at UI launch matches 100% of the Direction C redesign and the 11 fundamental UX/UI rules (`DESIGN.md`, `EXPERIENCE.md`, `UX-DR1`, `AD-19`).

**Acceptance Criteria:**

**Given** `packages/ui/src/styles/tokens.css`, `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/router.tsx`, and `apps/web/src/features/cockpit/index.tsx`
**When** the user starts and opens `apps/web` on `/cockpit` or navigates across the left rail entries
**Then**:
1. `packages/ui/src/styles/tokens.css` defines all Direction C semantic token aliases (`--color-surface-elevated`, `--color-surface-base`, `--color-surface-muted`, `--color-border-subtle`, `--color-text-primary`, `--color-text-secondary`, `--color-accent-primary`, `--color-status-success`, `--color-status-warning`, `--color-status-danger`) and layout utility classes used by the primitives of Epics 9, 10, and 11 (with zero hex colors outside `tokens.css`);
2. `ShellContainer.tsx` mounts **`FourZoneDirectionCShell`** in place of the old `AppShell` (removing the fixed right dock *"Assistant Agent & Permission Broker"* and the old `Inbox | Arbitration/Chat | Briefing` bottom bar), integrates in the `52px` Header the `⌘K` search (`TopHeaderSearchCommand`) and Account/Settings menu (`UserAccountDropdownAndSettingsModal`), and populates the `❓` column (`340px`) with `ContextualHelpColumnAndCenter`;
3. The left rail exposes the **8 fixed entries** (`Cockpit` `/cockpit`, `Mon Assistant` `/assistant`, `Mes Espaces` `/workspaces`, `Mes Agents` `/agents`, `Mes Processus` `/processes`, `Centre de Contrôle` `/control-center`, `Paramètres` `/settings`, `Aide` `/help`) and the Cockpit (`CockpitFeaturePanel`) renders only the progressive onboarding banner **`ProgressiveDay0AccostageBanner`** and the **`StreamlinedCockpitView`** stream (removing the old `ScopedPromptBox` and duplicate `PlatformOnboardingChecklistCard`)
**And** `pnpm turbo run lint typecheck test` passes with `0` errors.

### Story 12.2: Mounting the Dedicated All-in-One `Mon Assistant` (`/assistant`) Screen in `apps/web` (Epic 10: Collaborative Folders, 3-Speed Selector, `[S1]`/`[G1]`/`[O1]` Citations & 4-Level Governance)

As a Business User, Product Manager, or Tech Lead (`Hélène UJ-1`, `Yanis UJ-3`, `Marc UJ-5`),
I want to access from the **`2. 💬 Mon Assistant`** entry in the left rail (or from the Cockpit shortcut) the full `Mon Assistant` screen combining my thematic folders and collaborative threads, the 3-speed selector (`⚡ Fast`, `🧠 Reasoning`, `🔬 Deep Research`), deterministic citation pills `[S1]` / `[G1]` / `[O1]`, the `📄 Open in Studio` artifact card, and the `⚙️ Governance & Instructions (4 levels)` modal (Mode A Forms & Mode B Studio),
So that I can concretely use in the browser all conversational and collaborative capabilities delivered in Epic 10 (`Principles B, H, K`, `AD-6`, `AD-15`, `AD-19`).

**Acceptance Criteria:**

**Given** the `/assistant` route and the `apps/web/src/features/inbox/index.tsx` feature module (or dedicated `Mon Assistant` view)
**When** the user clicks **`💬 Mon Assistant`** in the left rail or on the Cockpit quick-access card
**Then**:
1. The screen interactively mounts and orchestrates the 4 `@orcia/ui` blocks from Epic 10:
   - **`AssistantFoldersAndCollaborativeThreadView`** (thematic folders sidebar, `🔒 Private` / `👁️ Read-Only` / `✍️ Co-Contribution` visibility, full-text history search);
   - **`AssistantSpeedSelectorAndStreamView`** (3-speed selector `⚡ Fast`, `🧠 Reasoning`, `🔬 Deep Research`, `TTFT < 1.2 s` indicator, and real-time progress);
   - **`AssistantCitationPillsAndArtifactCard`** (interactive `[S1]` Sources, `[G1]` Glossary & Norms, `[O1]` MCP Tools pills, evidence drawer, and long artifact card);
   - **`AssistantGovernanceModalAndStudio`** (opening the `⚙️ Customize & Govern` modal with Mode A 4-Level Forms $\leftrightarrow$ Mode B DAG Studio toggle);
2. All labels come from `fr.ts` / `en.ts` dictionaries (`100 %` bilingual parity)
**And** `pnpm turbo run lint typecheck test` passes with `0` errors.

### Story 12.3: Mounting in `apps/web` of 5-Sub-Tab `Mes Espaces` (`/workspaces`), DNA Chain & Starlark Glossary, MCP/A2A Test Bench `🔌` (`/agents`, `/settings`) & `orcia-pack-builder` Studio (`/processes`, `/help`) (Epic 11)

As a Space Lead, Business Steward, Pack Designer, or Administrator (`Marc UJ-5`, `Hélène UJ-1`, `Antoine UJ-2`, `Karim UJ-9`),
I want to find and operate directly in the **`3. 📦 Mes Espaces`**, **`4. 🤖 Mes Agents`**, **`5. 🔗 Mes Processus`**, **`7. ⚙️ Paramètres`**, and **`8. ❓ Aide`** screens of `apps/web` the 5 Space sub-tabs (`Overview`, `Documents & Sources`, `Deliverables & Artifacts`, `Glossary & Business Rules`, `Members & Team`), the `Text-to-Starlark` compiler & Glossary `✨ To Validate` queue, the 4-step Hot Test Bench (`🔌`) + governed MCP exposure, as well as the `orcia-pack-builder` System Studio (Processes 1 to 5 and `validate_help_article` validator),
So that all business governance, MCP security, and Pack extensibility features of Epic 11 are fully operational in the web UI (`Principles D.4, I, J, L, M`, `AD-7`, `AD-9`, `AD-19`, `AD-20`).

**Acceptance Criteria:**

**Given** the `/workspaces`, `/agents`, `/processes`, `/control-center`, `/settings`, and `/help` routes in `apps/web`
**When** the user navigates to these screens from the 8-entry left rail
**Then**:
1. **`📦 Mes Espaces` (`/workspaces`)** mounts **`WorkspaceFiveTabsAndExternalRebaseView`** (interactive navigation across the 5 sub-tabs, `📚 REFERENCE` / `🛠️ ACTIVE` source qualification, `Lock V1` exception waivers, and `🔒 HUMAN_AMENDED_EXTERNAL` `Lock V2` status) as well as **`DnaStarlarkCompilerAndGlossaryLifecycleView`** in the `Glossary & Business Rules` tab (`🛡️ DIRECTIVE ➔ 📏 NORME ➔ ⚙️ MÉCANISME` causal breadcrumb, `< 2 ms` Starlark compilation, and *In-Flow* promotion `Lock V4`);
2. **`🤖 Mes Agents` (`/agents`) & `⚙️ Paramètres` (`/settings`)** mount **`RemoteServiceTestBenchAndMcpExposureView`** allowing visual execution of the 4 steps of the Hot Test Bench (`🔌`) and enabling governed MCP exposure (`/api/v1/mcp`);
3. **`🔗 Mes Processus` (`/processes`) & `❓ Aide` (`/help`)** mount **`PackBuilderProcessesStudioView`** (`orcia-pack-builder` Processes 1 to 4 with mandatory Violet Human Anchor, *What-If* simulation, and Starlark certification) as well as **`HelpArticleGeneratorAndValidatorView`** (Process 5 `generate-and-attach-help` & `< 5 s` `validate_help_article` Gate) and the full Help Center;
4. Architectural isolation (`check-feature-boundaries.mjs`, `ui-isolation.test.ts`, `fr`/`en` i18n parity) and all `packages/ui` and `apps/web` Vitest suites pass at `100 %`.

### Story 12.4: "Zero Fake Data" UX Cleanup, First-Boot Platform Admin Creation Modal, Disabling Unconfigured Features, Sidebar Cleanup & NFR Label Purge

As a Platform Administrator or ORCIA User (`Karim UJ-9`, `Hélène UJ-1`, `Yanis UJ-3`),
I want the application to start on 1st boot with the Platform Administrator account creation modal, begin from a 100% blank UI with zero fake data (`0` `PAY-142` folder, `0` `PSD2` source, `0` pre-filled Starlark rule, `0` fake `Administrator / Tech Lead` profile), disable (`disabled`) all navigation entries and features not yet accessible due to insufficient configuration, remove the redundant language toggle from `TopHeaderBar`, remove the `Active Business Pack` selector and redundant shortcuts from the bottom of the left Sidebar, replace "Business Hat" with the "Role" selector using human-friendly labels, and purge all NFR and technical plumbing texts (`< 500ms`, `0 ms`, `< 2 ms`, `340px`, `Layer 5`, `AD-*`, `UX-DR*`),
So that the UI fully upholds the 11 fundamental UX/UI rules (`EXPERIENCE.md`, `DESIGN.md` — User-centered, Hick's Law / Minimalism, and the "start from an empty interface" credo).

**Acceptance Criteria:**

**Given** first boot of the platform (`0` initialized administrator accounts) in `apps/web`
**When** the application renders in the browser
**Then**:
1. **First-boot modal (`first-boot-admin-setup-modal`)**: the screen prominently displays the dedicated **Platform Administrator** account creation modal (Full name, Email address, Password, bootstrap token if required) with zero pre-filled fake identity; once submitted, the active identity shows the entered name and the **`Platform Administrator`** role (and never `Administrator / Tech Lead`);
2. **"Start from an empty interface" credo (`0` fake data)**: all screens (`Cockpit`, `Mon Assistant`, `Mes Espaces`, `Mes Agents`, `Mes Processus`, `FinOps`, `Configuration`, `Aide`) start with `0` fake folders (`PAY-142` / `ADR-019` removed), `0` pre-filled messages or excerpts, `0` fake sources or waivers, `0` fake Starlark mechanisms or glossary candidates, and `0` fake MCP services;
3. **Disabling (`disabled`) features unavailable due to missing configuration**: in the 8-entry Sidebar (`FourZoneDirectionCShell`) and central views, every feature whose configuration prerequisites are unmet (e.g., `Mon Assistant` and `Mes Agents` while no AI model is configured; `Mes Processus` and `FinOps` while no Space or AI model is configured) is visually disabled (`disabled`, `aria-disabled="true"`) with an explicit tooltip stating the required setup;
4. **Cleanup of `TopHeaderBar`, Sidebar footer, and User Menu**:
   - The redundant language toggle (`shell-locale-toggle`) is removed from `TopHeaderBar` (the language selector lives in the user menu on the right);
   - The `Active Business Pack` selector and redundant shortcuts (`sidebarModuleShortcuts`) are removed from the bottom of the left Sidebar;
   - In the user menu on the right (`UserAccountDropdownAndSettingsModal`), the selector is kept and renamed **"Role"** (`Rôle` in French) with readable business labels (*Platform Administrator*, *Product Manager / Business*, *Architect*, *Tech Lead / Developer*, *Security & Compliance*);
5. **Complete purge of NFR texts and internal jargon**: all mentions of NFR latencies (`< 500ms`, `0 ms`, `< 30 ms`, `< 50 ms`, `< 2 ms`, `< 5 s`, `< 100 ms`, `< 1.2 s`, `< 10 ms`, `< 15 s`), pixel dimensions (`340px`, `420px`, `280px`, `720px × max 600px`), and internal references (`Couche 5`, `Mode A — 3 onglets`, `AD-*`, `UX-DR*`, `LOCK TABLE users`, `POST /api/v1/auth/logout → /login`) are removed from the `fr.ts`, `en.ts`, and `epic5..11_labels.ts` dictionaries
**And** `100 %` `fr`/`en` bilingual parity, `@orcia/ui` isolation, and `pnpm turbo run lint typecheck test` pass with `0` errors.

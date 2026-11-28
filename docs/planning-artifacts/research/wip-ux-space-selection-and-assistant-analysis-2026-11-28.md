# WIP Analysis — Space Selection, Workspace Creation & Assistant UX

- **Status**: `WIP — Consolidated Discovery & Analysis`
- **Date**: `2026-11-28`
- **Branch**: `wip/ux-space-selection-and-assistant-analysis` (from `622096c`)
- **Perspectives**: `Sally (UX)` & `Winston (Architecture)`
- **Context**: Consolidated findings from 5 interactive UI/UX and architecture review exchanges.

---

## Findings Summary

| ID | Area | Kind | Severity | Track |
| :--- | :--- | :--- | :--- | :--- |
| `WIP-UX-01` | Sidebar `Espace actif` (`Tous mes espaces`) | UX Redesign | High | Track C |
| `WIP-UX-02` | Workspace creation: Lifecycle phase (`Construction` / `Exploitation` / `Évolution`) | Dead Field | Medium | Track C |
| `WIP-UX-03` | Workspace creation: Visibility (`Standard` / `Privé` / `Confidentiel`) & member gap | UX Redesign + Privacy Leak | High | Track C / A |
| `WIP-UX-04` | Workspace creation modal: `"Supervision Organisation : Plateforme Globale ORCIA"` badge | UX Artifact / Clutter | Low | Track A |
| `WIP-UX-05` | `Mon Assistant`: `Folder not found: <uuid>` error on first message | Bug | High (P1) | Track A |
| `WIP-UX-06` | `Mon Assistant`: `Dialogue direct & glossaire actifs · Recherche documentaire inactive` | UX Copy | Medium | Track B |
| `WIP-UX-07` | `Mon Assistant`: `Le modèle IA actif ne prend pas en charge les outils de l'espace` + `Rapide` lock | Capability Detection + UX Copy | High | Track B |
| `WIP-UX-08` | `Mon Assistant`: `+ Nouvelle conversation` click does nothing / stuck draft bubble | Bug | High (P1) | Track A |
| `WIP-UX-09` | `Mon Assistant`: All 3 tabs keep rendering full Conversation canvas | Bug / UX Layout | High | Track A / C |

---

## 1. `WIP-UX-01` — Sidebar `Espace actif` (`Tous mes espaces`) Selector

### Design Intent vs. Runtime Wiring
- **Intent**: `AD-14` (`adr/AD-14-decouplage-arbre-d-equipes-espace-solution.md`), `DESIGN.md`, and `EXPERIENCE.md` specify a single grouped Active Space switcher (`Personnel` + `Équipe / BU`) in Zone 1 so multi-project users switch context once across screens.
- **Implementation**:
  - `apps/web/src/components/useShellContainerState.ts#L10-L138`: stores `activeScopeId` (defaults to `"scope-global"`) in `localStorage` (`orcia.shell.active_scope_id.v1`).
  - `apps/web/src/components/shellNavigationContext.ts#L4-L29` & `ShellContainer.tsx#L77-L184`: exposes `activeScopeId` / `setActiveScopeId`.
  - `packages/ui/src/primitives/FourZoneSidebarRail.tsx#L127-L164`: renders `sidebar-workspace-selector` at the top of the expanded sidebar.
  - `packages/api-client/src/helpers.ts#L73-L99`: sends no global workspace header; each screen passes IDs per endpoint.

### Consumer Coverage Across `apps/web`
- **High**: `Mon Assistant` (`apps/web/src/features/inbox/useInboxPanelController.ts#L26-L197`), `Mes Espaces` (`apps/web/src/features/workspaces/index.tsx#L31-L180`).
- **Medium**: `Cockpit` (`apps/web/src/features/cockpit/index.tsx#L54-L136`), `Gates` (`apps/web/src/features/gates/index.tsx#L19-L66`), `FinOps` (`apps/web/src/features/finops/useFinopsDashboardController.ts#L33-L217`), SSE & notifications (`useShellAutonomousSupervision.ts#L15-L83`).
- **Partial / Minimal**:
  - `Mes Processus` (`apps/web/src/features/processes/ProcessesHubPage.tsx#L43-L77`): scopes pending runs and run launch `workspace_id`, but **does not filter** `listWorkflowsV2()` catalog or `CreateProcessFormDialog`.
  - `Mes Agents` (`apps/web/src/features/catalog/index.tsx#L57-L148`): **does not filter** `listAgentsAndSkills()` at all; only feeds test bench / sandbox / source inspector.
- **Ignored**: `Mon Organisation`, `Administration`, `Wizards`, `Profil`, `Aide`, and Process VSM.

### Three UX & Architecture Defects
1. **Misleading on global views**: Displaying `Espace actif` above `Mes Agents`, `Mes Processus`, `Mon Organisation`, or `Aide` implies filtering where none happens.
2. **Silent fallback on `Tous mes espaces`**: No action is gated when `"scope-global"` is active. Pages needing a concrete `workspaceId` call `resolveEffectiveWorkspaceId` (`apps/web/src/components/shellUnifiedScope.ts#L17-L43`), which silently targets the user's `PRIVATE_USER` space (or `workspaces[0]`).
3. **Duplicated local selectors**: `Cockpit` (`cockpit-select-workspace`), `FinOps` (`WORKSPACE | TEAM | GLOBAL` pills), `Activity`, and `Ontology` render separate in-page scope pickers.

### Open Redesign Questions
- Should `Espace actif` move out of the global sidebar into contextual screens (`Mon Assistant`, `Mes Espaces`, run launch), or stay global while clearly graying out / scoping views and removing silent `PRIVATE_USER` fallbacks?

---

## 2. `WIP-UX-02` & `WIP-UX-03` — Workspace Creation Modal: Lifecycle & Visibility

### `WIP-UX-02` — Lifecycle Phase (`Construction` / `Exploitation` / `Évolution`)
- **Wiring**: `CreateWorkspaceCard.tsx#L48-L218` (`workspace-phase-select`, default `"BUILD"`) persists `"BUILD" | "RUN" | "MIGRATION"` into `workspaces.settings_jsonb->>'lifecycle_phase'` (`sql_workspaces.py#L133`).
- **Behavioral effect**: **Zero** across workflows, agents, assistant, RAG, gates, RBAC, FinOps, and workers.
- **Display & edit gaps**: `WorkspaceFiveTabsAndExternalRebaseView.tsx#L130` destructures `lifecyclePhaseLabel` and never renders it; `updateWorkspacePhase` has no UI caller (`WorkspaceMembersAndSettingsTab.tsx` only exposes visibility).
- **Legacy origin**: `epic-05.md#L45` (Story 5.2) planned `<ProductLifecycleCard />` workflow suggestions, implemented only in `ControlCenterOverviewService` (`packages/orcia-core/src/orcia_core/orchestration/control_center.py#L50-L54`) against an in-memory dict with 3 hardcoded UUIDs (disconnected from PG18) and unmounted in `apps/web`.

### `WIP-UX-03` — Visibility (`Collectif d'équipe` / `Privé` / `Confidentiel`) & Privacy Leak
- **RBAC behavior** (`packages/orcia-core/src/orcia_core/permissions/evaluator.py#L156-L246`):
  - `STANDARD`: owner team members/leads (`DIRECT_TEAM`), parent roll-up (`READ_ONLY_OBSERVER`), and all `PLATFORM_ADMIN`s.
  - `PRIVATE_USER` (*Privé personnel*): creator only (`personal_owner_user_id`), permanently locked against switching to `STANDARD` (`403 ERR_PRIVATE_WORKSPACE_VISIBILITY_LOCKED`).
  - `CONFIDENTIAL_RESTRICTED` (*Confidentiel isolé*): explicit `workspace_memberships` only; hidden from team non-members, parent leads, and non-member `PLATFORM_ADMIN`s; mutable back to `STANDARD`.
- **Contradictions & missing features**:
  1. `PRIVATE_USER` was designed in `AD-16` & `epic-25.md#L7-L22` as a **single auto-provisioned personal space per user**, not a manual creation mode allowing unlimited locked spaces.
  2. `CONFIDENTIAL_RESTRICTED` inserts only the creator (`_sql_workspaces_sync.py#L96`), and there is **no API or UI to invite members** (`WorkspaceMembersAndSettingsTab.tsx#L50-L63` shows the OrgUnit roster; tracked under `ACTION_ITEM-28.1` item 4). Today `Confidentiel` is effectively single-user too.
  3. **FinOps label contradiction**: Label reads `"Privé personnel (Facturé à l'équipe)"`, yet `evaluator.py#L260-L265` and `_finops_scope_guards.py#L96-L122` exclude other users' `PRIVATE_USER` spaces from Team/BU/Global FinOps rollups.
  4. **Privacy leak (`WIP-UX-03d`)**: `GET /api/v1/org-units` (`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_org_units_queries.py#L108-L119`) aggregates `COUNT(*)` and `{id, slug, name}` across all `workspaces GROUP BY owner_org_unit_id` without filtering `PRIVATE_USER` or `CONFIDENTIAL_RESTRICTED`, leaking workspace names/slugs into `attached_workspaces` on `/organization`.

---

## 3. `WIP-UX-04` — Modal Badge `"Supervision Organisation : Plateforme Globale ORCIA"`

- **Origin**: `apps/web/src/features/workspaces/index.tsx#L60-L70` + `CreateWorkspaceCard.tsx#L95-L108` (`data-testid="workspace-active-scope-banner"`).
- **Behavior**: Purely a display echo of the sidebar `activeScopeId` (falls back to `orgSupervisionLabel` + `resolveGlobalScopeLabel` when `"scope-global"` / `Tous mes espaces` is active).
- **Defect**: Leftover from when `CreateWorkspaceCard` was an inline top-of-page card before wrapping in `<OrciaDialog>` (which also duplicates the `"Créer un Nouvel Espace de Travail"` heading). It does not pre-select `"Équipe de facturation"` and is not sent to the API.

---

## 4. `WIP-UX-05`, `WIP-UX-06`, `WIP-UX-07` — `Mon Assistant` Error & Composer Notices

### `WIP-UX-05` — Bug (P1): `Folder not found: <uuid>`
- **Backend**: `create_thread_sql` (`packages/orcia-core/src/orcia_core/orchestration/_internal/_sql_assistant_folders_mutations.py#L31-L52`) checks `folder_id = :fid AND workspace_id = :ws` and returns `404` `"Folder not found: <uuid>"` on mismatch.
- **Frontend root cause**:
  - `assistantFoldersAndPrefsStore.ts#L8-L15` persists `orcia.assistant_active_folder_id.v1` globally (not keyed per `workspaceId`).
  - `useInboxPanelController.ts#L55-L57, L112-L113` never resets `activeFolderId` when `activeWorkspaceId` changes or when the folder is absent from `foldersController.folders`.
  - When `activeFolder === null`, the UI hides the active folder badge (`AssistantStickyFooterBadges.tsx#L26`), so no folder appears selected — yet `useInboxPanelController.ts#L175-L176` calls `threads.ensureThreadForTurn(promptSeed, activeFolderId || null)` with the raw stale `activeFolderId` instead of `activeFolder?.folderId ?? null`.
  - Secondary race: `useServerAssistantFolders.ts#L84, L96-L128` keeps global cached `folders` until `listAssistantFolders(workspaceId)` resolves.
- **UX impact**: Untranslated English backend error with raw UUID and no UI way to clear the phantom folder.

### `WIP-UX-06` — Info Pill: `Dialogue direct & glossaire actifs · Recherche documentaire inactive`
- **Trigger**: `useActiveEmbeddingModelStatus.ts#L17-L54` queries `GET /api/v1/settings/ai-models/mappings?is_active=true` and checks for at least one active, non-draining `GLOBAL` model with `usage === "embedding"`. Rendered by `AssistantNoEmbeddingBanner.tsx#L13-L57`.
- **UX issue**: Leads with internal feature names (*dialogue direct & glossaire*) instead of clearly stating *why* (`no embedding model active`) and *what is impacted* (`document/RAG search is unavailable`).

### `WIP-UX-07` — Warning Pill: `Le modèle IA actif ne prend pas en charge les outils de l'espace` + `Rapide` Lock
- **Trigger**: `useInboxPanelController.ts#L199` computes `supportsTools = hasHubSupportsTools && streaming.supportsTools`. When `false`, `AssistantModelAndEffortPopover.tsx#L164-L213` disables `Standard` (`SPEED_2_AGENT_TOOLS`) and `Approfondi` (`SPEED_3_DEEP_AUDIT`), forcing `Rapide` (`SPEED_1_FAST`, no connectors/RAG/skills — blocking e.g. GitHub README reads).
- **Technical causes**:
  1. `infer_default_supports_tools` (`packages/orcia-core/src/orcia_core/orchestration/ai_models_capabilities.py#L24-L45`) returns `False` for `protocol_mode == "gemini_native"` (`generativelanguage.googleapis.com/v1beta`), which is the **default Gemini preset** in `apps/web/src/routes/settingsAiModelsPresets.ts#L47-L51`.
  2. Returns `False` for non-`/v1` Ollama endpoints (`parse_ollama_tags_response`).
  3. Migration `20261122_266a_story_26_6a_llm_supports_tools.py#L28-L30` defaulted `supports_tools` to `FALSE` for pre-existing mappings until re-tested (`POST /mappings/{id}/test`).
  4. Snapshot-only models (`llmTiers` without Hub `workspace_llm_tier_mappings` rows) yield `activeChatModels = []` → `hasHubSupportsTools = false`.
  5. Admin AI Model modal (`useAiModelConfigModalState.ts#L196-L231`) does not display or expose `supports_tools` / `supports_tools_override`.
- **UX issues**: Omits active model name, does not explain that *outils de l'espace* includes connectors/skills, provides no action CTA (unlike the left pill), and creates dual-pill jargon above the composer.

---

## 5. `WIP-UX-08` & `WIP-UX-09` — `Mon Assistant`: `+ Nouvelle conversation` No-Op & Tab Isolation

### `WIP-UX-08` — Bug (P1): `+ Nouvelle conversation` leaves draft user bubble & current tab untouched
- **Click chain**: `AssistantTopToolbar.tsx#L109-L118` → `apps/web/src/features/inbox/index.tsx#L155` (`threads.startNewThread(); streaming.resetStreamState("");`).
- **Root cause #1 (stuck user bubble)**: `AssistantSpeedSelectorAndStreamView.tsx#L111-L112` stores `st.lastSubmittedPrompt` and `st.lastSubmittedFiles` in isolated local state (`packages/ui/src/primitives/AssistantSpeedSelectorHelpers.tsx#L50-L53`) with no reset prop or effect; `L161` computes `shownUserQuestion = activeUserPrompt || st.lastSubmittedPrompt`, so resetting `activeUserPrompt` to `""` immediately falls back to `st.lastSubmittedPrompt` and keeps `<AssistantUserQuestionBubble />` (`AssistantActiveStreamContent.tsx#L92-L99`) on screen (along with `st.lastSubmittedFiles` and `st.localStoppedFlag`).
- **Root cause #2 (no-op on draft/other tabs)**: When `activeConversationId` is already `null` (e.g., after a failed first turn), `threads.startNewThread()` (`useServerAssistantThreads.ts#L201-L204`) is a no-op. `onNewConversation` also fails to switch back to `Discussion active` (`setSavedConversationsOpen(false); setFoldersPanelOpen(false)`), and does not clear `activeFolderId`, `governanceFeedback`, or `bgSnapshot.activeThreadId` (`useAssistantStreamingTurn.ts#L113-L135`).
- **Sally's UX advice**: Clicking `+ Nouvelle conversation` must always switch to `Discussion active`, clear the full canvas (prompt bubble, files, errors, stopped state, phantom folder), and focus the composer; when already on a clean empty draft, focus the composer (or disable the button) so it never feels dead.

### `WIP-UX-09` — Bug / UX Layout: `Discussion active`, `Conversations sauvegardées`, and `Dossiers` all render the full Chat canvas
- **Root cause**: Story 29.5 (`epic-29.md#L101-L122`) converted two old toggle booleans (`savedConversationsOpen`, `foldersPanelOpen` in `useInboxPanelController.ts#L58-L60`) into `<OrciaTabStrip>` tabs (`AssistantTopToolbar.tsx#L40-L90`), while `apps/web/src/features/inbox/index.tsx#L143-L289` kept the old 3-block vertical stack:
  1. `InboxActiveTraceAndTurns.tsx#L112-L120` renders `SavedConversationsPanel` **above** the chat.
  2. `index.tsx#L172-L242` renders `<OrciaDataCard testId="assistant-stream-card">` **unconditionally** on every tab.
  3. `InboxAuxiliaryPanels.tsx#L125-L171` renders `AssistantFoldersAndCollaborativeThreadView` **below** the chat (forcing users on `Dossiers` to scroll past the full chat box).
- **Spec contradiction**: `DESIGN.md#L88, L203-L210` defines `<OrciaTabStrip>` as a mutually exclusive view switcher. Also `SavedConversationsPanel` empty-state copy (`"Posez une question ci-dessous…"`) assumes the composer sits underneath.
- **Sally's UX advice**: Make each tab strictly focused on its own view (`Discussion active` = chat + composer only; `Conversations sauvegardées` = saved list/search + click opens in `Discussion active` + `+ Nouvelle conversation` empty-state CTA; `Dossiers` = folder CRUD/notes/threads + `"Démarrer une discussion dans ce dossier"` CTA). Optionally evaluate during `/grill-me` (Track C) whether a collapsible left conversation/folder rail inside `Mon Assistant` would be even faster than tabs.

---

## 6. Suggested Remediation Tracks

- **Track A — Quick-Win Fixes** (independent, low risk):
  - `WIP-UX-05`: Scope `orcia.assistant_active_folder_id.v1` by `workspaceId`, reset on workspace switch / missing folder, and pass `activeFolder?.folderId ?? null` in `ensureThreadForTurn`.
  - `WIP-UX-08`: Lift/reset `lastSubmittedPrompt`, `lastSubmittedFiles`, and `localStoppedFlag`, and reset tab, `activeThreadId`, and feedback in `onNewConversation`.
  - `WIP-UX-09` (immediate fix): Gate `assistant-stream-card` strictly to `activeTabId === "active"`, render only the active tab's panel, and update saved empty-state copy.
  - `WIP-UX-03d`: Exclude `PRIVATE_USER` and unauthorized `CONFIDENTIAL_RESTRICTED` workspaces from `GET /api/v1/org-units` `attached_workspaces`.
  - `WIP-UX-04`: Remove redundant `workspace-active-scope-banner` and duplicate `<h2>` inside `<OrciaDialog>` in `CreateWorkspaceCard`.
- **Track B — AI Capabilities & Assistant Status UX**:
  - `WIP-UX-07`: Audit Gemini native / Ollama tool-calling support & presets, expose `supports_tools` / `supports_tools_override` in Admin AI Models UI, and add model name + Admin link to the composer notice.
  - `WIP-UX-06` + `WIP-UX-07`: Consolidate the two status pills into clearer user-centric messaging.
- **Track C — Product / UX Redesign** (recommend `/grill-me` or `bmad-correct-course` first):
  - `WIP-UX-01`: Revisit global sidebar `Espace actif` vs contextual workspace selection and remove silent `PRIVATE_USER` fallbacks.
  - `WIP-UX-02`: Either wire `lifecycle_phase` to real UX value or remove it from workspace creation.
  - `WIP-UX-03`: Align `Privé` (auto-provisioned vs manually created), `Confidentiel` member invites (`ACTION_ITEM-28.1`), and FinOps billing semantics.
  - `WIP-UX-09` (UX architecture option): Evaluate strict 3-tab views vs. a collapsible left rail for saved conversations & folders.

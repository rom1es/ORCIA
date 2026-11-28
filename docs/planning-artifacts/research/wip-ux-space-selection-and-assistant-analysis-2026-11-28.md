# WIP Analysis — Space Selection, Workspace Creation & Assistant UX

- **Status**: `WIP — Consolidated Discovery & Analysis`
- **Date**: `2026-11-28`
- **Branch**: `wip/ux-space-selection-and-assistant-analysis` (from `622096c`)
- **Perspectives**: `Sally (UX)` & `Winston (Architecture)`
- **Context**: Consolidated findings from 11 interactive UI/UX and architecture review exchanges.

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
| `WIP-UX-10` | Repo-wide confidentiality scrub (`BGPN`, `MonCompte`, `DS3C` + `mon-compte` codename) — zero `grep` constraint | Hygiene / Scrub | High | Track D |
| `WIP-UX-11` | Shell / Cockpit: Temporary password amber banner glued to header & CTA glued to text | Bug / UI Layout | Medium | Track A |
| `WIP-UX-12` | Cockpit (Team Lead): Platform Admin onboarding title, `5/6` mismatch, admin PII leak & missing cross-role prerequisite pattern | Bug + UX Redesign | High | Track A / C |
| `WIP-UX-13` | Cockpit: Redundant Quick Access cards (block 2) & unlabeled inline Process Launch form (block 3) | UX Redesign | Medium | Track C |
| `WIP-UX-14` | `Mon Assistant`: Assistant reply rendered 3× (chat + raw Markdown wall + fake `"Brouillon de Document"` card) whenever a folder is active | Bug + UX Clutter | High (P1) | Track A / C |
| `WIP-UX-15` | `Mon Assistant` (`Dossiers`): Inverted layout (notes editor above create bar above folder list), duplicate pills, and missing folder→conversations view | UX Redesign | High | Track C |
| `WIP-UX-16` | `Mes Espaces`: Global actions (`Glossaire métier →`, `+ Nouvel espace`) placed inside the active space's identity card | UX Hierarchy | Medium | Track C |
| `WIP-UX-17` | `Mes Espaces` vs `/ontology`: Two competing Glossary screens (`Glossaire métier →` button vs Tab 4 `Glossaire & Règles Métiers`) + empty `"Équipe ()"` badge | UX Duplication + Bug | High | Track C / A |
| `WIP-UX-18` | `Mes Espaces` tabs: Rename `"Documents & Sources"` → `"Sources"` and `"Livrables & Artefacts"` → `"Livrables"` | UX Copy | Low | Track A |
| `WIP-UX-19` | `Mes Espaces` (`Vue d'ensemble`): `+ Demander une adaptation pour cet espace` blindly inserts a hardcoded dummy `RULE_FRESHNESS_DRIFT` waiver with zero runtime effect | Demo/Test Artifact + UX Confusion | High | Track C |
| `WIP-UX-20` | `Mes Agents` → `Mon Assistant`: `"Utiliser dans Mon Assistant"` reuses old conversation & failed sends silently lose the user's prompt | Bug (P1) | High | Track A |
| `WIP-UX-21` | `Mes Agents` / `Mon Assistant` / `Mes Espaces`: Raw English/UUID `"Pack 'orcia-docs' must be activated..."` dead-end & Pack activation buried in `Membres & Équipe` | UX Flow + Bug | High | Track A / C |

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

## 6. `WIP-UX-10` — Full-Repository Confidentiality Scrub (Zero-`grep` Constraint)

### Verified Repo-Wide Inventory (`git ls-files` / `git grep -i`)
- **Exact terms (`bgpn` | `moncompte` | `ds3c`)**: **22 tracked files** (`75` occurrences total); **0 Alembic migrations** (`infra/migrations/`):
  - `bgpn`: 6 files, 10 occurrences — **0 production code files** (only tech-lead reports, `sprint-change-proposal-2026-11-24-epic-29`, `scripts/tlr_index_legacy.json`, and generated `tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`).
  - `moncompte`: 6 files, 28 occurrences — **0 production code files** (unit/frontend tests + 2 tech-lead reports).
  - `ds3c`: 11 files, 37 occurrences — **1 production UI file** (`apps/web/src/i18n/locales/feature_admin_catalog_settings_labels_fr.ts#L72-L73`: `"GitLab DS3C"`, `"https://gitlab.ds3c.internal"`), 6 test files (`apps/web/src/__tests__/story-17-2*`, `story-18-1*`, `packages/ui/src/__tests__/searchable-select.test.tsx`, `tests/integration/api/test_story_17_2*`, `tests/unit/test_story_17_{2,3,4}*`), and 4 tech-lead reports.
- **Variant split (`mon[-_ ]compte`)**: **123 files, 338 occurrences** fall into two distinct categories:
  1. **Client project / SDLC pack codename (~30 files — must scrub)**: `packs/sdlc/workflows/vsm-mon-compte-idea-to-prod.yaml` (filename + content), `packs/sdlc/{apm.yml,pack.yaml,gates/hunter-prd-challenger.md}`, `packages/orcia-connectors/` (`_connectors_locales.py`, `adapters/atlassian_jira.py`, `adapters/git_provider.py` default `"mon-compte/crl-back"`, `bounded_workflow_models.py` `"MON-COMPTE"`), `apps/web/src/i18n/locales/process_catalog_{workflows,vsm_p2}_{en,fr}.ts`, `process_studio_ui_labels_{en,fr}.ts` (`"confluence://mon-compte/socle-architecture"`), E2E/unit tests (`20-process-studio-v2-finops-and-log-sink.spec.ts`, `story-24-1`, `autonomyTriggersAndWorkflowsV2Handlers.ts`), and `specs/` + `docs/`.
  2. **Generic French UI label `"Mon Compte"` (= *"My Account"* profile menu, ~90 files — product decision)**: confirm whether to keep generic `"Mon Compte"` (scrubbing only `moncompte` + project codename `mon-compte`) OR rename the French profile menu label (e.g. `"Mon Profil"`), regenerate `openapi.json`, and rename 2 tech-lead report files (`17-4-*`, `20-3-*`) so even `"mon[-_ ]?compte"` returns 0 matches.

### Hard Zero-`grep` Constraint — Pitfalls & Verification Protocol
1. **Generated files (`R-CORE-11`)**: Never hand-edit `tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, or `docs/site-catalog/index.html`; edit source reports and `scripts/tlr_index_legacy.json`, then run `pnpm site:sync && pnpm site:check`.
2. **Filenames**: Verify `git ls-files` as well as file contents (`packs/sdlc/workflows/vsm-mon-compte-idea-to-prod.yaml`, plus the 2 `tech-lead-reports/` filenames if `"Mon Compte"` UI labels are also scrubbed).
3. **Self-referential trap**: This WIP doc itself contains the literal terms — redact or delete it once remediation completes before running the final `git grep -iE` zero-match check. Any permanent CI regression guard must use bracketed regex literals (`[b]gpn`, `[m]oncompte`, `[d]s3c`) so the guard itself never triggers `grep`.
4. **Runtime DB & Git History**: `BGPN` / `MonCompte-Team` in local screenshots live in local PG18 rows (clear via `pnpm db:reset`); sanitizing git commit history requires a separate `git filter-repo` pass if desired.
- **Execution timing**: Run as a **dedicated final scrub PR on `main` after the other active conversation merges**.

---

## 7. `WIP-UX-11`, `WIP-UX-12`, `WIP-UX-13` — Personalized Cockpit & Team Lead First-Screen UX

### `WIP-UX-11` — UI Layout: Temporary password warning banner integration
- **Root causes**:
  - `apps/web/src/components/ShellAuthFallbackView.tsx#L88-L90` renders `<TemporaryPasswordWarningBanner />` with **no bottom margin/padding** (unlike `lastSyncError` at `L82`, which wraps in `pb-3`), gluing the amber banner directly onto `<OrciaPageHeader>`.
  - `apps/web/src/components/TemporaryPasswordWarningBanner.tsx#L16-L31` puts `className="flex items-center justify-between gap-3"` on `<OrciaAlertBanner>`, conflicting with the banner's internal icon/content flex layout and mashing `Modifier mon mot de passe` directly against the sentence with zero gap.
- **Fix / UX advice**: Wrap in `pb-3` / `mb-4` spacing and put text + CTA inside an explicit inner `flex flex-1 flex-wrap items-center justify-between gap-3` container so the CTA aligns cleanly right.

### `WIP-UX-12` — Bug + UX Redesign: Role-personalized Cockpit onboarding & cross-role prerequisites
- **Exact bugs** (`packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx#L62-L240`, `apps/web/src/features/cockpit/index.tsx#L92-L184`):
  1. **Admin PII leak**: `ProgressiveDay0AccostageBanner.tsx#L127-L129` renders `"Administrateur de plateforme initialisé : <name>"` whenever `!milestones.some(m => m.key === "first-admin" && m.completed)`. Because `first-admin` is filtered out for non-admins (e.g. `Team Lead`), that condition evaluates `true` and exposes the Platform Admin's name. Also `canConfigurePlatform` (`cockpit/index.tsx#L176`) is passed as a prop and **never read**.
  2. **Counter & numbering mismatch**: `cockpit/index.tsx#L173-L174` passes platform-wide `completedSetupStepsCount` (`5`) and hardcoded `totalCount={6}` even when only 3 milestones are visible (`3. Organisation`, `4. Premier Espace d'équipe`, `6. Premier Processus`), under a hardcoded platform title (`"Guide de Démarrage de la Plateforme"`).
  3. **Broken row grid**: `ProgressiveDay0AccostageBanner.tsx#L215-L216` places a 3-column grid directly on `<button>` inside a `flex-col` list, causing title, icon, and status (`Terminé` / `Configurer`) to stack vertically in stretched rows.
- **Sally & Winston's design for role-personalized Cockpit + cross-role prerequisites**:
  - Scope onboarding title, milestones, sequential numbering (`1..N`), and progress (`X / N`) strictly to the logged-in user's role (`Platform Admin` vs `Team/BU Lead` vs `Contributor`), never leaking Platform Admin identity or admin-only steps.
  - Introduce an explicit **upstream cross-role prerequisite** state (`blockedByProfile: "PLATFORM_ADMIN" | "TEAM_LEAD"`): when a user's action or step is blocked because another profile hasn't finished setup (e.g., AI models or enterprise connectors unconfigured), keep the user's own progress clean and show a neutral, PII-free prerequisite indicator (`"En attente d'un Administrateur de plateforme : configuration des modèles IA"`) + optional `"Copier la demande"` CTA explaining *why* the user cannot proceed and *which profile* owns the prerequisite.

### `WIP-UX-13` — UX Redesign: Purpose of Cockpit Block 2 (Quick Access) & Block 3 (Inline Process Launch)
- **Block 2 (`CockpitOrientationCards` in `StreamlinedCockpitView.tsx#L105-L111`)**: Empty-state fallback shown only when `totalDecisions === 0`. It duplicates `Mon Assistant`, `Mes Processus`, and `Mes Espaces` already permanently visible in the left sidebar. **Advice**: Replace with a calm empty state (`"Aucune décision ni revue en attente — tout est à jour"`) and personalized status.
- **Block 3 (`CockpitRunsSection.tsx#L97-L170`, `cockpit/index.tsx#L104-L136`)**: Legacy unlabeled quick-launch form duplicating `Mes Processus` and the workspace selector (`cockpit-select-workspace`, conflicting with `WIP-UX-01`), listing `Assistant ORCIA` as a process, and failing silently on empty title (`L109`). **Advice**: Remove the inline form from Cockpit (keep process launching in `Mes Processus`, optionally keeping one secondary `"Lancer un processus →"` link), dedicating Cockpit strictly to pending decisions/approvals, alerts, and the user's recent runs. *(Note: `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts#L40` targets `cockpit-select-workspace` and must be updated when removed.)*

---

## 8. `WIP-UX-14` & `WIP-UX-15` — `Mon Assistant` Folders Chaos & Triple-Rendered Reply

### `WIP-UX-14` — Bug + UX Clutter: Triple-copy reply & unrequested raw-Markdown `"Brouillon de Document"`
- **Root cause**: `apps/web/src/features/inbox/inboxCitationHelpers.ts#L187-L210` checks `if (!hasServerEvidence && activeFolderTitle === null) return null;`. Whenever **any folder is active**, `buildAssistantCitationCardPreview` returns a populated card even with `0 sources`, `0 glossary items`, and `0 tool outputs` — copying the reply text into **both** `sanitizedResponseText = trimmed` and `artifactContent = trimmed.slice(0, 800)` with `artifactTitle = activeFolderTitle`.
- **Resulting UI clutter**: `InboxAuxiliaryPanels.tsx#L173-L190` renders `<AssistantCitationPillsAndArtifactCard>` unconditionally at the bottom of the page, and `AssistantCitationPillsAndArtifactCard.tsx#L104-L109` dumps `sanitizedResponseText` as raw unformatted Markdown directly above a `<pre>` `"Brouillon de Document : <folder> DRAFT"` holding the same raw text — rendering the exact same reply **3 times** on screen with `"0 sources consultées · 0 termes du Glossaire"`.
- **Solution**:
  1. Remove the duplicated `sanitizedResponseText` raw text wall at the bottom of the page; keep Markdown rendering inside the chat bubble only.
  2. Move citations/sources/glossary into a compact collapsible footer **inside the assistant message bubble**, shown **only** when `sources.length > 0 || glossaryItems.length > 0 || toolOutputs.length > 0`.
  3. Never auto-create a `"Brouillon de Document"` card from ordinary replies just because a folder is active; turn `"Poursuivre dans un Processus / Créer un brouillon"` into an explicit message toolbar action (auto-rendering an artifact card only when a structured artifact is actually emitted).

### `WIP-UX-15` — UX Redesign: Inverted `Dossiers` panel & unclear Folder mental model
- **Root cause** (`packages/ui/src/primitives/AssistantFoldersAndCollaborativeThreadView.tsx#L128-L247`, `InboxAuxiliaryPanels.tsx#L133`):
  1. **Upside-down hierarchy**: Top bar (`Dossier actif` / `Notes épinglées` / `Partager / Visibilité` / `Désélectionner`) → auto-opened notes textarea (`defaultNotesOpen={true}`) → create-folder input → actual folder cards buried at the bottom.
  2. **Duplicate controls**: Duplicates the `Dossier actif : <name> ×` pill already shown in the composer above it.
  3. **Missing core concept**: Never lists the **conversations belonging to the selected folder** (or rename/delete / `+ Nouvelle discussion dans ce dossier`), obscuring what a Folder actually does.
- **Solution (Master-Detail inside the isolated `Dossiers` tab — combined with `WIP-UX-09`)**:
  - Define **Dossier** cleanly as a thematic project container = `Conversations` + `Instructions permanentes` + `Visibilité`.
  - **Master-Detail `Dossiers` tab**: **Left column** = `Mes Dossiers (N)` + `+ Nouveau dossier` + selectable folder list (name, visibility badge, conversation count); **Right column** = selected folder header (visibility selector + primary CTA `+ Nouvelle discussion dans ce dossier` jumping to `Discussion active`), **Conversations du dossier** list, and compact **Instructions du dossier** editor.
  - Inside `Discussion active` tab: keep only the compact `📁 Dossier : <name> ×` context chip above the composer.

---

## 9. `WIP-UX-16`..`WIP-UX-19` — `Mes Espaces` Header, Dual Glossary, Tab Labels & Dummy Waivers

### `WIP-UX-16` — UX Hierarchy: Global buttons inside the selected space's header card
- **Root cause**: `apps/web/src/features/workspaces/WorkspaceCompactHeader.tsx#L84-L118` renders a single `<OrciaPageHeader>` combining the *selected space's identity* on the left (`title={activeWorkspace.name}`, `Personnel` badge, billing subtitle) with *collection/global actions* on the right (`Glossaire métier →` and `+ Nouvel espace`). Without a `"Mes Espaces"` collection header above it, those buttons visually read as sub-actions of `"Espace personnel — Rouge Gorge"`.
- **Recommendation**: Separate the collection level (`Mes Espaces` header + `+ Nouvel espace` + space selector/list, coordinated with `WIP-UX-01`) from the active space's detail header (which should only hold actions on *that* space).

### `WIP-UX-17` — UX Duplication + Bug: Two different Glossary screens (`/ontology` vs Tab 4) & `"Équipe ()"`
- **Origin**: `WorkspaceStudioCardsAndDetailView.tsx#L46` wires `"Glossaire métier →"` to `/ontology` (legacy shortcut kept when `Vocabulaire` was removed from the sidebar), while Epic 28 (`Story 28.4`) added **Tab 4 (`Glossaire & Règles Métiers`)** directly inside each space.
- **Functional comparison**:
  - **`/ontology`** (*Glossaire métier partagé et base documentaire*): org-wide scope selector, glossary CRUD + `Propositions à valider` (duplicates Tab 4), plus role-adapted vocabulary, tripartite Doc/Jira/Git link search, and document freshness monitoring (`Surveillance de l'Actualité`).
  - **Tab 4 (`Glossaire & Règles Métiers`)**: scoped to the active space, visualizes the 4-level inheritance chain (`Entreprise → Direction → Équipe → Cet Espace`), duplicates glossary CRUD + pending terms (`0/15`), and hosts automatic Starlark business-rule verification (`Règles Métiers Automatiques`).
- **Bonus bug**: Personal spaces attached to the root org unit render `"Équipe ()"` with empty parentheses on Tab 4 (and `"Équipe de facturation : Plateforme Globale ORCIA"` in the header).
- **Recommendation**: Remove `"Glossaire métier →"` from the individual space header (`WorkspaceCompactHeader.tsx#L95-L105`), make Tab 4 the single glossary entry inside a space, and decide in `/grill-me` (Track C) whether to fold `/ontology`'s remaining unique features (freshness → `Sources`, org-wide glossary → `Mon Organisation`) or clearly relocate it as an org-level view. Fix `"Équipe ()"` fallback rendering in Track A.

### `WIP-UX-18` — UX Copy: Simplify Space Tab Labels
- **Requested renames**: `"Documents & Sources"` → **`"Sources"`**; `"Livrables & Artefacts"` → **`"Livrables"`**.
- **Target files (Track A)**: `apps/web/src/i18n/locales/governance_and_packs_labels_fr.ts#L8-L9,L30` (and `governance_and_packs_labels_en.ts#L8-L9,L29`), `contextual_help_catalog_{fr,en}.ts#L78`, plus test assertions in `story-28-2*`, `story-29-6*`, and `four-zone-shell-and-cockpit.test.tsx#L434`.

### `WIP-UX-19` — Demo/Test Artifact: Hardcoded dummy waiver button `+ Demander une adaptation pour cet espace`
- **Intended purpose (`AD-7` + `AD-11`, `Story 11.1`)**: Temporarily acknowledge a specific `[STALE_WARNING]` source freshness drift or Level 2/3 rule conflict on a specific source URI (pinned to `source_sha256` with a TTL, while Level 1 Enterprise rules remain inviolable).
- **Actual behavior (root cause)**:
  - `packages/ui/src/primitives/WorkspaceFiveTabsPanels.tsx#L62-L82` renders `register-waiver-btn-workspace-default` whenever `!sources.some(s => s.freshnessStatus === "STALE_WARNING")` — i.e., **even with 0 sources, 0 rules, and on a Personal Space** — with no dialog, rule selector, justification input, or approval workflow.
  - Clicking immediately calls `handleRegisterWaiver` (`apps/web/src/features/workspaces/useWorkspaceDnaAndWaivers.ts#L151-L165`), POSTing hardcoded dummy values (`source_sha256: "sha256:workspace-source-baseline-0001"`, `conflict_rule_id: "RULE_FRESHNESS_DRIFT"`, `norm_level: "3_WORKSPACE"`, `reason: "Dérogation locale validée par l'équipe de l'Espace."`, `ttl_days: 30`) into PG18 `workspace_exception_waivers` (scaffolding for E2E `17-workspace-sources-codegraph-dna-and-ontology.spec.ts` & `story-22-2`).
  - **Runtime consequences**: Zero effect on workflows, agents, assistant, RAG, or gates (`evaluate_conflict_waivers` is not wired into runtime execution; the only other SQL reader is `sql_cognitive_impact.py#L139,L256`). UI exposes raw tokens (`RULE_FRESHNESS_DRIFT`, `3_WORKSPACE`) and cannot revoke/delete the waiver.
- **Recommendation**: Remove the unconditional dummy button from Tab 1 (`Vue d'ensemble`); hide the Waivers panel when empty (and on Personal spaces); trigger waivers **only** contextually on an actual `[STALE_WARNING]` source or failing rule via a justification/TTL/approval dialog, add a Revoke action, and wire `evaluate_conflict_waivers` into gate/freshness checks (updating E2E `17-workspace-sources*`, `story-22-2`, `story-24-2`).

---

## 10. `WIP-UX-20` & `WIP-UX-21` — Agent Handoff, Lost Prompt on Error & Pack Activation Dead-End

### `WIP-UX-20` — Bug (P1): `"Utiliser dans Mon Assistant"` reuses old thread & failed turn wipes typed prompt
- **Old thread reused**: `apps/web/src/features/catalog/index.tsx#L210-L213` (`onUseAgentInAssistant`) only calls `writeAssistantPrefillPrompt(\`${agent.handle} \`)` + `navigateToRoute("/assistant")` without starting a new thread (`threads.startNewThread()`), resetting stream state, or switching to `Discussion active`.
- **Typed prompt disappears on error**: `AssistantSpeedSelectorAndStreamView.tsx#L114` clears the input (`st.setPromptText("")`) immediately on submit. When the backend rejects the turn, `isGenerating` resets to `false`, so `apps/web/src/features/inbox/index.tsx#L199-L203` evaluates `hideDuplicateCompletedStream = (!isGenerating && activeConversation.turns.length > 0)` as **`true`** — hiding the newly submitted user bubble completely while leaving the composer empty.
- **Fix**: `onUseAgentInAssistant` / `onUseSkillInAssistant` must start a fresh conversation on `Discussion active`; on any turn failure, never hide the failed user message (render failed bubble + `"Réessayer"` OR restore the prompt into the composer).

### `WIP-UX-21` — UX Flow + Bug: Unclear Pack-activation error & hidden activation UI
- **Root cause**: `redacteur-documentation-orcia` belongs to pack `orcia-docs`. New workspaces (e.g. `BEST-PROJECT`) start with 0 active packs, and `packages/orcia-core/src/orcia_core/packs/_internal/_sql_workspace_pack_views.py#L229` raises raw English + raw UUID: `Pack 'orcia-docs' must be activated in workspace '<uuid>' before execution.` Meanwhile `Mes Agents` (`catalog/index.tsx`) ignores workspace pack activation and offers `"Utiliser dans Mon Assistant"` anyway, and the Pack activation toggle (`<WorkspacePacksTabSection />`) is hidden at the bottom of `Mes Espaces` → **Tab 5 `Membres & Équipe`** (`apps/web/src/features/workspaces/WorkspaceMembersAndSettingsTab.tsx#L204`).
- **Fix**: (1) Translate the error cleanly in French using the **workspace name** (never raw UUID) with an inline 1-click CTA **`Activer le pack « orcia-docs » dans <Espace>`** (or role-blocker notice per `WIP-UX-12`); (2) Show workspace pack activation status in `Mes Agents`; (3) Move `<WorkspacePacksTabSection />` out of `Membres & Équipe` into a clearly named `Packs` or `Paramètres & Packs` tab/section.

---

## 11. Suggested Remediation Tracks

- **Track A — Quick-Win Fixes** (independent, low risk):
  - `WIP-UX-05`, `WIP-UX-08`, `WIP-UX-09` (tab-gating), `WIP-UX-14` (gate `buildAssistantCitationCardPreview` strictly on real server evidence / explicit artifact & stop duplicating raw text wall), `WIP-UX-20` (start new thread on `"Utiliser dans Mon Assistant"` + preserve/restore user prompt on turn error), `WIP-UX-21` (human-readable French pack error with workspace name instead of UUID), `WIP-UX-03d` (`/org-units` privacy filter), `WIP-UX-04` (modal badge/heading), `WIP-UX-11` (temp password banner spacing/flex), `WIP-UX-12` immediate bug fixes (gate admin PII with `canConfigurePlatform`, fix `X/N` count & row layout), `WIP-UX-17` micro-bug (`"Équipe ()"`), and `WIP-UX-18` (rename `"Sources"` & `"Livrables"`).
- **Track B — AI Capabilities & Assistant Status UX**:
  - `WIP-UX-07` (Gemini native / Ollama tool-calling presets & Admin override toggle) + `WIP-UX-06` (clearer status messaging).
- **Track C — Product / UX Redesign** (recommend `/grill-me` or `bmad-correct-course` first):
  - `WIP-UX-01` (sidebar vs contextual space selection), `WIP-UX-02` (lifecycle phase), `WIP-UX-03` (`Privé` vs `Confidentiel` + `ACTION_ITEM-28.1`), `WIP-UX-09` (3-tab views vs left rail), `WIP-UX-12` (role-personalized checklists + cross-role prerequisite pattern), `WIP-UX-13` (remove redundant Quick Access cards & inline Process Launch bar from Cockpit + update E2E `19-orchestration*`), `WIP-UX-14` + `WIP-UX-15` (Master-Detail `Dossiers` view with folder conversations + inline message-bubble citations/opt-in process CTA), `WIP-UX-16` (separate `"Mes Espaces"` page header / `+ Nouvel espace` from selected space card), `WIP-UX-17` (eliminate dual Glossary split-brain between `/ontology` and Tab 4), `WIP-UX-19` (remove dummy waiver button; make waivers strictly contextual to real drift/conflicts with runtime enforcement & revoke), and `WIP-UX-21` (inline 1-click pack activation from error/`Mes Agents` & relocate `<WorkspacePacksTabSection />` out of `Membres & Équipe`).
- **Track D — Dedicated Post-Merge Scrub PR (`WIP-UX-10`)**:
  - Replace all `BGPN`, `MonCompte`, `DS3C` (and `mon-compte` codename / optional UI label) across code, packs, tests, specs, and docs, regenerate site catalog (`pnpm site:sync && pnpm site:check`), and verify `git grep -iE` + `git ls-files` return 0 matches.

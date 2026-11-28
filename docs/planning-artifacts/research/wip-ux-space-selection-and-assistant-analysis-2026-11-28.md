# WIP Analysis — Space Selection, Workspace Creation & Assistant UX

- **Status**: `WIP — Analysis Consolidated & Spaces Decisions D1–D5 Locked`
- **Date**: `2026-11-28`
- **Branch**: `wip/ux-space-selection-and-assistant-analysis` (from `622096c`)
- **Perspectives**: `Sally (UX)` & `Winston (Architecture)`
- **Structure**: Grouped into 6 logical domains covering `WIP-UX-01`..`WIP-UX-21` (11 review exchanges).

---

## Findings Summary

| Group | ID | Area | Kind | Severity | Track |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `G1` | `WIP-UX-01` | Sidebar `Espace actif` (`Tous mes espaces`) | UX Redesign | High | Track C |
| `G1` | `WIP-UX-11` | Shell / Cockpit: Temp password banner glued to header & CTA glued to text | Bug / UI Layout | Medium | Track A |
| `G2` | `WIP-UX-12` | Cockpit (Team Lead): Admin onboarding title, `5/6` mismatch, PII leak & cross-role blocker pattern | Bug + UX Redesign | High | Track A / C |
| `G2` | `WIP-UX-13` | Cockpit: Redundant Quick Access cards (block 2) & unlabeled Process Launch bar (block 3) | UX Redesign | Medium | Track C |
| `G3` | `WIP-UX-02` | `Mes Espaces` modal: Lifecycle phase (`Construction` / `Exploitation` / `Évolution`) | Dead Field | Medium | Track C |
| `G3` | `WIP-UX-03` | `Mes Espaces` modal: Visibility (`Standard` / `Privé` / `Confidentiel`), member gap & privacy leak | UX Redesign + Privacy Leak | High | Track C / A |
| `G3` | `WIP-UX-04` | `Mes Espaces` modal: `"Supervision Organisation : Plateforme Globale ORCIA"` badge | UX Artifact / Clutter | Low | Track A |
| `G3` | `WIP-UX-16` | `Mes Espaces`: Global actions (`Glossaire métier →`, `+ Nouvel espace`) inside active space card | UX Hierarchy | Medium | Track C |
| `G3` | `WIP-UX-17` | `Mes Espaces` vs `/ontology`: Two competing Glossary screens + empty `"Équipe ()"` badge | UX Duplication + Bug | High | Track C / A |
| `G3` | `WIP-UX-18` | `Mes Espaces` tabs: Rename `"Documents & Sources"` → `"Sources"` & `"Livrables & Artefacts"` → `"Livrables"` | UX Copy | Low | Track A |
| `G3` | `WIP-UX-19` | `Mes Espaces` (`Vue d'ensemble`): Dummy `RULE_FRESHNESS_DRIFT` waiver button with zero runtime effect | Demo/Test Artifact + UX Confusion | High | Track C |
| `G4` | `WIP-UX-05` | `Mon Assistant`: `Folder not found: <uuid>` error on first message | Bug | High (P1) | Track A |
| `G4` | `WIP-UX-08` | `Mon Assistant`: `+ Nouvelle conversation` click does nothing / stuck draft bubble | Bug | High (P1) | Track A |
| `G4` | `WIP-UX-09` | `Mon Assistant`: All 3 tabs keep rendering full Conversation canvas | Bug / UX Layout | High | Track A / C |
| `G4` | `WIP-UX-14` | `Mon Assistant`: Reply rendered 3× + unrequested raw-Markdown `"Brouillon de Document"` ghost card | Bug + UX Clutter | High (P1) | Track A / C |
| `G4` | `WIP-UX-15` | `Mon Assistant` (`Dossiers`): Inverted layout, duplicate pills & missing folder→conversations view | UX Redesign | High | Track C |
| `G5` | `WIP-UX-06` | `Mon Assistant`: `Dialogue direct & glossaire actifs · Recherche documentaire inactive` | UX Copy | Medium | Track B |
| `G5` | `WIP-UX-07` | `Mon Assistant`: `Le modèle IA actif ne prend pas en charge les outils de l'espace` + `Rapide` lock | Capability Detection + UX Copy | High | Track B |
| `G5` | `WIP-UX-20` | `Mes Agents` → `Mon Assistant`: `"Utiliser dans Mon Assistant"` reuses old thread & error wipes typed prompt | Bug (P1) | High | Track A |
| `G5` | `WIP-UX-21` | `Mes Agents` / `Mon Assistant` / `Mes Espaces`: Raw UUID `"Pack 'orcia-docs' must be activated..."` & hidden Packs UI | UX Flow + Bug | High | Track A / C |
| `G6` | `WIP-UX-10` | Repo-wide confidentiality scrub (`BGPN`, `MonCompte`, `DS3C` + `mon-compte` codename) — zero `grep` constraint | Hygiene / Scrub | High | Track D |

---

## 1. Global Shell, Navigation & Space Scope (`WIP-UX-01`, `WIP-UX-11`)

### `WIP-UX-01` — Sidebar `Espace actif` (`Tous mes espaces`) Selector
- **Design Intent vs. Runtime Wiring**: `AD-14` (`adr/AD-14-decouplage-arbre-d-equipes-espace-solution.md`), `DESIGN.md`, and `EXPERIENCE.md` specify a single grouped Active Space switcher (`Personnel` + `Équipe / BU`) in Zone 1. Implementation: `useShellContainerState.ts#L10-L138` stores `activeScopeId` (`"scope-global"` default) in `localStorage` (`orcia.shell.active_scope_id.v1`); `shellNavigationContext.ts#L4-L29` & `ShellContainer.tsx#L77-L184` expose it; `FourZoneSidebarRail.tsx#L127-L164` renders `sidebar-workspace-selector`; `packages/api-client/src/helpers.ts#L73-L99` sends no global header (IDs pass per endpoint).
- **Consumer Coverage**: **High** (`Mon Assistant` `useInboxPanelController.ts#L26-L197`, `Mes Espaces` `workspaces/index.tsx#L31-L180`); **Medium** (`Cockpit`, `Gates`, `FinOps`, SSE `useShellAutonomousSupervision.ts#L15-L83`); **Partial** (`Mes Processus` `ProcessesHubPage.tsx#L43-L77` scopes runs but not catalog/create; `Mes Agents` `catalog/index.tsx#L57-L148` does not filter `listAgentsAndSkills()`); **Ignored** (`Mon Organisation`, `Administration`, `Wizards`, `Profil`, `Aide`, VSM).
- **Defects & Open Question**: (1) Misleading on global views (`Mes Agents`, `Mes Processus`, `Mon Organisation`, `Aide`); (2) Silent fallback on `"scope-global"` via `resolveEffectiveWorkspaceId` (`shellUnifiedScope.ts#L17-L43`) targeting `PRIVATE_USER` / `workspaces[0]`; (3) Duplicated local pickers (`Cockpit`, `FinOps`, `Activity`, `Ontology`). **Decide**: move `Espace actif` into contextual screens or make global views/fallbacks explicit.

### `WIP-UX-11` — Temporary Password Warning Banner Integration
- **Root causes**: `ShellAuthFallbackView.tsx#L88-L90` renders `<TemporaryPasswordWarningBanner />` with no bottom spacing (unlike `lastSyncError` at `L82` wrapped in `pb-3`), gluing it onto `<OrciaPageHeader>`. `TemporaryPasswordWarningBanner.tsx#L16-L31` puts `className="flex items-center justify-between gap-3"` on `<OrciaAlertBanner>`, conflicting with its internal icon/content flex layout and gluing `Modifier mon mot de passe` to the text.
- **Fix**: Wrap in `pb-3` / `mb-4` spacing and place text + CTA inside an explicit inner `flex flex-1 flex-wrap items-center justify-between gap-3` row.

---

## 2. Cockpit & Role-Personalized Onboarding (`WIP-UX-12`, `WIP-UX-13`)

### `WIP-UX-12` — Role-Personalized Onboarding, Admin PII Leak & Cross-Role Prerequisites
- **Exact bugs** (`ProgressiveDay0AccostageBanner.tsx#L62-L240`, `cockpit/index.tsx#L92-L184`):
  1. **Admin PII leak**: `ProgressiveDay0AccostageBanner.tsx#L127-L129` shows `"Administrateur de plateforme initialisé : <name>"` whenever `!milestones.some(m => m.key === "first-admin" && m.completed)`. Filtering `first-admin` out for non-admins makes that `true`, leaking the Platform Admin's identity; `canConfigurePlatform` (`cockpit/index.tsx#L176`) is passed and never read.
  2. **Counter & numbering mismatch**: `cockpit/index.tsx#L173-L174` passes platform-wide `completedSetupStepsCount` (`5`) and `totalCount={6}` when only 3 Team Lead steps are visible (`3. Organisation`, `4. Premier Espace d'équipe`, `6. Premier Processus`), under a hardcoded platform title (`"Guide de Démarrage de la Plateforme"`).
  3. **Broken row grid**: `ProgressiveDay0AccostageBanner.tsx#L215-L216` puts a 3-column grid directly on `<button>`, stacking label, icon, and status vertically.
- **Sally & Winston's design**: Scope title, milestones, `1..N` numbering, and `X / N` progress strictly to the connected role (`Platform Admin` vs `Team/BU Lead` vs `Contributor`), zero admin PII. Add an upstream **cross-role prerequisite** model (`blockedByProfile: "PLATFORM_ADMIN" | "TEAM_LEAD"`) displaying a neutral, PII-free notice (`"En attente d'un Administrateur de plateforme : configuration des modèles IA"`) + optional `"Copier la demande"` CTA.

### `WIP-UX-13` — Cockpit Block 2 (Quick Access) & Block 3 (Inline Process Launch)
- **Block 2 (`CockpitOrientationCards`, `StreamlinedCockpitView.tsx#L105-L111`)**: Empty-state fallback (`totalDecisions === 0`) duplicating `Mon Assistant`, `Mes Processus`, and `Mes Espaces` already in the sidebar. **Advice**: Replace with a calm empty state (*"Aucune décision ni revue en attente — tout est à jour"*).
- **Block 3 (`CockpitRunsSection.tsx#L97-L170`, `cockpit/index.tsx#L104-L136`)**: Unlabeled quick-launch form duplicating `Mes Processus` and the workspace selector (`cockpit-select-workspace`, conflicting with `WIP-UX-01`), listing `Assistant ORCIA` as a workflow, and failing silently on empty title (`L109`). **Advice**: Remove inline launch from Cockpit (keep in `Mes Processus`, optional `"Lancer un processus →"` link), dedicating Cockpit to decisions, alerts, and recent runs. *(Update `apps/web/e2e/19-orchestration-whatif-replay-and-gates.spec.ts#L40` when removed.)*

---

## 3. `Mes Espaces`: Creation, Visibility, Header, Glossary & Governance

### 3A. Workspace Creation Modal (`WIP-UX-02`, `WIP-UX-03`, `WIP-UX-04`)
- **`WIP-UX-02` — Lifecycle Phase (`Construction` / `Exploitation` / `Évolution`)**: `CreateWorkspaceCard.tsx#L48-L218` saves `"BUILD" | "RUN" | "MIGRATION"` to `workspaces.settings_jsonb->>'lifecycle_phase'` (`sql_workspaces.py#L133`). **Zero behavioral effect** across workflows, agents, assistant, RAG, gates, RBAC, FinOps, or workers. `WorkspaceFiveTabsAndExternalRebaseView.tsx#L130` destructures `lifecyclePhaseLabel` without rendering it; `updateWorkspacePhase` has no UI caller. Legacy `epic-05.md#L45` `<ProductLifecycleCard />` only exists in unmounted in-memory `ControlCenterOverviewService` (`control_center.py#L50-L54`).
- **`WIP-UX-03` — Visibility (`Standard` / `Privé` / `Confidentiel`) & Privacy Leak**:
  - RBAC (`evaluator.py#L156-L246`): `STANDARD` = team + parent roll-up + `PLATFORM_ADMIN`s; `PRIVATE_USER` = creator only, permanently locked (`403 ERR_PRIVATE_WORKSPACE_VISIBILITY_LOCKED`); `CONFIDENTIAL_RESTRICTED` = explicit `workspace_memberships` only, mutable back to `STANDARD`.
  - Gaps: (1) `AD-16` & `epic-25.md#L7-L22` specified `PRIVATE_USER` as a **single auto-provisioned personal space**, not a manual creation option; (2) `CONFIDENTIAL_RESTRICTED` inserts only the creator (`_sql_workspaces_sync.py#L96`) and has **no member-invite API/UI** (`WorkspaceMembersAndSettingsTab.tsx#L50-L63` shows OrgUnit roster; relates to `ACTION_ITEM-28.1` item 4); (3) `"Privé personnel (Facturé à l'équipe)"` contradicts `evaluator.py#L260-L265` & `_finops_scope_guards.py#L96-L122`, which exclude other users' `PRIVATE_USER` spaces from Team/BU/Global FinOps; (4) **Privacy leak (`WIP-UX-03d`)**: `GET /api/v1/org-units` (`sql_org_units_queries.py#L108-L119`) aggregates all workspaces by `owner_org_unit_id` without filtering `PRIVATE_USER` / `CONFIDENTIAL_RESTRICTED`, leaking names/slugs on `/organization`.
- **`WIP-UX-04` — Modal Badge `"Supervision Organisation : Plateforme Globale ORCIA"`**: `workspaces/index.tsx#L60-L70` + `CreateWorkspaceCard.tsx#L95-L108` (`workspace-active-scope-banner`) merely echo sidebar `activeScopeId` (`"scope-global"` fallback). Leftover from inline card before `<OrciaDialog>` (also duplicating the `<h2>` heading); does not pre-select billing team or affect API payload.

### 3B. Space Header, Tabs, Glossary & Waivers (`WIP-UX-16`..`WIP-UX-19`)
- **`WIP-UX-16` — Global Buttons Inside Selected Space Header**: `WorkspaceCompactHeader.tsx#L84-L118` mixes selected-space identity (`activeWorkspace.name`, `Personnel`) on the left with collection/global actions (`Glossaire métier →`, `+ Nouvel espace`) on the right. **Fix**: Separate `"Mes Espaces"` collection header (`+ Nouvel espace` + selector) from the selected space's detail header.
- **`WIP-UX-17` — Dual Glossary Screens (`/ontology` vs Tab 4) & `"Équipe ()"`**: `WorkspaceStudioCardsAndDetailView.tsx#L46` links `"Glossaire métier →"` to `/ontology` (org-wide scope, role vocabulary, tripartite search, freshness monitor, plus duplicate glossary CRUD/`Propositions à valider`), while Epic 28 (`Story 28.4`) added **Tab 4 (`Glossaire & Règles Métiers`)** inside each space (4-level inheritance chain, duplicate CRUD/`0/15` queue, Starlark business rules). Personal spaces also render `"Équipe ()"` with empty parentheses on Tab 4. **Fix**: Remove `"Glossaire métier →"` from space header (`WorkspaceCompactHeader.tsx#L95-L105`), keep Tab 4 as single glossary entry in a space, resolve `/ontology` overlap in `/grill-me`, and fix `"Équipe ()"`.
- **`WIP-UX-18` — Simplify Space Tab Labels**: Rename `"Documents & Sources"` → **`"Sources"`** and `"Livrables & Artefacts"` → **`"Livrables"`** in `governance_and_packs_labels_{fr,en}.ts#L8-L9`, `contextual_help_catalog_{fr,en}.ts#L78`, and test assertions (`story-28-2*`, `story-29-6*`, `four-zone-shell-and-cockpit.test.tsx#L434`).
- **`WIP-UX-19` — Hardcoded Dummy Waiver Button (`+ Demander une adaptation pour cet espace`)**: Intended (`AD-7`+`AD-11`, Story 11.1) for `[STALE_WARNING]` drift or Level 2/3 rule conflicts, but `WorkspaceFiveTabsPanels.tsx#L62-L82` renders `register-waiver-btn-workspace-default` whenever `!sources.some(s => s.freshnessStatus === "STALE_WARNING")` (even with 0 sources/rules on a Personal Space). `useWorkspaceDnaAndWaivers.ts#L151-L165` immediately POSTs hardcoded `RULE_FRESHNESS_DRIFT` / `3_WORKSPACE` / `sha256:workspace-source-baseline-0001` into PG18 `workspace_exception_waivers` (E2E `17-workspace-sources*` & `story-22-2` scaffolding). Zero runtime effect (`evaluate_conflict_waivers` unused outside `sql_cognitive_impact.py#L139,L256`) and no Revoke UI. **Fix**: Remove unconditional dummy button, hide empty/personal waiver card, trigger waivers only on real drift/conflicts via dialog + Revoke, and wire runtime enforcement.

---

## 4. `Mon Assistant`: Conversations, Tabs, Folders & Rendering

### 4A. Conversation Lifecycle & Tab Isolation (`WIP-UX-05`, `WIP-UX-08`, `WIP-UX-09`)
- **`WIP-UX-05` — Bug (P1): `Folder not found: <uuid>`**: `assistantFoldersAndPrefsStore.ts#L8-L15` stores `orcia.assistant_active_folder_id.v1` globally (not per `workspaceId`). `useInboxPanelController.ts#L55-L57, L112-L113` never resets `activeFolderId` on workspace switch; when `activeFolder === null`, the UI hides the badge (`AssistantStickyFooterBadges.tsx#L26`), yet `L175-L176` sends raw `activeFolderId` to `ensureThreadForTurn` → backend `create_thread_sql` (`_sql_assistant_folders_mutations.py#L31-L52`) returns 404. Also `useServerAssistantFolders.ts#L84, L96-L128` races global cached `folders`.
- **`WIP-UX-08` — Bug (P1): `+ Nouvelle conversation` No-Op**: `AssistantTopToolbar.tsx#L109-L118` → `inbox/index.tsx#L155` calls `threads.startNewThread(); streaming.resetStreamState("");`. Isolated local state `st.lastSubmittedPrompt` / `st.lastSubmittedFiles` / `st.localStoppedFlag` in `AssistantSpeedSelectorAndStreamView.tsx#L111-L112` (`AssistantSpeedSelectorHelpers.tsx#L50-L53`) is never reset, so `L161` (`activeUserPrompt || st.lastSubmittedPrompt`) keeps `<AssistantUserQuestionBubble />` (`AssistantActiveStreamContent.tsx#L92-L99`) on screen. `threads.startNewThread()` (`useServerAssistantThreads.ts#L201-L204`) is a no-op when `activeConversationId` is already `null`; `onNewConversation` also fails to switch to `Discussion active`, clear `activeFolderId`, `governanceFeedback`, or `bgSnapshot.activeThreadId` (`useAssistantStreamingTurn.ts#L113-L135`).
- **`WIP-UX-09` — Bug / UX Layout: All 3 Tabs Render Full Chat Canvas**: Story 29.5 (`epic-29.md#L101-L122`) wired `<OrciaTabStrip>` (`AssistantTopToolbar.tsx#L40-L90`) to old toggle booleans (`useInboxPanelController.ts#L58-L60`), leaving `inbox/index.tsx#L143-L289` stacked: `SavedConversationsPanel` **above** (`InboxActiveTraceAndTurns.tsx#L112-L120`), `assistant-stream-card` **unconditional** (`index.tsx#L172-L242`), and `AssistantFoldersAndCollaborativeThreadView` **below** (`InboxAuxiliaryPanels.tsx#L125-L171`), contradicting `DESIGN.md#L88, L203-L210`. **Advice**: Isolate each tab's body (or evaluate a collapsible left conversation/folder rail during `/grill-me`).

### 4B. Folders UX & Triple-Rendered Reply (`WIP-UX-14`, `WIP-UX-15`)
- **`WIP-UX-14` — Bug + UX Clutter: Triple Reply & Ghost `"Brouillon de Document"`**: `inboxCitationHelpers.ts#L187-L210` (`if (!hasServerEvidence && activeFolderTitle === null) return null`) fires **whenever any folder is active**, even with 0 sources/glossary/tools. `InboxAuxiliaryPanels.tsx#L173-L190` + `AssistantCitationPillsAndArtifactCard.tsx#L104-L109` dump raw unformatted Markdown (`sanitizedResponseText`) above a `<pre>` `"Brouillon de Document : <folder> DRAFT"` holding the same text — rendering the reply **3×** with `"0 sources consultées · 0 termes du Glossaire"`. **Fix**: Remove duplicated raw text wall; show collapsible citations **inside** the assistant bubble only when non-empty; make `"Poursuivre dans un Processus / Créer un brouillon"` an explicit toolbar action.
- **`WIP-UX-15` — UX Redesign: Inverted `Dossiers` Panel**: `AssistantFoldersAndCollaborativeThreadView.tsx#L128-L247` + `InboxAuxiliaryPanels.tsx#L133` (`defaultNotesOpen={true}`) stack active-folder pills (duplicating composer chip), notes textarea, create input, and folder cards upside down, without listing **conversations in the folder**. **Fix**: Inside the isolated `Dossiers` tab, use a Master-Detail layout: Left = `Mes Dossiers (N)` + `+ Nouveau dossier`; Right = header + `+ Nouvelle discussion dans ce dossier` CTA + `Conversations du dossier` + compact `Instructions du dossier`.

---

## 5. AI Capabilities, Agents Handoff & Pack Activation (`WIP-UX-06`, `WIP-UX-07`, `WIP-UX-20`, `WIP-UX-21`)

- **`WIP-UX-06` — No Embedding Info Pill**: `useActiveEmbeddingModelStatus.ts#L17-L54` checks `GET /api/v1/settings/ai-models/mappings?is_active=true` for an active, non-draining `GLOBAL` `embedding` model (`AssistantNoEmbeddingBanner.tsx#L13-L57`). Copy (*"Dialogue direct & glossaire actifs · Recherche documentaire inactive"*) obscures cause and impact.
- **`WIP-UX-07` — Tools Unsupported Warning + `Rapide` Lock**: `useInboxPanelController.ts#L199` computes `supportsTools = hasHubSupportsTools && streaming.supportsTools`. When `false`, `AssistantModelAndEffortPopover.tsx#L164-L213` disables `Standard`/`Approfondi` and locks `Rapide` (blocking connectors like GitHub). Causes: `infer_default_supports_tools` (`ai_models_capabilities.py#L24-L45`) returns `False` for default Gemini preset `gemini_native` (`settingsAiModelsPresets.ts#L47-L51`) and non-`/v1` Ollama; migration `20261122_266a` defaulted `FALSE` until re-tested; snapshot-only `llmTiers` lack Hub rows; Admin modal (`useAiModelConfigModalState.ts#L196-L231`) omits `supports_tools` / override. UX omits model name, explanation, and CTA link.
- **`WIP-UX-20` — Bug (P1): `"Utiliser dans Mon Assistant"` Reuses Old Thread & Error Wipes Prompt**: `catalog/index.tsx#L210-L213` (`onUseAgentInAssistant`) writes `writeAssistantPrefillPrompt` and navigates to `/assistant` without starting a new thread or switching to `Discussion active`. On send, `AssistantSpeedSelectorAndStreamView.tsx#L114` clears `promptText`; on backend error, `isGenerating` resets to `false` and `inbox/index.tsx#L199-L203` sets `hideDuplicateCompletedStream = true` (since `activeConversation.turns.length > 0`), **hiding the failed question completely**. **Fix**: Start a fresh thread on `"Utiliser dans Mon Assistant"` and preserve/restore failed prompts.
- **`WIP-UX-21` — UX Flow + Bug: Unclear Pack-Activation Dead-End & Hidden Packs UI**: `redacteur-documentation-orcia` requires pack `orcia-docs`, inactive on new workspaces (`BEST-PROJECT`). `_sql_workspace_pack_views.py#L229` raises raw English + UUID (`Pack 'orcia-docs' must be activated in workspace '<uuid>' before execution.`); `Mes Agents` ignores workspace pack state; `<WorkspacePacksTabSection />` is buried inside `Mes Espaces` → Tab 5 `Membres & Équipe` (`WorkspaceMembersAndSettingsTab.tsx#L204`). **Fix**: Translate error with workspace name + inline 1-click **`Activer le pack`** CTA (or role notice), show pack status in `Mes Agents`, and relocate Packs out of `Membres & Équipe`.

---

## 6. Repository-Wide Confidentiality Scrub (`WIP-UX-10`)

- **Exact terms (`bgpn` | `moncompte` | `ds3c`)**: **22 tracked files**, **75 occurrences**, **0 Alembic migrations**: `bgpn` (6 files, 10 hits — docs/reports/manifests only); `moncompte` (6 files, 28 hits — tests + 2 reports); `ds3c` (11 files, 37 hits — `feature_admin_catalog_settings_labels_fr.ts#L72-L73`, 6 test files, 4 reports).
- **Variant split (`mon[-_ ]compte`, 123 files / 338 hits)**: (1) **Project/pack codename (~30 files — must scrub)**: `packs/sdlc/workflows/vsm-mon-compte-idea-to-prod.yaml` (filename + content), `packs/sdlc/*`, `packages/orcia-connectors/` (`mon-compte/crl-back`, `MON-COMPTE`), `process_catalog_*` / `process_studio_ui_labels_*`, E2E/unit tests, `specs/`, `docs/`; (2) **Generic French UI `"Mon Compte"` (= My Account, ~90 files — decision)**: confirm whether to keep or rename (e.g. `"Mon Profil"`, regenerate `openapi.json`, rename 2 report files `17-4-*`, `20-3-*`).
- **Zero-`grep` protocol**: Edit source reports/`tlr_index_legacy.json` and regenerate `README.md`/`orciaSiteManifest.ts`/`site-catalog` via `pnpm site:sync && pnpm site:check` (`R-CORE-11`); check `git ls-files` filenames; redact/remove this WIP file before final verification (use bracketed `[b]gpn`/`[m]oncompte`/`[d]s3c` in any CI guard); reset local PG18 via `pnpm db:reset`. Run as a **dedicated post-merge PR on `main`**.

---

## 7. Suggested Remediation Tracks

- **Track A — Quick-Win Fixes** (independent, low risk): `WIP-UX-03d`, `WIP-UX-04`, `WIP-UX-05`, `WIP-UX-08`, `WIP-UX-09` (tab-gating), `WIP-UX-11`, `WIP-UX-12` (gate PII with `canConfigurePlatform`, fix `X/N` & row grid), `WIP-UX-14` (gate citation card on real evidence/artifacts, drop raw text wall), `WIP-UX-17` (`"Équipe ()"`), `WIP-UX-18` (`"Sources"` / `"Livrables"`), `WIP-UX-20`, `WIP-UX-21` (French pack error with workspace name).
- **Track B — AI Capabilities & Assistant Status UX**: `WIP-UX-07` (Gemini native/Ollama presets + Admin override) & `WIP-UX-06` (clearer status banner).
- **Track C — Product / UX Redesign** (`/grill-me` or `bmad-correct-course`): `WIP-UX-01`, `WIP-UX-02`, `WIP-UX-03` (+ `ACTION_ITEM-28.1`), `WIP-UX-09` (tabs vs rail), `WIP-UX-12` (role onboarding + cross-role prerequisite pattern), `WIP-UX-13` (simplify Cockpit + update E2E `19-orchestration*`), `WIP-UX-14` + `WIP-UX-15` (Master-Detail `Dossiers` + inline bubble citations), `WIP-UX-16`, `WIP-UX-17` (`/ontology` vs Tab 4), `WIP-UX-19` (contextual real waivers + revoke + runtime enforcement), `WIP-UX-21` (1-click pack activation & relocate Packs UI).
- **Track D — Dedicated Post-Merge Scrub PR**: `WIP-UX-10`.

---

## 8. Locked Design Decisions (`D1`–`D5` — Spaces UX Grill)

- **`D1` — 2-Level Space Navigation (~260px total)**: Remove global sidebar `Espace actif` (`Tous mes espaces`) dropdown (`WIP-UX-01`). Level 1 keeps global entries (`Cockpit`, `Mon Organisation`, `FinOps`, `Administration`, `Aide`) + **`Mes Espaces`** list (`🔒 Mon espace personnel` + Team Spaces, capped/searchable when many) + `+ Nouvel espace` (`WIP-UX-16`). Clicking a Space auto-collapses Level 1 to a `60px` icon rail and opens a `200px` Level-2 vertical sidebar with the full Space menu: `Assistant`, `Processus`, `Agents`, `Sources` (`WIP-UX-18`), `Livrables` (`WIP-UX-18`), `Glossaire`, `Packs`, `Paramètres` (eliminating the nested 5-tab bar).
- **`D2` — 1 Auto Personal Space + Minimal `+ Nouvel espace`**: Keep exactly 1 auto-provisioned `Mon espace personnel` per user (`AD-16`). `+ Nouvel espace` creates Team Spaces only with **Name + Billing Team only** (drops `WIP-UX-02` lifecycle phase, `WIP-UX-03` manual `Privé`, and `WIP-UX-04` scope banner).
- **`D3` — Defer Folders (`WIP-UX-05`, `WIP-UX-15`, folder-triggered `WIP-UX-14`)**: Space = main shared team/domain context (e.g., *RH — BU France*); Folders = future *Projects* inside a Space. Drop all Folder UI in `Mon Assistant` now while keeping backend API/PG18 intact; track `"Folders as Projects inside a Space"` as a deferred `action_item`.
- **`D4` — Strict Per-Space Pack Governance + Dedicated `Packs` Explorer (`WIP-UX-21`)**: Both Team Spaces and Personal Space include the Level-2 **`Packs`** explorer screen. `Agents` and `Processus` inside a Space strictly show only capabilities from Packs activated in that Space (plus custom Space items). Empty `Agents`/`Processus` display a role-aware empty state (`Activer des packs →` for Team Leads / Personal Space owner; neutral cross-role prerequisite notice per `WIP-UX-12` for Contributors). Pack cards show required Sources upfront and allow immediate activation with a soft **`Sources à relier`** badge + inline link to `Sources` instead of hard-blocking with `422`.
- **`D5` — Retire Half-Wired & Duplicate Surfaces**: Hide `Confidentiel` until member-invite UI is implemented (`ACTION_ITEM-28.1` item 4); retire standalone duplicate `/ontology` (`WIP-UX-17`, keeping Glossary per Space + Org); rename tabs to `Sources` & `Livrables` (`WIP-UX-18`).

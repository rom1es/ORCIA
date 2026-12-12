# 🎨 Exhaustive Visual & UX/UI Audit `23.7-sally` — Frozen Epic 23 E2E Campaign (`desktop-cockpit`, `1440×900`)

- **Auditor**: 🎨 **Sally** — UX Designer & Direction C UI Specialist (`bmad-agent-ux-designer`)
- **Branch / Frozen Commit**: `feat/epic-23-remediation-pg18-sse-direction-c` (`dd2d382` — zero application code modifications)
- **Inspected Scope**: **100% of the `58` PNG screenshots** generated under `./screenshots/` (`55` entries from `manifest.jsonl` covering `24` specs = `44` `passed`, `7` `failed`, `1` `timedOut`, `3` `skipped` `mobile-only`, plus `3` milestone screenshots `milestone-*.png`) at Desktop resolution `1440×900` (and full-page `1440×1056..1563`).
- **Applied References**:
  - [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) (Direction C Sobriety — 4 Zones, semantic tokens, 5 UI pillars, 19 signature components)
  - [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md) (6 UX rules, 3 zero-jargon microcopy invariants, Mobile Companion)
  - [`bilan-execution-tests-e2e-epic-23.md`](./bilan-execution-tests-e2e-epic-23.md) & [`manifest.jsonl`](./manifest.jsonl)
  - Previous audit: [`notes-audit-sally-ux.md` (Epic 22)](../e2e-campaign-epic-22/notes-audit-sally-ux.md)

---

## 1. Executive Summary & Breakdown by Severity (`P0` / `P1` / `P2` / `P3`)

### 1.1 Visual Inspection Coverage

| Metric | Campaign Volume | Inspected by Sally (`read_file`) | Inspection Rate |
| --- | ---: | ---: | ---: |
| **`passed` scenarios** (`18` 100% green specs + partial passes) | `44` | `44` | **100%** |
| **`failed` + `timedOut` scenarios** (`6` specs with failures/timeouts) | `8` (`7` failed + `1` timedOut) | `8` | **100%** |
| **`skipped` scenarios (`mobile-only`)** | `3` | `3` | **100%** |
| **Milestone screenshots (`milestone-*.png`)** | `3` | `3` | **100%** |
| **Total PNGs on disk** | **`58`** | **`58`** | **`100%`** |

> **Factual Note on `CAP-042` & Mobile Companion (`390×844`)**:
> In accordance with `ACTION_ITEM-23.6` ([`sprint-status.yaml`](../../sprint-status.yaml)) and the [execution summary](./bilan-execution-tests-e2e-epic-23.md), the `--project=mobile-companion` (`390×844`) project and capability `CAP-042` are **explicitly deferred out of Epic 23 scope** (`3` tests skipped on Desktop: `#14`, `#25`, `#27`). Consequently, no authenticated mobile surface (3-tab bottom bar, horizontal overflow checks on `/finops`, `/processes`, `/assistant`, Desktop redirects) was executed or visually inspected in this campaign.

### 1.2 Global Direction C Verdict (Epic 22 → Epic 23)

The functional and visual leap between Epic 22 and Epic 23 is substantial: removing the `resetDay0()` cascade and `HTTP 401` errors finally allowed inspecting all **24 complete specs** on Desktop (`44 / 52` executed scenarios `passed`, `84.6%`), including the review Focus view, `#6D28D9` / `#D97706` cards, `Mon Assistant` SSE streaming, Studio v2, `Configuration` (6 tabs), `/finops`, `/catalog`, `/ontology`, `/showcase`, and `/wizards`.

**Major visually verified wins:**
- **Elimination of pre-admin Day-0 ghosts**: no more ghost profile `AP Administrateur de la ...`, no more `Notifications 4` badge before admin creation, no more duplicate `Annuler (Esc)` in the Day-0 modal (replaced by a single `Fermer`), and no more fake `••••••••••••••` mask in password fields (empty `OrciaPasswordInput` with eye icon).
- **4-Zone Shell & Direction C `/login`**: the `O ORCIA` logo is back at the top of Zone 1, `TopHeaderBar` no longer has a duplicate `Espace` pill or truncated placeholder (`Rechercher... (⌘K)`), the session splash displays logo + spinner, and `/login` (`milestone-login-screen-and-password-eye.png`) is clean, sober, and compliant.
- **`Accostage 0/6 → 4/6` & Empty-State Cockpit Sobriety**: the unified `6`-milestone scale actually progresses (`0/6`, `1/6`, `2/6`, `4/6`), and the post-admin Cockpit (`01 #5`, `shell #52`) now fits in **2 cards** (`<= 3` blocks ✅).
- **Streamlined `Mon Assistant` & Structured Zone 4**: removal of `(0)` on `Conversations sauvegardées` / `Dossiers`, replacement of `embedding` with `Modèle de recherche sémantique requis`, and implementation of the **4 `DESIGN.md` blocks** in Zone 4 (`À quoi sert cet écran ?`, `EN N GESTES`, amber `UN EXEMPLE RÉEL` box, `CE QUI COINCE SOUVENT`) with collapsed `▸ Détails techniques` drawer and `Défiler pour voir la suite ↓` indicator.

**On the other hand, inspection of the `24` specs surfaces `17` residual UX/UI defects** broken down as follows:

| Severity | Count | Identifiers |
| --- | ---: | --- |
| **`P0` — Blocker** | **`1`** | `UX23-01` |
| **`P1` — Major** | **`9`** | `UX23-02`, `UX23-03`, `UX23-04`, `UX23-05`, `UX23-06`, `UX23-07`, `UX23-08`, `UX23-09`, `UX23-10` |
| **`P2` — Moderate** | **`5`** | `UX23-11`, `UX23-12`, `UX23-13`, `UX23-14`, `UX23-15` |
| **`P3` — Minor** | **`2`** | `UX23-16`, `UX23-17` |
| **Total `UX23-*` gaps** | **`17`** | *(+ out-of-scope note `CAP-042` / `ACTION_ITEM-23.6`)* |

---

## 2. Consolidated Table of `UX23-*` Gaps (`P0` / `P1` / `P2` / `P3`)

| ID | Severity | Component(s) Affected | Exact PNG Screenshot(s) | Precise Visual & Ergonomic Finding | UX / UI Recommendation |
| --- | :---: | --- | --- | --- | --- |
| **`UX23-01`** | **`P0`** | `GatesAdaptiveHumanReviewSection` (`apps/web/src/features/gates/GatesAdaptiveHumanReviewSection.tsx`) | `06-gates-review-and-anti-rubber-stamping/...--failed.png` (`#15`), `19-orchestration-whatif-replay-and-gates/...--failed.png` (`#47`) | After cold F5 on `/gates`, the `Point de contrôle : Validé` status, 4-block briefing (`Hypothèses relues`), and Section 1 (`Approuvé`) return, but **the entire external Jira staged-action tracking card/badge (`EXECUTED`) disappears from the screen and DOM**: the user has no visual proof of post-validation execution. | Rehydrate the staged Jira action state and card from PostgreSQL via `GET` on `/gates` mount and display it persistently under `Validation Section par Section`. |
| **`UX23-02`** | **`P1`** | `UserSettingsModalDialog`, `UserSettingsMcpTokensTab` (`packages/ui/src/primitives/UserSettingsModalDialog.tsx`, `UserSettingsMcpTokensTab.tsx`) | `14-auth-2fa-account-and-profile/...--popup-compte-utilisateur-parametres-5-onglets...--passed.png` (`#30`), `16-ai-models-reindex-connectors-and-broker/...--connecteur-socle-secret-write-only...--passed.png` (`#36`) | In the `Paramètres du compte` modal, the vertical bar of 5 tabs (`Général` to `Clés IDE & MCP`) leaves a **large empty white space to its right** because the active tab content starts *below* the menu instead of side-by-side in 2 columns. This squeezes the key list (`VSCode E2E`) and the red `Révoquer` button against the bottom edge (imminent clipping with 2+ keys). | Switch the `UserSettingsModalDialog` body to a 2-column grid/flex (`200px` left sidebar nav + `1fr` scrollable content on the right) to reclaim ~220 px vertically and give `Révoquer` breathing room. |
| **`UX23-03`** | **`P1`** | `AgentDetailAndSandboxModal`, `AgentSixBlocksKnowledgeToolsGuardrailsSections` (`packages/ui/src/components/AgentDetailAndSandboxModal.tsx`, `AgentSixBlocksKnowledgeToolsGuardrailsSections.tsx`) | `08-agents-skills-persistence/...--un-agent-configure-sur-les-6-blocs...--passed.png` (`#17`) | The `⚙ Agent E2E Conformité` modal takes up nearly the entire viewport height (`900px`): the heading `■ Bloc E — Boîte à Outils (Toolbox MCP) & Compétences (Skills)` is **clipped horizontally under the top sticky bar**, the slug `@agent-e2e-conformit` is truncated at 19 characters, and `Banc de Test Intégré` + `⚡ ▶ Exécuter l'Agent` touch the bottom edge with no fixed modal footer for saving. | Add `padding-top` below the modal sticky header, constrain `max-h-[82vh]` with a dedicated internal scroll area and fixed sticky save footer, and avoid truncating `@slug` in the badge. |
| **`UX23-04`** | **`P1`** | `FinopsGovernanceDashboardView` (`packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx`) | `12-finops-and-audit-provenance/...--bureau-activity-et-finops-etat-vide...--passed.png` (`#24`) | On empty-state `/finops`, the selected tab `Par Modèle et Niveau d'effort` renders **medium blue text on a pastel/medium blue background** (visual contrast `< 3:1`, nearly illegible — non-compliant with WCAG 2.2 AA), whereas in `13 #26` the active tab `Maîtrise humaine et Qualité` properly uses `#2563EB` background with `#FFFFFF` text. | Align empty-state active/disabled `/finops` tab states on the `#2563EB` / `#FFFFFF` token (`>= 4.5:1`) or a clearly differentiated, legible disabled state. |
| **`UX23-05`** | **`P1`** | `TopHeaderSearchCommand`, `TopHeaderSearchResultsPane` (`packages/ui/src/primitives/TopHeaderSearchCommand.tsx`, `TopHeaderSearchResultsPane.tsx`) & `docs/help/en/` | `10-command-palette-search/...--la-recherche-federee-vitesse-2-aboutit-cote-api--passed.png` (`#20`) | In the `⌘K` palette, each help result displays a blue `#2563EB` button containing the red emoji `❓` (`Ouvrir ❓ Aide`) with **very poor red-on-blue contrast**, clashing with the design system's line icons. Additionally, results mix the French article (`Catalogue Fédéré...`) and its **English duplicate** (`Federated Catalog: resources, versions, and reuse`). | Replace the red `❓` emoji with a white line SVG icon (`OrciaIcon`) inheriting `currentColor`, and filter `HelpArticle` search results by active language (`fr` / `en`). |
| **`UX23-06`** | **`P1`** | `WorkspaceDnaAndWaiversSection`, `WorkspaceStudioCardsAndDetailView` (`apps/web/src/features/workspaces/WorkspaceDnaAndWaiversSection.tsx`, `WorkspaceStudioCardsAndDetailView.tsx`) | `11-screens-smoke-without-server-errors/...--chaque-ecran-authentifie-se-charge-au-jour-0...--passed.png` (`#21`) | On Day-0 `/spaces` (`0` workspaces created), below the empty state `"Aucun Espace de Travail ne correspond à ce filtre..."`, **an entire ghost panel still appears** with technical slug `default-ws`, line `Emplacement d'enregistrement des livrables :: orcia://workspaces/default-ws/artifacts`, and the 5 sub-tabs (`1. Vue d'ensemble`..`5. Membres & Équipe`). | Hide the entire workspace detail panel (`WorkspaceDetailTabsPanel` / `WorkspaceDnaAndWaiversSection`) while no real workspace exists or is selected (zero `default-ws` fallback). |
| **`UX23-07`** | **`P1`** | `ProgressiveDay0AccostageBanner`, `PlatformOnboardingChecklistCard` (`packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`, `apps/web/src/features/cockpit/PlatformOnboardingChecklistCard.tsx`) | `14-auth-2fa-account-and-profile/...--mot-de-passe-temporaire-d-un-compte-invite...--passed.png` (`#29`), `15-organization-iam-secops-inbox-and-observer/...--bu-equipe-invitation-scopee...--passed.png` (`#31`) | When logged in as `Claire Invitée` (`Contributeur`) or `Marc Lead BU` (`Responsable de Direction (BU)`), the `Étape 1 : Compte Administrateur de la plateforme` card displays `Administrateur de plateforme initialisé ✓ Claire Invitée` (or `Marc Lead BU`), misattributing the administrator title to the signed-in collaborator; moreover, step `2. Connexion des Modèles IA` remains visible to roles without admin privileges. | Display the actual platform administrator's name (or a generic label without a misleading personal name) and tailor Cockpit onboarding steps to the connected role's actual permissions. |
| **`UX23-08`** | **`P1`** | `AiModelReindexPanel`, `ArbitrationTieBreakCard`, `CockpitUpstreamChallengePanel`, `RemoteServiceTestBenchAndMcpExposureView`, `PermissionBrokerCard`, `GatesAdaptiveHumanReviewSection`, `InboxNotificationsCenterView`, `CatalogExplorerPanel`, `WorkflowStudioSection` | `03 milestone-human-led-anchor-violet.png`, `03 milestone-arbitration-tiebreak-amber.png`, `06 #15`, `15 #34`, `16 #35`, `16 #37`, `18 #41`, `18 #45`, `19 #47` | **Architecture leaks, raw enums, unrendered Markdown, and NFR metrics in UI**:<br>- `/settings?tab=models` (`16 #35`): `(AD-24.7)`, `COMPLETED (100%)`.<br>- `/cockpit` (`03` milestones): `PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `(OPT_A_SPOT_15M)`, `(OPT_B_LOCK_48H)`, `frame-architecture-intent`, `PM_BUSINESS`, `axiom-l1-strategic-asset-immutable-schema`.<br>- `/agents` (`18 #45`): `1_NETWORK_TLS_ANTI_SSRF`, `2_AUTHENTICATION`, `3_CONTRACT_DISCOVERY`, `4_HOT_DRY_RUN`, `PASS`.<br>- `/assistant` (`16 #37`): raw Markdown (`###`, `` ` ``, `**`), `HTTP 403`, `(Step 1 • fetch_repo)`, URL-encoded URI `jira://IAM/...%3A%2F%2F...`.<br>- `/gates` (`06 #15`, `19 #47`): `Garde-fou < 15 s`, `step-architecture-gate`, `persistance PostgreSQL 18`, `PASS de la Gate`.<br>- `/inbox` (`15 #34`): `'inbox-review-step'`, `Synchronisation : 0.5 ms`.<br>- `/catalog` (`18 #41`): dashed box with bare `0`, `depth=0 :`, `depth=1 :`. | Translate 100% of enums/statuses into business French via `i18n` dictionaries, purge `(AD-24.7)`, `PostgreSQL 18`, `< 15 s`, `0.5 ms`, and `depth=*`, pass `PermissionBrokerCard` tips through `FormattedMarkdownContent`, and show a readable empty-state sentence instead of bare `0` on `/catalog`. |
| **`UX23-09`** | **`P1`** | `ShellContainer`, `ShellContextualHelpColumn`, `FourZoneDirectionCShell` (`apps/web/src/components/ShellContainer.tsx`, `ShellContextualHelpColumn.tsx`, `packages/ui/src/primitives/FourZoneDirectionCShell.tsx`) | `15-organization-iam-secops-inbox-and-observer/...--centre-de-notifications...--passed.png` (`#34`), `21-assistant-citations-v5-audit-help-showcase/...--centre-d-aide-contextuelle...--passed.png` (`#51`), `15-...--mode-observateur...--passed.png` (`#33`) | **Navigation / Breadcrumb / Zone 4 desynchronization**:<br>- On `/inbox` (`15 #34`), the breadcrumb displays `ORCIA > Mon Assistant > Décisions`, the Sidebar highlights `Mon Assistant`, and Zone 4 loads the `Mon Assistant` help article instead of an Inbox article.<br>- On `/showcase` (`21 #51`), the breadcrumb says `ORCIA > Aide > Présentation ORCIA`, but the Sidebar highlights `Cockpit` instead of `Aide`.<br>- On `/organization` (`15 #33` observer), the breadcrumb shows `ORCIA > Configuration > Mon Organisation` while `Configuration` is absent from the Sidebar.<br>- Globally, the `[Espace]` segment is missing from the `TopHeaderBar` breadcrumb (`DESIGN.md` §2.1). | Align the Zone 4 router and Sidebar highlight on `/inbox` and `/showcase`, attach read-only `/organization` under a coherent path outside the hidden menu, and inject the active Workspace into the breadcrumb when a workspace is selected. |
| **`UX23-10`** | **`P1`** | `PacksRegistryPage` (`apps/web/src/features/settings/packs/PacksRegistryPage.tsx`), `WorkspaceStudioCardsAndDetailView` | `18-catalog-packs-wizards-and-mcp-bench/...--registre-des-packs-declaratifs...--passed.png` (`#43`), `17-workspace-sources...--rattachement-source-code...--passed.png` (`#38`) | In `/settings/packs` (`18 #43`), the 2nd KPI mini-card of `Pack Ingénierie Logicielle & SDLC` abruptly clips `Compétences` into `4 Compéte` against its right border. Furthermore, singulars take an erroneous `s` (`1 Chaînes`, `1 Agents`, `1 Compétences`, `1 Validations` on `#43`; `1 Sources rattachées` on `#38`), and connectors/agents expose raw names (`mcp:atlassian-jira (read, write_preview)`, `crl-etude-archi`). | Widen the 5 mini-counter grid (`grid-cols-2 sm:grid-cols-3` or reduced padding + untruncated `Compétences` label), fix `n <= 1` pluralization, and display business labels for connectors and agents. |
| **`UX23-11`** | **`P2`** | `StudioCopilotSidebar`, `WorkspaceStudioCardsAndDetailView`, `IamSecopsExceptionForm` (`apps/web/src/features/processes/studio/StudioCopilotSidebar.tsx`, `apps/web/src/features/workspaces/WorkspaceStudioCardsAndDetailView.tsx`, `apps/web/src/features/admin/iam/IamSecopsExceptionForm.tsx`) | `09 #18`, `20 #48`, `20 #49` (`/processes/studio/...`); `07 #16`, `11 #21`, `17 #38`, `17 #40` (`/spaces`); `15 #32` (`/settings?tab=iam`) | **Field and selector truncations at `1440×900`**:<br>- Studio (`09 #18`, `20 #48/#49`): placeholder `Ex : Ajouter un contrôle de p` cut off in the input next to `Demander`.<br>- Workspaces (`07 #16`, `11 #21`, `17 #38/#40`): placeholder `Rechercher un espace ou une équ` cut off in the filter bar.<br>- IAM SecOps (`15 #32`): label `Plateforme entière (toutes les directi` clipped in the `Périmètre cible (« Sur quoi ? »)` `<select>`. | Shorten placeholders (`Ex : Ajouter un contrôle...`, `Rechercher un espace...`) or provide sufficient minimum width (`min-w`) / stack `input` + button in the Studio side panel and widen IAM form columns. |
| **`UX23-12`** | **`P2`** | `docs/help/fr/agents.md`, `docs/help/fr/ontology.md` / `ShellContextualHelpColumn` | `08 #17`, `18 #45` (`/agents`), `17 #39` (`/ontology`) | On `/agents`, the amber `UN EXEMPLE RÉEL` box in Zone 4 renders a **literal unformatted backtick**: `puis l'appelle directement depuis Mon Assistant via <code>@</code>.` On `/ontology` (`17 #39`), the help article title shows `promotions L4 → L1`, internal architecture jargon that is hard for a business user to understand. | Replace `<code>@</code>` (backticked) with `« @ »` (or `<code>@</code>`) in `docs/help/fr/agents.md` (and check all help `.md` files), and rephrase `promotions L4 → L1` as `de l'Espace à l'Entreprise`. |
| **`UX23-13`** | **`P2`** | `FourZoneDirectionCShell` (`packages/ui/src/primitives/FourZoneDirectionCShell.tsx`) | `01 #5`, `10 #19`, `10 #20`, `11 #22`, `15 #31`, `16 #37`, `18 #43`, `shell #52`, `shell #54` (`1440×1056` to `1440×1563`) | On the 9 screenshots exceeding `900 px` height (`fullPage`), Zone 1 (Sidebar) and Zone 4 (Help) cut off sharply at `y = 900 px` and Zone 3 clips its bottom block (`Accès rapides` on Cockpit, `Processus du Pack ORCIA` on `/settings/packs`), while a **`156` to `663 px` tall empty `#EAF2FB` band** extends unnecessarily below `y = 900 px`. | Fix the height/overflow model of the `FourZoneDirectionCShell` root container (`h-screen overflow-hidden` on shell vs. `min-h-screen` of an inner wrapper) to eliminate the double scroll context / ghost height. |
| **`UX23-14`** | **`P2`** | `FinopsKpiStrip`, `StreamlinedCockpitView` (`packages/ui/src/primitives/finops/FinopsKpiStrip.tsx`, `packages/ui/src/primitives/StreamlinedCockpitView.tsx`) | `13 #26` (`/finops`), `03 #10`, `03 milestone-human-led-anchor-violet.png`, `19 #46` (`/cockpit`) | On `/finops` (`13 #26`), the 4 KPI cards (`COÛT CONSOLIDÉ`..`ÉCONOMIES`) are **stacked vertically in 1 full-width column**, pushing the 4 tabs all the way down (`~850–900 px`) and hiding active tab content below the fold. On an active `/cockpit` (`03 #10`, `19 #46`), the `Guide de Démarrage` stays expanded at full height above counters and decisions, pushing and half-clipping the `Ouvrir l'atelier de relecture →` CTA at the `900 px` edge. | Arrange the 4 `FinopsKpiStrip` KPIs in a `grid-cols-2 xl:grid-cols-4` grid, and automatically collapse/compact the Cockpit onboarding card onto 1 line as soon as an active decision or run is present. |
| **`UX23-15`** | **`P2`** | `FourZoneSidebarRail`, `FirstBootAdminSetupModal`, `admin/index.tsx`, `SettingsPacksSection`, `WorkspaceStudioCardsAndDetailView` | `00 #2`, `01 #6`, `shell #53`, `shell #55` (Day 0); `14 #28`, `15 #32`, `18 #42` (`/settings`); `07 #16`, `17 #38` (`/spaces`) | **Minor structural inconsistencies in shell and sub-navigation**:<br>- On pre-admin Day 0, `Mes Espaces` remains active/black in Zone 1 while `Mon Assistant`, `Mes Processus`, `Mes Agents`, and `FinOps` are grayed out, and the mandatory admin creation modal exposes an ambiguous `Fermer` button.<br>- On `/settings`, the 6th tab `Mon Organisation` wraps alone onto a 2nd line; in `Packs Métiers` (`18 #42`), the active pack is shown twice (grid + bottom line).<br>- On `/spaces`, a 2nd internal breadcrumb duplicates the `TopHeaderBar` breadcrumb. | Uniformly gray out `Mes Espaces` before admin creation and clarify non-dismissibility (or explicit lock) on the Day-0 modal; adjust spacing of the 6 `/settings` tabs to fit on 1 row; remove the duplicate active-packs summary and the 2nd internal breadcrumb on `/spaces`. |
| **`UX23-16`** | **`P3`** | `apps/web/src/features/ontology/index.tsx`, `OrciaProductShowcaseSiteView`, `DurableWizardRunnerView`, `AiModelsMasterTable`, `WorkspaceStudioCardsAndDetailView`, LLM cassette | `17 #39` (`/ontology`), `21 #51` (`/showcase`), `18 #44` (`/wizards`), `02 #7` (`/assistant`), `16 #35` (`/settings?tab=models`), `07 #16` (`/spaces`) | **Textual polish & microcopy**:<br>- `/ontology` (`17 #39`): duplicated `<select>` option `Organisation (Global) · Organisation (Global)`.<br>- `/showcase` (`21 #51`): copy announces `3 espaces strictement séparés` vs. **`4` tabs** below, and a button exposes `(docs/site-catalog/index.html)`.<br>- `/wizards` (`18 #44`): button label `Créer un espace d'exemple prêt à l'emploi` vs. help `« Provisionner un espace de démonstration »`.<br>- `/spaces` (`07 #16`, `11 #21`): visible double space in the `Mes  Espaces` badge.<br>- `/settings?tab=models` (`16 #35`): `4 tiers cognitifs` (anglicism vs. `paliers`).<br>- `/assistant` (`02 #7`): cassette response starting with a lowercase letter (`synthèse conforme pour...`). | Deduplicate the `/ontology` option label, align `4` workspaces on `/showcase` without technical path, harmonize `/wizards` and Zone 4, fix the double space in `Mes Espaces`, and use `paliers`. |
| **`UX23-17`** | **`P3`** | Final E2E screenshot coverage (`00`, `04`, `07`, `17`, `20`) | `00 #3`, `00 #4`, `04 #12`, `07 #16`, `17 #40`, `20 #48`, `20 #49` | - `00 #3`, `00 #4`, and `04 #12` capture the `Chargement de la session...` loading screen (which now cleanly renders the `O ORCIA` logo and spinner ✅, but does not show a business surface).<br>- In `07 #16`, the test fails because `getByText('Espace E2E Comptabilité').first()` targets the hidden `<option>` of the Zone 1 `<select>` even though the card is clearly visible.<br>- In `20 #48`, the final screenshot stays on the Studio and shows neither the 11-step VSM map nor the HITL drawer; in `17 #40`, the bottom of the page (waivers / tripartite graph) is not visible in the capture. | Add milestone screenshots (`milestone-*.png`) on the 11-step VSM map, the HITL drawer, and the tripartite graph; scope E2E locators to `<main>` rather than global `.first()`. |

---

## 3. Detailed Screen-by-Screen Cards (`00`–`21` + `shell.spec.ts`)

### 3.1 Specs `00` & `01` — Stack Smoke, Session Splash & Day-0 Bootstrap (`#1`–`#6`)
- **Inspected screenshots (`6 / 6`)**:
  - `00-stack-smoke/...--l-api-fastapi-repond...--passed.png` (`#1`, `1440×900`, `/cockpit`)
  - `00-stack-smoke/...--apres-reset-jour-0...--passed.png` (`#2`, `1440×900`, `/`)
  - `00-stack-smoke/...--story-16-1...--passed.png` (`#3`, `1440×900`, `/cockpit`)
  - `00-stack-smoke/...--story-16-2...--passed.png` (`#4`, `1440×900`, `/cockpit`)
  - `01-day0-boot-and-f5-persistence/...--le-premier-administrateur-cree-survit-a-un-f5...--passed.png` (`#5`, `1440×1487`, `/`)
  - `01-day0-boot-and-f5-persistence/...--apres-reset-jour-0...--passed.png` (`#6`, `1440×900`, `/`)
- **Validated progress**:
  - Transition screen `#3` & `#4` upgraded with `O ORCIA` logo + `Chargement de la session...` spinner (no more bare Epic 22 text).
  - Day-0 modal (`#1`, `#2`, `#6`): complete removal of `AP Administrateur de la ...`, `Notifications 4`, duplicate `Annuler (Esc)` (replaced by a single `Fermer`), and fake `••••••••••••••` mask (empty fields with `OrciaPasswordInput` eye icon).
  - Post-admin Cockpit (`#5`): **2 main blocks** (`<= 3` ✅), `Accostage 1/6` consistent with `Étape 1 ✓ Alice Admin E2E`, 6 legible untruncated milestones, clean `TopHeaderBar` (`ORCIA > Cockpit`, full `Rechercher... (⌘K)`), Zone 4 equipped with the 4 `DESIGN.md` blocks and `▸ Détails techniques` accordion.
- **Gaps found**: `UX23-13` (empty `#EAF2FB` band below `y = 900px` on `#5` `1440×1487` cutting off the bottom of the 3 quick-access tiles and Zone 4), `UX23-15` (`Mes Espaces` not grayed out pre-admin and ambiguous `Fermer` button on Day-0 modal), `UX23-17` (`#3`, `#4` on splash).

### 3.2 Spec `02` — `Mon Assistant` (SSE Streaming & Folders) (`#7`–`#9`)
- **Inspected screenshots (`3 / 3`)**:
  - `02-assistant-streaming-and-folders/...--un-tour-d-assistant...--passed.png` (`#7`, `1440×900`, `/assistant`)
  - `02-assistant-streaming-and-folders/...--un-dossier-cree-dans-un-espace...--passed.png` (`#8`, `1440×900`, `/assistant`)
  - `02-assistant-streaming-and-folders/...--un-dossier-survit-au-redemarrage...--passed.png` (`#9`, `1440×900`, `/assistant`)
- **Validated progress**:
  - Complete disappearance of the false `HTTP 401` alert (`#7` passes with real SSE stream, `Réflexion pendant 0s >`, answer + action bar below the answer).
  - Clean header without `(0)` (`Conversations sauvegardées`, `Dossiers`, `Dossiers (1)`).
  - Zone 4 faithful to `/assistant` (`Mon Assistant : questions, dossiers et citations vérifiées`, mention aligned with `Polyvalent · Standard`).
  - Replacement of `embedding` with `Modèle de recherche sémantique requis` (`#8`, `#9`).
- **Gaps found**: `UX23-16` (cassette starting with lowercase `synthèse conforme pour...` in `#7`), and slight context mismatch in `#9` where the left selector reads `Tous les espaces` while `Dossier E2E PostgreSQL` is active at the bottom (bottom card touching the `900px` bottom edge).

### 3.3 Spec `03` — Human-Led Governance: Violet Anchor, Rewind & Amber Arbitration (`#10` + `2` milestones)
- **Inspected screenshots (`3 / 3`)**:
  - `03-human-led-anchor-and-arbitration/...--milestone-human-led-anchor-violet.png` (`1440×900`, `/cockpit`)
  - `03-human-led-anchor-and-arbitration/...--milestone-arbitration-tiebreak-amber.png` (`1440×900`, `/cockpit`)
  - `03-human-led-anchor-and-arbitration/...--survie-au-f5--passed.png` (`#10`, `1440×900`, `/cockpit`)
- **Validated progress**:
  - Both milestones clearly showcase Direction C chromatic differentiation: `✍️ RÉDACTION PERSONNELLE OBLIGATOIRE` card in Violet `#6D28D9` / `#F5F3FF` background with `(0/30)` counter and zero AI buttons; `⚖️ ARBITRAGE REQUIS` card in Amber `#D97706` / `#FFFBEB` background with Recommended Option A vs. Option B, estimated costs, and justification input.
  - In `#10`, `Accostage 4/6` accurately reflects the 4 completed milestones.
- **Gaps found**:
  - `UX23-08` (**P1**, high impact): `PENDING` / `RUNNING` badges, `Règle de départage: PAUSE_AND_ESCALATE`, `Retenir cette option (OPT_A_SPOT_15M)` / `(OPT_B_LOCK_48H)` buttons, and technical slug leaks (`frame-architecture-intent`, `delegate-remediation-subworkflow`, `axiom-l1-strategic-asset-immutable-schema`, `PM_BUSINESS`) in the upstream challenge card.
  - `UX23-14` (**P2**): Cockpit stacking during active execution (`#10`) half-clipping the `Ouvrir l'atelier de relecture →` button at `y = 900px`.

### 3.4 Spec `04` — Multi-Actor `Claim` & SSE Broadcast (`#11`–`#12`)
- **Inspected screenshots (`2 / 2`)**:
  - `04-multi-actor-claim-sse/...--a-prend-en-charge-une-tache...--passed.png` (`#11`, `1440×900`, `/cockpit` — rendered on `/login` for the 2nd actor/context)
  - `04-multi-actor-claim-sse/...--le-flux-sse-d-un-acteur-connecte...--passed.png` (`#12`, `1440×900`, `/cockpit` — `Chargement de la session...` splash)
- **Finding**: `/login` (`#11`) is clean with `O ORCIA` logo and password eye; `#12` captures the loading splash (`UX23-17`).

### 3.5 Spec `05` — `isDirty` Escape Guard & Mobile Companion (`#13`–`#14`)
- **Inspected screenshots (`2 / 2`)**:
  - `05-mobile-companion-and-rgaa/...--escape-sur-un-formulaire-modifie...--passed.png` (`#13`, `1440×900`, `/`)
  - `05-mobile-companion-and-rgaa/...--aucun-debordement-horizontal-sur-mobile...--skipped.png` (`#14`, `1440×900`, `/cockpit` — splash)
- **Finding**: `#13` demonstrates an excellent RGAA amber alert banner inside the Day-0 modal (`⚠ Modifications non enregistrées` + `Continuer l'édition` / red `#DC2626` `Quitter sans enregistrer`); `#14` is `skipped` (`ACTION_ITEM-23.6` / `CAP-042`).

### 3.6 Specs `06` & `19` — Gates, 4-Block Briefing, Anti-Rubber-Stamping & Jira Actions (`#15`, `#46`, `#47`)
- **Inspected screenshots (`3 / 3`)**:
  - `06-gates-review-and-anti-rubber-stamping/...--failed.png` (`#15`, `1440×900`, `/gates`)
  - `19-orchestration-whatif-replay-and-gates/...--instanciation-depuis-le-cockpit...--passed.png` (`#46`, `1440×900`, `/cockpit`)
  - `19-orchestration-whatif-replay-and-gates/...--validation-deterministe-sandbox...--failed.png` (`#47`, `1440×900`, `/gates`)
- **Validated progress**: The `Synthèse de Relecture avant Validation (4 Points Clés)` grid (`1. Résumé Exécutif`, `2. Points Clés & Vérifications Croisées`, `3. Décisions Proposées`, `4. Hypothèses Retenues`) + green `✓ Hypothèses relues` pill + `Validation Section par Section` (`Alt + ↑ / ↓`, `Section 1 Approuvé`) are clean, airy, and readable.
- **Gaps found**:
  - **`UX23-01` (`P0`)** on `#15` and `#47`: visual and DOM disappearance of the Jira action `EXECUTED` status/badge after cold F5.
  - **`UX23-08` (`P1`)**: title exposing `(Briefing 4 Blocs, Découpage & Garde-fou < 15 s)`, `step-architecture-gate`, `persistance PostgreSQL 18`, `PASS de la Gate`.
  - **`UX23-14` (`P2`)** on `#46`: same clipping of the `Ouvrir l'atelier de relecture →` button at `y = 900px` on `/cockpit`.

### 3.7 Spec `07` — Workspaces, Organization & F5 Persistence (`#16`)
- **Inspected screenshot (`1 / 1`)**:
  - `07-spaces-org-and-workspace-persistence/...--failed.png` (`#16`, `1440×900`, `/spaces`)
- **Finding**: The `Espace E2E Comptabilité` card (`Équipe de facturation : Equipe E2E`, selectors `Phase : Construction`, `Collectif d'équipe`, primary button `Travailler dans cet Espace`) is properly displayed and legible in `<main>`, visually confirming that the E2E failure comes from an ambiguous Playwright selector (`UX23-17`).
- **Gaps found**: `UX23-11` (truncated `Rechercher un espace ou une équ` placeholder), `UX23-15` (duplicate internal breadcrumb), `UX23-16` (double space `Mes  Espaces`).

### 3.8 Spec `08` — 6-Block Agents & Skills (`#17`)
- **Inspected screenshot (`1 / 1`)**:
  - `08-agents-skills-persistence/...--passed.png` (`#17`, `1440×900`, `/agents`)
- **Finding**: Rich form (read-only tools vs. `Écrire (Write-Preview)`, safety rules, integrated test bench `Conditions réunies : 6/6`).
- **Gaps found**: **`UX23-03` (`P1`)** (`■ Bloc E...` title clipped under the modal header, `@agent-e2e-conformit` truncated, full-height modal with no visible save button at bottom), `UX23-12` (backtick `` `@` `` in Zone 4).

### 3.9 Specs `09` & `20` — Process Studio v2, VSM Value Stream, Autonomy & FinOps (`#18`, `#48`, `#49`)
- **Inspected screenshots (`3 / 3`)**:
  - `09-pack-builder-and-contextual-help/...--passed.png` (`#18`, `1440×900`, `/processes/studio/wf-01-qualification-prd`)
  - `20-process-studio-v2-finops-and-log-sink/...--catalogue-agents-avec-pont-assistant...--failed.png` (`#48`, `1440×900`, `/processes/studio/wf-01-qualification-prd`)
  - `20-process-studio-v2-finops-and-log-sink/...--contrat-d-autonomie...--failed.png` (`#49`, `1440×900`, `/processes/studio/wf-01-qualification-prd`)
- **Validated progress**: Studio v2 is visually clear and well structured: top bar `← Retour à Mes Processus`, `Voir l'Étape 01 dans la chaîne de valeur`, `En préparation · v1.0.0-draft` / `Actif · v1.0.1` badge, cyan `Autonomie signée` badge (strict adherence to `UX-DR17`: no violet on autonomy ✅), `Processus piloté par l'objectif` vs. `par les jalons` selector, and green `Déclencheur enregistré et activé pour ce processus.` banner in `#49`.
- **Gaps found**: `UX23-11` (`Ex : Ajouter un contrôle de p` truncated in `StudioCopilotSidebar` across all 3 screenshots), snake_case `demande_source` on `#18`/`#48` (fixed to `Demande initiale` on `#49`), `UX23-17` (`#48` final screenshot does not show 11-step VSM or HITL drawer).

### 3.10 Spec `10` — Federated Search Palette `⌘K` (`#19`–`#20`)
- **Inspected screenshots (`2 / 2`)**:
  - `10-command-palette-search/...--ctrl-k-ouvre-la-palette...--passed.png` (`#19`, `1440×1487`, `/cockpit`)
  - `10-command-palette-search/...--la-recherche-federee-vitesse-2...--passed.png` (`#20`, `1440×1487`, `/cockpit`)
- **Validated progress**: Floating palette is well centered and clear (`🔍`, 3 pills `📍 Cet écran` / `📦 Cet Espace` / `🌐 Tous mes Espaces`, `PASSAGES PROCHES PAR LE SENS` section, `Tab / ↵ / ⌘↵` shortcut bar, and fallback link `💬 Poser la question « agents » à Mon Assistant →`).
- **Gaps found**: **`UX23-05` (`P1`)** (red-on-blue `Ouvrir ❓ Aide` button + English duplicate `Federated Catalog...` in FR list) and `UX23-13` (empty background below `900px` on `1440×1487`).

### 3.11 Spec `11` — Error-Free Screens Smoke & `/login` Screen (`#21`–`#22` + milestone)
- **Inspected screenshots (`3 / 3`)**:
  - `11-screens-smoke-without-server-errors/...--chaque-ecran-authentifie...--passed.png` (`#21`, `1440×900`, `/spaces`)
  - `11-screens-smoke-without-server-errors/...--la-mire-login...--passed.png` (`#22`, `1440×1487`, `/`)
  - `11-screens-smoke-without-server-errors/...--milestone-login-screen-and-password-eye.png` (`1440×900`, `/login`)
- **Validated progress**: `/login` screen is spotless (`O ORCIA`, `Connexion à ORCIA`, fields without pre-filled mask, `OrciaPasswordInput` eye icon, full-width `#2563EB` button).
- **Gaps found**: **`UX23-06` (`P1`)** (ghost `default-ws` panel visible under empty `/spaces` state in `#21`), `UX23-11` (`Rechercher un espace ou une équ`), `UX23-13` (`1440×1487` in `#22`).

### 3.12 Spec `12` (`epic16`) — Reflexive Trace & Surgical Inspector (`#23`)
- **Inspected screenshot (`1 / 1`)**:
  - `12-epic16-reflexive-trace-and-line-inspector/...--passed.png` (`#23`, `1440×900`, `/processes`)
- **Finding**: Very clean and instructive rendering of the reflexive trace (`Délégation à @analyste-metier`, `Préparation de l'aperçu d'écriture gouvernée`, `Consolidation du livrable final`, monospace `[S1] docs/product/capabilities.yaml #L1-35` pill, `Zone 4` synchronized on `/processes`). No critical gap found.

### 3.13 Specs `12` (`finops`) & `13` (`epic-7`) — FinOps & Autonomy Governance (`#24`–`#27`)
- **Inspected screenshots (`4 / 4`)**:
  - `12-finops-and-audit-provenance/...--bureau-activity-et-finops...--passed.png` (`#24`, `1440×900`, `/finops`)
  - `12-finops-and-audit-provenance/...--mobile-finops...--skipped.png` (`#25`, `1440×900`, `/cockpit` — splash)
  - `13-epic-7-autonomous-governance-and-supervision/...--bureau-publication-v2...--passed.png` (`#26`, `1440×900`, `/finops`)
  - `13-epic-7-autonomous-governance-and-supervision/...--mobile-processes...--skipped.png` (`#27`, `1440×900`, `/cockpit` — splash)
- **Gaps found**: **`UX23-04` (`P1`)** (illegible contrast on empty-state active tab `Par Modèle et Niveau d'effort` in `#24`), **`UX23-14` (`P2`)** (vertical stacking of 4 KPIs in `#26` pushing tabs to the bottom of the viewport), and floating position of `Journal d'Activité →` button above the `h1` heading.

### 3.14 Spec `14` — Authentication, 2FA, Temporary Password & `Paramètres du compte` (`#28`–`#30`)
- **Inspected screenshots (`3 / 3`)**:
  - `14-auth-2fa-account-and-profile/...--politique-d-authentification...--passed.png` (`#28`, `1440×900`, `/settings`)
  - `14-auth-2fa-account-and-profile/...--mot-de-passe-temporaire...--passed.png` (`#29`, `1440×900`, `/`)
  - `14-auth-2fa-account-and-profile/...--popup-compte-utilisateur-parametres...--passed.png` (`#30`, `1440×900`, `/profile`)
- **Validated progress**: `Politique d'Authentification de la Plateforme` screen (`#28`) is clear with crisp radio cards and green confirmation banner; in `#29`, the `Configuration` entry is properly hidden in the Sidebar for a `Contributeur`.
- **Gaps found**: **`UX23-02` (`P1`)** (white void and `Révoquer` button pushed to bottom of `UserSettingsModalDialog` in `#30`), **`UX23-07` (`P1`)** (`Claire Invitée` displayed as `Administrateur de plateforme initialisé` in `#29`), `UX23-15` (6th tab `Mon Organisation` orphaned on 2nd row in `#28`), plus `(/LOGIN)` in a `#28` subtitle.

### 3.15 Spec `15` — Organization, IAM SecOps, Observer Mode & `/inbox` (`#31`–`#34`)
- **Inspected screenshots (`4 / 4`)**:
  - `15-organization-iam-secops-inbox-and-observer/...--bu-equipe-invitation...--passed.png` (`#31`, `1440×1558`, `/`)
  - `15-organization-iam-secops-inbox-and-observer/...--annuaire-iam...--passed.png` (`#32`, `1440×900`, `/settings?tab=iam`)
  - `15-organization-iam-secops-inbox-and-observer/...--mode-observateur...--passed.png` (`#33`, `1440×900`, `/organization`)
  - `15-organization-iam-secops-inbox-and-observer/...--centre-de-notifications...--passed.png` (`#34`, `1440×900`, `/inbox`)
- **Validated progress**: Clear temporary-password banner (`#31`, `#33`), legible account directory (`#32`), clean read-only lock on `/organization` for `Oscar Observateur` (`#33`).
- **Gaps found**: **`UX23-07` (`P1`)** (`Marc Lead BU` named as initialized admin in `#31`), **`UX23-09` (`P1`)** (`/inbox` `#34` shows `Mon Assistant` breadcrumb + Sidebar + Zone 4, and `/organization` `#33` shows `Configuration` in breadcrumb without a `Configuration` Sidebar entry), **`UX23-08` (`P1`)** (`'inbox-review-step'` and `Synchronisation : 0.5 ms` in `#34`), `UX23-11` (`Plateforme entière (toutes les directi` truncated in `#32`), `UX23-13` (`1440×1558` in `#31`).

### 3.16 Spec `16` — AI Models, Reindexing, Connectors & Permission Broker (`#35`–`#37`)
- **Inspected screenshots (`3 / 3`)**:
  - `16-ai-models-reindex-connectors-and-broker/...--jour-0-sans-embedding...--passed.png` (`#35`, `1440×900`, `/settings?tab=models`)
  - `16-ai-models-reindex-connectors-and-broker/...--connecteur-socle...--passed.png` (`#36`, `1440×900`, `/settings`)
  - `16-ai-models-reindex-connectors-and-broker/...--interception-permission-broker...--passed.png` (`#37`, `1440×1056`, `/assistant`)
- **Gaps found**: **`UX23-08` (`P1`)** (`(AD-24.7)` + `COMPLETED (100%)` in `#35`; raw Markdown `###` / backticks / `**`, `HTTP 403`, `(Step 1 • fetch_repo)`, and URL-encoded URI in `#37`), **`UX23-02` (`P1`)** (`UserSettingsModalDialog` `Connexions aux outils` tab with ~220 px top void in `#36`), `UX23-13` (`1440×1056` in `#37`), `UX23-16` (`4 tiers cognitifs` in `#35`).

### 3.17 Spec `17` — Workspace Sources, Glossary / Ontology & Tripartite DNA (`#38`–`#40`)
- **Inspected screenshots (`3 / 3`)**:
  - `17-workspace-sources-codegraph-dna-and-ontology/...--rattachement-source-code...--passed.png` (`#38`, `1440×900`, `/workspaces/$wsId/sources`)
  - `17-workspace-sources-codegraph-dna-and-ontology/...--glossaire-d-espace...--passed.png` (`#39`, `1440×900`, `/ontology`)
  - `17-workspace-sources-codegraph-dna-and-ontology/...--chaine-adn-starlark...--failed.png` (`#40`, `1440×900`, `/workspaces/$wsId`)
- **Validated progress**: Very clear 4-level grid on `/ontology` (`#39`), red `Règle verrouillée` badge on `Axiome Qualité Globale`, legible `Estimer l'impact` / `Proposer au niveau supérieur` buttons.
- **Gaps found**: `UX23-11` (`Rechercher un espace ou une équ` in `#38`, `#40`), `UX23-10` (`1 Sources rattachées` in `#38`), `UX23-12` (`promotions L4 → L1` in `#39` Zone 4), `UX23-16` (`Organisation (Global) · Organisation (Global)` in `#39`), `UX23-17` (`#40` remains at top of page without showing the waivers / tripartite graph block).

### 3.18 Spec `18` — Catalog, Packs, Wizards & MCP Test Bench (`#41`–`#45`)
- **Inspected screenshots (`5 / 5`)**:
  - `18-catalog-packs-wizards-and-mcp-bench/...--explorateur-du-catalogue...--timedOut.png` (`#41`, `1440×900`, `/catalog`)
  - `18-catalog-packs-wizards-and-mcp-bench/...--activation-de-pack...--passed.png` (`#42`, `1440×900`, `/settings`)
  - `18-catalog-packs-wizards-and-mcp-bench/...--registre-des-packs-declaratifs...--passed.png` (`#43`, `1440×1563`, `/settings/packs`)
  - `18-catalog-packs-wizards-and-mcp-bench/...--parcours-guide...--passed.png` (`#44`, `1440×900`, `/wizards`)
  - `18-catalog-packs-wizards-and-mcp-bench/...--banc-de-test-connecteur...--failed.png` (`#45`, `1440×900`, `/agents`)
- **Gaps found**:
  - **`UX23-10` (`P1`)** on `#43`: `4 Compéte` clipped in the mini-tile, `1 Chaînes` / `1 Agents` / `1 Compétences`, raw codes `mcp:atlassian-* (read, write_preview)` and `crl-*`.
  - **`UX23-08` (`P1`)** on `#41` & `#45`: bare `0` inside an empty frame + `depth=0` / `depth=1` (`/catalog`) and `1_NETWORK_TLS_ANTI_SSRF`..`4_HOT_DRY_RUN` + `PASS` (`/agents`).
  - `UX23-12` (backtick `` `@` `` in `#45` Zone 4), `UX23-13` (`1440×1563` in `#43` clipping `Processus du Pack ORCIA`), `UX23-15` (duplicated active pack in `#42`), `UX23-16` (button vs. help label in `#44`).

### 3.19 Spec `21` — Contextual Help, `/showcase` & Citations (`#50`–`#51`)
- **Inspected screenshots (`2 / 2`)**:
  - `21-assistant-citations-v5-audit-help-showcase/...--creation-de-dossier...--passed.png` (`#50`, `1440×900`, `/assistant`)
  - `21-assistant-citations-v5-audit-help-showcase/...--centre-d-aide-contextuelle...--passed.png` (`#51`, `1440×900`, `/showcase`)
- **Validated progress**: `/assistant` (`#50`) is clean and responsive; `/showcase` (`#51`) presents an elegant Direction C layout (structured cards, instructive violet `Ancrages de Rédaction Humaine` box, `Synchronisé : 2026-11-19` pill).
- **Gaps found**: **`UX23-09` (`P1`)** (Sidebar keeps `Cockpit` active on `/showcase` instead of `Aide`) and `UX23-16` (`3 espaces strictement séparés` vs. `4` tabs, and path `(docs/site-catalog/index.html)` inside the button).

### 3.20 `shell.spec.ts` — 4-Zone Shell, `[` Rail & Day-0 Accessible Modal (`#52`–`#55`)
- **Inspected screenshots (`4 / 4`)**:
  - `shell/...--presente-les-4-zones...--passed.png` (`#52`, `1440×1487`, `/`)
  - `shell/...--grise-les-entrees-de-menu...--passed.png` (`#53`, `1440×900`, `/`)
  - `shell/...--le-raccourci-replie-et-deplie...--passed.png` (`#54`, `1440×1487`, `/`)
  - `shell/...--la-modale-jour-0-est-un-dialogue-accessible...--passed.png` (`#55`, `1440×900`, `/`)
- **Finding**: All 4 zones are structured and legible after admin creation (`#52`, `#54`), and modal accessibility is respected (`#55`). Remaining issues are `UX23-13` (`1440×1487` on `#52`, `#54`) and `UX23-15` (`Mes Espaces` not grayed out in `#53` + `Fermer` button in `#53`, `#55`).

---

## 4. Comparative Assessment Epic 22 → Epic 23 of Items `P0-UX` to `P3-UX`

| Epic 22 Item | Initial Subject (`notes-audit-sally-ux.md` Epic 22) | Epic 23 Status (`dd2d382`) | Evidence & Progress Details |
| --- | --- | :---: | --- |
| **`P0-UX-1`** | Erroneous `401` diagnostic on `Mon Assistant` + HTTP jargon + dead end | ✅ **Resolved** | `02 #7` traverses real SSE streaming without a `401` banner. |
| **`P0-UX-2`** | Visual blind spot on screens `04`–`21` + Mobile Companion due to `resetDay0()` | ⚠️ **Partial** | Desktop screens `04`–`21` + `shell.spec.ts` are now **100% visible** (`58/58` PNGs inspected). **Mobile Companion (`390×844` / `CAP-042`) deferred** out of Epic 23 (`ACTION_ITEM-23.6`). |
| **`P1-UX-3`** | Overloaded Cockpit (`6`–`7` blocks > `3` max) & redundancies | ⚠️ **Partial** | Reduced to **2 cards** on empty post-admin state (`01 #5`, `shell #52` ✅). When active (`03 #10`, `19 #46`), onboarding stays open above KPIs/decisions and clips the CTA at `900px` (`UX23-14`). |
| **`P1-UX-4`** | Day-0 modal: duplicate `Annuler (Esc)`, bland CTA, `••••••••••••••` mask | ✅ **Resolved** *(`P2` caveat)* | Duplicate removed (single `Fermer`), `••••••••` mask replaced by empty `OrciaPasswordInput` with eye icon (`00 #2`, `shell #55`). Minor `UX23-15` caveat on `Fermer`. |
| **`P1-UX-5`** | Zone 4 desynchronized from route, clipped at bottom, missing the 4 `DESIGN.md` blocks | ✅ **Largely resolved** | The 4 structured blocks + collapsed `▸ Détails techniques` + `Défiler pour voir la suite ↓` are in place on nearly all routes ✅. Remaining issues: `/inbox` displaying the `Mon Assistant` article (`UX23-09`) and `` `@` `` on `/agents` (`UX23-12`). |
| **`P1-UX-6`** | Duplicate `Accostage 0/5`, Step 1 ignored, duplicate Step 2/3, truncations | ✅ **Resolved** *(`P1` caveat)* | Unified `0/6`→`1/6`→`4/6` scale, 6 untruncated milestones ✅. Residual naming anomaly `UX23-07` (`Claire Invitée` / `Marc Lead BU` shown under `Administrateur de plateforme initialisé`). |
| **`P1-UX-7`** | Day-0 ghosts: `AP Administrateur...`, `Notifications 4`, active `Mes Espaces` | ⚠️ **Partial** | Pre-admin `AP` and `Notifications 4` completely purged ✅. `Mes Espaces` stays ungrayed pre-admin (`UX23-15`) and ghost `default-ws` displays on empty `/spaces` (`UX23-06`). |
| **`P2-UX-8`** | Technical jargon (`embedding`, `BASE -> PACK`, `(Esc)`) | ⚠️ **Shifted to new screens** | Previous occurrences fixed ✅, but screens `04`–`21` expose `AD-24.7`, `PAUSE_AND_ESCALATE`, `OPT_A_SPOT_15M`, `1_NETWORK_TLS_ANTI_SSRF`, `PostgreSQL 18`, `0.5 ms`, `depth=0`, raw Markdown (`UX23-08`). |
| **`P2-UX-9`** | `TopHeaderBar` truncations (`Espace : ...`, `Rechercher...`) | ✅ **Resolved in Header** *(elsewhere `UX23-11`)* | Clean `TopHeaderBar` with no truncation ✅. New truncations found in Studio (`Ex : Ajouter un contrôle de p`), `/spaces`, IAM, and `/settings/packs` (`4 Compéte`, `UX23-10`, `UX23-11`). |
| **`P2-UX-10`** | `ORCIA` logo in Zone 2, bare splash, `/login` missing logo/eye, breadcrumb missing Team | ✅ **Largely resolved** | `O ORCIA` at top of Zone 1 ✅, splash with logo+spinner ✅, `/login` with logo+eye ✅. Remaining issues: `/inbox` & `/showcase` desync and missing `[Espace]` in breadcrumb (`UX23-09`). |
| **`P2-UX-11`** | WCAG AA audit of disabled states and alerts | ❌ **Not closed** | Two clear non-compliances found on screens `10` and `12`: active tab `Par Modèle et Niveau d'effort` on empty `/finops` (`UX23-04`) and red-on-blue `Ouvrir ❓ Aide` button in `⌘K` (`UX23-05`). |
| **`P3-UX-12`** | Missing final E2E screenshots on milestones (`HumanLedAnchorCard`, etc.) | ✅ **Largely resolved** | `3` `milestone-*.png` captures added (violet anchor, amber arbitration, `/login`), to be extended for VSM/HITL and API traces (`UX23-17`). |

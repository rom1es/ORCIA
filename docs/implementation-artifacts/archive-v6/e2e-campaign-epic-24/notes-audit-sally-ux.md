# 🎨 Exhaustive Visual & UX/UI Counter-Audit `24.7-sally` — Frozen Epic 24 E2E Campaign (`desktop-cockpit`, `1440×900`)

- **Auditor**: 🎨 **Sally** — UX Designer & Direction C UI Specialist (`bmad-architect-worker`)
- **Date**: `2026-11-20`
- **Branch / Inspected State**: `feat/epic-24-remediation-pg18-ux-and-cockpit` (base `303ba27` + `Story 24.7` reconciliations)
- **Inspected Scope**: **100% of the `61` PNG screenshots** present under `./screenshots/` (`55` entries in [`manifest.jsonl`](./manifest.jsonl) covering `24` specs = `52` `passed`, `0` `failed`, `0` `timedOut`, `3` `skipped` `mobile-only`, plus **`6` milestone captures `milestone-*.png`** including the `3` new Epic 24 milestones) at strictly locked `1440×900` Desktop resolution (`0` vertical overflow outside the shell).
- **Applied References**:
  - [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) & [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md)
  - [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md) (`UX23-01..17`, `USER24-BUG-1..6`, `REM24-01..12`)
  - [`bilan-execution-tests-e2e-epic-24.md`](./bilan-execution-tests-e2e-epic-24.md) & [`playwright-results.json`](./playwright-results.json)
  - Comparison: [`notes-audit-sally-ux.md` (Epic 23)](../e2e-campaign-epic-23/notes-audit-sally-ux.md)

---

## 1. Executive Summary & Breakdown by Severity (`P0` / `P1` / `P2` / `P3`)

### 1.1 Visual Inspection Coverage (`61 / 61` PNGs inspected via `read_file`)

| Metric | Campaign Volume | Inspected by Sally (`read_file`) | Inspection Rate |
| --- | ---: | ---: | ---: |
| **`passed` scenarios** (`24/24` 100% green Desktop specs) | `52` | `52` | **100%** |
| **`failed` + `timedOut` scenarios** | `0` | `0` | **100%** (`0` failures) |
| **`skipped` scenarios (`mobile-only`)** (`#14`, `#25`, `#27`) | `3` | `3` | **100%** |
| **Milestone captures (`milestone-*.png`)** (`3` historical + `3` Epic 24) | `6` | `6` | **100%** |
| **Total PNGs on disk (`< 450 KB`, max `274,576` B)** | **`61`** | **`61`** | **`100%`** |

> **Scope Note `CAP-042` / `ACTION_ITEM-23.6`:** The `3` `mobile-only` scenarios (`#14` `05`, `#25` `12-finops`, `#27` `13-epic-7`) are intentionally `skipped` under `--project=desktop-cockpit` and remain tracked separately under `ACTION_ITEM-23.6` (`P2`) in [`sprint-status.yaml`](../../sprint-status.yaml).

### 1.2 Direction C Verdict & Comparison Epic 23 → Epic 24

The visual and ergonomic transformation between the Epic 23 campaign (`44/52`, `1 P0`, `9 P1`, `5 P2`, `2 P3`) and the Epic 24 campaign (`52/52` Desktop PASS, `0` failures) is complete across all blocking and major criteria:

- **All critical and major blockers (`1 P0` + `9 P1` from `UX23-01..10`) are resolved and verified on the PNG screenshots.**
- **All `6` user-reported issues `USER24-BUG-1..6` are visually verified as fixed** (zero `#EAF2FB` band beneath the shell across `61/61` captures, clicking `1. Compte Admin` $\rightarrow$ `/profile` with no `Not Found`, HTML Markdown rendering in `/help` & Zone 4, horizontal `Personnalisation` tabs, Account menu without duplicate `Paramètres`, single PAT banner + clean labels, and complete disappearance of `default-ws` at `0` workspaces).
- **Uncompromising inspection of the `61` screenshots finds only `3 P2` (moderate) and `4 P3` (minor) items** — zero `P0`, zero `P1`:

| Severity | Epic 23 (`dd2d382`) | Epic 24 (`Story 24.7`) | Delta | Epic 24 Identifiers |
| --- | ---: | ---: | ---: | --- |
| **`P0` — Blocker** | `1` | **`0`** | **`-1`** | — |
| **`P1` — Major** | `9` | **`0`** | **`-9`** | — |
| **`P2` — Moderate** | `5` | **`3`** | **`-2`** | `UX24-01`, `UX24-02`, `UX24-03` |
| **`P3` — Minor** | `2` | **`4`** | `+2` | `UX24-04`, `UX24-05`, `UX24-06`, `UX24-07` |
| **Total observed gaps** | **`17`** | **`7`** | **`-10`** | **`0 P0 / 0 P1` — `Case A` threshold met** |

---

## 2. Resolution Verification for `UX23-01..17` & `USER24-BUG-1..6`

### 2.1 Verification of the `6` User Reports (`USER24-BUG-1..6`)

| ID | Initial Description | Epic 24 Visual Evidence (`read_file`) | Verdict |
| --- | --- | --- | :---: |
| **`USER24-BUG-1`** | External vertical scroll revealing an empty `#EAF2FB` band beneath the shell | `61/61` PNGs strictly framed at `1440×900` (`tokens-shell.css:22-32` `100dvh; overflow: hidden`), `0` `#EAF2FB` band under Zone 1/3/4 (see `01 #5`, `10 #19/#20`, `11 #22`, `15 #31`, `16 #37`, `18 #43`, `shell #52/#54`). | ✅ **Resolved** |
| **`USER24-BUG-2`** | Clicking `1. Compte Admin` $\rightarrow$ `/welcome-setup` (`Not Found`) | `01 #5` (`url: http://127.0.0.1:3101/profile`) directly displays the `Profil` page for `Alice Admin E2E` (`@alice.admin`, `Administrateur de la plateforme`, KPIs, shortcuts), `0` `Not Found`. | ✅ **Resolved** |
| **`USER24-BUG-3`** | Raw Markdown (`**...**`, backticked `ⓘ`) in `/help` & Zone 4 | `08 #17` / `18 #45` Zone 4 renders `via « @ »` with no raw backtick; `16 #37` `PermissionBrokerCard` renders HTML bold + `<code>` badges + decoded URI; `ContextualHelpSharedBlocks.tsx` uses `renderInlineMarkdownNodes` (`21 #51` verifies `0` raw `**`/backticks and `> 0` `strong, code`). | ✅ **Resolved** |
| **`USER24-BUG-4A`** | Vertical list + ~220 px white void in `Paramètres du compte` | `14 #30` and `16 #36` show `UserSettingsModalDialog` with horizontal `.orcia-ds-tabs` (`Général | Personnalisation | Compte & Sécurité | Connexions aux outils | Clés IDE & MCP`) with zero lateral void or overlap. | ✅ **Resolved** |
| **`USER24-BUG-4B`** | Duplicate `Paramètres` + `Personnalisation` in bottom-left Account menu | `SidebarAccountPopover.tsx` removes `account-popover-settings-btn` and keeps only `Personnalisation`, `Profil`, `Aide`, and `Se déconnecter` (verified in `14 #30` and tests `authAndOrgHelpers.ts:115`). | ✅ **Resolved** |
| **`USER24-BUG-5`** | Confusing `IDE MCP (SPACE · default) ... · 60 RPM` label + re-displayed secret banner | `14 #30` (`VSCode E2E`) proves upon reopening the modal the total absence of the `lastIssuedPlaintext` banner, clean display `Identifiant : pat_mcp_aynsVt...`, clean JSON, and red `Révoquer` button without `IDE MCP (SPACE · default)` or `60 RPM`. | ✅ **Resolved** |
| **`USER24-BUG-6`** | Ghost `default-ws` panel at `0` workspaces & tab 5 stuck on `2. DOCUMENTS & SOURCES` | `11 #21` (Day-0 `/spaces`) shows only the empty state `"Aucun Espace de Travail ne correspond à ce filtre..."` without a `default-ws` panel; `07 #16` and `17 #38` only show the detail panel when a real workspace is selected; `WorkspaceFiveTabsPanels.tsx` switches all 5 tabs. | ✅ **Resolved** |

### 2.2 Verification of the `17` Epic 23 Findings (`UX23-01..UX23-17`)

| ID (`Epic 23`) | Initial Sev. | Initial Finding | Epic 24 Visual Evidence (`read_file`) | Verdict |
| --- | :---: | --- | --- | :---: |
| **`UX23-01`** | **`P0`** | Disappearance of Jira `EXECUTED` card/badge after F5 on `/gates` | `06 #15`, `milestone-gates-hitl-drawer.png`, and `19 #47` display `Point de contrôle : Validé   Jira PAYBUILD-101 : Exécutée` after `reloadColdFromPg`. | ✅ **Resolved** |
| **`UX23-02`** | **`P1`** | ~220 px white void in `UserSettingsModalDialog` | `14 #30`, `16 #36`: complete horizontal tab bar, unobstructed content, `Révoquer` well spaced. | ✅ **Resolved** |
| **`UX23-03`** | **`P1`** | `AgentDetailAndSandboxModal` outside `OrciaDialog`, `Bloc E` clipped, no sticky footer | `08 #17`: opaque `#FFFFFF` modal on `OrciaDialog` (`max-h-[82vh]`), `Bloc E` fully readable, sticky footer `Sauvegarde automatique active` + `Enregistrer` visible. *(Minor accented slug note moved to `UX24-04` `P3`).* | ✅ **Resolved** |
| **`UX23-04`** | **`P1`** | Illegible contrast on empty-state `/finops` active tab | `12 #24`: `Par Modèle et Niveau d'effort` in `#FFFFFF` on `#2563EB` (`tokens-dark.css:13` `#93C5FD` on `#1E293B` `8.45:1`). | ✅ **Resolved** |
| **`UX23-05`** | **`P1`** | Red `❓` emoji + English duplicate `Federated Catalog` in `⌘K` | `10 #20`: `#2563EB` blue button with white vector `OrciaIcon` + `Ouvrir l'aide`, `0` English articles in FR results. | ✅ **Resolved** |
| **`UX23-06`** | **`P1`** | Ghost `default-ws` panel on `/spaces` at `0` workspaces | `11 #21`: panel completely absent at `0` workspaces. | ✅ **Resolved** |
| **`UX23-07`** | **`P1`** | `Claire Invitée` / `Marc Lead BU` shown as `Administrateur de plateforme initialisé` | `14 #29` (`Claire Invitée`) displays `Administrateur de plateforme initialisé ✓ Alice Admin E2E`, hides `Étape 2`, and shows only milestones `4` and `6`. | ✅ **Resolved** |
| **`UX23-08`** | **`P1`** | Raw enums (`PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `(AD-24.7)`, `COMPLETED`, `HTTP 403`, bare `0`, `depth=0/1`, `0.5 ms`, raw Broker Markdown) | `03` (`En cours`, `En attente`, `Validé`, `Pause et escalade humaine`, `Retenir cette option`, `Règle fondamentale de structure immuable`), `06 #15` (`Conception des processus...` without `< 15 s` / `PostgreSQL 18`), `15 #34` (`Prise en charge directe — Relecture en boîte de réception`, `Synchronisation : temps réel`), `16 #35` (`Terminée (100%)` without `AD-24.7`), `16 #37` (rendered Markdown + decoded URI), `18 #41` (`Aucun élément disponible...`, `Niveau principal :` / `Niveau 1 :`). *(Residual What-If items isolated in `UX24-03` `P2`).* | ✅ **Resolved** |
| **`UX23-09`** | **`P1`** | `/inbox` mapped to Assistant, `/showcase` to Cockpit, `/organization` under hidden Configuration, missing `[Espace]` | `04 #12` & `15 #34` (`/inbox`: breadcrumb `ORCIA > Boîte de Réception` + `/inbox` Zone 4), `15 #33` (`/organization`: breadcrumb `ORCIA > Mon Organisation` + dedicated Zone 4), `03` / `17 #38` / `20` (`[Espace]` segment in breadcrumb), `21 #51` (`eight-menu-item-help` verified active at L219 — post-reload flash isolated in `UX24-02` `P2`). | ✅ **Resolved** |
| **`UX23-10`** | **`P1`** | `4 Compéte` clipped, `1 Chaînes` / `1 Sources rattachées`, raw connector/agent names | `18 #43` (full `4 Compétences`, `1 Agent`, `1 Compétence`, `1 Validation`, `0 Chaîne`, `1 Processus`, human-readable labels `Atlassian Jira`, `Redacteur Documentation Orcia`) & `17 #38` (`1 Source rattachée`). | ✅ **Resolved** |
| **`UX23-11`** | **`P2`** | `1440×900` truncations (`Ex : Ajouter un contrôle de p`, `Rechercher un espace ou une équ`, `Plateforme entière (toutes les directi`) | `09 #18` & `20 #48` (full `Ex : Ajouter un contrôle...`), `07 #16` & `17 #38` (full `Rechercher un espace...`), `15 #32` (full `Plateforme entière (Global)`). | ✅ **Resolved** |
| **`UX23-12`** | **`P2`** | Backticked `@` on `/agents` and `promotions L4 → L1` on `/ontology` | `08 #17` & `18 #45` (`via « @ »`), `17 #39` & `milestone-ontology-tripartite-waivers.png` (`de l'Espace à l'Entreprise`). | ✅ **Resolved** |
| **`UX23-13`** | **`P2`** | Empty `#EAF2FB` band below `900 px` on `fullPage` captures | `61/61` PNGs at `1440×900` with zero empty `#EAF2FB` band. | ✅ **Resolved** |
| **`UX23-14`** | **`P2`** | `/finops` KPIs stacked in 1 column, expanded `Accostage` clipping Cockpit CTA | `13 #26` & `20 #49` (`4`-column horizontal grid + aligned `Journal d'Activité →`); `03 #10`, `03 milestone-violet`, `19 #46` (`Accostage 4/6` collapsed to 1 line, `Ouvrir l'atelier de relecture →` intact). | ✅ **Resolved** |
| **`UX23-15`** | **`P2`** | `Mes Espaces` active on Day 0, admin modal `Fermer` button, duplicate pack `/settings`, 2nd breadcrumb `/spaces`, 6th `/settings` tab on 2nd line | `shell #53`/`#55` (`Mes Espaces` grayed out on Day 0 + `Étape obligatoire · Non ignorable` badge without `Fermer`), `18 #42` (no duplicate active line at bottom), `07 #16` / `17 #38` (zero 2nd internal breadcrumb). *(The 6th `/settings` tab stays on 1 line but is clipped to `Mon Organ` when Zone 4 is open $\rightarrow$ `UX24-01` `P2`).* | ✅ **Resolved** *(except `UX24-01`)* |
| **`UX23-16`** | **`P3`** | Microcopy (`/ontology` duplicate option, `/showcase` `3 espaces` / file path, `Mes  Espaces`, `tiers`, lowercase cassette) | `17 #39` (unique `Organisation (Global)`), `21 #51` (`4 espaces structurés` + `Exporter le site HTML autonome`), `07 #16` (`Mes Espaces`), `16 #35` (`4 paliers cognitifs`), `02 #7` (`Synthèse conforme...`). | ✅ **Resolved** |
| **`UX23-17`** | **`P3`** | `00 #3/#4` & `04 #12` captures on `Chargement...` splash, missing `6` milestones | `00 #3` (`/cockpit`), `00 #4` (`/processes`), `04 #12` (`/inbox`) all on settled surfaces + `6` `milestone-*.png` captures present (`< 450 KB`). | ✅ **Resolved** |

---

## 3. Residual Findings in Epic 24 (`0 P0`, `0 P1`, `3 P2`, `4 P3`)

Zero blocking (`P0`) or major (`P1`) defects were observed across the `61` PNGs. For absolute accuracy, the **`7` residual observations (`3 P2` + `4 P3`)** seen directly in the screenshots are recorded below:

| ID | Sev. | Component / File | Exact PNG Screenshot(s) | Honestly Observed Visual Finding | Recommendation |
| --- | :---: | --- | --- | --- | --- |
| **`UX24-01`** | **`P2`** | `SettingsHubView` (`apps/web/src/routes/settings.tsx:137-189`) | `shell #52`, `14 #28`, `15 #32`, `16 #35`, `18 #42` (`/configuration`, `/settings`) | At `1440×900` when the Zone 4 column (`340 px`) is open, the `6` tabs forced into `flexWrap: "nowrap"` slightly overflow the horizontal container and visually clip the last tab `Mon Organisation` into `Mon Organ`. | Allow controlled `flex-wrap` or shorten tab labels/icons (`Habilitations`, `Auth`, `Modèles IA`, `Connecteurs`, `Packs`, `Organisation`) so all `6` buttons fit without truncation or horizontal scroll inside `~760 px`. |
| **`UX24-02`** | **`P2`** | `ShellContainer.tsx:82,127` & `21-assistant...spec.ts:237-240` | `21-assistant-citations-v5-audit-help-showcase/...--centre-d-aide...--passed.png` (`#51`, `/showcase`) | Although `21 #51` validates `eight-menu-item-help` `data-active="true"` at L219 before reload, after `reloadClearingStorage(page)` (which clears `localStorage`) the test only waits for `orcia-product-showcase-site-view`. Because `isShowcaseStandalone` skips `<ShellHydratingLoaderView />` while `PlatformSetupProvider` has not yet received `getAccostageStatus()`, the final screenshot catches the transient window where the `7` entries outside `Cockpit` (including `Aide`) appear grayed out. | Retain the last known state or avoid applying Day-0 graying (`!adminCreated`) while `PlatformSetupProvider`'s `isInitialLoading` is in progress for an authenticated user, and wait for rail stabilization in `21 #51` after `reloadClearingStorage`. |
| **`UX24-03`** | **`P2`** | `CockpitUpstreamChallengePanel.tsx` / `what_if_replay.py` | `03-...--milestone-arbitration-tiebreak-amber.png` (`/cockpit`) | The arbitration card and buttons (`Pause et escalade humaine`, `Retenir cette option`, `Règle fondamentale de structure immuable`) are clean, but the What-If preview box above still retains `[Traduction Ontologique -> PM_BUSINESS]`, `'delegate-remediation-subworkflow'`, `'frame-architecture-intent.human_architecture_intent'`, and `dependent_on_human_architecture_intent`. *(Informational note: the 4th Cockpit card `Gouvernance Human-Led` on `shell #54` and `10 #19` intentionally remains pending under frozen ticket `UX-COCKPIT-DAY0-01`).* | Map `target_profile_archetype`, `challenger_step_key`, and `section_key` via `formatStepKeyLabel` / profile dictionary in `translated_summary` and `UpstreamChallengeWhatIfPreviewCard`. |
| **`UX24-04`** | **`P3`** | `normalize_identifier_slug` (`packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_models.py:51-54`) | `08-agents-skills-persistence/...--un-agent-configure...--passed.png` (`#17`) | The `AgentDetailModalHeader` badge and execution output display `@agent-e2e-conformit` (missing trailing `e`), because the Python slugifier uses `re.sub(r"[^a-z0-9]+", ...)` without `NFKD` accent normalization, stripping the `é` in `Conformité` after API round-trip (whereas the JS preview produces `@agent-e2e-conformite`). | Add `unicodedata.normalize("NFKD", raw_name).encode("ascii", "ignore").decode("ascii")` in `normalize_identifier_slug`. |
| **`UX24-05`** | **`P3`** | `WorkflowStudio` (`packages/ui/src/shell/WorkflowStudioSection.tsx`) | `09-pack-builder...--passed.png` (`#18`), `20-process-studio...--passed.png` (`#48`) | Under `1. Éléments d'entrée & Livrable attendu`, the technical parameter name `Demande_initiale_expression_du_besoin_ou_ticket_d_entr_e_` remains visible in front of the readable label `(Demande initiale (expression du besoin ou ticket d'entrée))`. | Hide the snake_case key behind a technical tooltip or show only the human label when present. |
| **`UX24-06`** | **`P3`** | `OntologyAndKbExplorerPanel.tsx`, `SettingsAuthenticationSection.tsx`, `GatesAdaptiveHumanReviewSection.tsx` | `17` (`milestone-ontology-tripartite-waivers.png`, `#40`), `14 #28`, `06 #15`, `19 #47` | - On `/ontology` (`17 #40`, `milestone-ontology-tripartite-waivers.png`), the left card placeholders are clipped (`...ou une réfé`, `...confluence://ESPACE/p`) and the right pink box `Surveillance de l'Actualité des Documents` stays empty under `Mise à jour recommandée` in global mode.<br>- On `14 #28`, the subtitle mentions `(/LOGIN)`; on `06 #15` / `19 #47`, Block 1 displays `step-architecture-gate`. | Shorten `/ontology` placeholders, display a readable empty-state message in the right box when `alerts.length === 0`, and humanize `step-architecture-gate` / `(/LOGIN)`. |
| **`UX24-07`** | **`P3`** | `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts:150` | `06-...--milestone-gates-hitl-drawer.png` | The screenshot named `milestone-gates-hitl-drawer.png` captures the `/gates` screen after F5 (decisively proving the `P0` `UX23-01` fix `Jira PAYBUILD-101 : Exécutée` ✅) rather than the HITL drawer of a V2 run inside `/processes` (`InteractiveRunDrawer`). | Later add a dedicated 7th milestone on `InteractiveRunDrawer` in `20-process-studio`. |

---

## 4. Detailed Visual Inspection by Batch & Milestones (`61 / 61` PNGs)

### 4.1 The `6` Milestone Screenshots (`milestone-*.png`)
1. `03-...--milestone-human-led-anchor-violet.png` (`/cockpit`, `199,119 B`): Full `1440×900` shell, breadcrumb `ORCIA > Equipe E2E > Espace Gouvernance E2E > Cockpit` with `[Espace]`, translated badges `En cours` & `En attente`, Violet `#6D28D9` card `RÉDACTION PERSONNELLE OBLIGATOIRE` `(0/30)` with zero AI buttons, unclipped `Ouvrir l'atelier de relecture →` button ✅.
2. `03-...--milestone-arbitration-tiebreak-amber.png` (`/cockpit`, `263,623 B`): Amber `#D97706` card `ARBITRAGE REQUIS`, `Règle de départage: Pause et escalade humaine`, Option A vs. Option B, `Retenir cette option` buttons, `Règle fondamentale de structure immuable` ✅ *(What-If residuals `UX24-03` noted as `P2`)*.
3. `06-...--milestone-gates-hitl-drawer.png` (`/gates`, `265,728 B`): **`Point de contrôle : Validé   Jira PAYBUILD-101 : Exécutée`** present in the UI after `reloadColdFromPg`, clean 4-block grid, green `Hypothèses relues`, Section 1 `Approuvé`, zero `< 15 s` or `PostgreSQL 18` jargon ✅ *(`UX24-07` `P3`)*.
4. `11-...--milestone-login-screen-and-password-eye.png` (`/login`, `29,236 B`): Centered Direction C screen, empty fields with `OrciaPasswordInput` eye icon, `#2563EB` `Se connecter` button, `0` alerts ✅.
5. `17-...--milestone-ontology-tripartite-waivers.png` (`/ontology`, `238,251 B`): Deduplicated `Organisation (Global)` option, Zone 4 `de l'Espace à l'Entreprise`, tripartite links displayed ✅ *(`UX24-06` `P3`)*.
6. `20-...--milestone-vsm-11-steps.png` (`/processes/.../vsm`, `253,262 B`): Breadcrumb `ORCIA > Equipe E2E > Espace Studio V2 > Mes Processus > Chaîne de valeur`, `vsm-portal-core-idea-to-prod · v2.0.0`, tabs `Aujourd'hui | Avec les agents | Comparer`, complete graph of all **11 steps (`01`..`11`)** and primary/secondary feedback loops crystal clear ✅.

### 4.2 Full Coverage of the `24` Specs (`#1`–`#55`)
- **`00-stack-smoke` (`#1`–`#4`)**: Opaque Day-0 modal with `Étape obligatoire · Non ignorable` badge without `Fermer` (`#1`, `#2`); `#3` stabilized on `/cockpit` (`Accostage 1/6`), `#4` stabilized on `/processes` — **total disappearance of the loading splash** ✅.
- **`01-day0-boot` (`#5`–`#6`)**: `#5` proves direct landing on **`/profile`** (`USER24-BUG-2` ✅) without `#EAF2FB` band; `#6` proves return of the Day-0 modal after `pnpm db:reset`.
- **`02-assistant` (`#7`–`#9`)**: `#7` starts with capitalized `"Synthèse conforme..."`, clean action bar; `#8` & `#9` show persisted folders `Dossier E2E persistant` / `Dossier E2E PostgreSQL` + `Modèle de recherche sémantique requis` banner.
- **`03-human-led` (`#10`)**: `Accostage 4/6` collapsed to 1 line (`> Déplier le guide`), 4 KPI counters in 4 columns, `En cours` / `Validé`, unclipped CTA ✅.
- **`04-multi-actor-claim-sse` (`#11`–`#12`)**: `#11` on `/login`, `#12` stabilized on **`/inbox`** with dedicated contextual help `Boîte de Réception : notifications, prises en charge et décisions d'équipe` ✅.
- **`05-mobile-companion-and-rgaa` (`#13`–`#14`)**: `#13` clean RGAA amber banner `Modifications non enregistrées`; `#14` `skipped` (`mobile-only`, `ACTION_ITEM-23.6`).
- **`06-gates` (`#15`) & `19-orchestration` (`#46`–`#47`)**: `Point de contrôle : Validé   Jira PAYBUILD-101 : Exécutée` persisted on `#15` and `#47` ✅; compacted `/cockpit` on `#46` ✅.
- **`07-spaces` (`#16`) & `11-screens-smoke` (`#21`–`#22`)**: `#16` crisp `Espace E2E Comptabilité` card, zero duplicate breadcrumb, full `Rechercher un espace...` placeholder, `Mes Espaces` without double space; `#21` (`/spaces` at `0` workspaces) free of any `default-ws` ✅; `#22` on `/cockpit` `1440×900` without `#EAF2FB`.
- **`08-agents` (`#17`)**: `AgentDetailAndSandboxModal` inside `OrciaDialog`, `Bloc E` intact, sticky `Enregistrer` footer, Zone 4 `via « @ »` ✅ *(`UX24-04` `P3` `@agent-e2e-conformit`)*.
- **`09-pack-builder` (`#18`) & `20-process-studio` (`#48`–`#49`)**: Studio `Ex : Ajouter un contrôle...` unclipped (`#18`, `#48`); `/finops` 4 KPIs in 4 columns + `wf-01-qualification-prd` `Opérationnel` table (`#49`) ✅ *(`UX24-05` `P3`)*.
- **`10-command-palette-search` (`#19`–`#20`)**: `⌘K` palette without `❓` emoji (white `OrciaIcon` on `#2563EB`), exclusively French results, zero `#EAF2FB` ✅.
- **`12-epic16` (`#23`), `12-finops` (`#24`–`#25`), `13-epic-7` (`#26`–`#27`)**: `#23` clean reflexive trace on `/processes`; `#24` `#FFFFFF` on `#2563EB` contrast (`Par Modèle et Niveau d'effort`) + aligned `Journal d'Activité →`; `#26` 4 KPIs in 4 columns; `#25`/`#27` `skipped` (`mobile-only`).
- **`14-auth` (`#28`–`#30`)**: `#28` clean local/2FA policy *(`UX24-01` `P2` + `(/LOGIN)` `P3`)*; `#29` (`Claire Invitée`) displays `Alice Admin E2E` and filters to 2 milestones; `#30` `UserSettingsModalDialog` horizontal tabs + `Clés IDE & MCP` tab without re-displayed secret banner or `IDE MCP (SPACE · default)` / `60 RPM` ✅.
- **`15-organization-iam-secops-inbox-and-observer` (`#31`–`#34`)**: `#31` (`Marc Lead BU`) clean `Accostage 2/6`; `#32` full `Plateforme entière (Global)` *(`UX24-01` `P2`)*; `#33` (`Oscar Observateur`) breadcrumb `ORCIA > Mon Organisation`; `#34` (`/inbox`) breadcrumb `ORCIA > Boîte de Réception`, `Prise en charge directe — Relecture en boîte de réception`, `Synchronisation : temps réel` ✅.
- **`16-ai-models-reindex-connectors-and-broker` (`#35`–`#37`)**: `#35` `Terminée (100%)` and `4 paliers cognitifs` without `AD-24.7`; `#36` horizontal `Connexions aux outils` tab without vertical void; `#37` `PermissionBrokerCard` with rendered HTML Markdown and decoded URI ✅.
- **`17-workspace` (`#38`–`#40`)**: `#38` `1 Source rattachée`, breadcrumb `ORCIA > Espace CodeGraph E2E > Mes Espaces > Sources`; `#39` unique `Organisation (Global)` option + Zone 4 `de l'Espace à l'Entreprise`; `#40` persisted tripartite graph.
- **`18-catalog-packs-wizards-and-mcp-bench` (`#41`–`#45`)**: `#41` `/catalog` without bare `0` or `depth=0/1`; `#42` unique pack without duplicated row; `#43` `/settings/packs` `4 Compétences`, `1 Agent`, `1 Compétence`, `1 Validation`, `0 Chaîne`, human labels; `#44` clean `/wizards`; `#45` clean `/agents` MCP tab.
- **`21-assistant-citations-v5-audit-help-showcase` (`#50`–`#51`)**: `#50` streamlined `/assistant`; `#51` `/showcase` `4 espaces structurés` + `Exporter le site HTML autonome` without internal path ✅ *(transient post-reload graying flash noted in `UX24-02` `P2`)*.
- **`shell.spec.ts` (`#52`–`#55`)**: `#52` `/configuration` *(`UX24-01` `P2`)*; `#53` & `#55` all entries except `Cockpit` grayed out on Day 0 (including `Mes Espaces`), non-dismissible modal; `#54` post-admin `/cockpit` `1440×900` complete ✅.

---

## 5. Sally Conclusion (`0 P0`, `0 P1`)

**UX/UI Verdict:** **`0` `P0` gaps, `0` `P1` gaps** across all `61` PNG screenshots (`100%` inspected). All `UX23-01..17` and `USER24-BUG-1..6` remediations are visually confirmed. The `3` minor `P2` and `4` `P3` observations do not obstruct any business journey and are routed to a post-closure UX hygiene batch (in parallel with `ACTION_ITEM-23.6` Mobile Companion). **Full UX sign-off for Epic 24 `Case A` closure.**

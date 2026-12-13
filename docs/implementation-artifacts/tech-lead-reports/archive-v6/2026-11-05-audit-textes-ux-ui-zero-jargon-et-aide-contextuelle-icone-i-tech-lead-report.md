# Tech Lead Report — UX/UI Copy Audit & Redesign (Zero Internal Jargon) and Contextual Help via `ⓘ` Icon (`ContextualInfoTriggerButton`)

- **Identifier**: `2026-11-05-audit-textes-ux-ui-zero-jargon-et-aide-contextuelle-icone-i`
- **Category**: `Ad-Hoc Evolution` (Cross-cutting UX/UI audit by Sally & Winston — FR/EN i18n dictionaries, `apps/web` views, `@orcia/ui` `ContextualInfoTriggerButton` component, and Right Contextual Help Column)
- **Analysis Date**: `2026-11-05`
- **Author**: Tech Lead / Senior Dev Agent (with **Sally** `bmad-agent-ux-designer` & **Winston** `bmad-agent-architect`)
- **Status**: `Verified & Done` (`Pre-Code Analysis` $\rightarrow$ `In Progress` $\rightarrow$ `Verified & Done`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Written BEFORE Coding)

### 1.1 Functional Scope & References

- **Functional and UX/UI Objectives**:
  1. **Zero internal ORCIA plumbing or jargon visible to the user**: Purge all `i18n` dictionaries (`apps/web/src/i18n/locales/*.ts`) and screens (`apps/web/src/components/ShellContainer.tsx`, `apps/web/src/routes/*.tsx`, `apps/web/src/features/**/*.tsx`) of any internal implementation terms (SQL table names like `domain_events_outbox`, internal engines or components like `DBOS`, `PostgreSQL 18`, `PG18`, `pgvector`, `halfvec`, `Outbox`, `CAS`, `SHA-256`, `Starlark`, `Palier 1b`, `Wasmtime`, `Passthrough`, `Service Principal`, `Argon2id`, `OIDC PKCE`, `Tie-Break`, `Rubber-stamping`, `What-If`, `Rebase`, `Verrou V1..V5`, `RRF`, `BM25`, `HNSW`, `CTE`, `ETag`, `SSE`, `TTFT`, `FIFO`, `MCP_IDE_CLIENT`, `AD-10`, `AD-15`, `RFC 9457`, `human_authored_required: true`, `WAITING_FOR_HUMAN_ARBITRATION`, `CONTRIBUTOR_ACTION_REQUIRED`, `READ_ONLY_OBSERVER`, `1_ENTERPRISE`, `ORCIA_BOOTSTRAP_TOKEN`, `run-lock.json`, etc.). <!-- markdown-english-ignore -->
  2. **Self-explanatory, immediate labels (< 2 seconds to understand)**: Consistently adopt the end user's point of view and business vocabulary, while maintaining **100% recursive FR/EN key parity**.
  3. **Zero explanatory walls of text in the workspace — Redirect via `ⓘ` icon (`ContextualInfoTriggerButton`) to the right contextual help column**:
     - Create and export in `@orcia/ui` (`packages/ui/src/components/ContextualInfoTriggerButton.tsx` and `packages/ui/src/index.ts`) the `ContextualInfoTriggerButton` component displaying an `"i"` inside a clickable `18px × 18px` circle (`aria-label`, focus ring, styled via `packages/ui/src/styles/tokens.css`, zero raw hex colors).
     - Wire clicking `ⓘ` to automatically open the right contextual help column (`FourZoneDirectionCShell` / `ShellContainer.tsx`) and scroll to/highlight the associated explanation section (`sectionId` in `ContextualHelpColumnAndCenter.tsx`).
     - Enrich the contextual help catalog (`apps/web/src/components/contextualHelpCatalog.ts`, `ShellContainer.tsx`, `docs/help/fr/spaces-sources.md`, and `docs/help/en/spaces-sources.md`) to provide a clear, user-centric, jargon-free explanation for every `ⓘ` button.
  4. **Document the 3 new UX/UI rules permanently** in `GEMINI.md`, `CLAUDE.md`, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`, and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md`.
- **Applicable Architecture & UX Decisions**:
  - `AD-01` & `AD-19`: Strict isolation of `@orcia/ui` (`packages/ui`) from `@tanstack/react-router`, `@orcia/api-client`, and `zustand`.
  - `UX-DR1` to `UX-DR16` (`DESIGN.md` & `EXPERIENCE.md`): Direction C Dual-Adaptive, exclusive semantic CSS tokens, Violet `#6D28D9` (`--color-human-led-violet`) strictly reserved for `HumanLedAnchorCard`, Hick's Law / Minimalism.

### 1.2 Cross-Audit by Sally (UX Designer) & Winston (System Architect) of UI Copy

The exhaustive audit of the 7 dictionary files in `apps/web/src/i18n/locales/` and `apps/web/src/` views identified the following internal jargon families and defined their user-centric rewording along with the associated contextual help `sectionId`:

| File / Domain | Before Text (ORCIA Internal Jargon / Plumbing) | Critique by Sally (UX) & Winston (Architect) | After Text (FR / EN — User-Centric) & `sectionId` (`ⓘ`) |
| :--- | :--- | :--- | :--- |
| `fr.ts` / `en.ts` (`shell`, `humanAnchor`, `arbitrationTieBreak`) | `"Saisie Humaine Requise (Verrou V1)"`, `"human_authored_required: true"`, `"Arbitrage Humain & Tie-Break"`, `"Délai avant escalade (Tie-Break)"` | **Sally**: "Verrou V1", `human_authored_required: true`, and "Tie-Break" are technical specification identifiers. **Winston**: The user needs to understand that personal authoring or a final tie-breaking decision is expected. | `"Rédaction personnelle requise"` / `"Personal authoring required"`, `"Arbitrage et départage"` / `"Arbitration & final decision"`, `sectionId: "human-authoring"` | <!-- markdown-english-ignore -->
| `fr.ts` / `en.ts` (`workspaceTopology`, `catalogExplorer`, `permissionBroker`) | `"Topologie d'Espaces (4 Niveaux)"`, `"Gouvernance du Catalogue (Starlark)"`, `"Jeton restreint (15 min) & Quotas"`, `"Simulation d'impact (What-If)"`, `"Arbre d'Héritage (4 Niveaux)"`, `"Coffre-fort d'Identifiants (Passthrough)"` | **Sally**: `Starlark`, `What-If`, `Passthrough`, `4 Niveaux` expose the rule engine and authentication mechanism. **Winston**: Replace with business intent (validation rules, pre-publish simulation, secure direct credentials). | `"Organisation des espaces"` / `"Workspace organization"`, `"Validation et publication au catalogue"` / `"Catalog review & publishing"`, `"Simulation d'impact avant application"` / `"Impact preview before applying"`, `"Identifiants de connexion sécurisés"` / `"Secure connection credentials"`, `sectionId: "workspace-hierarchy"`, `"permission-simulation"` | <!-- markdown-english-ignore -->
| `fr.ts` / `en.ts` (`bootstrapOnboarding`, `ontologyExplorer`, `modulePages`) | `"Bootstrap Jour 0 & Profils"`, `"assistant-agent v1.0.0"`, `"Graphe Ontologique (Profondeur <= 2)"`, `"Orchestration durable DBOS Transact..."`, `"Catalogue unifié (Agents, Skills...)"`, `"Ledger d'audit immuable PostgreSQL 18..."`, `"Gouvernance des espaces 4 niveaux, rattachement explicite des sources et RBAC."` | **Sally**: Module subtitles recite the Architecture Spine (`DBOS Transact`, `PostgreSQL 18`, `Profondeur <= 2`, `RBAC`) instead of explaining what the screen is for. **Winston**: Shorten to 1 benefit-oriented sentence and move details to the right contextual help via `ⓘ`. | `"Configuration initiale et profils"` / `"Initial setup & profiles"`, `"Assistant ORCIA prêt"`, `"Cartographie des connaissances"` / `"Knowledge map"`, short user-centric subtitles + `ⓘ` icon (`sectionId: "module-overview"`) | <!-- markdown-english-ignore -->
| `fr.ts` / `en.ts` (`upstreamChallengeModal`, `humanGates`, `inboxAndClaims`) | `"Signalement de Défaut Amont (Rebase)"`, `"Rebase ciblé (recalculer depuis l'étape amont)"`, `"Anti-Rubber-Stamping"`, `"Journal d'Audit Immuable (SHA-256)"`, `"File d'Arbitrage (FIFO)"`, `"Bandeau SSE Temps Réel"` | **Sally**: `Rebase`, `Anti-Rubber-Stamping`, `SHA-256`, `FIFO`, `SSE` are Git/network/crypto jargon. **Winston**: Translate into "Correction on a previous step", "Careful review check", "Verified activity log", "First-come pending requests queue". | `"Demande de correction sur une étape précédente"` / `"Request correction on a previous step"`, `"Relancer à partir de cette étape"` / `"Restart from this step"`, `"Vérification de relecture attentive"` / `"Careful review check"`, `"File des demandes à traiter"` / `"Pending requests queue"`, `sectionId: "upstream-correction"`, `"careful-review"` | <!-- markdown-english-ignore -->
| `inbox_and_cockpit_labels.ts` | `"Mode Observateur (Lecture Seule — JWT claim READ_ONLY_OBSERVER)"`, `"Action Requise : Rédaction Humaine (human_authored_required)"`, `"File FIFO déterministe, filtrable par périmètre..."`, `"Synchronisation temps réel (SSE < 2s)..."`, `"Mode secours actif : Polling HTTP 15s (flux SSE interrompu)"`, `"Preuve de Lecture & Anti-Rubber-Stamping"`, `"fast_approval_warning: true consigné dans l'Audit Ledger"`, `"Rebase Ciblé & Préservation des Saisies Humaines"`, `"run-lock.json"`, `"Brouillon Éphémère (step_executions)"`, `"Snapshot Immuable (blackboard_snapshots)"`, `"Écart de Coût (> 20 % vs Pack Lockfile)"` | **Sally**: Massive exposure of SQL table names (`step_executions`, `blackboard_snapshots`), internal files (`run-lock.json`), and constants (`READ_ONLY_OBSERVER`, `fast_approval_warning: true`). **Winston**: Replace with `"Brouillon en cours"` (Active draft), `"Version validée"` (Validated version), `"Mode consultation seule"` (View-only mode), `"Actualisation automatique (mode secours 15 s)"` (Auto-refresh fallback). | Clean user-centric labels + `ⓘ` buttons (`sectionId: "inbox-priority"`, `"cockpit-timeline"`, `"cost-variance"`) | <!-- markdown-english-ignore -->
| `admin_and_studio_labels.ts` | `"Isolation : Bac à sable Wasmtime (Palier 1b)"`, `"Contrat Starlark & Quotas"`, `"Gouvernance du Catalogue & Bac à Sable (Palier 1b)"`, `"Matrice de Permissions Effective (4 Niveaux)"`, `"Catalogue des Erreurs Localisées (RFC 9457)"`, `"Administration Jour 0 & Sécurité (Argon2id / OIDC PKCE)"`, `"Jeton d'amorçage (ORCIA_BOOTSTRAP_TOKEN)"`, `"Verrouillage matériel exclusif (SELECT FOR UPDATE)..."`, `"Modèle Relationnel & Périmètres (4 Niveaux)"`, `"Filtrage de visibilité SQL strict : aucun résultat hors périmètre..."`, `"Unité d'Organisation (BU / Team)"`, `"Ex. 1_ENTERPRISE, BU_FINANCE..."`, `"Attribuer un Rôle sur un Périmètre (Role Grant)"`, `"Principal (Utilisateur, Équipe ou Service Principal)"`, `"Ancrage d'Héritage (INHERITANCE_BLOCK)"` | **Sally**: This is the screen most polluted by technical plumbing (`SELECT FOR UPDATE`, `Argon2id`, `OIDC PKCE`, `RFC 9457`, `Wasmtime Palier 1b`, `Starlark`, `1_ENTERPRISE`, `Service Principal`). **Winston**: Keep only organizational business concepts (Units, Teams, Spaces, Roles, Inheritance isolation) and move explanations into the help column via `ⓘ`. | `"Environnement d'exécution isolé"`, `"Règles de sécurité et limites d'usage"`, `"Validation et publication au catalogue"`, `"Aperçu des droits d'accès"`, `"Messages d'erreur et codes de diagnostic"`, `"Configuration initiale et authentification"`, `"Clé d'installation initiale"`, `"Organisation et contrôle d'accès"`, `"Ex. Direction Générale, Pôle Finance, Équipe Audit"`, `"Bénéficiaire (Utilisateur, Équipe ou Compte technique)"`, `"Cloisonnement des accès hérités"`, `sectionId: "iam-org-tree"`, `"iam-role-grants"`, `"iam-inheritance-block"`, `"iam-visibility-check"` | <!-- markdown-english-ignore -->
| `shell_and_search_labels.ts` | `"Aide Contextuelle Hybride (Git + Surcouche Locale)"`, `"Synchronisé via Cache Redis & Stockage CAS"`, `"Fusion Git (Base) + Surcouche Locale (PostgreSQL 18)"`, `"Restaurer la version précédente (Rollback)"`, `"Recherche Hybride (BM25 + HNSW + RRF)"`, `"Index pgvector halfvec(1024) + FTS PostgreSQL 18 — Filtré par périmètre..."`, `"Score RRF"`, `"Profondeur CTE <= 2"`, `"Validation Optimiste (ETag)"`, `"Conflit de concurrence (HTTP 412)"` | **Sally**: A user opening help or search does not need to know that help merges Git + Redis + CAS + PG18 or that search uses `BM25 + HNSW + RRF` over `halfvec(1024)`! **Winston**: Rename to `"Aide contextuelle"`, `"Recherche globale (texte et sens)"`, `"Pertinence"`, `"Conflit de modification simultanée"`. | `"Aide contextuelle"`, `"Documentation à jour"`, `"Guide de référence et notes de votre organisation"`, `"Rétablir la version précédente"`, `"Recherche intelligente"`, `"Recherche par mots-clés et par sens dans vos espaces autorisés"`, `"Pertinence"`, `"Relations directes et indirectes"`, `"Vérification des modifications concurrentes"`, `"Modification simultanée détectée"` | <!-- markdown-english-ignore -->
| `assistant_labels.ts` | `"Assistant Contextuel Temps Réel (SSE)"`, `"TTFT : 180 ms"`, `"Quota Redis : 14 / 60 req/min"`, `"Action Suggérée (Confirmation Humaine Requise)"`, `"Diff Structuré (Simulation What-If)"`, `"Exécuter via API REST (trace_id consigné)"`, `"Diagnostic Guidé d'Erreur (RFC 9457)"`, `"Aucun appel LLM externe pour les erreurs connues (0 $)"` | **Sally**: `SSE`, `TTFT`, `Quota Redis`, `What-If`, `API REST (trace_id consigné)`, `RFC 9457`, `0 $` are engineering metrics. **Winston**: Display `"Assistant ORCIA"`, `"Délai de réponse : 180 ms"`, `"Limite d'usage : 14 / 60 demandes/min"`, `"Aperçu des modifications proposées"`, `"Appliquer l'action"`, `"Diagnostic et résolution guidée"`. | User-centric labels with zero jargon | <!-- markdown-english-ignore -->
| `governance_and_packs_labels.ts` | `"Constructeur de Packs & Lockfile (SHA-256)"`, `"Manifeste pack.yaml + pack.lock.json (Pinning SHA-256 & Mode Air-Gapped)"`, `"Validation Déterministe du Graphe (5 Verrous)"`, `"Mode Air-Gapped (Zéro Appel Réseau Externe)"`, `"V1 : Présence d'au moins un nœud à rédaction humaine obligatoire (human_authored_required)"`, `"Verrouillage Strict SHA-256 (pack.lock.json)"`, `"Passerelle MCP (Outbox & Quotas)"`, `"Événements domain_events_outbox"`, `"Statut du Canal SSE / Streamable HTTP"`, `"Simulation What-If avant Publication"` | **Sally**: `domain_events_outbox`, `SHA-256`, `5 Verrous`, `human_authored_required`, `SSE / Streamable HTTP`, `What-If` expose all the backend plumbing. **Winston**: Translate into `"Création et publication de packs"`, `"Vérification de conformité du processus"`, `"Mode hors-ligne autonome"`, `"Connexion aux outils externes (IDE)"`, `"Simulation d'impact avant publication"`. | Clear, self-explanatory labels + `ⓘ` buttons | <!-- markdown-english-ignore -->
| `ShellContainer.tsx`, `settings.tsx`, `wizards.tsx`, `login.tsx`, `features/**/*.tsx` | Help texts or descriptions containing `PostgreSQL 18`, `DBOS Transact`, `Outbox`, `SHA-256`, `Starlark`, `Wasmtime`, `Passthrough`, `1_ENTERPRISE`, `Service Principal`, `WAITING_FOR_HUMAN_ARBITRATION`, `CONTRIBUTOR_ACTION_REQUIRED`, `orcia://...` exposed bluntly as an explanation sentence | **Sally & Winston**: Clean up all visible labels and replace long inline explanatory paragraphs with short headings accompanied by an `ⓘ` button (`ContextualInfoTriggerButton`) opening the right contextual help on the corresponding section. *Test compatibility note*: retain in `/settings` key-term examples the sample identifiers verified by existing tests (`INHERITANCE_BLOCK`, `ROLE:Chef1`, `aqwZSX`, `BU vs Espace`) while explaining them in plain language. | Short headings + `<ContextualInfoTriggerButton />` wired to the right help column |

### 1.3 GitNexus Impact Analysis (Executed BEFORE Coding)

- **GitNexus queries executed (`repo: "ORCIA"`)**:
  - `gitnexus_query({ search_query: "ContextualHelpColumnAndCenter FourZoneDirectionCShell ShellContainer i18n", repo: "ORCIA" })`
  - `gitnexus_impact({ target: "ShellContainer", direction: "upstream", repo: "ORCIA" })` $\rightarrow$ `impactedCount: 15`, `risk: LOW` (direct caller: `RootLayoutComponent` in `apps/web/src/routes/__root.tsx`).
  - `gitnexus_impact({ target: "ContextualHelpColumnAndCenter", direction: "upstream", repo: "ORCIA" })` $\rightarrow$ `impactedCount: 19`, `risk: HIGH` (direct callers: `InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx` and `OntologyFeaturePanel` in `apps/web/src/features/ontology/index.tsx`).
  - `gitnexus_impact({ target: "FourZoneDirectionCShell", direction: "upstream", repo: "ORCIA" })` $\rightarrow$ `impactedCount: 3`, `risk: LOW` (direct caller: `InnerShellContainer` in `apps/web/src/components/ShellContainer.tsx`).
- **`HIGH` risk mitigation measures on `ContextualHelpColumnAndCenter`**:
  - All new properties added to `ContextualHelpColumnAndCenterProps` (`activeSectionId?: string | null`, `sections?: readonly UiContextualHelpSectionItem[]`) and `FourZoneDirectionCShellProps` (`helpColumnOpen?: boolean`, `onHelpColumnOpenChange?: (open: boolean) => void`) are **strictly optional and backward-compatible**.
  - All existing `data-testid` attributes on `ContextualHelpColumnAndCenter` and `FourZoneDirectionCShell` (`contextual-help-hybrid-panel`, `contextual-help-merged-layers`, `contextual-help-what-for-box`, `help-accordion-steps-btn`, `help-accordion-terms-btn`, `help-accordion-faq-btn`, `contextual-help-version-pill`, `contextual-help-rollback-btn`, `contextual-help-rollback-banner`, `contextual-help-ask-assistant-btn`, `shell-help-toggle-btn`, `zone-contextual-help`) are fully preserved.

### 1.4 Refactoring Opportunities & File Size Control (300–400 Line Threshold)

- **Extraction of the contextual help article catalog**:
  - `apps/web/src/components/ShellContainer.tsx` was `549` lines long because it embedded the construction of contextual help articles (`buildContextualHelpArticle`).
  - We extracted the enriched contextual help catalog (with `sectionId`-targetable sections for all `ⓘ` buttons) into a dedicated module **`apps/web/src/components/contextualHelpCatalog.ts`**, slimming `ShellContainer.tsx` down to `339` lines and cleanly centralizing FR/EN explanations.
- **Reusable `@orcia/ui` component**:
  - Created `packages/ui/src/components/ContextualInfoTriggerButton.tsx` (re-exported in `packages/ui/src/index.ts`), avoiding any help button duplication across `apps/web` screens.

---

## 2. Implementation Plan (Written BEFORE Coding)

### 2.1 Database & Alembic Migrations (`infra/migrations/`)
- *Not applicable (pure `@orcia/ui` Design System, `i18n` dictionaries, `apps/web` views, and UX/UI documentation evolution).*

### 2.2 Hexagonal Core (`packages/orcia-kernel`, `packages/orcia-core`) & Workers (`apps/worker`)
- *Not applicable.*

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI SDK (`packages/api-client`)
- *Not applicable.*

### 2.4 Vite + TanStack Router Direction C SPA (`packages/ui`, `apps/web`)
1. **`@orcia/ui` Design System (`packages/ui`)**:
   - Add in `packages/ui/src/styles/tokens.css` semantic classes `.orcia-info-trigger-btn` (`18px × 18px`, clean clickable circle, `--color-border-subtle` border, `--color-action-primary` text, accessible `:hover` and `:focus-visible`) and `.orcia-help-section-card--active` (visual highlighting of the targeted help section via `--color-action-primary-subtle` and `--color-action-primary`).
   - Create `packages/ui/src/components/ContextualInfoTriggerButton.tsx`:
     - Props: `sectionId: string`, `label: string`, `onOpenHelpSection?: (sectionId: string) => void`, `testId?: string`.
     - Render: `<button type="button" className="orcia-info-trigger-btn" aria-label={label} title={label} data-testid={testId ?? `contextual-info-trigger-${sectionId}`} data-help-section-target={sectionId} onClick={() => onOpenHelpSection?.(sectionId)}><span aria-hidden="true">i</span></button>`.
   - Export `ContextualInfoTriggerButton` and `ContextualInfoTriggerButtonProps` in `packages/ui/src/index.ts`.
   - Update `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` to support controlled opening of the right help column (`helpColumnOpen?: boolean`, `onHelpColumnOpenChange?: (open: boolean) => void`) while preserving default internal state in uncontrolled mode.
   - Update `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx`:
     - Support `activeSectionId?: string | null` and `sections?: readonly UiContextualHelpSectionItem[]` (in `UiContextualHelpArticleView` and `ContextualHelpColumnAndCenterProps`).
     - When an `activeSectionId` is provided, automatically open the corresponding accordion, display and highlight the explanation card `data-testid={`help-section-${section.sectionId}`}` (`data-active="true"`), and trigger `scrollIntoView` if available.
     - Hide internal plumbing keys (`redisCacheKey`, `casKey`) from visible text display while keeping `data-testid="contextual-help-merged-layers"` with a user-centric label.
2. **FR/EN `i18n` Dictionaries & `apps/web` Views**:
   - Purge all internal ORCIA jargon in:
     - `apps/web/src/i18n/locales/fr.ts` and `apps/web/src/i18n/locales/en.ts`
     - `apps/web/src/i18n/locales/inbox_and_cockpit_labels.ts`
     - `apps/web/src/i18n/locales/admin_and_studio_labels.ts`
     - `apps/web/src/i18n/locales/shell_and_search_labels.ts`
     - `apps/web/src/i18n/locales/assistant_labels.ts`
     - `apps/web/src/i18n/locales/governance_and_packs_labels.ts`
   - Create `apps/web/src/components/contextualHelpCatalog.ts` containing contextual help articles and sections (`sectionId`) in French and English for all screens.
   - Enrich `ShellNavigationContextValue` in `apps/web/src/components/ShellContainer.tsx` with `openHelpSection: (sectionId: string) => void`, `activeHelpSectionId: string | null`, and `helpColumnOpen: boolean`, connected to `FourZoneDirectionCShell` and `ContextualHelpColumnAndCenter`.
   - Integrate `ContextualInfoTriggerButton` (`ⓘ`) and clean up inline texts in `ShellContainer.tsx`, `routes/settings.tsx`, `routes/wizards.tsx`, `routes/login.tsx`, and `features/{cockpit,inbox,workspaces,catalog,ontology,gates,finops,admin}/index.tsx`.
   - Update `docs/help/fr/spaces-sources.md` and `docs/help/en/spaces-sources.md`.
3. **Documentation of UX/UI Invariants**:
   - Update `GEMINI.md`, `CLAUDE.md`, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`, and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md` to record the 3 golden rules (Zero internal jargon, Immediate self-explanatory labels, Zero inline explanatory walls of text — Redirect via `ⓘ` icon to the right contextual help).
4. **Unit Tests & Verification**:
   - Add Vitest tests in `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` and `apps/web/src/__tests__/i18n-and-shell.test.tsx` (testing `ⓘ` click opening right help and activating the targeted section + automated anti-internal-jargon test on `frDictionary` and `enDictionary`).

---

## 3. Summary of Changes & Results (Completed AFTER Implementation)

### 3.1 Table of Created / Modified Files

| File | Action | Role & Details |
| :--- | :---: | :--- |
| `packages/ui/src/components/ContextualInfoTriggerButton.tsx` | **Created** | `@orcia/ui` Design System component displaying a clean circular `18px × 18px` button with letter `"i"`, accessible (`aria-label`, `title`, `data-testid="contextual-info-trigger-${sectionId}"`, `data-help-section-target`), triggering `onOpenHelpSection(sectionId)` on click. |
| `packages/ui/src/styles/tokens.css` | **Modified** | Added semantic classes `.orcia-info-trigger-btn` (`:hover`, `:focus-visible`, zero raw hex) and `.orcia-help-section-card` / `.orcia-help-section-card--active`. |
| `packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx` | **Modified** | Added `UiContextualHelpSectionItem`, `article.sections`, and `activeSectionId?: string \| null`; automatic opening of the associated accordion, highlighting (`data-active="true"`) of `help-section-${sectionId}`, `scrollIntoView`, and visual hiding of technical keys (`redisCacheKey`, `casKey`). |
| `packages/ui/src/primitives/FourZoneDirectionCShell.tsx` | **Modified** | Added optional controlled props `helpColumnOpen?: boolean` and `onHelpColumnOpenChange?: (open: boolean) => void` to enable automatic opening of the right help column on `ⓘ` click. |
| `packages/ui/src/index.ts` | **Modified** | Public export of `ContextualInfoTriggerButton`, `ContextualInfoTriggerButtonProps`, and `UiContextualHelpSectionItem`. |
| `packages/ui/src/__tests__/four-zone-shell-and-cockpit.test.tsx` | **Modified** | Added unit test validating `ContextualInfoTriggerButton`, controlled opening of `FourZoneDirectionCShell`, and `data-active="true"` highlighting of `help-section-iam-org-tree` in `ContextualHelpColumnAndCenter`. |
| `apps/web/src/i18n/locales/fr.ts` & `en.ts` | **Modified** | Complete purge of internal jargon (`DBOS`, `PostgreSQL 18`, `Starlark`, `Wasmtime`, `Passthrough`, `Tie-Break`, `Rubber-stamping`, `What-If`, `Rebase`, `Verrou V1`, `SHA-256`, `FIFO`, `SSE`, `human_authored_required`) with 100% recursive FR/EN key parity. | <!-- markdown-english-ignore -->
| `apps/web/src/i18n/locales/inbox_and_cockpit_labels.ts` | **Modified** | User-centric rewording of Cockpit, Decision Inbox, Execution Timeline, and Careful Review labels. |
| `apps/web/src/i18n/locales/admin_and_studio_labels.ts` | **Modified** | User-centric rewording of Studio, Catalog, Permissions, Error Diagnostics, and Authentication labels. |
| `apps/web/src/i18n/locales/shell_and_search_labels.ts` | **Modified** | User-centric rewording of Contextual Help, Smart Search, and Knowledge Map labels. |
| `apps/web/src/i18n/locales/assistant_labels.ts` | **Modified** | User-centric rewording of My Assistant, Action Proposals, and Guided Diagnostics labels. |
| `apps/web/src/i18n/locales/governance_and_packs_labels.ts` | **Modified** | User-centric rewording of Business Packs, Process Compliance, and External Tools Connection labels. |
| `apps/web/src/components/contextualHelpCatalog.ts` | **Created** | Centralized catalog of FR/EN contextual help cards per route with targeted sections (`iam-org-tree`, `iam-role-grants`, `iam-inheritance-block`, `connectors-overview`, `ai-models-overview`, `packs-overview`, `workflows-overview`, `audit-overview`, `module-overview`, `cockpit-decisions`, `assistant-modes`, `workspace-sources`, `glossary-rules`). |
| `apps/web/src/components/ShellContainer.tsx` | **Modified** | Refactored via `contextualHelpCatalog.ts` (reduced from `549` to `339` lines) and wired `openHelpSection(sectionId)` / `activeHelpSectionId` / `helpColumnOpen` into `ShellNavigationContextValue`. |
| `apps/web/src/components/ModuleWorkspaceView.tsx` | **Modified** | Added `<ContextualInfoTriggerButton sectionId="module-overview" />` next to each module title. |
| `apps/web/src/routes/{settings,wizards,login}.tsx` | **Modified** | Removed inline technical jargon blocks and added `<ContextualInfoTriggerButton />` buttons (`iam-org-tree`, `iam-role-grants`, `ai-models-overview`, `connectors-overview`, `audit-overview`, `module-overview`). |
| `apps/web/src/features/{cockpit,workspaces,inbox,catalog,ontology,gates,finops,admin}/index.tsx` & `PlatformOnboardingChecklistCard.tsx` | **Modified** | User-centric rewording of all inline texts and addition of `<ContextualInfoTriggerButton />` buttons connected to the right contextual help column. |
| `apps/web/src/__tests__/i18n-and-shell.test.tsx` | **Modified** | Added integration test for `ⓘ` click (`contextual-info-trigger-iam-org-tree` and `contextual-info-trigger-iam-role-grants`) opening the right help column and activating the corresponding section + automated anti-jargon test across 100% of `frDictionary` and `enDictionary` leaves. |
| `docs/help/{fr,en}/spaces-sources.md` | **Modified** | Reworded FR/EN Markdown help guides without internal jargon. |
| `GEMINI.md`, `CLAUDE.md`, `EXPERIENCE.md`, `DESIGN.md` | **Modified** | Permanently recorded the 3 golden rules of user-centric microcopy and the targeted `ⓘ` contextual help trigger (`ContextualInfoTriggerButton`). |

### 3.2 Metrics & Verification Gates (`AD-17` & `AD-19`)

- **TypeScript Tests & Typecheck (`pnpm turbo run lint typecheck test`)**:
  - `@orcia/ui`: `13` test files passed (`44 / 44` green tests), `0` TypeScript errors (`tsc --noEmit`).
  - `@orcia/web`: `1` test file passed (`15 / 15` green tests including 100% recursive FR/EN parity, internal anti-jargon test, and `ⓘ` open/highlight test), `0` TypeScript errors (`tsc --noEmit`).
  - `@orcia/api-client`: `lint`, `typecheck`, `test` green.
- **Python Quality & Boundaries**:
  - `.venv/bin/ruff check .`: `All checks passed!`
  - `.venv/bin/ruff format --check .`: `496 files already formatted`
  - `.venv/bin/lint-imports`: `5 kept, 0 broken` (`AD-19` & `AD-20`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: `{"ok": true, "total_findings": 0}`.
- **GitNexus Graph Analysis (`detect_changes`)**:
  - No regressions or contract breakages detected on existing flows.

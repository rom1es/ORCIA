# Story 23.4 — Unifying PG18 `Accostage X/6`, Removing Day 0 Phantoms (`AP`, `Notifications 4`) & First Administrator Modal Ergonomics

- **Date**: 2026-11-20
- **Story / Sprint Key**: `23-4-unification-accostage-x-sur-6-fin-fantomes-jour0-et-modale-admin` (`Epic 23` — Wave 1 `P1`)
- **Capability(ies)**: `CAP-005`, `CAP-060`, `CAP-061` — classification: `feature` + `ux` + `hygiene` (`REM23-06`, `REM23-07`, `REM23-08` / `ARCH23-05`, `P1-UX-4`, `P1-UX-6`, `P1-UX-7`, `P2-UX-8`, `P2-UX-9`, `P2-UX-11`)
- **Author / Context**: `22.10-impl` (scoping) / `23.4-impl` + `23.4-test` + `23.4-validate` (`APPROVED` Round 2). Aligns the Day 0 onboarding flow on a single PostgreSQL 18 source of truth **`Accostage X/6`**, removes the phantom `AP` identity and `Notifications 4` prior to first user creation, eliminates Cluster A pre-auth `401` requests, homogenizes the shell under the Day 0 modal, and fixes the ergonomic defects of `FirstBootAdminSetupModal`.
- **Associated Commits**: `feat(epic-23): unify accostage 0-6/6, eliminate Day 0 phantoms & Cluster A 401s (story 23.4)` (on `feat/epic-23-remediation-pg18-sse-direction-c`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **E2E Evidence & Screenshots (`e2e-campaign-epic-22`)**:
  1. **`Accostage X/5` vs `6` Milestones Split-Brain (`REM23-06` / `P1-UX-6`, `ARCH23-05`)**:
     - On [`#5` (`01-day0-boot` F5)](../e2e-campaign-epic-22/screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--le-premier-administrateur-cree-survit-a-un-f5-sans-localstorage-rehydratation-postgresql--passed.png) and [`#10` (`03-human-led`)](../e2e-campaign-epic-22/screenshots/03-human-led-anchor-and-arbitration/desktop-cockpit--signature-de-l-ancrage-violet-30-car-rejet-agent-422-arbitrage-motive-et-survie-au-f5--passed.png), `Accostage 0/5` is rendered twice while Step 1 (`Alice Admin E2E ✓`) is already validated (`2/5` in `#10` still ignores Step 1); Step 3 restarts at `1. Modèles IA` (duplicate of Step 2) and truncates 3 labels out of 5 (`2. Structure Organisationnel...`, `4. Sources Documentaires &...`, `5. Packs Métiers & Atelier de...`).
     - Code root cause: [`progressive_accostage.py#L146`](../../../packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py#L146) pre-populates `self._completed_keys = {"first-admin"}` on `ACCOSTAGE_SIX_MILESTONES` (`6` milestones, `L54-L97`), whereas [`platformSetupStore.tsx#L451-L466`](../../../apps/web/src/components/platformSetupStore.tsx#L451-L466) recalculates `/5` without `adminCreated`, and [`platformSetupHydration.ts#L191`](../../../apps/web/src/components/platformSetupHydration.ts#L191) ignores `workspace_llm_tier_mappings`.
  2. **Day 0 Pre-Admin Phantoms & Dead Props (`REM23-07` / `P1-UX-7`, `P2-UX-11`, `ARCH23-05`)**:
     - With `0` users in the database ([`#2` modal](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--apres-reset-jour-0-la-modale-de-premier-administrateur-est-presentee--passed.png), [`#4` 16.2](../e2e-campaign-epic-22/screenshots/00-stack-smoke/desktop-cockpit--story-16-2-moteur-reflexif-asyncio-survie-f5-waiting-write-preview-approbation-writeprev--failed.png), [`#6` reset](../e2e-campaign-epic-22/screenshots/01-day0-boot-and-f5-persistence/desktop-cockpit--apres-reset-jour-0-la-modale-revient-0-utilisateur-en-base--passed.png)), [`ShellContainer.tsx#L119-L125`](../../../apps/web/src/components/ShellContainer.tsx#L119-L125) falls back to [`DEFAULT_HUMAN_PROFILE`](../../../apps/web/src/components/shellPresets.ts#L26-L32) (`AP Administrateur de la ... Contributeur`), `buildShellNotificationItems` (`shellScopeOptions.ts#L252-L336`) injects `Notifications 4`, `hiddenMenuKeys` (`L263-L264`) hides `Configuration` (`7` menus vs `8`), and `buildShellDisabledMenuKeys` (`shellScopeOptions.ts#L189-L221`) leaves `Mes Espaces` and `Aide` black/active while the others are grayed out without an explanatory tooltip. In addition, `ShellContainer.tsx#L202-L204,L278-L287` retains `5` dead props (`showOrganizationMenu`, `organizationMenuActive`, `activityMenuActive`, `onSelectOrganizationMenu`, `onSelectActivityMenu`).
  3. **First Administrator Modal (`REM23-08` / `P1-UX-4`, `P2-UX-8`)**:
     - In [`FirstBootAdminSetupModal.tsx`](../../../apps/web/src/components/FirstBootAdminSetupModal.tsx), `closeLabel="Annuler (Esc)"` (`L105`) and `first-boot-admin-cancel-btn` (`L221-L228`) render two identical `Annuler (Esc)` buttons (with the English abbreviation `Esc` and a dominant black border in the top-right corner), the password field shows `placeholder="••••••••••••"` over `WebkitTextSecurity: "disc"` (`L193,L199`), and the primary CTA `Créer le compte Administrateur` (`L233-L244`) lacks `#2563EB` hierarchy.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `ProgressiveDay0AccostageService` (`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py:L130-L335`): `impactedCount: 590`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 3` (`bootstrap/__init__.py`, `sql_first_user_guard.py`), `d=2: 404`, `d=3: 183`, `processes_affected: 195`, `modules_affected: 20`.
  - `ProgressiveDay0AccostageBanner` (`packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx`): `impactedCount: 127`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 87`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 18`.
  - `InnerShellContainer` (`apps/web/src/components/ShellContainer.tsx`): `impactedCount: 131`, `risk: "CRITICAL"`, `epistemic: "exact"`, `direct: 91`, `d=2: 33`, `d=3: 7`, `processes_affected: 138`, `modules_affected: 20` (`ShellContainer` has `6` homonyms in the index, max `impactedCount: 562`).
  - `FirstBootAdminSetupModal`: affected by GitNexus index lag (`2 commitsBehind`), verified by direct inspection (`L80-L260`).
- **File Size & Mandatory Splits (`> 300–400` L)**:
  - `apps/web/src/components/platformSetupStore.tsx` (`521` L > `400` L): extract `Accostage6Milestones` types/derivations into `platformSetupAccostage.ts` (`< 200` L) and bring `platformSetupStore.tsx` under `< 380` L.
  - `apps/web/src/components/ShellContainer.tsx` (`403` L > `400` L): remove the `5` dead Epic 21 props and extract pre-admin guard helpers into `shellPresets.ts` / `shellScopeOptions.ts` to drop below `< 350` L.
  - `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` (`335` L): keep under `< 350` L.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No migration required: all PG18 tables (`users`, `workspace_llm_tier_mappings`, `org_units`, `workspaces`, `workspace_datasources`, `workflow_definitions_v2`) already exist.

### 2.2 Hexagonal Core Domain (`packages/orcia-core/`)
1. **`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`**:
   - Remove the hardcoded `self._completed_keys = {"first-admin"}` at `L146`: compute the first milestone (`first-admin`) dynamically from the actual PG18 count (`users_count > 0` / `admin_created`).
   - Harmonize `ACCOSTAGE_SIX_MILESTONES` (`L54-L97`) with the 6 non-redundant milestones: `1. Compte Admin`, `2. Modèles IA`, `3. Organisation`, `4. Premier Espace`, `5. Première Source`, `6. Premier Processus`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Verify that the bootstrap/accostage status endpoint also reflects `workspace_llm_tier_mappings` (`modelsCount > 0`) upon hydration after `F5`.
- Regenerate `@orcia/api-client` if any accostage DTO field is adjusted (`0-diff` OpenAPI).

### 2.4 UI & Experience (`apps/web/`, `packages/ui/`)
1. **Unifying `Accostage X/6` (`platformSetupStore.tsx`, `platformSetupHydration.ts`, `cockpit/index.tsx`, `ProgressiveDay0AccostageBanner.tsx`)**:
   - Remove the divergent `/5` calculation and align on the `6` PG18 milestones (`adminCreated` included upon first admin creation → `1/6`, then `workspace_llm_tier_mappings`, `orgUnits`, `workspaces`, `datasources`, `workflows`).
   - Display **a single** `Accostage X/6` badge in the card header (remove the external duplicate in `cockpit/index.tsx#L181-L243`).
   - Fix Step 3 so it no longer duplicates `1. Modèles IA` (Step 2) and widen list widths/columns so no label is truncated at `1440px`.
2. **Eliminating Day 0 Pre-Admin Phantoms (`ShellContainer.tsx`, `shellScopeOptions.ts`, `FourZoneSidebarRail.tsx`)**:
   - When `platformAdmin === null` (`0` users in database):
     - Do **not** fall back to `DEFAULT_HUMAN_PROFILE` (`AP`): display a neutral anonymous state (or no user profile card).
     - Do **not** generate the `4` synthetic `SETUP_PREREQUISITE` notifications (`Notifications 4` -> `0` / hidden until a user is created).
     - Uniformly lock blocked Day 0 menu entries with readable WCAG AA contrast and an explanatory tooltip on hover/focus.
     - **E2E compatibility alert (`shell.spec.ts#L55-L56,L94-L102`)**: `shell.spec.ts` currently asserts the absence of `eight-menu-item-configuration` without `PLATFORM_ADMIN` and inspects `disabledReasons` (`aria-disabled="true"`). Preserve this explicit contract or synchronize `shell.spec.ts` consistently with the Direction C `RBAC` policy (`Configuration` reserved for `PLATFORM_ADMIN` roles).
     - Remove the `5` dead props `showOrganizationMenu`, `organizationMenuActive`, `activityMenuActive`, `onSelectOrganizationMenu`, `onSelectActivityMenu` in `ShellContainer.tsx`.
3. **Day 0 Modal Ergonomics (`FirstBootAdminSetupModal.tsx`, `RadixDesignSystemPrimitives.tsx`, `fr.ts`)**:
   - Remove the duplicate `Annuler (Esc)` button (`first-boot-admin-cancel-btn` `L221-L228`); keep only accessible closing consistent with the mandatory nature of Day 0 admin creation (no ambiguous cancel or English `(Esc)`, use `(Échap)` if closing is present).
   - Remove `placeholder="••••••••••••"` (`L193`) in favor of an empty field (`placeholder=""` + show/hide password eye toggle button).
   - Give the primary CTA `Créer le compte Administrateur` a crisp solid `#2563EB` style (and a clearly differentiated disabled state while required fields are incomplete).

### 2.5 Impact Analysis on the Test Pyramid (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (`pytest`)**: unit tests on `progressive_accostage.py` verifying `0/6` without user, `1/6` upon admin creation (without hardcoded `{"first-admin"}`), and actual `1/6 -> 6/6` progression.
- **Layer 1b (`Vitest`)**: update/add tests in `apps/web/src/__tests__/` (`day0-modal-and-settings-auth-token-wiring.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`) verifying: zero `AP`, zero `Notifications 4` at `0` users, a single `Accostage X/6` badge, no duplicate `Annuler` button, and presence of the password eye toggle button.
- **Layer 2 (`testcontainers` PG18)**: extension of `test_contextual_help_and_accostage_postgres18.py` verifying `Accostage 0/6 -> 1/6 -> 2/6` after admin and AI model creation in `workspace_llm_tier_mappings`.
- **Layer 5 (E2E)**: `01-day0-boot-and-f5-persistence.spec.ts` and `shell.spec.ts` green on Desktop + Mobile.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py` | Modification | Removed hardcoded `{"first-admin"}` initialization; `0/6` by default and dynamic PG18 `0/6..6/6` synchronization via `sync_from_pg18_counts`. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_accostage_counts.py` & `sql_platform_setup_store.py` | Modification | Full PG18 counting of the 6 milestones (`users`, `org_units`, `workspaces`, `workspace_llm_tier_mappings`/`llm_model_endpoints`, `workspace_datasources`, `workflow_definitions_v2`/`workflow_runs`) and hydration of `llm_tiers` from `workspace_llm_tier_mappings WHERE is_active = TRUE` when `platform_settings` is empty. |
| `apps/api/src/orcia_api/routers/bootstrap_accostage.py` & `schemas/bootstrap.py` (+ SDK `packages/api-client/`) | Modification | Exposed PG18 counts and `workflows_count` in `AccostageStatusResponse` + OpenAPI `0-diff` regeneration. |
| `apps/web/src/components/platformSetupStore.tsx`, `platformSetupContextTypes.ts`, `platformSetupAccostage.ts`, `platformSetupHydration.ts` | Refactoring / Creation | Modular extraction (`platformSetupStore.tsx` < 350 L); strict `Accostage 0/6..6/6` unification without protected pre-auth requests (Cluster A `401`s eliminated). |
| `apps/web/src/components/ShellContainer.tsx`, `ShellAuthFallbackView.tsx`, `shellPresets.ts`, `shellScopeOptions.ts`, `shellNotificationBuilder.ts` | Refactoring / Creation | Removed `DEFAULT_HUMAN_PROFILE` (`AP`), removed `Notifications 4` prior to admin creation, removed the 5 dead Epic 21 props, uniformly locked Day 0 menu items (`spaces`, `help`, etc.) with WCAG AA tooltips. |
| `packages/ui/src/primitives/OrciaPasswordInput.tsx`, `RadixDesignSystemPrimitives.tsx`, `FourZoneDirectionCShell.tsx`, `ProgressiveDay0AccostageBanner.tsx`, `tokens.css` | Creation / Modification | Reusable `<OrciaPasswordInput />` component (`maskMode="masked-text" | "password"`, i18n eye toggle, zero `placeholder="••••"`), explicit `aria-modal="true"` on `OrciaDialog`, `[` shortcut guard when an `aria-modal="true"` dialog is open, `#2563EB` hierarchy + Step 3 fix without truncation. |
| `apps/web/src/components/FirstBootAdminSetupModal.tsx`, `apps/web/src/features/cockpit/index.tsx`, `apps/web/src/i18n/locales/shell_and_search_labels.ts` | Modification | Removed duplicate `Annuler (Esc)` button, password + confirmation fields via `OrciaPasswordInput` with `autoFocus`, crisp `#2563EB` primary CTA, removed duplicate `/5` badge on Cockpit. |
| `infra/scripts/e2e/reset_day0.py` | Modification | Idempotent re-sync of `declarative_pack_bundles` after `TRUNCATE CASCADE` during E2E Day 0 reset. |
| `tests/unit/test_epic_9_story_9_2_accostage_and_first_user.py`, `tests/integration/test_contextual_help_and_accostage_postgres18.py`, `tests/integration/test_e2e_reset_day0_postgres18_and_redis.py`, `packages/ui/src/__tests__/orcia-password-input.test.tsx` + Vitest/E2E audits | Creation / Modification | Full coverage across all 5 `AD-17` layers, PG18 progression `0/6 -> 6/6` with `create_app()` RAM eviction, `declarative_pack_bundles >= 1`, `OrciaPasswordInput`, `OrciaDialog aria-modal="true"`, `[` guard, and `createWorkspaceViaUi` stabilization. |

### 3.2 Metrics, Quantitative Results & Quality
- **Test Coverage (Story 23.4 bootstrap module)**: **`96.75 %`** (`progressive_accostage.py` `99 %`, `sql_platform_setup_store.py` `93 %`, `sql_accostage_counts.py` `91 %`) — $\ge 90\%$ requirement met.
- **Full Python Unit Suite**: `.venv/bin/pytest tests/unit/ -q` (`100 %` green, exit code `0`).
- **PostgreSQL 18 + Redis 7.4 Integration (`testcontainers`, real `create_app()` Composition Root without override)**: `test_contextual_help_and_accostage_postgres18.py` + `test_e2e_reset_day0_postgres18_and_redis.py` — **`2 passed`** (`0` skip, `0` fail).
- **Static Quality, Contracts & Architecture**:
  - `.venv/bin/ruff check` & `ruff format --check`: `0` errors (`850` compliant files).
  - `.venv/bin/mypy --strict`: `0` errors (`551` Python files + `infra/scripts/e2e/reset_day0.py`).
  - `.venv/bin/lint-imports`: **`Contracts: 5 kept, 0 broken`** (`597` files).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **`0` findings**.
  - `pnpm turbo run lint typecheck test`: **`9/9` tasks passed** (`@orcia/api-client`, `@orcia/ui` `29` suites / `97` tests, `@orcia/web` `53` suites / `203` tests, including all AST audits `no-hidden-legacy-panels`, `e2e-testids-sync`, `anti-jargon-and-secrets-ui`, `zero-dead-buttons-and-silent-catches`).
- **Recorded Technical Debt**: added `ACTION_ITEM-23.4` (`status: open`, `priority: P3`) in `docs/implementation-artifacts/sprint-status.yaml` for the future split of `apps/web/src/components/platformSetupGovernanceActions.ts` (`502` L) and `apps/web/src/i18n/locales/shell_and_search_labels.ts` (`628` L) noted by `23.4-validate`.

### 3.3 Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Desktop E2E Canary Chain (`--project=desktop-cockpit --retries=0 --timeout=35000`, without `ORCIA_E2E_SEED_FIXTURES`)**: **`19 passed, 3 skipped (mobile-only), 0 failed`** across the 9 specs (`00-stack-smoke`, `01-day0-boot-and-f5-persistence`, `02-assistant-streaming-and-folders`, `03-human-led-anchor-and-arbitration`, `05-mobile-companion-and-rgaa`, `11-screens-smoke-without-server-errors`, `12-finops-and-audit-provenance`, `13-epic-7-autonomous-governance-and-supervision`, `shell.spec.ts`), with **`7/7` Desktop PNG screenshots visually validated** by `23.4-validate` (verdict **`APPROVED`**).
- **Documentation & Catalog Consistency**: `pnpm site:sync && pnpm site:check` (`0` errors), `scripts/check_implementation_docs.py`, and `test_epic22_to_epic23_traceability.py` validated prior to commit.

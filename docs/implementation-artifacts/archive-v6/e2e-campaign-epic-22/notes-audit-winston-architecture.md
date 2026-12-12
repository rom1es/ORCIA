# 🏗️ Cross-Audit Architecture & PostgreSQL 18 Truth — Epic 22 E2E Campaign (Winston / Story 22.9)

- **Auditor**: 🏗️ **Winston** (System Architect — `bmad-agent-architect`)
- **Scope**: Architectural diagnosis of root causes from the Epic 22 E2E campaign (`feat/epic-22-remediation-pg18-direction-c`, commit `a1bb059`), cross-check against 🎨 **Sally**'s visual findings ([`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md)), interface arbitrations, and topological sequencing for **Epic 23**.
- **Applied References**:
  - [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) (`AD-1`..`AD-24`)
  - [`sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-18-epic-22-remediation-plan.md)
  - [`bilan-execution-tests-e2e-epic-22.md`](./bilan-execution-tests-e2e-epic-22.md) & [`playwright-results.json`](./playwright-results.json)
  - [`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md) & screenshots in `./screenshots/`
  - Architectural invariants and append-only trigger policy in [`GEMINI.md`](../../../GEMINI.md)

---

## 1. Executive Summary & PostgreSQL 18 Truth Metrics

🏗️ The Epic 22 campaign (`110` planned scenarios: `55` `desktop-cockpit` + `55` `mobile-companion`, duration `432,047 ms` / `7.20 min`) demonstrates a **PostgreSQL 18 maturity paradox**:

1. **Positive proof (`#1`–`#10`)**: Epic 22 fixes eliminated the PG18 persistence failures seen in Epic 21 on Mon Assistant folders (`#8`, `#9` PASS in `assistant_folders`) and on the *Human-Led* workflow (`#10` PASS in `human_anchor_signatures`, `step_executions`, `blackboard_snapshots`).
2. **Latent failure exposed (`#10` → `#11`–`#110`)**: as soon as scenario `#10` (`03-human-led-anchor-and-arbitration.spec.ts`) actually inserted rows into `step_executions` and `blackboard_snapshots`, the Day 0 reset script (`resetDay0()`) hit the `ON DELETE RESTRICT` constraint on `blackboard_snapshots`, triggering **`87` cascading failures** (`43` desktop + `44` mobile) and masking **`100%` of Mobile Companion (`0 / 55` PASS)** as well as all specs `04` through `21` and `shell.spec.ts`.
3. **Proof of Fail-Closed hardening (`#3`, `#4`, `#7`)**: after purging `ORCIA_E2E_SEED_FIXTURES`, the E2E stack (`ORCIA_ENV="e2e"`) legitimately rejects anonymous smoke API requests with `HTTP 401` (`#3`, `#4`) and exposed a critical missing `Authorization: Bearer` header in the SSE client `streamAssistantTurnSse` (`#7`, plus the same latent defect in `useReflexiveExecutionController.ts` and the inverse gap of missing auth on `/api/v1/events/stream`).

| Category | Scenarios | Architectural Root Causes (`ARCH23-*`) |
| --- | ---: | --- |
| **Passed (`passed`)** | **7** (`#1`, `#2`, `#5`, `#6`, `#8`, `#9`, `#10`) | Real PG18 persistence proven, but residual Shell/Help/Accostage/Cockpit/Modal defects (`ARCH23-04`..`ARCH23-08`) |
| **Direct `HTTP 401` Failures** | **3** (`#3`, `#4`, `#7`) | Anonymous Day 0 E2E requests (`ARCH23-02`) + SSE client without `Authorization: Bearer` (`ARCH23-03`) |
| **`resetDay0()` Cascade Failures** | **87** (`#11`–`#110` excluding skips) | `DELETE FROM step_executions` blocked by FK `ON DELETE RESTRICT` + append-only triggers (`ARCH23-01`), masking `04`–`21` & Mobile (`ARCH23-10`) |
| **Skipped (`skipped` viewport)** | **13** (`2` desktop, `11` mobile) | Expected `test.skip` guards on non-targeted viewport |

---

## 2. Architectural Diagnosis of Root Causes (`ARCH23-01`..`ARCH23-10`)

### `ARCH23-01` (`P0`) — Collision Between `09_reset_db_first_boot.py` (`DELETE FROM`) and `ON DELETE RESTRICT` Constraints + Append-Only Triggers

- **Exact location**:
  - E2E caller: [`apps/web/e2e/support/day0.ts`](../../../apps/web/e2e/support/day0.ts#L12-L18) → [`infra/scripts/e2e/reset_day0.py`](../../../infra/scripts/e2e/reset_day0.py#L23-L39)
  - SQL script: [`infra/scripts/maintenance/09_reset_db_first_boot.py`](../../../infra/scripts/maintenance/09_reset_db_first_boot.py#L38-L108) and [`L137-L159`](../../../infra/scripts/maintenance/09_reset_db_first_boot.py#L137-L159)
  - PG18 constraints & triggers:
    - [`infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py`](../../../infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py#L90-L92) (`run_id REFERENCES workflow_runs(id) ON DELETE RESTRICT`, `step_execution_id REFERENCES step_executions(id) ON DELETE RESTRICT`, `parent_snapshot_id REFERENCES blackboard_snapshots(id) ON DELETE RESTRICT`) and [`L138-L142`](../../../infra/migrations/versions/0011_story_3_2_step_executions_and_blackboard_snapshots.py#L138-L142) (`trg_blackboard_snapshots_append_only` `BEFORE UPDATE OR DELETE ... FOR EACH ROW`)
    - [`infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py`](../../../infra/migrations/versions/20261116_0601_story_6_1_audit_ledger_append_only.py#L145-L153) (`prevent_audit_ledger_mutation` `BEFORE UPDATE OR DELETE ON audit_ledger FOR EACH ROW`)
    - [`infra/migrations/versions/0015_story_3_4_human_anchors_and_arbitration.py`](../../../infra/migrations/versions/0015_story_3_4_human_anchors_and_arbitration.py#L42) (`authored_by_user_id REFERENCES users(id) ON DELETE RESTRICT`)
    - [`infra/migrations/versions/0013_story_3_2e_connector_schemes_expand.py`](../../../infra/migrations/versions/0013_story_3_2e_connector_schemes_expand.py#L89) (plus `L108`, `L127`, `L146`: `ON DELETE RESTRICT` to `connector_schemes(scheme)`)
  - Non-`public` DBOS schema: [`packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py`](../../../packages/orcia-core/src/orcia_core/orchestration/_internal/dbos_engine.py#L89-L109) and [`uow.py`](../../../packages/orcia-core/src/orcia_core/orchestration/_internal/uow.py#L70-L93) (`schema="dbos"`).

- **Failure mechanism**:
  1. `09_reset_db_first_boot.py` places `alembic_version`, `blackboard_snapshots`, and `audit_ledger` in `PROTECTED_TABLES` (`L38-44`), then loops with `DELETE FROM {table_name}` over `ORDERED_MUTABLE_TABLES_TO_CLEAR` (`L145-150`, including `step_executions` at `L59` and `workflow_runs` at `L62`), followed by a loop over any other `public` table (`L153-158`).
  2. As soon as test `#10` (`03-human-led-anchor-and-arbitration.spec.ts`) creates a step execution and signs the human anchor in PG18, `blackboard_snapshots` holds at least one row referencing `step_executions(id)` and `workflow_runs(id)` via `ON DELETE RESTRICT` (`0011:L90-91`).
  3. On the very next call to `resetDay0()` (scenario `#11`), `DELETE FROM step_executions` immediately violates FK `blackboard_snapshots_step_execution_id_fkey` (`RestrictViolationError`), rolling back the entire transaction and leaving `Alice Admin E2E` in DB for all **87 subsequent scenarios**.
  4. **Three secondary blind spots detected in this mechanism**:
     - **`connector_schemes` reference table**: missing from both `PROTECTED_TABLES` and `ORDERED_MUTABLE_TABLES_TO_CLEAR`, so it gets targeted by the dynamic loop `L153-158` (`DELETE FROM connector_schemes`) whereas `00-stack-smoke.spec.ts:L64-68` requires its presence after `resetDay0()`.
     - **`dbos` schema & E2E Redis**: `09_reset_db_first_boot.py:L141` only inspects `schemaname = 'public'` (leaving potential residual `dbos.*` checkpoints), and `reset_day0.py` neither flushes Redis (`help:*`, `speed2:*`, `lock:step:*` locks) nor resets `app.state.platform_setup_snapshot` inside the live FastAPI `uvicorn` process kept running by `e2e_stack.py`.

- **Architectural arbitration (strict compliance with `GEMINI.md` on append-only triggers)**:
  - **Blocking rule**: `GEMINI.md` strictly forbids disabling (`ALTER TABLE ... DISABLE TRIGGER`) append-only triggers `trg_blackboard_snapshots_append_only` and `prevent_audit_ledger_mutation` in migrations or maintenance scripts.
  - **Option A — `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` exclusively inside the isolated E2E stack (`reset_day0.py`)**:
    - *Verified PostgreSQL 18 property*: the triggers in `0011:L138-142` and `20261116_0601:L148-152` are declared `BEFORE UPDATE OR DELETE ... FOR EACH ROW` (and **not** `BEFORE TRUNCATE`). A `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` on transactional/append-only tables (strictly **excluding** `alembic_version` and `connector_schemes`, and resetting `platform_auth_settings` + `boot_epoch` + `dbos.*` excluding DBOS system tables if needed) atomically empties `step_executions`, `workflow_runs`, `blackboard_snapshots`, and `audit_ledger` without ever touching or disabling any trigger.
    - *Mandatory guardrail*: **never** put this `TRUNCATE` of append-only tables in the shared maintenance script [`09_reset_db_first_boot.py`](../../../infra/scripts/maintenance/09_reset_db_first_boot.py) (which must stay safe for a dev/staging DB by refusing or keeping append-only tables intact). Confine it strictly to [`infra/scripts/e2e/reset_day0.py`](../../../infra/scripts/e2e/reset_day0.py) after verifying [`is_isolated_e2e_database_url(state["database_url"])`](../../../infra/scripts/e2e/e2e_stack_config.py#L28) (`dbname == "orcia_e2e"`, local host, non-dev port), complemented by a `FLUSHDB` on `state["redis_url"]` and a `boot_epoch` bump.
  - **Option B — Instant cloning from a template database (`orcia_e2e_template`) in `e2e_stack.py`**:
    - *Advantage*: bit-exact Day 0 state in `< 150 ms`.
    - *Drawback*: forces `uvicorn` (`asyncpg` + `DBOS`) and all its connection pools to close/reopen on every `resetDay0()` (`DROP DATABASE ... WITH (FORCE)` kills active FastAPI connections and triggers `Pool/ConnectionClosed` errors on `app_lifespan`).
  - **Recommended decision**: **Option A (`TRUNCATE ... RESTART IDENTITY CASCADE` targeted under `is_isolated_e2e_database_url` guard + Redis `FLUSHDB` in `reset_day0.py`)** + explicit addition of `"connector_schemes"` to `PROTECTED_TABLES` in `09_reset_db_first_boot.py` and safe cleanup `if COUNT(*) == 0` / explicit guard in maintenance.

---

### `ARCH23-02` (`P0`) — `HTTP 401` Rejections on `00-stack-smoke.spec.ts` `#3` and `#4` (Test Misalignment vs `ORCIA_ENV="e2e"` Hardening)

- **Exact location**:
  - E2E tests: [`apps/web/e2e/00-stack-smoke.spec.ts`](../../../apps/web/e2e/00-stack-smoke.spec.ts#L34-L141) (`#3` `L34-70` `GET /api/v1/sources/inspect-lines`, `#4` `L72-141` `POST /api/v1/executions/reflexive` / `GET /api/v1/executions/{id}`)
  - E2E config: [`infra/scripts/e2e/e2e_stack_config.py`](../../../infra/scripts/e2e/e2e_stack_config.py#L76) (`"ORCIA_ENV": "e2e"`)
  - Auth guard:
    - [`apps/api/src/orcia_api/routers/sources_surgical.py`](../../../apps/api/src/orcia_api/routers/sources_surgical.py#L113) (`resolve_request_user`)
    - [`apps/api/src/orcia_api/routers/executions_trace.py`](../../../apps/api/src/orcia_api/routers/executions_trace.py#L90) (and `L190`, `L212`: `resolve_request_user`)
    - [`apps/api/src/orcia_api/routers/_auth_token_issuer.py`](../../../apps/api/src/orcia_api/routers/_auth_token_issuer.py#L29-L34)
    - [`packages/orcia-core/src/orcia_core/permissions/service.py`](../../../packages/orcia-core/src/orcia_core/permissions/service.py#L100-L109) and [`L197-L202`](../../../packages/orcia-core/src/orcia_core/permissions/service.py#L197-L202)

- **Failure mechanism**:
  - `00-stack-smoke.spec.ts` runs `resetDay0()` in `beforeEach` (`L8-10`), leaving `0` users in DB, then tests `#3` and `#4` call `apiGet(request, ...)` / `apiPost(request, ...)` directly **without a Bearer `token`**.
  - Under `ORCIA_ENV="e2e"`, `PERSONA_IMPERSONATION_ENVIRONMENTS = frozenset({"local", "test"})` forbids impersonation (`allow_persona_impersonation = False`), so `resolve_user()` legitimately raises `AuthenticationRequiredError` (`HTTP 401`).

- **Architectural arbitration**:
  - **Never** relax the backend (`ORCIA_ENV="e2e"` must stay *fail-closed* identical to production for authentication).
  - **E2E fix**: in `00-stack-smoke.spec.ts` `#3` and `#4`, either (a) **explicitly verify the anonymous `401` rejection** then create the first admin (`createFirstAdminViaUi` or shared helper `createFirstAdminAndGetBearerToken`) and pass `{ token }` to `apiGet`/`apiPost`, or (b) separate an anonymous smoke (`/health`, `401` rejection on `/api/v1/sources/inspect-lines` & `/api/v1/executions/reflexive`) from authenticated `Story 16.1`/`16.2` scenarios.

---

### `ARCH23-03` (`P0`) — Missing `Authorization: Bearer` Header in `fetch` SSE Streams & Misleading `401` Diagnostic (`P0-UX-1`)

- **Exact location**:
  - Active bug `#7`: [`packages/api-client/src/domains/bootstrapAndOntology.ts`](../../../packages/api-client/src/domains/bootstrapAndOntology.ts#L358-L370) (`streamAssistantTurnSse`) vs [`apps/api/src/orcia_api/routers/assistant_workspace.py`](../../../apps/api/src/orcia_api/routers/assistant_workspace.py#L230-L245) (`user: CurrentUserDep`)
  - Reference SDK transport: [`packages/api-client/src/helpers.ts`](../../../packages/api-client/src/helpers.ts#L78-L130) (`createRequestJson` injects `defaultAccessTokenProvider?.()`, `options.baseUrl`, `credentials: "include"`, `Accept-Language`, and throws RFC 9457 `OrciaProblemError`)
  - **Latent sibling bug (static audit)**: [`apps/web/src/features/shared/useReflexiveExecutionController.ts`](../../../apps/web/src/features/shared/useReflexiveExecutionController.ts#L127-L131) calls `fetch(streamUrl, ...)` directly without `Authorization: Bearer` on `/api/v1/executions/{execution_id}/trace-stream` (protected by `resolve_request_user` in [`executions_trace.py`](../../../apps/api/src/orcia_api/routers/executions_trace.py#L212)) — this bug will break `12-epic16` as soon as `resetDay0()` is unblocked!
  - **Symmetric security gap**: [`apps/web/src/components/useWorkspaceEventsSse.ts`](../../../apps/web/src/components/useWorkspaceEventsSse.ts#L31-L32) uses `new EventSource("/api/v1/events/stream?...")` (unable to send an `Authorization: Bearer` header), while [`apps/api/src/orcia_api/routers/inbox_and_leases.py`](../../../apps/api/src/orcia_api/routers/inbox_and_leases.py#L267-L286) does not yet call `resolve_request_user` or `_enforce_inbox_workspace_guard`.
  - **Misleading UX error message (`P0-UX-1`)**: [`apps/web/src/features/inbox/useAssistantStreamingTurn.ts`](../../../apps/web/src/features/inbox/useAssistantStreamingTurn.ts#L315-L328):
    ```ts
    errorMessage: isFr
      ? `⚠️ Impossible d'obtenir une réponse de Mon Assistant (${detail}). Vérifiez que le modèle IA configuré est bien démarré.`
    ```

- **Failure mechanism (`#7`)**:
  - `configureActiveEmbeddingModelViaApi(page)` and `createFirstAdminViaUi(page)` properly authenticate the browser (`authSessionStore.accessToken` registered via `registerDefaultAccessTokenProvider`).
  - On `/assistant`, REST requests (`/folders`, `/overview` in `#8` and `#9`) go through `createRequestJson` → `Authorization: Bearer ...` header present → `200 OK`.
  - When sending a message (`#7`), `streamAssistantTurnSse` bypasses `createRequestJson` and calls `globalThis.fetch("/api/v1/assistant/three-speed/stream", ...)` **without `Authorization`**, causing an immediate `HTTP 401` on FastAPI (`resolve_request_user` only reads the `Bearer` header, never the `HttpOnly` refresh cookie), followed by the erroneous message blaming the AI model.

- **Recommended unified interface contract (`AD-6` + RFC 9457)**:
  1. Factor out a single `createRequestSse(options)` primitive in [`packages/api-client/src/helpers.ts`](../../../packages/api-client/src/helpers.ts) modeled directly on `createRequestJson` (`options.baseUrl`, `options.fetchImpl`, `defaultAccessTokenProvider?.()`, `credentials: "include"`, `Accept-Language`, and on `!response.ok`: parse `application/problem+json` → `throw new OrciaProblemError(problem)` + transparent refresh on `401` via refresh cookie if relevant).
  2. Migrate `streamAssistantTurnSse` (`bootstrapAndOntology.ts`), the reflexive stream (`useReflexiveExecutionController.ts` → SDK method `streamReflexiveExecutionTraceSse`), and `useWorkspaceEventsSse.ts` onto this authenticated `fetch + ReadableStream` transport, then protect `GET /api/v1/events/stream` with `resolve_request_user` + `_enforce_inbox_workspace_guard`.
  3. In `useAssistantStreamingTurn.ts:L315-328`, branch on `OrciaProblemError` (`err.problem.status` / `err.problem.error_code`):
     - `401` / `403` → business message for expired/unauthorized session (without raw HTTP code) + **`Se reconnecter →`** action to `/login`;
     - `502` / `503` / `504` / timeout → AI service unavailability message + link to `Configuration › Modèles IA` (depending on role).

---

### `ARCH23-04` (`P1`) — Zone 4 (`Aide Contextuelle`) Desynchronized and Markdown Structure Unrendered (`P1-UX-5`, `P2-UX-8`)

- **Exact location**:
  - Section overwrite: [`apps/web/src/components/ShellContextualHelpColumn.tsx`](../../../apps/web/src/components/ShellContextualHelpColumn.tsx#L40-L89) (especially `L71`: `sections: contextualHelpArticle.sections` and `L86-88`: silent `catch {}`)
  - Mixed static sections: [`apps/web/src/components/contextualHelpCatalog.ts`](../../../apps/web/src/components/contextualHelpCatalog.ts#L99-L144) + [`apps/web/src/components/_contextualHelpSections.ts`](../../../apps/web/src/components/_contextualHelpSections.ts#L269-L301) (`GENERAL_SECTIONS_FR` injecting `"cockpit-decisions"` and `"assistant-modes"` on **every** screen outside `/configuration`)
  - Markdown sources & backend parser: [`docs/help/fr/assistant.md`](../../../docs/help/fr/assistant.md#L1-L32), [`docs/help/fr/cockpit.md`](../../../docs/help/fr/cockpit.md#L1-L32), [`packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py`](../../../packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py#L17-L32) and [`L75-L123`](../../../packages/orcia-core/src/orcia_core/catalog/contextual_help_loader.py#L75-L123)
  - Router: [`apps/api/src/orcia_api/routers/portal_and_help.py`](../../../apps/api/src/orcia_api/routers/portal_and_help.py#L121-L151)
  - Rendering & scroll: [`packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx`](../../../packages/ui/src/primitives/ContextualHelpColumnAndCenter.tsx#L175-L353) and [`FourZoneHelpAsideColumn.tsx`](../../../packages/ui/src/primitives/FourZoneHelpAsideColumn.tsx#L31-L32) (`maxHeight: "calc(100vh - 52px)"`)

- **Exact diagnosis of Sally's observed gaps**:
  1. **Cockpit ↔ Assistant bleed**: even when `/api/v1/help/resolve?route=/assistant` replies with the real `docs/help/fr/assistant.md` guide (`#8`, `#9`), `ShellContextualHelpColumn.tsx:L71` **ignores** the returned structured content and re-injects `contextualHelpArticle.sections` (`GENERAL_SECTIONS_FR`), displaying the `ⓘ Décisions en attente et relectures ("Le Cockpit regroupe...")` card on `/assistant`, and `Les 3 modes de réponse de Mon Assistant` on `/cockpit` (`#5`).
  2. **Optimistic initial state & silent `catch {}`**: `ShellContextualHelpColumn.tsx:L40-48` initializes `resolvedLayers = ["BASE", "PACK", "WORKSPACE"]` and `rollbackAvailable = true` before resolution, and its `catch {}` (`L86-88`) swallows network errors (explaining the `#7` `Mon Assistant @1.0.0` `BASE → PACK → WORKSPACE (core)` vs `#8` `Mon Assistant : questions, dossiers et citations vérifiées` `BASE (core)` drift).
  3. **Disappearance of the 4 `DESIGN.md` blocks (`EN N GESTES`, `UN EXEMPLE RÉEL`, `CE QUI COINCE SOUVENT`) and technical plumbing**:
     - `docs/help/fr/*.md` files already contain those exact sections, but `parse_declarative_help_markdown` (`contextual_help_loader.py:L21-27`) folds `## Un exemple réel` into `key_terms_items` and `## Ce qui coince souvent` into `faq_items`.
     - `ContextualHelpColumnAndCenter.tsx` then renders generic accordions (with `openFaq = false` by default at `L93`) and exposes `@1.0.0` + `Sources du guide : BASE → PACK → WORKSPACE (core)` (`L178-197`) at the top of the panel.
  4. **Bottom clipping without scroll cue**: `FourZoneHelpAsideColumn.tsx:L31` bounds the aside to `calc(100vh - 52px)` with `overflowY: auto`, so on full-page screenshots (`1303px`–`1362px`) as well as at `900px`, content overflows and is cut off sharply without a visual indicator.

- **Arbitration & target contract**:
  - Remove `GENERAL_SECTIONS_FR/EN` as a global catch-all: slice sections by route (`SECTIONS_BY_ROUTE` or `sections` returned directly by the resolved article via `/api/v1/help/resolve`).
  - Extend the `HelpArticleSchemaItem` DTO contract (or explicitly parse `real_example_text` / `common_pitfalls_items` in `contextual_help_loader.py`) to natively render the `À quoi sert cet écran`, `En N gestes`, amber `Un exemple réel` callout, and `Ce qui coince souvent` blocks, while hiding `@version` / `Sources du guide : BASE...` behind an admin-only "Technical details" drawer.

---

### `ARCH23-05` (`P1`) — Split-Brain Accostage Model (`X/5` vs `6` milestones), Day 0 Ghost State & First Admin Modal (`P1-UX-4`, `P1-UX-6`, `P1-UX-7`)

- **Exact location**:
  - Accostage split-brain (`6` backend vs `5` frontend):
    - Backend: [`packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py`](../../../packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py#L54-L97) (`ACCOSTAGE_SIX_MILESTONES`, 6 milestones) and [`L146`](../../../packages/orcia-core/src/orcia_core/bootstrap/progressive_accostage.py#L146) (`self._completed_keys = {"first-admin"}` hardcoded in `__init__`!)
    - Frontend Store: [`apps/web/src/components/platformSetupStore.tsx`](../../../apps/web/src/components/platformSetupStore.tsx#L451-L466) (`completedSetupStepsCount` recalculates `/5` without counting `adminCreated`) and [`platformSetupHydration.ts`](../../../apps/web/src/components/platformSetupHydration.ts#L145-L152) (`accostageCounts`)
    - Cockpit: [`apps/web/src/features/cockpit/index.tsx`](../../../apps/web/src/features/cockpit/index.tsx#L100-L140) (`milestones` starts at `"1. Modèles IA"` inside the `"Étape 3"` block) and [`L181-L243`](../../../apps/web/src/features/cockpit/index.tsx#L181-L243) (`Accostage 0/5` badge duplicated with the internal badge of [`ProgressiveDay0AccostageBanner.tsx`](../../../packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx))
  - Pre-admin Day 0 ghosts (`0` users in DB):
    - Ghost profile `AP`: [`apps/web/src/components/ShellContainer.tsx`](../../../apps/web/src/components/ShellContainer.tsx#L119-L125) falls back to [`DEFAULT_HUMAN_PROFILE`](../../../apps/web/src/components/shellPresets.ts#L26-L32) (`"Administrateur de la plateforme"`, `"PLATFORM_ADMIN"`) when `platformAdmin === null`!
    - Hidden `Configuration` (`7` entries vs `8`) + asymmetric disabling: [`ShellContainer.tsx`](../../../apps/web/src/components/ShellContainer.tsx#L263-L264) (`hiddenMenuKeys` hides `"configuration"`) and [`buildShellDisabledMenuKeys`](../../../apps/web/src/components/shellScopeOptions.ts#L189-L221) (does not disable `spaces` when `platformAdmin === null`).
    - `Notifications 4` from Day 0: [`buildShellNotificationItems`](../../../apps/web/src/components/shellScopeOptions.ts#L252-L336) emits 4 synthetic `SETUP_PREREQUISITE` notifications even when `platformAdmin === null` (`llmTiers`, `hasBillingTeam`, `orgUnits`, `workspaces`). Moreover, `platformSetupHydration.ts:L191` reads `llmTiers` only from `platform_setup_state`, ignoring `workspace_llm_tier_mappings` (`modelsCount > 0` in `accostageCounts`!).
  - Day 0 Modal (`P1-UX-4`):
    - [`apps/web/src/components/FirstBootAdminSetupModal.tsx`](../../../apps/web/src/components/FirstBootAdminSetupModal.tsx#L105) passes `closeLabel={`${rgaaLabels.cancelCta} (Esc)`}` to [`OrciaDialog`](../../../packages/ui/src/primitives/RadixDesignSystemPrimitives.tsx#L125-L131) AND renders a second `first-boot-admin-cancel-btn` button (`Annuler (Esc)`) at [`L221-L228`](../../../apps/web/src/components/FirstBootAdminSetupModal.tsx#L221-L228).
    - [`L193`](../../../apps/web/src/components/FirstBootAdminSetupModal.tsx#L193) sets `placeholder="••••••••••••"` on an `<input type="text">` masked by `WebkitTextSecurity: "disc"` (`L199`), creating the illusion of a pre-filled password.
    - [`L233-L244`](../../../apps/web/src/components/FirstBootAdminSetupModal.tsx#L233-L244) applies `disabled={!canCreateAdmin}` without sufficient visual distinction from secondary buttons.
  - Residual dead props Epic 21 → Epic 22: [`ShellContainer.tsx`](../../../apps/web/src/components/ShellContainer.tsx#L202-L204) and [`L278-L287`](../../../apps/web/src/components/ShellContainer.tsx#L278-L287) still pass `showOrganizationMenu`, `organizationMenuActive`, `activityMenuActive`, `onSelectOrganizationMenu`, `onSelectActivityMenu`, ignored by `FourZoneDirectionCShell.tsx`.

- **Architectural arbitration**:
  - **Single `Accostage` source of truth (`6` milestones or `5` post-admin, but consistent End-to-End)**: align `progressive_accostage.py` (remove hardcode `{"first-admin"}` at `L146`; compute from `COUNT(*) FROM users > 0`), `platformSetupStore.tsx`, and `cockpit/index.tsx` onto a single non-redundant milestone structure (`1. Compte Admin`, `2. Premier Modèle IA`, `3. Organisation`, `4. Premier Espace`, `5. Première Source`, `6. Premier Processus` → `X/6`, as specified in `DESIGN.md`), with a single `Accostage X/6` badge in the card header.
  - **Pre-admin state isolation (`platformAdmin === null`)**: render neither `AP` identity nor `Notifications 4` in `ShellContainer` while `platformAdmin === null` (0 users in PG18), and display the 8 menu entries uniformly locked or a dedicated Day 0 shell beneath the non-dismissible modal (remove the 2 `Annuler (Esc)` buttons on the mandatory Day 0 modal, replace `••••••••••••` with a blank or clear placeholder + show/hide eye button).

---

### `ARCH23-06` (`P1`) — Cockpit Overload (`6`–`7` visual blocks vs `DESIGN.md` `<= 3` max rule) (`P1-UX-3`)

- **Exact location**:
  - [`apps/web/src/features/cockpit/index.tsx`](../../../apps/web/src/features/cockpit/index.tsx#L186-L293)
  - [`packages/ui/src/primitives/StreamlinedCockpitView.tsx`](../../../packages/ui/src/primitives/StreamlinedCockpitView.tsx#L150-L258)
  - [`apps/web/src/features/cockpit/CockpitRunsSection.tsx`](../../../apps/web/src/features/cockpit/CockpitRunsSection.tsx#L41-L235)
  - [`apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx`](../../../apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx#L233-L383)

- **Drift mechanism**:
  - Although `cockpit/index.tsx` groups the DOM under `2–3` `<section>` tags, visually **6 to 7 stacked cards** appear (`1303px`–`1362px` tall on `#5` and `#10`): (1) 3-column `Accostage` banner, (2) `Aucune décision en attente` strip, (3) `Accès rapide à Mon Assistant` card, (4) 3 orientation tiles grid, (5) `CockpitRunsSection` (empty state without workspace or untitled quick-launch form at very bottom in `#10`), (6) `CockpitHumanLedGovernanceSection` permanently mounted below the `900px` fold.
- **UI architecture decision**:
  - Reduce `/cockpit` to **3 strict distinct visual blocks** (`<= 3` Hick's Law):
    1. **Block 1 — Accostage** (hidden once `6/6` complete, or collapsible);
    2. **Block 2 — Human Decisions Queue** (`StreamlinedCockpitView`: calm banner if 0 decisions, or real decision list + targeted opening of `HumanLedAnchorCard` / `ArbitrationTieBreakCard` **only when a run awaits action** — stop permanently mounting `CockpitHumanLedGovernanceSection` empty);
    3. **Block 3 — Consolidated Quick Launch & Access** (unifying assistant / process / workspace access bar without duplicating 3 paths to `Mon Assistant`).

---

### `ARCH23-07` (`P2`) — `TopHeaderBar` Redundancy, `1440px` Truncations, `ORCIA` Logo Placement & Loading Screen (`P2-UX-9`, `P2-UX-10`)

- **Exact location**:
  - [`packages/ui/src/primitives/FourZoneTopHeaderSection.tsx`](../../../packages/ui/src/primitives/FourZoneTopHeaderSection.tsx#L85-L153) (`ORCIA` at `L85`, breadcrumb at `L87-126`, `topbar-fixed-workspace-selector` `max-w-[240px]` at `L128-153`)
  - [`apps/web/src/components/shellPresets.ts`](../../../apps/web/src/components/shellPresets.ts#L178-L200) (`buildShellBreadcrumbItems` omits `Équipe / Direction`)
  - [`apps/web/src/components/ShellContainer.tsx`](../../../apps/web/src/components/ShellContainer.tsx#L180-L182) (`ShellHydratingLoaderView` in `#1`)

- **Finding & arbitration**:
  - Keeping both the **Dual Selector** in `Zone 1` (`FourZoneSidebarRail.tsx:L112-173`) **and** the `topbar-fixed-workspace-selector` button in `Zone 2` (`FourZoneTopHeaderSection.tsx:L128-153`) steals `240px` from `TopHeaderBar` at `1440px`, truncating both `Espace : Plateforme Globale O...` and the `Rechercher dans cet Espace ou partout (... ⌘K` placeholder (`#2`–`#10`).
  - **Decision**: remove `topbar-fixed-workspace-selector` from `Zone 2` (except on mobile `< 768px` where the Sidebar is collapsed) or convert it to a compact passive badge, move the `ORCIA` logo to the top of `Zone 1` (`DESIGN.md` §2.1), include the active unit/workspace in `buildShellBreadcrumbItems` (`ORCIA > [Équipe] > Cockpit`), shorten the search placeholder to `Rechercher… (⌘K)`, and equip `ShellHydratingLoaderView` (`#1`) with an ORCIA logo + subtle progress indicator.

---

### `ARCH23-08` (`P2`) — Header Redundancy on `/assistant`, `(0)` Counters & Technical Jargon (`P2-UX-8`)

- **Exact location**:
  - [`apps/web/src/components/ModuleWorkspaceView.tsx`](../../../apps/web/src/components/ModuleWorkspaceView.tsx#L60-L101) (hides header card for `cockpit`, `catalog`, `finops`, but **not** for `inbox`/`assistant`)
  - [`apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx`](../../../apps/web/src/features/inbox/SavedConversationsAndThreadView.tsx#L44-L100) (`Conversations sauvegardées (0)`, `Dossiers (0)`, mix of `orcia-ds-btn` + raw Tailwind classes)
  - [`packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx`](../../../packages/ui/src/primitives/AssistantSpeedSelectorAndStreamView.tsx#L257-L259) (`assistant-welcome-hero-title`)
  - [`apps/web/src/features/inbox/index.tsx`](../../../apps/web/src/features/inbox/index.tsx#L90-L96) (`AssistantNoEmbeddingBanner`)

- **Finding & arbitration**:
  - Exclude `inbox` (`assistant` mode) from the redundant header card in `ModuleWorkspaceView.tsx:L60-62` (moving the `ⓘ` icon into `AssistantTopToolbar`), hide `(0)` counters when empty (or show a subtle badge only when `> 0`), standardize all `AssistantTopToolbar` buttons onto `@orcia/ui` classes (`orcia-ds-btn`), and replace `"embedding"` with `"indexation sémantique"` in `fr.ts` i18n dictionaries.

---

### `ARCH23-09` (`P3`) — Visual Proof Traceability in `03-human-led-anchor-and-arbitration.spec.ts` (`P3-UX-12`)

- **Exact location**: [`apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts`](../../../apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts#L39-L149)
- **Finding**: Test `#10` navigates back to `/cockpit` and completes resolution before the `afterEach` screenshot, so the final PNG shows neither the purple `#6D28D9` card (`HumanLedAnchorCard`) nor `ArbitrationTieBreakCard`. In Epic 23, saving an intermediate `testInfo.attach(...)` capture during the purple anchor and arbitration steps will allow Sally to audit these signature components without slowing the suite.

---

### `ARCH23-10` (`P0`) — `87` Masked Scenarios (`0 / 55` Mobile Companion & `04`–`21` Unproven in Epic 22) (`P0-UX-2`)

- **Exact location**: `20` full specs blocked at `beforeEach` (`04-multi-actor-claim-sse.spec.ts` through `21-assistant-citations-v5-audit-help-showcase.spec.ts`, plus `shell.spec.ts`) and **the entire `mobile-companion` project** (`44` `beforeEach` failures + `11` skips across `00`..`21` and `shell`).
- **Architectural impact**:
  - **Real coverage proven in Epic 22**: only `users`, `assistant_folders`, `human_anchor_signatures`, `step_executions`, `blackboard_snapshots` on `desktop-cockpit` (`#1`–`#10`).
  - **Critical surfaces not yet proven under `ORCIA_ENV=e2e` without `ORCIA_E2E_SEED_FIXTURES`**:
    1. **Mobile Companion (`390×844`)**: 3-tab bottom bar (`mobile-bottom-tab-bar`), desktop-only banner on `/configuration`, zero overflow on `/assistant`, `/spaces`, `/processes`, `/finops` (`05`, `12`, `13`, `14`, `shell`).
    2. **Real-time streams & multi-actor RBAC**: SSE `/api/v1/events/stream` (`04`), `/api/v1/executions/{id}/trace-stream` (`12-epic16`, exposed to `ARCH23-03`), SecOps isolation / `READ_ONLY_OBSERVER` mode (`15`), SSRF Guard & Permission Broker (`16`), Starlark DNA chain / Ontology (`17`), Catalog / Wizards (`18`), Orthogonal Gates / `ChunkedValidationCard` (`19`), Studio V2 / Autonomy (`20`), Citations v5 / Help Center / `/showcase` (`21`).

---

## 3. UX ↔ Architecture Cross-Dialogue (Sally ↔ Winston)

Cross-referencing Sally's visual report ([`notes-audit-sally-ux.md`](./notes-audit-sally-ux.md)) with code inspection first shows a **positive divergence** from Epic 21 (on Desktop `a1bb059`, the `8` unnumbered menus, stacked Dual Selector, Breadcrumb, and green Step 1 checkmark are properly rendered), while confirming **12 alignment points** whose root source is purely architectural:

| Sally ID (`notes-audit-sally-ux.md`) | Winston Architectural Diagnosis | Joint UX ↔ Tech Contract / Arbitration |
| --- | --- | --- |
| **`P0-UX-1`** (`401` message blaming AI model + raw HTTP code + dead end) | **`ARCH23-03`** (`streamAssistantTurnSse` without `Bearer`, `useAssistantStreamingTurn.ts:L324-326`) | 1) Migrate all SSE onto `createRequestSse` (`Bearer` + `OrciaProblemError`); 2) Map `401/403` to a `role="alert"` banner *Session expired* with **`Se reconnecter →`** CTA. |
| **`P0-UX-2`** (Total Mobile blind spot `0/55` & screens `04`–`21`) | **`ARCH23-01`** (`resetDay0()` blocked on FK `ON DELETE RESTRICT`) + **`ARCH23-10`** | Unblock `reset_day0.py` (`TRUNCATE ... RESTART IDENTITY CASCADE` in isolated E2E + Redis `FLUSHDB`) **in Wave 0** before any UX campaign. |
| **`P1-UX-3`** (Cockpit `6`–`7` blocks > `3` max, anonymous form in `#10`) | **`ARCH23-06`** (`cockpit/index.tsx` + `StreamlinedCockpitView` + `CockpitRunsSection` + `CockpitHumanLedGovernanceSection`) | Strictly cap at 3 visual blocks: `1. Accostage`, `2. Décisions` (without mounting `CockpitHumanLedGovernanceSection` empty), `3. Merged Quick Launch & Access`. |
| **`P1-UX-4`** (Day 0 Modal: double `Annuler (Esc)`, weak CTA, `••••••••••••••`) | **`ARCH23-05`** (`FirstBootAdminSetupModal.tsx:L105,L193,L221-244` + `OrciaDialog`) | Mandatory Day 0 modal **without Cancel/Esc button** (only accessible close cross if `isDirty` or non-dismissible while 0 admins), clear placeholder without black dots, eye toggle + crisp `#2563EB` CTA. |
| **`P1-UX-5`** (Zone 4: Cockpit ↔ Assistant bleed, clipped bottom, 4 `DESIGN.md` blocks missing) | **`ARCH23-04`** (`ShellContextualHelpColumn.tsx:L71` overwrites with `GENERAL_SECTIONS_FR`, `FourZoneHelpAsideColumn.tsx:L31`) | Remove `L71` overwrite; serve per-route sections from `/api/v1/help/resolve`; map `Un exemple réel` (amber box) and `Ce qui coince souvent` into dedicated components. |
| **`P1-UX-6`** (`Accostage 0/5` duplicated and ignoring Step 1, `1. Modèles IA` repeated) | **`ARCH23-05`** (split-brain `ACCOSTAGE_SIX_MILESTONES` vs frontend `/5` + `self._completed_keys = {"first-admin"}`) | Single `X/6` source of truth computed from PG18 (`users > 0` included), single badge, untruncated labels. |
| **`P1-UX-7`** (Pre-admin Day 0: ghost `AP` profile, `Notifications 4`, `7` menus, active `Mes Espaces`) | **`ARCH23-05`** (`DEFAULT_HUMAN_PROFILE` fallback `ShellContainer.tsx:L121`, `buildShellNotificationItems`, `hiddenMenuKeys`) | Render neither `AP` avatar nor prerequisite notifications while `platformAdmin === null`; uniformly lock navigation under Day 0 modal. |
| **`P2-UX-8`** (Jargon `embedding`, `BASE → PACK → WORKSPACE`, `@1.0.0`, `(Esc)`) | **`ARCH23-04`**, **`ARCH23-08`** (`ContextualHelpColumnAndCenter.tsx:L178-197`, `fr.ts`) | Replace `embedding` with `indexation sémantique`, `(Esc)` with `(Échap)`, hide `@version` / `BASE → PACK → WORKSPACE` in an admin-only technical accordion. |
| **`P2-UX-9`** (`1440px` `TopHeaderBar` truncations: `Espace : Plateforme Globale O...`, `partout (... ⌘K`) | **`ARCH23-07`** (redundant `topbar-fixed-workspace-selector` in `FourZoneTopHeaderSection.tsx:L128-153`) | Remove duplicate workspace selector from Desktop header (Zone 1 Dual Selector is authoritative) and shorten placeholder to `Rechercher… (⌘K)`. |
| **`P2-UX-10`** (`ORCIA` logo in Zone 2 vs Zone 1, Breadcrumb missing Team, bare `/login` & loader) | **`ARCH23-07`** (`FourZoneTopHeaderSection.tsx:L85`, `shellPresets.ts:L178-200`, `ShellHydratingLoaderView`) | Place `ORCIA` logo at top of Zone 1 (`DESIGN.md` §2.1), enrich breadcrumb with active unit, style loader + `/login` with ORCIA brand and password eye toggle. |
| **`P2-UX-11`** (WCAG AA contrasts: disabled states, amber alert, `➤` button) | **`ARCH23-08`** + CSS tokens (`packages/ui/src/styles/tokens.css`) | Audit `>= 4.5:1` ratios for `--color-state-warning` / amber text and disabled menus/buttons after migrating to unified tokens. |
| **`P3-UX-12`** (Visual proof of `HumanLedAnchorCard` / `ArbitrationTieBreakCard` in `#10`) | **`ARCH23-09`** (`03-human-led-anchor-and-arbitration.spec.ts`) | Attach intermediate Playwright screenshots at purple (`#6D28D9`) anchor and arbitration milestones before returning to `/cockpit`. |

---

## 4. Recommended Topological Sequencing Plan for Epic 23

Epic 23 execution must strictly follow **3 sequential waves** (do not run a full campaign until Wave 0 is green, otherwise regressions remain masked):

### Wave 0 — Critical Unblocking of PostgreSQL 18 Truth & SSE Authentication (`P0`)
1. **Story 23.1 (`ARCH23-01`) — Day-0 E2E Reset Compatible with `ON DELETE RESTRICT` + Append-Only + Redis**:
   - Protect `connector_schemes` in `09_reset_db_first_boot.py` (keep the maintenance script strictly safe outside E2E).
   - In `infra/scripts/e2e/reset_day0.py` (strictly guarded by `is_isolated_e2e_database_url` — `orcia_e2e` only), run `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` on app + append-only tables (`blackboard_snapshots`, `audit_ledger`, `step_executions`, `workflow_runs`, etc.) **excluding** `alembic_version` and `connector_schemes`, reset `platform_auth_settings` (new `boot_epoch`), clean `dbos` if applicable, and run `FLUSHDB` on Redis (`state["redis_url"]`).
   - Add a `testcontainers` PG18 integration test covering the sequence: *insert `step_executions` + `blackboard_snapshots` + `audit_ledger` → `reset_day0` → re-verify `COUNT(*) == 0` on `users`, `step_executions`, `blackboard_snapshots` and `COUNT(*) == 1` on `connector_schemes`*.
2. **Story 23.2 (`ARCH23-02`, `ARCH23-03`) — Unified SSE Auth (`createRequestSse`) & Smoke `00` Alignment**:
   - Introduce `createRequestSse` in `packages/api-client/src/helpers.ts` (`Bearer` + `credentials: "include"` + `OrciaProblemError` + `Accept-Language`).
   - Switch `streamAssistantTurnSse` (`bootstrapAndOntology.ts`), `useReflexiveExecutionController.ts` (`/trace-stream`), and `useWorkspaceEventsSse.ts` (`/api/v1/events/stream`) onto `createRequestSse`; lock `GET /api/v1/events/stream` with `resolve_request_user` + `_enforce_inbox_workspace_guard`.
   - In `useAssistantStreamingTurn.ts`, distinguish `401/403` (*session expired* + `Se reconnecter →` CTA) from AI provider errors (`502/503/504`).
   - Update `00-stack-smoke.spec.ts` `#3` and `#4` to assert anonymous `401` rejection then authenticate via first admin before Story `16.1`/`16.2` calls.

### Wave 1 — UX Remediation & Direction C Contracts (`P1` / `P2`)
3. **Story 23.3 (`ARCH23-04`) — Zone 4 Contextual Help 100% Faithful to Route & `DESIGN.md`**:
   - Delete `GENERAL_SECTIONS_FR/EN` and `ShellContextualHelpColumn.tsx:L71` overwrite; render sections from the active route's real guide (`/assistant` ≠ `/cockpit`), restore `EN N GESTES`, `UN EXEMPLE RÉEL` (amber), `CE QUI COINCE SOUVENT`, hide `@version` / `BASE → PACK` plumbing from non-admins, and make scrollbars visible.
4. **Story 23.4 (`ARCH23-05`) — `X/6` Accostage Unification, Removal of Day 0 Ghosts & First Admin Modal**:
   - Unify `progressive_accostage.py` + `platformSetupStore.tsx` + `cockpit/index.tsx` on PG18 `X/6` source of truth (without hardcoded `{"first-admin"}`), remove `AP` ghost profile and `Notifications 4` before admin creation, clean dead `ShellContainer.tsx` props, fix `FirstBootAdminSetupModal.tsx` (zero double `Annuler (Esc)`, clear placeholder + eye toggle, `#2563EB` CTA hierarchy).
5. **Story 23.5 (`ARCH23-06`, `ARCH23-07`, `ARCH23-08`, `ARCH23-09`) — Cockpit Sobriety (`<= 3` blocks), `TopHeaderBar` & `/assistant`**:
   - Reduce `/cockpit` to 3 strict visual blocks (mount `CockpitHumanLedGovernanceSection` only when a run is pending / explicitly triggered), remove duplicated `topbar-fixed-workspace-selector` on Desktop, place `ORCIA` logo in Zone 1, polish `/assistant` (remove redundant `ModuleWorkspaceView` header + `(0)` counters + `embedding` jargon), and add intermediate step captures in `03-human-led-anchor-and-arbitration.spec.ts`.

### Wave 2 — Full `110 / 110` Desktop + Mobile Companion Proof (`ARCH23-10`)
6. **Story 23.6 — Full Epic 23 Playwright E2E Campaign (`00`..`21` + `shell`, Desktop + Mobile `390×844`)**:
   - Run all `110` scenarios without `ORCIA_E2E_SEED_FIXTURES` or PG/Redis mocks (`--retries=0`), targeting **`97 / 97` executed PASS (`0` failures, `13` expected viewport skips)** and full Sally visual audit of all previously hidden surfaces (`mobile-companion` `05`/`12`/`13`/`14`/`shell` and business screens `04`–`21`), before re-evaluating `capabilities.yaml` statuses.

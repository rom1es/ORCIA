---
date: 2026-11-28
story: "WAVE0-LOT2-PRIVACY-PII-D8-32-4"
domain: "org-units-privacy-cockpit-ai-models-studio (ux)"
summary: "Wave 0 Lot 0.2: org-units privacy filter (WIP-UX-03d), banner layout (WIP-UX-11), Cockpit/API PII scrub & grid (WIP-UX-12), Gemini/Ollama tool-calling + toggle (D8), Studio guard (32.4)."
status: done
route: direct
baseline_commit: "4b3c46e2"
review_loop_iteration: 1
---

# WAVE0-LOT2-PRIVACY-PII-D8-32-4 — Privacy, PII, Layout, AI Tool-Calling (`D8`) & Studio Pre-Hydration Guard

- **Date**: 2026-11-28
- **Story / Sprint Key**: `WAVE0-LOT2-PRIVACY-PII-D8-32-4` (Wave 0 — Lot 0.2, incorporating `WIP-UX-03d`, `WIP-UX-11`, `WIP-UX-12`, `D8`/`WIP-UX-07` core+modal, and `ACTION_ITEM-32.4`)
- **Capability(ies)**: `CAP-067` (Org Units), `CAP-034` / `CAP-036` (Onboarding & Day-0 Cockpit), `CAP-069` / `CAP-085` (AI Models Hub & `supports_tools`), `CAP-028` / `CAP-049` (Process Studio) — classification: `ux`
- **Author / Context**: Fix 5 durable privacy, PII, layout, AI tool-calling (`D8`), and pre-hydration bugs on fresh `main` (`4b3c46e2`) prior to the Epic 33 UI redesign, strictly excluding Waves 1–3 UI redesign items (`D1`–`D7`, `D9`).
- **Associated Commits**: `4b3c46e2` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
Five durable cross-cutting defects persist on `main` post-confidentiality scrub (`4b3c46e2`) and will survive the upcoming Epic 33 layout redesign if not resolved now:
1. **`WIP-UX-03d` — Workspace Privacy Leak in `org-units` Endpoints**:
   - `load_all_nodes_and_workspaces` (`sql_org_units_queries.py:88-146`), `query_filtered_org_unit_summaries` (`_sql_org_units_search.py:62-74`), `update_org_unit_on_postgres18` (`_sql_org_units_mutations.py:168-173`), `invite_org_unit_user` (`org_unit_invitations.py:160-161,223-227,271-273`), and the in-memory fallback (`org_units.py:98-103`) aggregate all `workspaces` per `owner_org_unit_id` without checking workspace visibility or membership.
   - Because PG18 `workspaces` stores `PRIVATE_USER` metadata inside `settings_jsonb` (`ui_visibility_mode`, `is_personal_workspace`, `personal_owner_user_id`) alongside `visibility_mode` (where `ensure_personal_workspace_on_postgres18` also inserts a `workspace_memberships` row), SQL and in-memory filtering must strictly isolate `PRIVATE_USER` from `workspace_memberships` (`AD-16`) and restrict `CONFIDENTIAL_RESTRICTED` to explicit `workspace_memberships` (`AD-14`), preventing non-member colleagues and non-member `PLATFORM_ADMIN`s from seeing hidden workspace names, slugs, or IDs.
2. **`WIP-UX-11` — Temporary Password Banner Spacing & Inner Flex Row**:
   - `ShellAuthFallbackView.tsx:88-90` renders `<TemporaryPasswordWarningBanner />` without bottom spacing (unlike `lastSyncError` wrapped in `pb-3` at `L81-87`), gluing it onto `<OrciaPageHeader>`.
   - `TemporaryPasswordWarningBanner.tsx:16-31` passes `className="flex items-center justify-between gap-3 ..."` onto `<OrciaAlertBanner>`, conflicting with `.orcia-ds-alert-content` and gluing the CTA button to the warning text.
3. **`WIP-UX-12` — Backend & UI Admin PII Leak, Progress Counter Mismatch, `0/0` Edge Case & Broken Row Grid**:
   - Wire-level PII leak: `GET /api/v1/bootstrap/accostage-status` (`_progressive_accostage_models.py:194-196`, `_bootstrap_llm_routes.py:69-72`) returns `first_admin_email`, `first_admin_display_name`, and `platform_admin_display_name` to all callers, and `platformSetupHydration.ts:148-156` caches it in `localStorage`.
   - UI leak: `ProgressiveDay0AccostageBanner.tsx:127-143` renders `"Administrateur de plateforme initialisé : <name>"` whenever `!milestones.some(m => m.key === "first-admin" && m.completed)` while ignoring `canConfigurePlatform` (`L46`).
   - Counter mismatch & `0/0`: `apps/web/src/features/cockpit/index.tsx:173-174` passes platform-wide `completedSetupStepsCount` and `totalCount={6}` instead of computing `X / N` from visible `milestones`, and `totalCount === 0` (`OBSERVER`) triggers `effectiveCompletedCount >= effectiveTotalCount` (`0/0` compact toggle).
   - Broken grid: `ProgressiveDay0AccostageBanner.tsx:215-216` places `grid grid-cols-[...]` directly on `<button>`, stacking label, icon, and status vertically.
4. **`D8` / `WIP-UX-07` — Gemini Native REST Tool-Calling, Capability Inference & Admin Override Toggle**:
   - `infer_default_supports_tools` (`ai_models_capabilities.py:24-44`) and `detect_discovered_model_supports_tools` (`L47-83`), plus `discover_gemini_native`, default `supports_tools=False` for `gemini_native` (even though `settingsAiModelsPresets.ts` defaults Google Gemini to `gemini_native`) and for bare `http://localhost:11434` Ollama endpoints (which normalize to `/v1/chat/completions`).
   - Additionally, `BaseHttpxLlmAdapter.stream_chat_events` relies on `ToolCallAccumulator.process_chunk` (`llm_tool_dialects.py:164-251`), which lacked Gemini SSE `functionCall` accumulation, and `build_gemini_native_request_body` (`llm_gemini_dialect.py:85-92`) lacked multi-turn `functionCall`/`functionResponse` serialization (`ACTION_ITEM-26.4` Gemini REST scope).
   - Meanwhile, native Ollama `/api/chat` and `/api/tags` (`parse_ollama_tags_response`) lack streaming `tool_calls` parsing (`supports_tools=False` remains intentional).
   - Admin AI Models config modal (`useAiModelConfigModalState.ts`, `AiModelFormFields.tsx`) does not expose `supports_tools_override`.
5. **`ACTION_ITEM-32.4` — Pre-Hydration Fallback Workspace UUID `404` in Process Studio**:
   - `WorkflowFiveBlocksCanvas.tsx:37,55-60` falls back to `DEFAULT_FALLBACK_WORKSPACE_ID = "0192c4e0-0000-7000-8000-000000000201"` before auth and workspace setup hydration complete, and `useStudioWorkflowController.ts:68-94` executes `getWorkflowV2` without an auth hydration guard.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Exploration & Upstream Impact**:
  - `load_all_nodes_and_workspaces` (`sql_org_units_queries.py`) is shared by **read** (`list_org_units_from_postgres18`), **mutations** (`create_org_unit_on_postgres18`, `update_org_unit_on_postgres18`, `delete_org_unit_on_postgres18`), and **sync** (`sync_platform_settings_org_units_if_present`). `delete_org_unit_on_postgres18` relies on unfiltered `ws_counts` to enforce `409 ERR_ORG_UNIT_NOT_EMPTY`. Gating visibility on `caller_user_id: str | None = None` preserves internal counts while filtering `GET /org-units`, `PATCH /org-units/{id}`, and `POST /org-units/{id}/invite-user` responses.
  - `infer_default_supports_tools` (`ai_models_capabilities.py`) is consumed by `_test_chat_connection`, `create_ai_model_mapping_pg18`, `build_inmemory_mapping_record`, `POST /mappings/{mapping_id}/test`, and `detect_discovered_model_supports_tools`.
  - Backend Pydantic schemas (`apps/api/src/orcia_api/schemas/ai_models_hub.py`), DB migration (`20261122_266a_story_26_6a_llm_supports_tools.py`), and generated TS types (`packages/api-client/src/generated/schema.ts`) already expose `supports_tools` and `supports_tools_override: boolean | null` — zero new Alembic migrations or OpenAPI breaking changes are needed.
  - Line-count control (`<= 300` lines): Extract `_sql_org_units_visibility.py` and `AiModelSupportsToolsField.tsx` so all created and touched production files stay `<= 300` lines; maintain `AD-19` boundary by re-exporting `filter_workspaces_visible_to_caller` through `orcia_core.permissions` (`org_hierarchy.py`, `__init__.py`).

### 1.3 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | Given an Org Unit owning `STANDARD`, another user's `PRIVATE_USER` (even with a `workspace_memberships` row), and a `CONFIDENTIAL_RESTRICTED` workspace, when a non-member (colleague or `PLATFORM_ADMIN`) calls `GET /api/v1/org-units` (unfiltered or `?q=`/`?kind=`), `PATCH /api/v1/org-units/{id}`, or `POST /api/v1/org-units/{id}/invite-user`, only `STANDARD` (and explicitly member-accessible non-private) workspaces appear; `DELETE /api/v1/org-units/{id}` still returns `409` if hidden workspaces exist. |
| AC2 | When `mustChangePassword` is true in `ShellAuthFallbackView`, `<TemporaryPasswordWarningBanner />` has `pb-3` bottom spacing and wraps text + CTA in an inner `flex flex-1 flex-wrap items-center justify-between gap-3` row. |
| AC3 | Non-admin callers (`!canConfigurePlatform`) receive `None` for `first_admin_email`, `first_admin_display_name`, and `platform_admin_display_name` on `GET /api/v1/bootstrap/accostage-status`, never cache admin PII, never see Platform Admin PII in Cockpit, see `X / N` matching visible `milestones`, never see `0/0` compact toggle (`OBSERVER`), and render each milestone row inside an inner `grid` row (`block w-full` `<button>`). |
| AC4 | Option A (`D8`): `gemini_native` streaming tool calls (`ToolCallAccumulator`) and multi-turn `functionCall`/`functionResponse` (`build_gemini_native_request_body`) work end-to-end; `infer_default_supports_tools` and discovery return `True` for `gemini_native` chat models (excluding embeddings & `interactions`-only models) and `/v1` or bare `http://localhost:11434` Ollama endpoints (while `/api/chat`, `/api/tags`, and `parse_ollama_tags_response` stay `False`); Admin modal exposes bilingual `fr`/`en` `supports_tools_override` toggle with explicit `null` reset on `PATCH`; `ARCHITECTURE-SPINE.md`, `AD-24`, and `ACTION_ITEM-26.4` match. |
| AC5 | `WorkflowFiveBlocksCanvas.tsx` has zero hardcoded `0192c4e0-0000-7000-8000-000000000201` UUID, gates studio workspace/auth requests on completed auth + workspace hydration (`!isAuthHydrating && isAuthenticated && !isWorkspaceHydrating && workspaceId.length > 0`), passes Vitest pre-hydration assertions, and `ACTION_ITEM-32.4` moves from `docs/implementation-artifacts/sprint-status.yaml` (`open`) to `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml` (`status: done`). |

### 1.4 I/O & Edge Cases
| Input / Condition | Expected Output / Guard |
| :--- | :--- |
| `caller_user_id is None` in `load_all_nodes_and_workspaces` | Unfiltered workspace counts returned for internal sync and `409` non-empty delete guard |
| Empty `caller_user_id == ""` or non-UUID persona ID in SQL | Guarded by `:caller_user_id <> ''` and `LOWER(wm.user_id::text) = LOWER(:caller_user_id)` (no UUID cast `DataError`) |
| `PRIVATE_USER` workspace with a `workspace_memberships` row | Private branch is exclusive (`settings_jsonb.personal_owner_user_id` match only); never falls through to membership branch |
| `CONFIDENTIAL_RESTRICTED` with `invited_org_unit_id` membership | Visible if non-private AND caller's `primary_org_unit_id` matches `wm.invited_org_unit_id` |
| `milestones.length === 0` (`OBSERVER`) | `isAllCompleted` requires `effectiveTotalCount > 0`; Cockpit hides onboarding card when `adminCreated && milestones.length === 0` |
| `usage == "embedding"` or `deep-research-*` Gemini model or Ollama `/api/chat` | `infer_default_supports_tools` returns `False`; Admin toggle hidden for embedding |
| `supports_tools_override` reset to `Auto` (`null`) in Edit | `PATCH` explicitly includes `"supports_tools_override": null` so backend clears override |
| Pre-hydration (`isHydrating` / `!isAuthenticated` / `isInitialLoading` / empty `workspaces`) | Studio canvas performs zero `getWorkflowV2` (when unauthenticated), `/autonomy-contract`, or `/triggers` calls and never sends fallback UUID |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- [ ] None required (`workspaces.visibility_mode`, `workspaces.settings_jsonb`, `workspace_memberships`, and `workspace_llm_tier_mappings.supports_tools{,_override}` already exist in PostgreSQL 18 migrations).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`)
- [ ] `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_org_units_visibility.py`: add shared 3-branch SQL visibility clause (`settings_jsonb->>'ui_visibility_mode'`, `is_personal_workspace`, `personal_owner_user_id`, `visibility_mode`, `workspace_memberships` with `::text` `LOWER` comparison, no UUID cast), bypassed only when `caller_user_id is None`.
- [ ] `packages/orcia-core/src/orcia_core/bootstrap/_internal/{sql_org_units_queries.py,_sql_org_units_search.py,sql_org_units.py,_sql_org_units_mutations.py}`: wire optional `caller_user_id` & `caller_primary_org_unit_id` into read queries and `update_org_unit_on_postgres18` returned summary (keeping `delete_org_unit_on_postgres18` and `sync_platform_settings_org_units_if_present` unfiltered).
- [ ] `packages/orcia-core/src/orcia_core/permissions/{_org_hierarchy_summary.py,org_hierarchy.py,__init__.py}`: add & publicly export `filter_workspaces_visible_to_caller(user, workspaces, memberships)` matching the exact 3-branch PG18 rule (no `evaluator.py` runtime import; keeps other teams' `STANDARD` workspaces visible while isolating `PRIVATE_USER` and `CONFIDENTIAL_RESTRICTED`).
- [ ] `packages/orcia-core/src/orcia_core/orchestration/{llm_tool_dialects.py,llm_gemini_dialect.py}`: add Gemini SSE `functionCall` delta accumulation in `ToolCallAccumulator.process_chunk` and multi-turn `functionCall` / `functionResponse` serialization in `build_gemini_native_request_body`.
- [ ] `packages/orcia-core/src/orcia_core/orchestration/{ai_models_capabilities.py,ai_models_discovery_dialects.py}`: enable `supports_tools=True` default for `gemini_native` chat models (excluding embeddings & `interactions`-only models) and `/v1` or bare `http://localhost:11434` OpenAI-normalized Ollama endpoints, while keeping `/api/chat`, `/api/tags`, and `parse_ollama_tags_response` as `False`.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`, `docs/`)
- [ ] `apps/api/src/orcia_api/routers/{org_units.py,_org_units_evaluator_ops.py,org_unit_invitations.py}`: pass caller identity into PG18 queries/mutations and filter in-memory fallback / mutation response projections via `filter_workspaces_visible_to_caller`.
- [ ] `apps/api/src/orcia_api/routers/{bootstrap.py,_bootstrap_llm_routes.py}`: scrub `first_admin_email`, `first_admin_display_name`, and `platform_admin_display_name` to `None` on `GET /api/v1/bootstrap/accostage-status` when caller is not `PLATFORM_ADMIN`.
- [ ] `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/{ARCHITECTURE-SPINE.md,adr/AD-24-hub-des-modeles-ia-fiable-decouverte.md}` & `docs/implementation-artifacts/sprint-status.yaml`: align `AD-24.8` and narrow `ACTION_ITEM-26.4` to native Ollama `/api/chat` and Gemini `/interactions`.
- [ ] Verify `packages/api-client` OpenAPI schema (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)
- [ ] `WIP-UX-11`: `apps/web/src/components/ShellAuthFallbackView.tsx` (`pb-3` wrapper) and `TemporaryPasswordWarningBanner.tsx` (inner `flex flex-1 flex-wrap items-center justify-between gap-3` row).
- [ ] `WIP-UX-12`: `apps/web/src/components/platformSetupHydration.ts` (avoid caching admin PII for non-admin sessions), `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` (gate admin PII on `canConfigurePlatform`, guard `effectiveTotalCount > 0`, inner `grid` `<span>` inside `block w-full` `<button>`), and `apps/web/src/features/cockpit/index.tsx` (compute `X / N` from visible `milestones`, hide card when `adminCreated && milestones.length === 0`, pass `null` admin PII when `!canConfigurePlatform`).
- [ ] `D8` / `WIP-UX-07`: `apps/web/src/routes/settingsAiModelsPresets.ts` (`inferFrontendSupportsToolsDefault`), `apps/web/src/features/admin/ai-models/{AiModelSupportsToolsField.tsx,AiModelFormFields.tsx,useAiModelConfigModalState.ts}`, and bilingual `fr`/`en` labels (`ai_models_hub_labels.ts`, `ai_models_hub_labels_en.ts`).
- [ ] `ACTION_ITEM-32.4`: `apps/web/src/features/processes/studio/{WorkflowFiveBlocksCanvas.tsx,useStudioWorkflowController.ts,useWorkflowAutonomyContract.ts,useWorkflowTriggers.ts}` (remove fallback UUID, gate `getWorkflowV2` on auth hydration and workspace calls on auth + workspace hydration); move `ACTION_ITEM-32.4` from `sprint-status.yaml` (`open`) to `archive/sprint-status-epics-01-32-archive.yaml` (`done`).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- [ ] **Layer 1a & 1b**: `tests/unit/test_org_units_workspace_visibility_filter.py`, `tests/unit/test_gemini_native_streaming_tool_loop.py`, updated Story 26.6a unit tests, `apps/web/src/__tests__/wave0-lot2-banner-and-accostage-privacy.test.tsx`, `apps/web/src/__tests__/wave0-lot2-ai-models-supports-tools-toggle.test.tsx`, `apps/web/src/__tests__/action-item-32-4-studio-prehydration-guard.test.tsx`, and updated `four-zone-shell-and-cockpit.test.tsx` / `story-25-1` / `story-7-1` / `story-7-2` / `story-16-3`.
- [ ] **Layer 2**: `tests/integration/api/test_org_units_workspace_privacy_isolation_postgres18.py` (`isolated_worker_pg18_env` + `create_app()`, zero `FakeSqlEngine`), updated `test_story_26_6a_supports_tools_postgres18.py`, updated `test_story_24_5_accostage_and_inbox_help_postgres18.py`, and `test_story_17_2_org_units_hierarchy_postgres18.py`.
- [ ] **Layer 3 & Governance**: `pnpm --filter @orcia/ui test`, `pnpm --filter @orcia/web typecheck`, `pnpm --filter @orcia/web test`, `pnpm site:sync && pnpm site:check`, `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py`, `agent_check.py static`, `agent_check.py impact`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Concise Summary |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/_sql_org_units_visibility.py` | Created | Shared 3-branch PG18 workspace visibility SQL predicate (`69 L`) |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/{sql_org_units_queries.py,_sql_org_units_search.py,sql_org_units.py,_sql_org_units_mutations.py}` | Modified | Wired optional `caller_user_id` + `caller_primary_org_unit_id` into reads and update summaries while keeping `409` delete counts unfiltered |
| `packages/orcia-core/src/orcia_core/permissions/{_org_hierarchy_summary.py,org_hierarchy.py,evaluator.py,__init__.py}` | Modified | Added `filter_workspaces_visible_to_caller` and `MatrixPermissionEvaluator.memberships` |
| `apps/api/src/orcia_api/routers/{org_units.py,_org_units_evaluator_ops.py,_org_units_mutation_handlers.py,org_unit_invitations.py}` | Modified | Passed caller identity into PG18 queries/mutations and filtered in-memory fallback responses |
| `packages/orcia-core/src/orcia_core/orchestration/{_llm_tool_dialects_gemini.py,llm_tool_dialects.py,llm_gemini_dialect.py}` | Created / Modified | Extracted Gemini SSE `functionCall` accumulator helper (`51 L`) and multi-turn `functionCall`/`functionResponse` serializer (`248 L`) |
| `packages/orcia-core/src/orcia_core/orchestration/{ai_models_capabilities.py,ai_models_discovery_dialects.py,_ai_models_discovery_common.py}` | Modified | Enabled `supports_tools=True` for Gemini native chat & bare/v1 Ollama while keeping `/api`, `/api/chat`, `/api/tags`, embeddings, and `interactions`-only models `False` |
| `apps/api/src/orcia_api/routers/{bootstrap_accostage.py,_bootstrap_llm_routes.py}` | Modified | Scrubbed `first_admin_email`, `first_admin_display_name`, and `platform_admin_display_name` to `None` for non-admin callers |
| `apps/web/src/components/{ShellAuthFallbackView.tsx,TemporaryPasswordWarningBanner.tsx,platformSetupHydration.ts}` | Modified | Added `pb-3` banner wrapper, inner flex row, and avoided stale non-admin `PLATFORM_ADMIN` cache |
| `packages/ui/src/primitives/ProgressiveDay0AccostageBanner.tsx` & `apps/web/src/features/cockpit/index.tsx` | Modified | Gated Admin PII on `canConfigurePlatform`, aligned `X / N` to visible milestones, guarded `0/0`, moved 3-col grid inside `<button>` |
| `apps/web/src/features/admin/ai-models/{AiModelSupportsToolsField.tsx,AiModelFormFields.tsx,AiModelConfigModal.tsx,useAiModelConfigModalState.ts}` | Created / Modified | Added bilingual `fr`/`en` `supports_tools_override` toggle with explicit `null` reset on `PATCH` and anti-password-manager attributes |
| `apps/web/src/routes/settingsAiModelsPresets.ts` & `apps/web/src/i18n/locales/ai_models_hub_labels{,_en}.ts` | Modified | Aligned `inferFrontendSupportsToolsDefault` (`/api`, `/api/chat`, `/api/tags` -> `False`) and added `fr`/`en` labels |
| `apps/web/src/features/processes/studio/{WorkflowFiveBlocksCanvas.tsx,useStudioWorkflowController.ts,useWorkflowAutonomyContract.ts,useWorkflowTriggers.ts}` | Modified | Removed fallback UUID `0192c4e0-0000-7000-8000-000000000201` and gated Studio fetches on auth + workspace hydration (`ACTION_ITEM-32.4`) |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/{ARCHITECTURE-SPINE.md,adr/AD-24-hub-des-modeles-ia-fiable-decouverte.md}` & `docs/implementation-artifacts/{sprint-status.yaml,archive/sprint-status-epics-01-32-archive.yaml}` | Modified | Aligned `AD-24.8`, narrowed `ACTION_ITEM-26.4`, and archived `ACTION_ITEM-32.4` as `done` |
| `tests/` & `apps/web/src/__tests__/` & `packages/ui/src/__tests__/` | Created / Modified | Added PG18 privacy isolation test, Gemini streaming tool loop unit test, Web regression specs, and updated Studio/Cockpit/Story 26.6a tests |

### 3.2 Quantitative Metrics, Coverage & Static Quality
- **Test coverage**: `66 passed` in targeted backend unit run; `.venv/bin/python -m diff_cover.diff_cover_tool` (`--compare-branch=HEAD --fail-under=90`): `91%` (`101 lines`, `Missing: 9 lines`).
- **Static Quality & Architecture** (all run via `scripts/agent_check.py`):
  - `agent_check.py static`: `PASS [static]: 15 gates in 65.00s` (includes `ruff check`, `ruff format --check`, `mypy`, `lint-imports`, `lint_spine.py`)
  - `agent_check.py impact`: `PASS [impact]: 242 py + 2 vitest pkg(s) in 222.37s`
  - `scripts/check_agent_rules.py`: `PASS [rules-lint]: AGENTS.md=3927 B (<= 4096 B)`
  - `scripts/lint_tests.py`: `PASS [lint-tests]: 0 strict violations (allowlists: fake_sql=0, redundancy_exempt=0, story_files=236, unguarded_routes=0)`
  - `pnpm --filter @orcia/web typecheck`: `0` errors
  - File length discipline: all created and modified functional production files are `<= 300` lines (`llm_tool_dialects.py` 281 L, `ai_models_discovery_dialects.py` 295 L, `AiModelFormFields.tsx` 300 L, `useAiModelConfigModalState.ts` 300 L, `_sql_org_units_visibility.py` 69 L, `_llm_tool_dialects_gemini.py` 51 L; `permissions/__init__.py` 344 L and `permissions/evaluator.py` 398 L unchanged above helper addition).

### 3.3 AD-17 Test Pyramid & Vertical Wiring Verification
- **Layer 1a (Python Unit)**: `66 passed` (`test_org_units_workspace_visibility_filter.py`, `test_gemini_native_streaming_tool_loop.py`, Story `17.2`, `20.1`, `25.2`, `26.6a`, `19.2`, `9.2`, `24.5`, `10.2`), plus tooling suites (`test_generate_capabilities_index.py`, `test_confidentiality_scrub_hygiene.py`).
- **Layer 1b (Frontend Unit / Vitest)**: `pnpm --filter @orcia/web test`: `108 passed (108)`, `386 passed (386)` (including `wave0-lot2-banner-and-accostage-privacy.test.tsx`, `wave0-lot2-ai-models-supports-tools-toggle.test.tsx`, `action-item-32-4-studio-prehydration-guard.test.tsx`, RGAA/autocomplete & zero-dead-button audits); `@orcia/ui`: `41 files, 159 tests` passed prior to D8-only final refactor and re-verified via `agent_check.py impact` (`2 vitest pkg(s)`).
- **Layer 2 (PG18 Integration, `--no-cov`, zero `FakeSqlEngine`)**: `tests/integration/api/test_story_26_6a_supports_tools_postgres18.py` (`1 passed` post-final edit); `test_org_units_workspace_privacy_isolation_postgres18.py`, `test_story_17_2_org_units_hierarchy_postgres18.py`, and `test_story_24_5_accostage_and_inbox_help_postgres18.py` passed on Targets 1–3.
- **Layer 3 (Governance & Site Sync)**: `pnpm site:sync && pnpm site:check`, `scripts/check_implementation_docs.py`.

### 3.4 Token, Duration KPIs & Flake Log (`T-D9` / Epic 32 Instrumentation)
- **Token & Duration KPIs** *(measured across conversation `57422e6a-9335-4bda-acab-fae0b5a85647` via `.venv/bin/python scripts/agent_token_report.py --transcripts-dir /home/romain/.gemini/antigravity/brain --conv 57422e6a-9335-4bda-acab-fae0b5a85647 --format markdown`, covering all 5 combined targets)*:

| KPI | Epic 30–31 Baseline | Target | Measured (This Story) |
| :--- | :--- | :--- | :--- |
| Billed input tokens / story | median 66.6 M | <= 40 M (-40%) | `39,586,748` (`128` turns, fresh `1,838,353`, cached `37,748,395`, avg `309,271`/turn; `0` reads in `generated/`) |
| Test-related tokens / story | median 27.4 M | <= 14 M (-50%) | `15,305,201` combined across 5 targets (`read_test` `5,077,584` + `run_test_or_check` `4,926,663` + `write_test` `5,300,954`) |
| Always-on rules bytes / truncation | `36,416 B` (`12,464 B` trunc.) | `AGENTS.md` <= 3.5 KB, 0 truncated | `AGENTS.md=3927 B (<= 4096 B)` (`PASS [rules-lint]`) |

- **Flake Log**:

| Date | Test / Check ID | Stage | Symptom | Root Cause / Resolution | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-11-28 | `.venv/bin/diff-cover` | Verification | Stale shebang pointing to another checkout | Invoked `.venv/bin/python -m diff_cover.diff_cover_tool` directly | Resolved |
| 2026-11-28 | `test_epic_10_story_10_2` | Impact | `/api` suffix expected `supports_tools=False` | Restored `/api` alongside `/api/chat` and `/api/tags` in `is_non_v1_ollama_endpoint` and frontend preset helper | Resolved |

### 3.5 Spec Change Log & Review Triage
- **Spec changes**: Resolved `D8` via Option A (`gemini_native` REST tool-calling + capability detection + `AD-24.8` alignment + narrowing `ACTION_ITEM-26.4` to `/api/chat` and `/interactions`) and expanded `WIP-UX-03d` to cover search, update, invitations, in-memory fallback, and non-member `PLATFORM_ADMIN` callers.
- **Review findings** (`bmad-architect-worker`, `pro`, `a81282d1-5f97-4da5-9371-5d9a068b62c4`):
  - Pre-implementation review: Round 1 `CHANGES_REQUESTED` -> Round 2 **`APPROVED`** (resolved `AD-19` `filter_workspaces_visible_to_caller` placement, `409` delete-guard count preservation, `WIP-UX-12` backend/frontend PII gating, `D8` Option A `AD-24.8`, and `ACTION_ITEM-32.4` hydration/archival).
  - Post-implementation diff review & delta confirmation (`_llm_tool_dialects_gemini.py`, `llm_tool_dialects.py`, `_ai_models_discovery_common.py`, `ai_models_discovery_dialects.py`, `ai_models_capabilities.py`, `settingsAiModelsPresets.ts`): **`APPROVED`** (0 blockers, `<= 300 L` & DAG verified).

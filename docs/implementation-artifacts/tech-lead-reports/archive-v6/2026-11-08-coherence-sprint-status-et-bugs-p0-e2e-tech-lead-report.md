# 2026-11-08 — `sprint-status.yaml` Consistency & P0 E2E Bug Fixes

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-coherence-sprint-status-et-bugs-p0-e2e` (`Epic 13`, tickets `BUG-E2E-01..04`)
- **Capabilities**: `CAP-073` (Assistant folders), `CAP-023` (human anchors / arbitration), `CAP-040` (notifications / real-time claim), `CAP-001` (authentication) — classification `feature` (bugfix) + `doc`
- **Dedicated Branch**: `fix/p0-e2e-bugs`
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Sprint Tracking Inconsistencies (2026-11-08 Findings)
1. `CAP-ACT-5` marked `done` even though only 3 / 57 capabilities are at `verification: runtime`.
2. `TEST-07` marked `done` even though the HTTP refactoring of historical integration files (`test_story_9_*`, `10_*`, `11_*`) is not completed.
3. `CAP-ACT-1` and `UX-DS-RADIX-01` attached to `epic-12` (completed) instead of `epic-13`.
4. Stories `3.4`, `4.3`, `5.1` marked `done` even though their UI / real-time surface is not usable (`BUG-E2E-02/03/05`): must be annotated.
5. Stale `last_updated`.

### 1.2 P0 Bugs (to be investigated in code before detailed planning)
| Bug | Symptom | Violated Guardrail |
| :--- | :--- | :--- |
| `BUG-E2E-04` | `resolve_user()` falls back to the `marc` persona without a token; dummy notifications seeded in memory | Security (impersonation), zero fake data |
| `BUG-E2E-01` | Assistant folders not rehydrated from PostgreSQL after `F5` | Guardrail #3 (`F5` survival via `GET`) |
| `BUG-E2E-02` | `HumanLedAnchorCard` / `ArbitrationTieBreakCard` not mounted in `apps/web` | Guardrail #5 / vertical wiring |
| `BUG-E2E-03` | `/api/v1/events/stream` replays and then closes (no persistent SSE) | Rule 2 (zero fake streaming), FR-2 |

The detailed impact study (GitNexus) for each bug is recorded in Section 2 progressively, prior to each code modification.

### 1.3 Investigation Results (Root Causes)
| Bug | Observed Root Cause | GitNexus Impact |
| :--- | :--- | :--- |
| `BUG-E2E-04` | Identity relies on **in-memory personas** (`karim`, `claire`, `marc`, `nadia`): `AuthAndOrganizationService.resolve_user` falls back to `marc` without a token, and **any caller can pass `?persona_key=karim`** (admin). The 1st admin created on Day 0 in PostgreSQL (`users`) is unknown to `AuthAndOrganizationService`, and `apps/web` never sends a `Bearer` token. `initialize_app_services` seeds 4 dummy notifications. | `resolve_user`: **CRITICAL** (90 callers, 86 processes); `seed_default_notifications`: **CRITICAL** (87 dependents) |
| `BUG-E2E-01` | `AssistantFoldersAndSharingService` is **100 % in-memory** (`self._folders: dict`) even though migration `0025` creates `assistant_folders`, `assistant_threads`, `assistant_folder_shares`: missing SQL adapter (Guardrail #1). On the web side, local creation with client ID followed by `POST` to a dummy fallback `workspace_id` (`…000301`), and zero `GET` on startup. | Service + router + `apps/web/src/features/inbox/index.tsx` |
| `BUG-E2E-03` | `GET /api/v1/events/stream` reads `list_recent_events()` then closes the generator; dummy default `workspace_id` (`…000301`); no `EventSource` in `apps/web`. | Router `inbox_and_leases.py` + SSE broker + web |
| `BUG-E2E-02` | Existing `@orcia/ui` components never mounted; requires a run screen carrying an anchor / arbitration (no run exists on Day 0). | `apps/web` (new screen or cockpit panel) |

Each P0 bug requires its own full story rather than a one-off hotfix. `BUG-E2E-04` in particular requires an architectural decision (end-to-end authentication model).

## 2. Implementation Plan

### 2.0 Step 0 — Documentation Consistency
- Fix `sprint-status.yaml` (statuses, epic assignments, annotations, `last_updated`) and the `CAP-ACT-5` / `TEST-07` line in report `2026-11-08-test-07-a-10-...`.

### 2.1 BUG-E2E-04 — Bounded Security Fix (2026-11-08 User Decision)
- Core (`permissions`): `AuthenticationRequiredError` (`401 ERR_AUTH_REQUIRED`, FR/EN catalog), pure function `persona_impersonation_allowed(orcia_env)` (true only for `local` / `test`), `allow_persona_impersonation` parameter on `AuthAndOrganizationService` (default `False`, safe): without a Bearer token and without permission, `resolve_user` raises `AuthenticationRequiredError` and ignores any `persona_key`.
- Composition Root: `allow_persona_impersonation=persona_impersonation_allowed(ORCIA_ENV)`; seed notifications only populated when `ORCIA_E2E_SEED_FIXTURES=1` (set by `infra/scripts/e2e/e2e_stack_config.py`).
- Out of scope (`AUTH-01` ticket): authentication against the `users` table, token sent by `apps/web`, reading `ORCIA_ENV` / `ORCIA_BOOTSTRAP_TOKEN` in `get_accostage_service`, notification persistence.
- Pyramid: Security Layer (`tests/security/test_authentication_enforcement.py`, 12 tests); Layer 1 (`test_story_5_1_*` explicit notification arrange); Layer 5: E2E stack stays in `local` and seeds its fixtures, spec `04` unchanged.

## 3. Summary of Changes & Results (Post-Implementation)

### 3.0 Step 0 — Documentation Consistency (done)
| Item | Before | After |
| :--- | :--- | :--- |
| `CAP-ACT-5` | `done` | `in-progress` (54/54 live capabilities tested, but 3/57 in `runtime`) |
| `TEST-07` | `done` | `review` (remaining: HTTP refactoring of historical files `test_story_9_*`, `10_*`, `11_*`) |
| `CAP-ACT-1`, `UX-DS-RADIX-01` | `epic-12` | `epic-13` |
| Stories `3.4`, `4.3`, `5.1` | `done` without caveats | `done` + annotation pointing to `BUG-E2E-02/05/03` |
| Story `13.1` | `review` | `review` justified (waiting for CAP-ACT-1 / CAP-ACT-5) |
| `last_updated` | 09:30 | 14:40 |

### 3.1 BUG-E2E-04 (done — bounded fix)
| File | Modification |
| :--- | :--- |
| `packages/orcia-core/src/orcia_core/permissions/errors.py` | `AuthenticationRequiredError` + `ERR_AUTH_REQUIRED` catalog entry (FR/EN) |
| `packages/orcia-core/src/orcia_core/permissions/service.py` | `persona_impersonation_allowed`, `allow_persona_impersonation` parameter, rejection without Bearer |
| `packages/orcia-core/src/orcia_core/permissions/__init__.py` | Export + reference topology builder parameter |
| `apps/api/src/orcia_api/dependencies/core_and_lifespan.py` | Reading `ORCIA_ENV`, removal of dummy notifications outside E2E stack |
| `infra/scripts/e2e/e2e_stack_config.py` | `ORCIA_E2E_SEED_FIXTURES=1` |
| `tests/security/test_authentication_enforcement.py` | New (12 tests: 401 without Bearer, 401 despite `persona_key=karim`, valid Bearer accepted, persona in local, zero notifications on startup) |
| `tests/security/test_api_security_baseline.py`, `tests/unit/test_story_5_1_*` | Inverted probe / explicit arrange |

- Verifications: `pytest tests/security` 33 passed; `pytest tests/unit tests/contract tests/conformance tests/evals` (excluding containers) green except 2 **pre-existing failures on `main`** (`test_ac_e2_*`, `test_ac_f2_*`) → ticket `TEST-HYG-01`; `ruff`, `mypy --strict`, `lint-imports` (5/5) green.
- Pre-edit GitNexus impact: `resolve_user` and `seed_default_notifications` **CRITICAL**; behavior unchanged in `local` / `test` (default for E2E stack and tests), only non-local mode changes.

### 3.2 BUG-E2E-01 (done on portal side; SQL persistence → BUG-E2E-01b)
Additional finding: the SQL adapter cannot be delivered without `AUTH-01` (`assistant_folders.owner_user_id → users(id)` foreign key while API identity is an in-memory persona).

| File | Modification |
| :--- | :--- |
| `apps/web/src/features/inbox/useServerAssistantFolders.ts` | New hook: `GET …/overview` rehydration, creation / notes / visibility via API, server IDs, explicit rejection without workspace, surfaced errors |
| `apps/web/src/features/inbox/index.tsx` | Hook wiring; removal of fabricated client ID and dummy fallback workspace `…000301` |
| `packages/api-client/src/domains/bootstrapAndOntology.ts` | Typed method `configureAssistantFolderSharing` |
| `apps/web/src/i18n/locales/assistant_labels.ts` | FR/EN messages `assistantFoldersSync` |
| `apps/web/src/__tests__/vitest.setup.ts` | Stateful mock backend for folders (POST / share / overview) + `seedVitestPlatformSetupState` |
| `apps/web/src/__tests__/assistant-folders-server-rehydration.test.tsx` | New (4 tests: `F5` survival via GET, rejection without workspace, persisted notes + visibility, displayed error) |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Pre-populated real workspace, awaiting server round-trip |
| `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` | Creation of a real workspace, awaiting `GET overview` after `F5`, `test.fail` removed; `test.fixme` "survives API restart" (`BUG-E2E-01b`) |

- Verifications: `pnpm turbo run lint typecheck test` (web 47, ui 68, api-client 8) green; **E2E 02 on isolated stack: 2 passed, 1 `fixme`**.
- Side fix: documentation `docs/testing-strategy.md` (and its references in `README.md`, `architecture.md`, `AGENTS.md`) cited non-existent ports, scripts, and E2E files (`:55433`, `pnpm test:e2e:up`, `refuse_if_not_e2e_target`, `test_rag_hybrid_rrf_eval.py`…); replaced with actual mechanisms (`testcontainers`, API `:8100`, web `:3101`, `is_isolated_e2e_database_url`, `pnpm e2e`) and every file link verified.

### 3.3 BUG-E2E-03 (done — real-time SSE stream `< 500 ms` + `EventSource` consumer)
| File | Modification |
| :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/presence_and_sse.py` | Added `subscribe(listener, workspace_id=...) -> unsubscribe` on `SseBroadcastPort` and `InMemorySseBrokerAdapter`; immediate subscriber notification in `publish()` |
| `apps/api/src/orcia_api/routers/inbox_and_leases.py` | `asyncio.Queue` subscription via `loop.call_soon_threadsafe` on `GET /api/v1/events/stream`, keeping connection open in real time (`< 500 ms`, `AD-4`) |
| `apps/web/src/components/useWorkspaceEventsSse.ts` | New `EventSource` hook listening for `connected`, `task.claim.locked`, and `task.claim.released` |
| `apps/web/src/components/ShellContainer.tsx` | Wired `useWorkspaceEventsSse` into `InnerShellContainer` |
| `tests/unit/test_story_5_1_notifications_claim_and_resource_leases.py` | Verified real-time `subscribe()` notification on `claim` and `release` |
| `apps/web/e2e/04-multi-actor-claim-sse.spec.ts` | Removed `test.fail` on real-time test (`2 passed`, latency ~248 ms < 500 ms) |

### 3.4 BUG-E2E-02 (done — `HumanLedAnchorCard` & `ArbitrationTieBreakCard` mounted in `/cockpit` + E2E 03 green)
| File | Modification |
| :--- | :--- |
| `packages/ui/src/primitives/ArbitrationTieBreakCard.tsx` | Reactive handling of `selectedOptionKey` (`activeChosenKey = chosenKey ?? selectedOptionKey`) during server rehydration after `F5` |
| `packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py` | Preserved `arbitration_question_title`, `arbitration_context_summary`, and `arbitration_tie_break_policy` in `draft_artifact` |
| `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | SQL synchronization of `step_exec` during `POST /api/v1/orchestration/runs/anchors/sign` |
| `apps/web/src/features/cockpit/CockpitHumanLedGovernanceSection.tsx` | New Human-Led governance panel mounting `HumanLedAnchorCard` and `ArbitrationTieBreakCard` connected to `@orcia/api-client` (`getOrchestrationState`, `getRunBlackboardState`, `instantiateWorkflowRun`, `signHumanAnchor`, `requestHumanArbitration`, `resolveHumanArbitration`) |
| `apps/web/src/features/cockpit/index.tsx` | Mounted `CockpitHumanLedGovernanceSection` and server-side instantiation when launching a process |
| `apps/web/src/__tests__/vitest.setup.ts` | Stateful Vitest transport for `/api/v1/orchestration/state`, `instantiate`, `blackboard`, `anchors/sign`, `arbitration`, and `arbitration/resolve` |
| `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx` | Registered `HumanLedAnchorCard` and `ArbitrationTieBreakCard` in `requiredPropsByComponent` + full dynamic test with `F5` survival |
| `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` | Replaced `test.fixme` with full E2E scenario (lock < 30 chars, SHA-256 signature >= 30 chars, agent 422 rejection `ERR_HUMAN_ANCHOR_REQUIRED`, arbitration escalation and resolution, real `F5` survival `localStorage.clear()` + `page.reload()`) |

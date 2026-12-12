---
title: 'Story 1.5: Day 0 Governed Bootstrap System Workflows & Autonomous Team and Multi-Workspace Multi-Source Onboarding by Team Lead (init-organization, init-workspace, init-datasource, init-user)'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: 'b1e16780b99cfa642a6bcba45b55cc16a34912f9' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** ORCIA must provide pre-bundled system workflows (`orcia://system/bootstrap/{init-organization,init-workspace,init-datasource,init-existing-project,init-skill,init-user}`) locked by blocking Deterministic Gates so that: (1) no organization cold-starts (`init-organization`) without valid authentication/RBAC configuration and without at least **2 distinct LLM model families** verified by `ModelRouterService` (`AD-10`), (2) a Team Lead (`TEAM_LEAD`) can autonomously onboard (`init-workspace`) their team, sub-teams, and `1..N` solution Workspaces (with `TEAM`/`WORKSPACE` overrides, `3_TEAM`/`3_WORKSPACE` Ontologies without conflict against N1/N2/`3_TEAM`, and member invitations automatically triggering `init-user` on first login to bind their Jira/Confluence/Git accounts in `AES-256-GCM` `passthrough`), and (3) no source (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`) is published via `init-datasource` without a *Permission Broker* sheet authored and signed as a **Human Anchor** (`UX-DR3`, `#6D28D9`) or `freshness_ttl_days` (`FR-28`, `AD-16`).

**Approach:** Create Alembic revision `0005_story_1_5_system_bootstrap_workflows_and_onboarding.py` (`llm_model_endpoints`, `system_bootstrap_runs`, `user_onboarding_states` with `UUIDv7` keys), implement in `packages/orcia-core/bootstrap/{models.py,engine.py}` the `ModelRouterService` (orthogonality check for $\ge 2$ distinct LLM families) and `SystemBootstrapWorkflowService` (`init-organization`, `init-workspace`, `init-datasource`, `init-user`), expose FastAPI routes `/api/v1/bootstrap/*`, regenerate `packages/api-client` with `0-diff`, and deliver in `@orcia/ui` (`packages/ui`) and `apps/web` the `BootstrapOnboardingPanel` component integrating the **`Human-Led Anchor Card` (`UX-DR3`, Violet `#6D28D9`)** in **⚙️ 7. Administration & Workspace Management** (`fr`/`en` `i18n`).

## Boundaries & Constraints

**Always:**
- Use `.venv/bin/` exclusively for Python and maintain `0` `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` imports in `packages/orcia-core/domain`, `ports`, `permissions`, `catalog`, and `bootstrap`.
- Create the incremental migration `infra/migrations/versions/0005_story_1_5_system_bootstrap_workflows_and_onboarding.py` (`down_revision = "0004_story_1_4"`) in raw SQL with `UUIDv7` keys and test `upgrade -> downgrade -> upgrade` on PostgreSQL 18 (`testcontainers`).
- In **Step 0 (Pre-Story Refactoring)**, compact `packages/orcia-core/src/orcia_core/bootstrap/catalog_seeds.py` and `packages/ui/src/shell/CatalogExplorerPanel.tsx` under `285` lines and keep all created or modified files under `280–300` lines.
- Lock `init-organization` with a Deterministic Gate requiring a valid Auth/RBAC configuration and $\ge 2$ distinct active and verified LLM model families in `ModelRouterService` (`ModelOrthogonalityViolationError` `HTTP 422 ERR_MODEL_ORTHOGONALITY_VIOLATION` if $< 2$ families).
- Lock `init-datasource` with a Deterministic Gate rejecting publication (`HTTP 422`) until (a) the *Permission Broker* Markdown/YAML sheet is authored and signed as a **Human Anchor** (`human_anchor_justification` $\ge 30$ non-trivial characters + `human_anchor_signature` + `human_anchor_author_id`, otherwise `HumanAnchorRequiredError` `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`) and (b) `freshness_ttl_days` is provided (`1 <= freshness_ttl_days <= 3650`, otherwise `ValidationDomainError` `HTTP 422 ERR_VALIDATION_FAILED`).
- Reserve Violet `#6D28D9` (`--color-human-led-violet` / `--color-human-led-violet-bg` `#F5F3FF`) exclusively for the `Human-Led Anchor Card` (`UX-DR3`, `human_authored_required: true`), with no *"Generate with AI"* button inside the card.

**Never:**
- Never modify Alembic revisions `0001` through `0004` or disable the *Append-Only* trigger.
- Never allow a `READ_ONLY_OBSERVER` (`OBSERVER` / `BU_DIRECTOR`) to execute a `/api/v1/bootstrap/*` mutation workflow (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`), nor a non-`PLATFORM_ADMIN` to execute `init-organization` (`HTTP 403 ERR_SCOPE_ACCESS_DENIED`).
- Never allow a `3_WORKSPACE` or `3_TEAM` Ontology term in `init-workspace` to contradictorily redefine an upstream canonical term `1_ENTERPRISE` or `2_DOMAIN` (`ValidationDomainError` `HTTP 422`).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Day 0 Bootstrap `orcia://system/bootstrap/init-organization` (`AD-10`, `FR-28`) | Call `POST /api/v1/bootstrap/init-organization` by a `PLATFORM_ADMIN` with Auth config (`OIDC` and/or `LOCAL`), RBAC mapping, and list of LLM endpoints (`provider_slug`, `model_family`, `model_name`, `connectivity_verified`) | `ModelRouterService` verifies that at least **2 distinct LLM model families** (`model_family`) have `connectivity_verified=True` and `is_active=True`, validates the Auth/RBAC config, bootstraps the foundation catalog, and records a `SystemBootstrapRunRecord(status="COMPLETED", gate_passed=True)` | Fewer than 2 distinct connected LLM families -> `ModelOrthogonalityViolationError` (`HTTP 422 ERR_MODEL_ORTHOGONALITY_VIOLATION`); empty Auth/RBAC -> `ValidationDomainError` (`HTTP 422`); non-`PLATFORM_ADMIN` caller -> `ScopeAccessDeniedError` (`HTTP 403`) |
| Autonomous Team & Multi-Workspace Onboarding `orcia://system/bootstrap/init-workspace` (`AD-14`, `FR-28`) | Call `POST /api/v1/bootstrap/init-workspace` by a `TEAM_LEAD` (or `PLATFORM_ADMIN`) defining the team (and sub-teams), `TEAM` standards, `3_TEAM` Ontology, `1..N` solution Workspaces (with `WORKSPACE` overrides and `3_WORKSPACE` Ontology), and member invitations (`email`, `human_profile_archetype`, `role`) | Creates/updates the `OrgUnit` entries, the `1..N` `Workspaces`, `TEAM` and `WORKSPACE` overrides, validates the absence of ontological conflict with N1/N2/`3_TEAM`, and creates for each invited member a `UserOnboardingState(init_user_completed=False)` ready for `init-user` | `3_WORKSPACE` term conflicting with N1/N2/`3_TEAM` or empty Workspaces list -> `ValidationDomainError` (`HTTP 422`); caller without `TEAM_LEAD` / `PLATFORM_ADMIN` role -> `ScopeAccessDeniedError` (`HTTP 403`) |
| Automatic `orcia://system/bootstrap/init-user` Trigger on 1st Login (`FR-28`, `NFR-SEC-4`) | Call `POST /api/v1/bootstrap/init-user` (or initial login of an invited member) with confirmation of `human_profile_archetype` and `passthrough` secrets (`git_token`, `jira_token`, `confluence_token`) | Encrypts each secret in `AES-256-GCM` via `PassthroughVaultCipher`, records the `PassthroughCredentialRecord` entries in `AuthAndOrganizationService` and `PermissionBrokerService`, and marks `UserOnboardingState(init_user_completed=True)` | Empty secret or containing control characters -> `ValidationDomainError` (`HTTP 422`); `READ_ONLY_OBSERVER` caller -> `ObserverModeReadOnlyError` (`HTTP 403`) |
| Multi-Source Governed Publication `orcia://system/bootstrap/init-datasource` (`AD-16`, `FR-28`, `UX-DR3`) | Call `POST /api/v1/bootstrap/init-datasource` (repeatable to attach to a single Workspace multiple `git://`, multiple `confluence://` with CQL `space_key`/labels filter, and multiple `jira://` with JQL filter) accompanied by the *Permission Broker* Markdown/YAML sheet, Human Anchor signature, and `freshness_ttl_days` | The Deterministic Gate checks the Human Anchor (`human_anchor_justification` $\ge 30$ chars + `human_anchor_signature` + `human_anchor_author_id`) and `freshness_ttl_days` (`1..3650`), registers the policy in `PermissionBrokerService`, attaches the source (`WorkspaceDatasourceEntity`) to the Workspace without overwriting other sources of the same scheme, and publishes the entry in the Federated Catalog | Human justification $< 30$ chars or missing signature -> `HumanAnchorRequiredError` (`HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`); missing or out-of-range (`1..3650`) `freshness_ttl_days` -> `ValidationDomainError` (`HTTP 422 ERR_VALIDATION_FAILED`); Workspace access denied -> `ScopeAccessDeniedError` (`HTTP 403`) |

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0005_story_1_5_system_bootstrap_workflows_and_onboarding.py` — Incremental Alembic migration `0005` (`down_revision = "0004_story_1_4"`) creating `llm_model_endpoints`, `system_bootstrap_runs`, and `user_onboarding_states` (`UUIDv7`).
- `packages/orcia-core/src/orcia_core/bootstrap/workflow_bootstrap_seeds.py` & `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` — Idempotent seeds for the 6 `orcia://system/bootstrap/*` workflows, the 3 orthogonal LLM families (`anthropic`, `openai`, `mistral`), and initial runs.
- `infra/scripts/maintenance/04_backfill_system_bootstrap.py` — Idempotent maintenance script (`--dry-run` rollback by default, `--apply` commit).
- `packages/orcia-core/src/orcia_core/bootstrap/models.py` & `packages/orcia-core/src/orcia_core/bootstrap/engine.py` — `ModelRouterService` ($\ge 2$ LLM families `AD-10`) and `SystemBootstrapWorkflowService` (`init-organization`, `init-workspace`, `init-datasource`, `init-user`).
- `packages/orcia-core/src/orcia_core/schemas/bootstrap.py` & `packages/orcia-core/src/orcia_core/schemas/__init__.py` — Pydantic v2 schemas (`extra="forbid"`) for `/api/v1/bootstrap/*`.
- `apps/api/src/orcia_api/routers/bootstrap.py` & `apps/api/src/orcia_api/main.py` — FastAPI router `/api/v1/bootstrap/*`.
- `packages/api-client/` — OpenAPI 3.1 regeneration (`openapi.json`, `src/generated/schema.ts`, `src/index.ts`).
- `packages/ui/src/shell/BootstrapOnboardingPanel.tsx`, `packages/ui/src/shell/types.ts` & `packages/ui/src/index.ts` — Pure `@orcia/ui` component for Day 0 bootstrap, autonomous `TEAM_LEAD` multi-workspace/multi-source onboarding, and **`Human-Led Anchor Card` (`UX-DR3`, `#6D28D9`)**.
- `apps/web/src/components/ModuleWorkspaceView.tsx`, `apps/web/src/components/workspaceFixtures.ts`, `apps/web/src/i18n/locales/fr.ts` & `apps/web/src/i18n/locales/en.ts` — Integration in **⚙️ 7. Administration & Workspace Management** with `fr`/`en` `i18n` parity.
- `tests/unit/test_system_bootstrap.py`, `tests/integration/test_real_containers.py` & `apps/web/e2e/shell.spec.ts` — 5-layer test suite (`AD-17`).

## Tasks & Acceptance

**Execution:**
- [x] Step 0 (Line-count control `< 300` lines): compact `packages/orcia-core/src/orcia_core/bootstrap/catalog_seeds.py` and `packages/ui/src/shell/CatalogExplorerPanel.tsx` under `285` lines.
- [x] `infra/migrations/versions/0005_story_1_5_system_bootstrap_workflows_and_onboarding.py`, `workflow_bootstrap_seeds.py` & `infra/scripts/maintenance/04_backfill_system_bootstrap.py` — Create revision `0005` (`llm_model_endpoints`, `system_bootstrap_runs`, `user_onboarding_states`), seeds for the 6 `orcia://system/bootstrap/*` workflows, and the idempotent backfill script (`--dry-run` / `--apply`).
- [x] `packages/orcia-core/src/orcia_core/bootstrap/models.py` & `engine.py` — Implement `ModelRouterService` (orthogonality check for $\ge 2$ LLM families `AD-10`) and `SystemBootstrapWorkflowService` (`init-organization`, `init-workspace`, `init-datasource` with Human Anchor + `freshness_ttl_days` Deterministic Gate, and `init-user` with `AES-256-GCM` `passthrough` binding).
- [x] `apps/api/src/orcia_api/routers/bootstrap.py` & `packages/api-client/` — Expose `/api/v1/bootstrap/state`, `/api/v1/bootstrap/init-organization`, `/api/v1/bootstrap/init-workspace`, `/api/v1/bootstrap/init-datasource`, and `/api/v1/bootstrap/init-user`, then regenerate `packages/api-client` with `0-diff` (keeping `packages/api-client/src/index.ts` under `290` lines).
- [x] `packages/ui/src/shell/BootstrapOnboardingPanel.tsx` & `apps/web/` — Implement `BootstrapOnboardingPanel` with the `Human-Led Anchor Card` (`#6D28D9`, `UX-DR3`) in module **⚙️ 7. Administration** and `fr`/`en` translations.
- [x] `tests/unit/test_system_bootstrap.py`, `tests/integration/test_real_containers.py`, `packages/ui/src/__tests__/shell.test.tsx`, `packages/api-client/src/__tests__/client.test.ts` & `apps/web/e2e/shell.spec.ts` — Validate the 5 test layers with coverage $\ge 90\%$ on `packages/orcia-core`.

**Acceptance Criteria:**
- Given a new ORCIA instance in **⚙️ 7. Administration**, when the administrator launches `orcia://system/bootstrap/init-organization`, then the Deterministic Gate blocks validation until (1) the authentication configuration (OIDC and/or local Argon2id Auth) and RBAC mapping are valid and (2) `ModelRouterService` has successfully verified connectivity of at least **2 distinct LLM model families** (`AD-10`), then bootstraps the foundation catalog.
- Given a **Team Lead (`TEAM_LEAD`)** executing `orcia://system/bootstrap/init-workspace` in self-service, when they configure their team (and sub-teams), invite members, and create one or more **Workspaces (software solutions)**, then they define `TEAM` standards and the `3_TEAM` Ontology, create each Workspace with its `WORKSPACE` override (`AD-14`), notification inbox, and `3_WORKSPACE` Ontology (without conflict with N1/N2/`3_TEAM`), and pre-assign each invited member's Human Profile archetype and roles; on each member's first login, `orcia://system/bootstrap/init-user` confirms their Human Profile and binds their **Jira**, **Confluence**, and **Git** accounts in `passthrough` mode (`AES-256-GCM`).
- Given an Administrator or **Team Lead (`TEAM_LEAD`)** executing `orcia://system/bootstrap/init-datasource` multiple times to attach to the same Workspace multiple `git://` repositories, multiple `confluence://` spaces (CQL `space_key`/labels filters), and multiple `jira://` projects (JQL filters), when they submit each source for publication, then the Deterministic Gate rejects publication (`HTTP 422`) until (a) the *Permission Broker* YAML/Markdown sheet has been authored and signed as a **Human Anchor** (`human_authored_required: true`, $\ge 30$ characters) and (b) `freshness_ttl_days` is provided (`FR-28`, `AD-16`).

## Design Notes

- To keep every file under `290` lines, extract API Client types/helpers into `packages/api-client/src/helpers.ts` as needed if `packages/api-client/src/index.ts` approaches `290` lines.
- In `BootstrapOnboardingPanel.tsx`, the `Human-Led Anchor Card` (`data-testid="human-led-anchor-card"`) uses exclusively the CSS variables `var(--color-human-led-violet)` (`#6D28D9`) and `var(--color-human-led-violet-bg)` (`#F5F3FF`), locks the `init-datasource` publish button while the human justification is $< 30$ characters or the signature is missing, and contains no AI auto-completion button (`UX-DR3`).

## Verification

**Commands:**
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` — expected: `0 errors`
- `.venv/bin/mypy --strict packages/orcia-core apps/api apps/worker` — expected: `Success: no issues found`
- `.venv/bin/pytest --cov=packages/orcia-core --cov-fail-under=90` — expected: `>= 90% coverage, all tests pass`
- `pnpm turbo run lint typecheck test` — expected: `0 errors, all unit tests pass`
- `pnpm --filter @orcia/web test:e2e` — expected: `Desktop & Mobile Playwright tests pass`
- `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` — expected: `0 findings`
- `.venv/bin/python scripts/check_implementation_docs.py` — expected: `0 errors`

## Review Log

| # | Lens | Finding | Disposition | Resolution |
|---|------|---------|-------------|------------|
| 1 | `edge-case-hunter` / `blind-hunter` | `execute_init_organization` does not require a non-empty cleaned value for `rbac_role_mappings["PLATFORM_ADMIN"]` and merges `llm_endpoints` with pre-seeded endpoints instead of replacing the active set | `patch` | Validate `_clean(payload.rbac_role_mappings.get("PLATFORM_ADMIN", ""), ...)` and replace `self.model_router._endpoints = {ep.endpoint_key: ep for ep in payload.llm_endpoints}` |
| 2 | `edge-case-hunter` / `blind-hunter` / `verification-gap` | `execute_init_workspace` ignores a partial sub-team (`subteam_slug` without `subteam_name`), does not check `enforce_scope_mutation_guard` on an existing Workspace, duplicates `ovr-team-*`/`ovr-ws-*` on every call, does not persist `team_ont` in `_upstream_ontology`, does not record the creator `TEAM_LEAD`'s Workspace membership, and overwrites `workspace_ids`/`init_user_completed` of an existing member | `patch` | Validate the `subteam_slug`/`subteam_name` pair, apply `enforce_scope_mutation_guard` on `ex_ws`, deduplicate `_overrides` by `override_key`, persist `self._upstream_ontology.update(team_ont)`, record creator + invitee memberships, and merge `workspace_ids` |
| 3 | `edge-case-hunter` / `blind-hunter` | `execute_init_datasource` does not sanitize `cql_filter`/`jql_filter`, does not verify `pol.connector_scheme == payload.scheme` / `service_principal_allowed` consistency, and does not expose `visibility_scope` (`SHARED_WORKSPACE | SHARED_TEAM`) | `patch` | Validate `_clean` on `cql_filter`/`jql_filter`, verify `pol.connector_scheme == payload.scheme` and `service_principal_allowed` consistency, and support `visibility_scope` (`SHARED_WORKSPACE` or `SHARED_TEAM`) |
| 4 | `edge-case-hunter` / `blind-hunter` / `verification-gap` | `execute_init_user` does not forbid a non-admin from passing another user's `user_email`, and `POST /api/v1/auth/passthrough-credentials` does not register the secret in `permission_broker_service` | `patch` | Verify `em == user.email.lower() or user.platform_role == "PLATFORM_ADMIN"` in `execute_init_user` and call `permission_broker_service.register_passthrough_credential(record)` in `routers/auth.py` |
| 5 | `verification-gap` / `edge-case-hunter` | `test_real_containers.py` lost the `SELECT COUNT(*) == 0` assertion after `--dry-run`, and `test_system_bootstrap.py` / `test_permissions_and_auth.py` do not verify `resolve_effective_workflow` after `init-workspace` or `check-access` after `init-user` / `passthrough-credentials` | `patch` | Restore the `--dry-run` rollback assertion in `test_real_containers.py` and add the `resolve_effective_workflow` and `check-access` assertions in `test_system_bootstrap.py` and `test_permissions_and_auth.py` |

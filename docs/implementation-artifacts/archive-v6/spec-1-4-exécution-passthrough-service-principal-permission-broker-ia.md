---
title: 'Story 1.4: Passthrough / Service Principal Execution & AI Permission Broker Connected to Jira'
type: 'feature'
created: '2026-10-25'
status: 'done'
route: 'dispatch'
baseline_commit: '42e87e7bfa8ecd0b330b6e89be62cef270c5f9c4' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** ORCIA must guarantee that every resolution or execution against an external source (`git://`, `nexus://`, `confluence://`, `jira://`, `db://`, or MCP client) runs by default with the user's delegated identity (`execution_identity: passthrough`) without privilege escalation (*Confused Deputy* via an unapproved `service_principal`), and that on access denial (`HTTP 401/403` or missing `EXECUTE` permission), `PermissionBrokerService` intercepts the error, consults the Clearances Knowledge Base (Markdown files with YAML frontmatter `uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`), returns an RFC 9457 envelope enriched with `permission_broker_hint`, and automatically opens the **Agent Assistant & Permission Broker Dock** on the right with an amber card (`#D97706`, `UX-DR11`) showing the source, missing role, approver, SLA, pre-filled access request link in **Atlassian Jira**, and the *Pause / Replay step* button (`FR-22`).

**Approach:** Create Alembic revision `0004_story_1_4_permission_broker_and_step_denials.py` (`permission_broker_policies`, `permission_broker_tickets` with `UUIDv7` keys), implement in `packages/orcia-core/permissions/broker.py` the `PermissionBrokerService` engine (`passthrough` vs `service_principal` guard, Clearances KB Markdown/YAML parser, `uri_pattern` matching, encoded pre-filled Jira link builder, `WAITING_FOR_PERMISSION -> PAUSED -> REPLAYED` / `GRANTED` lifecycle management, and `PermissionBrokerDeniedError` / `ConfusedDeputyBlockedError` exceptions), expose the FastAPI routes `/api/v1/permissions/broker/*`, regenerate `packages/api-client` with `0-diff`, and deliver in `@orcia/ui` (`packages/ui`) and `apps/web` the `PermissionBrokerCard` component (`UX-DR11`) integrated into `AssistantDock` with automatic opening on `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` (`fr`/`en` `i18n`).

## Boundaries & Constraints

**Always:**
- Use `.venv/bin/` exclusively for Python and maintain `0` `fastapi`, `sqlalchemy`, `dramatiq`, `redis`, or `litellm` imports in `packages/orcia-core/domain`, `ports`, `permissions`, and `catalog`.
- Create the incremental migration `infra/migrations/versions/0004_story_1_4_permission_broker_and_step_denials.py` (`down_revision = "0003_story_1_3"`) in raw SQL with `UUIDv7` keys and test `upgrade -> downgrade -> upgrade` on PostgreSQL 18 (`testcontainers`).
- Execute every external connector by default in `execution_identity: passthrough` and reject any `service_principal` execution attempt not explicitly approved by an administrator (`ConfusedDeputyBlockedError`, `HTTP 403 ERR_CONFUSED_DEPUTY_BLOCKED`).
- Intercept every access denial (`HTTP 401/403` or missing `EXECUTE` permission) in `PermissionBrokerService`, resolve the `uri_pattern` in the Clearances KB, generate the pre-filled Jira link encoded via `urllib.parse.quote`, and populate `permission_broker_hint` in the RFC 9457 envelope.
- Automatically open the Agent Assistant & Permission Broker Dock on the right (`dockCollapsed = false`) upon receiving or selecting a `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state and display the amber card (`#D97706`, `UX-DR11`).
- Preserve the strict isolation of `packages/ui` (`@orcia/ui` without `next/*`, `zustand`, `@orcia/api-client`, or hex colors outside `tokens.css`), `100%` parity of the `i18n` dictionary (`fr`/`en`), and each file under `280–300` lines with unit coverage $\ge 90\%$.

**Never:**
- Never modify Alembic revisions `0001`, `0002`, and `0003` or disable the *Append-Only* trigger.
- Never allow a `READ_ONLY_OBSERVER` (`OBSERVER` / `BU_DIRECTOR`) to import a KB policy or mutate a Permission Broker ticket (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
- Never interpolate unencoded raw user parameters into the Jira access request URL (`request_url_template`).

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| `passthrough` vs `service_principal` Execution (`AD-6`, `FR-22`) | Connector call (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`, `mcp://`) with `execution_identity="passthrough"` (default) or `"service_principal"` | In `passthrough` with valid right: execution authorized (`status="GRANTED"`). In `service_principal`: authorized only if the policy/connector has `service_principal_allowed=True` and non-empty `approved_by_admin_id` | Unapproved `service_principal` -> `ConfusedDeputyBlockedError` (`HTTP 403 ERR_CONFUSED_DEPUTY_BLOCKED`) |
| `401/403` Interception by `PermissionBrokerService` & YAML/Markdown KB (`FR-22`) | Access denied (`simulated_upstream_status` `401`/`403` or missing `EXECUTE` permission or missing external role) on a URI (e.g., `git://github.enterprise/payments/checkout-core.git`, `confluence://PAY/Architecture-PCI@v4`, `jira://SECOPS/SEC-108`) | `fnmatch`/prefix lookup of the most specific `uri_pattern` in the Clearances KB, creation of a `WAITING_FOR_PERMISSION` ticket (`step_state="PERMISSION_DENIED_STEP"`), generation of the pre-filled Jira link, and enrichment of `permission_broker_hint` in the RFC 9457 envelope | If `raise_on_denied=True` -> raises `PermissionBrokerDeniedError` (`HTTP 403 ERR_PERMISSION_BROKER_INTERCEPTED` with `permission_broker_hint`); if `raise_on_denied=False` -> returns the `PermissionCheckResponseSchema` object with the created ticket |
| Import of a Clearances KB Markdown Sheet with YAML Frontmatter | Markdown document starting with `---\nuri_pattern: ...\nrequired_role: ...\napprover_team: ...\nrequest_url_template: ...\nsla_hours: 4\n---` + procedural body | Parses and validates the 5 mandatory keys (`uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours > 0`), stores the policy in the KB | Missing frontmatter, `sla_hours <= 0`, or non-`https://` `request_url_template` -> `ValidationDomainError` (`HTTP 422 ERR_VALIDATION_FAILED`); `READ_ONLY_OBSERVER` caller -> `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` |
| Automatic Opening of the Permission Broker Dock & *Replay Step N* (`UX-DR11`, `FR-22`) | Receiving/triggering `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` in the UI | The right Dock automatically expands (`data-collapsed="false"`), displays the amber `PermissionBrokerCard` (`#D97706`) with source, missing role, approver team, SLA, pre-filled Jira link, and *Pause* (`PAUSED`) / *Replay step* (`REPLAYED` / `GRANTED`) buttons | Action on non-existent `ticket_id` -> `HTTP 404 ERR_RESOURCE_NOT_FOUND`; action in `READ_ONLY_OBSERVER` mode -> `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` |

</frozen-after-approval>

## Code Map

- `infra/migrations/versions/0004_story_1_4_permission_broker_and_step_denials.py` — Incremental Alembic migration `0004` (`down_revision = "0003_story_1_3"`) creating `permission_broker_policies` and `permission_broker_tickets` (`UUIDv7`).
- `packages/orcia-core/src/orcia_core/bootstrap/permission_broker_seeds.py` & `packages/orcia-core/src/orcia_core/bootstrap/seeder.py` — Idempotent seeds for KB policies (`git://`, `confluence://`, `jira://`, `db://`, `nexus://`) and an initial `PERMISSION_DENIED_STEP` ticket.
- `infra/scripts/maintenance/03_backfill_permission_broker.py` — Idempotent maintenance script (`--dry-run` rollback by default, `--apply` commit).
- `packages/orcia-core/src/orcia_core/domain/exceptions.py` & `packages/orcia-core/src/orcia_core/domain/__init__.py` — Added `PermissionBrokerDeniedError` (`ERR_PERMISSION_BROKER_INTERCEPTED`, HTTP 403) and `ConfusedDeputyBlockedError` (`ERR_CONFUSED_DEPUTY_BLOCKED`, HTTP 403).
- `packages/orcia-core/src/orcia_core/permissions/broker.py` & `packages/orcia-core/src/orcia_core/permissions/__init__.py` — `PermissionBrokerPolicy`, `PermissionBrokerTicket`, `PermissionCheckOutcome`, `parse_permission_kb_markdown`, `PermissionBrokerService`, and `build_default_permission_broker_service`.
- `packages/orcia-core/src/orcia_core/schemas/permission_broker.py` & `packages/orcia-core/src/orcia_core/schemas/__init__.py` — Pydantic v2 schemas (`extra="forbid"`) for `/api/v1/permissions/broker/*`.
- `apps/api/src/orcia_api/routers/permission_broker.py` & `apps/api/src/orcia_api/main.py` — FastAPI router `/api/v1/permissions/broker/*`.
- `packages/api-client/` — OpenAPI 3.1 regeneration (`openapi.json`, `src/generated/schema.ts`, `src/index.ts`).
- `packages/ui/src/shell/PermissionBrokerCard.tsx`, `packages/ui/src/shell/AssistantDock.tsx`, `packages/ui/src/shell/AppShell.tsx`, `packages/ui/src/shell/types.ts` & `packages/ui/src/index.ts` — Pure `@orcia/ui` component `PermissionBrokerCard` (`UX-DR11`) and automatic opening of `AssistantDock`.
- `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/components/ModuleWorkspaceView.tsx`, `apps/web/src/components/workspaceFixtures.ts`, `apps/web/src/i18n/locales/fr.ts` & `apps/web/src/i18n/locales/en.ts` — UI integration in the Dock and in modules (Cockpit, Catalog, Gates & Clearances) with `fr`/`en` `i18n` parity.
- `tests/unit/test_permission_broker.py`, `tests/integration/test_real_containers.py` & `apps/web/e2e/shell.spec.ts` — 5-layer test suite (`AD-17`).

## Tasks & Acceptance

**Execution:**
- [x] `infra/migrations/versions/0004_story_1_4_permission_broker_and_step_denials.py` & `infra/scripts/maintenance/03_backfill_permission_broker.py` — Create revision `0004` (`permission_broker_policies`, `permission_broker_tickets`) and the idempotent backfill script (`--dry-run` / `--apply`).
- [x] `packages/orcia-core/src/orcia_core/permissions/broker.py` & `domain/exceptions.py` — Implement `PermissionBrokerService`, the Markdown/YAML parser (`uri_pattern`, `required_role`, `approver_team`, `request_url_template`, `sla_hours`), the `passthrough` vs `service_principal` guard, pre-filled Jira link generation, RFC 9457 envelope with `permission_broker_hint`, and `PAUSE` / `REPLAY` (`Replay Step N`) actions.
- [x] `apps/api/src/orcia_api/routers/permission_broker.py` & `packages/api-client/` — Expose `/api/v1/permissions/broker/state`, `/api/v1/permissions/broker/policies/import-markdown`, `/api/v1/permissions/broker/check-access`, and `/api/v1/permissions/broker/tickets/{ticket_id}/action`, then regenerate `packages/api-client` with `0-diff`.
- [x] `packages/ui/src/shell/PermissionBrokerCard.tsx`, `AssistantDock.tsx`, `AppShell.tsx` & `apps/web/` — Implement the amber `PermissionBrokerCard` (`UX-DR11`), automatic opening of the right Dock on `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state, simulator trigger in Cockpit/Catalog/Gates, and `fr`/`en` translations.
- [x] `tests/unit/test_permission_broker.py`, `tests/integration/test_real_containers.py`, `packages/ui/src/__tests__/shell.test.tsx` & `apps/web/e2e/shell.spec.ts` — Validate the 5 test layers with coverage $\ge 90\%$ on `packages/orcia-core`.

**Acceptance Criteria:**
- Given a connector configured with `execution_identity: passthrough` (or `service_principal` only if approved by an admin), when a step attempts to access a `git://` repository, a `confluence://` page, or a `jira://` project without the required role (`401/403`) or without `EXECUTE`, then `PermissionBrokerService` intercepts the exception, resolves the `uri_pattern` in the Markdown/YAML KB, and returns an RFC 9457 envelope enriched with `permission_broker_hint` (and blocks any unapproved `service_principal` with `HTTP 403 ERR_CONFUSED_DEPUTY_BLOCKED`).
- Given the receipt or selection of the `PERMISSION_DENIED_STEP` / `WAITING_FOR_PERMISSION` state in the web UI, when the user views the blocked step, then the **Agent Assistant & Permission Broker Dock** opens automatically on the right with an amber card (`#D97706`, `UX-DR11`) showing the exact source and missing role, approver team and SLA, pre-filled access request link in **Atlassian Jira**, and the *Pause / Replay step* button (`FR-22`).
- Given the 5-layer test suite (`AD-17`), when all checks are executed, then `pytest --cov=packages/orcia-core --cov-fail-under=90`, `testcontainers`, `Schemathesis`, `Vitest`, and `@playwright/test` pass 100%.

## Design Notes

- Clearances KB Markdown sheets support from Story 1.4 the optional metadata `human_anchor_author_id`, `human_anchor_signature`, and `freshness_ttl_days` in their YAML frontmatter so they can be directly reused by the Deterministic Gate `init-datasource` of Story 1.5.
- To guarantee `Schemathesis` compliance on `/api/v1/permissions/broker/*` routes, reject any control character or null byte in text inputs with `ValidationDomainError` (`HTTP 422`).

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
| 1 | `blind-hunter` | `broker.py` (527 lines) and `exceptions.py` (333 lines) exceed the 300-line per-file limit | `patch` | Split `broker.py` into `broker_models.py` (`< 260` lines) + `broker.py` (`< 270` lines) and compact `exceptions.py` under `295` lines |
| 2 | `blind-hunter` / `edge-case-hunter` | `import_policy_markdown` accepts `service_principal_allowed: true` and `approved_by_admin_id` in frontmatter without requiring `PLATFORM_ADMIN`, and does not enforce Pydantic bounds (`sla_hours <= 720`, `freshness_ttl_days <= 3650`, max lengths) or deduplication by `uri_pattern` | `patch` | Require `user.platform_role == "PLATFORM_ADMIN"` for `service_principal_allowed=True` (otherwise `ConfusedDeputyBlockedError`), bind `approved_by_admin_id=user.id`, validate all bounds in `parse_permission_kb_markdown`, and deduplicate `uri_pattern` in memory and SQL |
| 3 | `blind-hunter` / `edge-case-hunter` / `verification-gap` | `GET /api/v1/permissions/broker/state` and `list_tickets` do not filter by caller Workspace access; `check_or_intercept_access` and `apply_ticket_action` do not consistently verify `_enforce_mutation_allowed` on `target.workspace_id` or the `REPLAYED/GRANTED -> PAUSED` regression | `patch` | Apply `resolve_workspace_access` and `_enforce_mutation_allowed(user, target.workspace_id or workspace_id)` on `list_tickets`, `check_or_intercept_access`, and `apply_ticket_action`, support transition to `GRANTED`, and forbid `REPLAYED/GRANTED -> PAUSED` |
| 4 | `blind-hunter` | `resolve_matching_policy` falls back to a policy of the same scheme with a different path (`git://*/payments/*` for `git://.../hr/payroll.git`), and `check_or_intercept_access` ignores ACLs by `resource_uri`, the `PassthroughVaultCipher` vault, and role checks when `simulated_upstream_status=200` | `patch` | Match only via `fnmatchcase(target_uri, policy.uri_pattern)`, resolve Catalog ACLs by `resource_id` or `resource_uri`, verify the external role or a valid `PassthroughVaultCipher` secret even when `simulated_upstream_status == 200` |
| 5 | `blind-hunter` | `PermissionBrokerCard.tsx` does not render `procedureMarkdown`, `workspaceFixtures.ts` and `permission_broker_tickets` omit `procedure_markdown`, and the simulator panel is shown on all modules instead of `cockpit`, `catalog`, and `gates` | `patch` | Render `procedureMarkdown` in `PermissionBrokerCard.tsx`, add `procedure_markdown` to fixtures/seeds/migration `0004`, and restrict `permission-broker-simulator-panel` to `cockpit`, `catalog`, and `gates` modules |
| 6 | `verification-gap` / `edge-case-hunter` | `getPermissionBrokerState` in `packages/api-client/src/index.ts` does not accept `workspaceId`, `client.test.ts` only checks `toHaveBeenCalledTimes(20)`, and `test_permission_broker.py` does not test `simulated_upstream_status=None` with `granted_external_roles`, `id` preservation on upsert, or `workspace_id` filtering | `patch` | Add `workspaceId?: string` to `getPermissionBrokerState`, assert `toHaveBeenCalledWith(...)` in `client.test.ts`, and add the corresponding unit tests in `test_permission_broker.py` |

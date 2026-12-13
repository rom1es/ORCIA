# Story 7.1 — Signed Autonomy Contract (`autonomy_contracts`), Scoped Service-Principal Identity, Studio V2 Modal & `AUTONOMOUS_CONTRACT` Regime

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-1-contrat-d-autonomie-signé-identité-service-principal-scopée` (`Epic 7`)
- **Capability(ies)**: `CAP-201` (existing in `docs/product/capabilities.yaml`, transition from `planned` to `partial`) — classification: `feature`
- **Author / Context**: Implementation of the contract-based autonomous execution foundation (`FR-5`, `FR-22`, `FR-29`, `AD-3`, `AD-6`, `AD-18`, `AD-19`, `AD-21`, `NFR-SEC-4`) without `SECOPS` co-signature, under dual core guard and with Process Studio V2 (`/processes/studio/$workflowId`) integration.
- **Associated Commits**: *(implementation in progress — managed by coordinator)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- Repetitive, analytical (`UJ-11`), or documentation (`packs/orcia-docs/workflows/generate-and-attach-help`, classified `LOW_NON_CRITICAL`) processes do not yet have a persistent autonomy contract or an automatic issuance mechanism for a `SignedApprovalToken` scoped to an active `SERVICE_PRINCIPAL` account in `iam_accounts`.
- **Expected behavior**:
  - Any switch to the `AUTONOMOUS_CONTRACT` regime on a `LOW_NON_CRITICAL` or `STANDARD` workflow requires an active contract signed in `autonomy_contracts` by an authorized `TEAM_LEAD`, `BU_LEAD` (or `PLATFORM_ADMIN`) within the scope — **without `SECOPS` co-signature** (`AD-3`, `AD-6`, `AD-18`).
  - `HIGH_CRITICAL` workflows are formally rejected (`HTTP 422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`).
  - Dual core guard: (1) the selected `SERVICE_PRINCIPAL` must be `ACTIVE` and attached to the Workspace scope in `iam_accounts`, (2) the confinement invariant `allowed_write_actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)` must be satisfied (`HTTP 403 ERR_CONTRACT_PRIVILEGE_ESCALATION` otherwise).
  - Signing, revocation, and any autonomous escalation emit Outbox events (`AutonomousContractSigned`, `AutonomousContractRevoked`, `AutonomousEscalated`) to `domain_events_outbox` and the immutable `audit_ledger`.
  - During an autonomous Run (`AUTONOMOUS_CONTRACT`), if all deterministic Gates (including `validate_help_article`) and agentic Gates (`agentic_score >= 0.85`, `fact_verification >= 0.90`, `0` ontology conflicts, `0` `[STALE_WARNING]`) pass, the `PermissionBroker` issues an autonomous `SignedApprovalToken` scoped strictly to the authorized actions and closes the Run as `COMMITTED_AUTONOMOUS`; otherwise the Run suspends all writes and transitions to `PAUSED_AUTONOMOUS_ESCALATION`.
  - The Process Studio V2 UI (`/processes/studio/$workflowId`) integrates the `AutonomyContractModal` (`OrciaDialog`, zero raw hex, zero inline `<svg>`, zero technical jargon) directly into the split header of `WorkflowFiveBlocksCanvas.tsx` and deletes the orphaned `WorkflowTopGovernanceBar.tsx` component.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_impact` & `gitnexus_query`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `WorkflowFiveBlocksCanvas` (`apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx`, **785 lines**): `impactedCount: 692`, `risk: CRITICAL` (d=1: 491, d=2: 155, d=3: 46, 149 processes). Significantly exceeds the `300–400` line threshold -> upfront splitting into `< 350`-line subcomponents (`StudioWorkflowHeaderBar.tsx`, `StudioFiveBlocksGrid.tsx`).
  - `WorkflowTopGovernanceBar` (`packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx`): `impactedCount: 213`, `risk: CRITICAL` in the global graph, yet **0 real application consumers** in `apps/web` (`grep`: only exported in `packages/ui/src/index.ts` and tested in `packages/ui/src/__tests__/admin-and-studio-primitives.test.tsx`). Safe deletion after cleaning up the export and associated unit test.
  - `SignedApprovalToken` (`packages/orcia-connectors/src/orcia_connectors/protocol.py`): `impactedCount: 13`, `risk: MEDIUM` (9 direct imports in `orcia_connectors/adapters/*`, `bounded_workflow_v2.py`, `codegraph_tool_runner.py`). Adding `SignedApprovalToken.issue_autonomous(...)` as an additive classmethod maintains 100% compatibility for all 13 existing dependents.
  - `ConnectorInvoker` (`packages/orcia-core/src/orcia_core/permissions/connector_invoker.py`): `impactedCount: 9`, `risk: LOW` (2 direct imports: `litellm_adapter.py`, `orchestration/connector_invoker.py`).
  - `audit_finops` (`AuditLedgerOutboxSubscriber`, `AUDITABLE_EVENT_TYPES`, `map_domain_event_to_ledger_entry`): `AUDITABLE_EVENT_TYPES` does not yet list `AutonomousContractSigned`, `AutonomousContractRevoked`, or `AutonomousEscalated`. They must be added with business-friendly summaries and secret scrubbing (`scrub_sensitive_dict`).
- **Exploration & Key Codebase Findings**:
  - **Constraint `test_hexagonal_purity_permissions_package`** (`tests/unit/test_permissions_and_auth.py:L37`): `packages/orcia-core/src/orcia_core/permissions/**` forbids any import of `sqlalchemy`, `fastapi`, `dramatiq`, `redis`, `litellm`. Furthermore, `import-linter` Contract 2 forbids `orcia_core.permissions` (layer 4) from importing `audit_finops` (layer 2) or `orchestration` (layer 1), and Contract 4 forbids `orcia_core` from importing `orcia_connectors`.
    - *Architectural decision*: pure domain logic and ports (`AutonomyContract`, `SignAutonomyContractCommand`, `AutonomyContractRepositoryPort`, `AutonomyContractService`) live in `orcia_core.permissions.autonomy_contracts` (`0` SQL/SDK); the PostgreSQL 18 adapter (`sql_autonomy_contracts.py`) lives in `orcia_core.bootstrap._internal` (layer 1, alongside `sql_iam_accounts.py` and `sql_iam_grants.py`) and publishes to `domain_events_outbox` + optional `AuditLedgerSinkPort` bridge injected at the Composition Root.
  - **Constraint `test_core_domain_isolation.py`**: 0 SDLC domain keywords (`jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd`) in `workflows|packs|storage|kernel|orchestration|gates` of `orcia_core`. All core examples and tests use neutral names (`catalog_item`, `document_publish`, `help_article`).
  - **Actual Alembic `head`**: `20261117_0605` (`20261117_0605_epic6_review_adaptive_gate_policy_check.py`). Latest `workflow_runs.status` constraint: `20261116_0602` (`INITIALIZED`, `RUNNING`, `WAITING_FOR_HUMAN_ARBITRATION`, `WAITING_FOR_HUMAN_GATE`, `PAUSED_CIRCUIT_BREAKER`, `PAUSED_BUDGET_EXCEEDED`, `PAUSED_MAX_RETRIES`, `COMPLETED`, `FAILED`, `ROLLED_BACK`). Latest `domain_events_outbox.event_type` constraint: `20261116_0601` (19 types including `StepCompleted` ... `ConnectorCircuitTripped`).
- **Refactoring & Technical Debt Opportunities**:
  - **Duplicate detected (`bounded_workflow_v2.py`)**: `packages/orcia-connectors/src/orcia_connectors/bounded_workflow_v2.py` and `apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py` are strictly identical (empty `diff`). `AUTONOMOUS_CONTRACT` execution logic will be factored into `packages/orcia-connectors/src/orcia_connectors/autonomous_runner.py` and cleanly re-exported to prevent drift.
  - **Splitting `WorkflowFiveBlocksCanvas.tsx` (`785` L)**: immediate extraction of `StudioWorkflowHeaderBar.tsx` and `StudioFiveBlocksGrid.tsx` (`< 350` L each) prior to adding the "Autonomy Contract" button and modal.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- **`infra/migrations/versions/20261117_0701_story_7_1_autonomy_contracts_and_run_statuses.py`** (`down_revision = "20261117_0605"`, reversible raw SQL):
  1. Creation of `autonomy_contracts` table (`id` UUID PK, `workspace_id`, `workflow_id`, `workflow_version`, `workflow_sha256`, `criticality` CHECK `('LOW_NON_CRITICAL', 'STANDARD')`, `service_principal_id` FK `iam_accounts(id) ON DELETE RESTRICT`, `allowed_read_sources_jsonb`, `allowed_write_actions_jsonb`, `max_cost_per_run_usd > 0`, `tie_break_policy`, `post_hoc_sampling_rate` `0.10..0.20`, `status` `('ACTIVE', 'REVOKED', 'SUPERSEDED')`, `signed_by_user_id`, `signed_by_role` `('TEAM_LEAD', 'BU_LEAD', 'PLATFORM_ADMIN')`, `signature_sha256`, `signed_at`, `revoked_at`, `revoked_by_user_id`), partial unique index `uq_autonomy_contracts_active_wf ON (workspace_id, workflow_id) WHERE status = 'ACTIVE'`, and index `idx_autonomy_contracts_sp ON (service_principal_id)`.
  2. Expansion of `workflow_runs.status` `CHECK` preserving the 10 existing statuses and adding `'PAUSED_AUTONOMOUS_ESCALATION'` and `'COMMITTED_AUTONOMOUS'`.
  3. Expansion of `domain_events_outbox.event_type` `CHECK` preserving the 19 existing types and adding `'AutonomousContractSigned'`, `'AutonomousContractRevoked'`, and `'AutonomousEscalated'`.
- **`infra/scripts/maintenance/09_reset_db_first_boot.py`**: addition of `"autonomy_contracts"` before `"iam_accounts"` in `ORDERED_MUTABLE_TABLES_TO_CLEAR`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- **`packages/orcia-core/src/orcia_core/kernel/_governance_events.py` & `kernel/events.py`**: immutable events `AutonomousContractSigned`, `AutonomousContractRevoked`, `AutonomousEscalated`.
- **`packages/orcia-core/src/orcia_core/permissions/errors.py` & `_error_catalog.py`**: errors `CriticalWorkflowRequiresHumanGateError` (422), `AutonomyContractNotFoundError` (404), `ServicePrincipalInvalidForContractError` (422), `ContractPrivilegeEscalationError` (403), `AutonomyContractSignForbiddenError` (403) with FR/EN copy.
- **`packages/orcia-core/src/orcia_core/permissions/autonomy_contracts.py` (`< 280` L)**: entities `AutonomyContract`, `SignAutonomyContractCommand`, `AutonomyContractRepositoryPort`, and `AutonomyContractService` enforcing single signature (`TEAM_LEAD` | `BU_LEAD` | `PLATFORM_ADMIN`, `OBSERVER` 403 rejection), `HIGH_CRITICAL` rejection (422), active scoped `SERVICE_PRINCIPAL` validation, and the invariant `allowed_write_actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)` (403).
- **`packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_autonomy_contracts.py` (`< 300` L)**: PostgreSQL 18 adapter (`SqlAutonomyContractRepository`) + transactional Outbox write (`domain_events_outbox`) + optional relay to `AuditLedgerSinkPort`.
- **`packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py`**: support for the 3 new events in `AUDITABLE_EVENT_TYPES` and `_build_event_summary`.
- **`packages/orcia-connectors/src/orcia_connectors/protocol.py` & `autonomous_runner.py` & `bounded_workflow_v2.py`**:
  - `SignedApprovalToken.issue_autonomous(...)` with `preview_id = f"autonomous:{contract_id}:{run_id}:{action_key}"` and `approver_user_id = f"sp:{service_principal_id}"`, validated by `verify_signed_approval_token(...)`.
  - `AUTONOMOUS_CONTRACT` execution verifying an `ACTIVE` unrevoked contract at every step boundary, `criticality != HIGH_CRITICAL`, deterministic Gates (`PASS`, including `validate_help_article`) and agentic Gates (`agentic_score >= 0.85`, `fact_verification >= 0.90`, `0` ontology conflicts, `0` `[STALE_WARNING]`), execution via `ConnectorInvoker` (`execute`, `SecretRef` via `SecretProviderPort`) -> `COMMITTED_AUTONOMOUS` or `PAUSED_AUTONOMOUS_ESCALATION` + `AutonomousEscalated` suspension.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **`apps/api/src/orcia_api/schemas/autonomy_contracts.py`**: Pydantic v2 Request/Response models registered in `SCHEMA_DOMAIN_MODULES` of `scripts/export_openapi.py`.
- **`apps/api/src/orcia_api/routers/autonomy_contracts.py` (`< 280` L)**:
  - `GET /api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/autonomy-contract`
  - `POST /api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/autonomy-contract` (`201`)
  - `POST /api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/autonomy-contract/revoke` (`200`)
  - `POST /api/v1/workspaces/{workspace_id}/workflows/{workflow_id}/runs/autonomous` (`201`)
- **`apps/api/src/orcia_api/dependencies/`**, **`errors/registry.py`**, **`main.py`**: Composition Root wiring (`get_autonomy_contract_service`), registration of the 5 new RFC 9457 errors, and router inclusion.
- OpenAPI 3.1 and `@orcia/api-client` regeneration (`export_openapi.py` + `--check`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- Splitting of `WorkflowFiveBlocksCanvas.tsx` into `StudioWorkflowHeaderBar.tsx` and `StudioFiveBlocksGrid.tsx` (`< 350` L).
- Deletion of `packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx`, its export in `packages/ui/src/index.ts`, and cleanup of the associated unit test.
- Creation of `packages/ui/src/primitives/AutonomyContractModal.tsx` (`< 320` L) based on `OrciaDialog`: closed selector of active Workspace service accounts, selection of authorized read sources and write actions, budget cap (anti-LastPass attributes), business-phrased tie-break policy on ambiguity, `<ContextualInfoTriggerButton />` (`ⓘ`), `<OrciaIcon />`, `0` `#hex`, `0` technical jargon.
- Vertical wiring in `WorkflowFiveBlocksCanvas.tsx` / `StudioWorkflowHeaderBar.tsx` via `@orcia/api-client` (`GET` on mount, `POST` signing/revocation), translations in `apps/web/src/i18n/locales/{fr,en}.ts`, and update of `zero-dead-buttons-and-silent-catches-audit.test.tsx`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`tests/unit/test_story_7_1_autonomy_contracts.py`)**: `pytest` + `hypothesis` on `Actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)`, `422` `HIGH_CRITICAL` rejection, single signature without `SECOPS`, `SignedApprovalToken.issue_autonomous`, `COMMITTED_AUTONOMOUS` vs `PAUSED_AUTONOMOUS_ESCALATION` execution (including `generate-and-attach-help` / `validate_help_article`), green `test_core_domain_isolation.py`.
- **Layer 1b (`apps/web/src/__tests__/story-7-1-studio-autonomy-contract-modal-and-f5.test.tsx`)**: opening modal in Studio V2, signing, revoking, `F5` survival (`unmount()` -> `render()`), passing `zero-dead-buttons-and-silent-catches-audit.test.tsx` and `design-system-look-and-feel-isolation.test.tsx`.
- **Layer 2 (`tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py`)**: Alembic migration `20261117_0701` (`upgrade` + `downgrade` + `upgrade`), `AsyncClient(app)` `HTTP ➔ PostgreSQL 18` + direct `SELECT` (`autonomy_contracts`, `workflow_runs`, `domain_events_outbox`, `audit_ledger`), and `09_reset_db_first_boot.py` test.
- **Layer 3 & Security (`tests/security/test_story_7_1_contract_confinement_and_secrets.py`)**: `403 READ_ONLY_OBSERVER` rejection, `403` privilege escalation rejection, `0` plaintext secrets, `export_openapi.py --check`, `lint-imports`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Size | Concise Description |
| :--- | :--- | :--- | :--- |
| `infra/migrations/versions/20261117_0701_story_7_1_autonomy_contracts_and_run_statuses.py` | Creation | 250 L | Reversible Alembic migration (`down_revision = "20261117_0605"`): `autonomy_contracts` table (`ACTIVE`/`REVOKED`/`SUPERSEDED`, active partial unique index `(workspace_id, workflow_id)`), `CHECK` expansion on `workflow_runs.status` (`PAUSED_AUTONOMOUS_ESCALATION`, `COMMITTED_AUTONOMOUS`) & `domain_events_outbox.event_type` (`AutonomousContractSigned`, `AutonomousContractRevoked`, `AutonomousEscalated`). |
| `infra/scripts/maintenance/09_reset_db_first_boot.py` | Modification | 279 L | Addition of `"autonomy_contracts"` before `"iam_accounts"` in `ORDERED_MUTABLE_TABLES_TO_CLEAR`. |
| `packages/orcia-core/src/orcia_core/kernel/_governance_events.py`, `events.py`, `__init__.py` & `errors.py` | Modification | 329 / 374 L | Events `AutonomousContractSigned`, `AutonomousContractRevoked`, `AutonomousEscalated`, and `CriticalWorkflowRequiresHumanGateError` (`422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE`) deduplicated from `orchestration/errors.py`. |
| `packages/orcia-core/src/orcia_core/audit_finops/outbox_subscriber.py` | Modification | 221 L | Support for the 3 autonomous events in `AUDITABLE_EVENT_TYPES` and `_build_event_summary`. |
| `packages/orcia-core/src/orcia_core/permissions/_autonomy_confinement.py`, `autonomy_contracts.py`, `_error_catalog.py`, `errors.py`, `__init__.py` | Creation / Modification | 193 / 377 / 315 L | Pure hexagonal domain without SQL/SDK (`AutonomyContract`, `SignAutonomyContractCommand`, `AutonomyContractRepositoryPort`, `AutonomyContractService`), single signature (`TEAM_LEAD`\|`BU_LEAD`\|`PLATFORM_ADMIN`, zero `SECOPS`), dual core guard (active scoped `SERVICE_PRINCIPAL` + `Actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)`), bilingual RFC 9457 errors. |
| `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_autonomy_contracts.py` & `bootstrap/__init__.py` | Creation / Modification | 367 L | PostgreSQL 18 adapter (`SqlAutonomyContractRepository`) + transactional Outbox persistence + `audit_ledger` + `persist_autonomous_run_outcome_on_postgres18`. |
| `packages/orcia-core/src/orcia_core/orchestration/help_generator_and_validator.py` | Modification | — | Registration of `"AutonomyContractModal"` in `KNOWN_ORCIA_UI_COMPONENTS`. |
| `packages/orcia-connectors/src/orcia_connectors/protocol.py`, `autonomous_runner.py`, `__init__.py` & `apps/worker/src/orcia_worker/workflows/bounded_workflow_v2.py` | Creation / Modification / Refactoring | 204 / 325 L | Addition of `SignedApprovalToken.issue_autonomous(...)`, `execute_autonomous_contract_run` runner (`COMMITTED_AUTONOMOUS` vs `PAUSED_AUTONOMOUS_ESCALATION`, revocation re-check at each step, `validate_help_article` support), and deduplication of the `bounded_workflow_v2.py` worker mirror. |
| `apps/api/src/orcia_api/schemas/autonomy_contracts.py`, `routers/autonomy_contracts.py`, `dependencies/*`, `errors/registry.py`, `main.py` & `scripts/export_openapi.py` | Creation / Modification | 137 / 380 L | Endpoints `/api/v1/workspaces/{workspace_id}/workflows/{workflow_id:path}/autonomy-contract` (`GET`/`POST`/`/revoke`) and `/runs/autonomous` (`POST`), Composition Root, RFC 9457 registry, `0-diff` OpenAPI shard `autonomy_contracts`. |
| `packages/api-client/src/domains/autonomyContracts.ts`, `index.ts`, `generated/autonomy_contracts.ts` | Creation / Modification | 81 L | Typed `@orcia/api-client` client generated from OpenAPI 3.1 (`0-diff`). |
| `packages/ui/src/primitives/AutonomyContractModal.tsx`, `index.ts`, `admin-and-studio-primitives.test.tsx` *(deletion of `WorkflowTopGovernanceBar.tsx`)* | Creation / Deletion | 351 L | `AutonomyContractModal` (`OrciaDialog`, `<OrciaIcon />`, `<ContextualInfoTriggerButton />`, anti-LastPass attributes, `0` `#hex`, `0` technical jargon) and complete removal of orphaned `WorkflowTopGovernanceBar`. |
| `apps/web/src/features/processes/studio/` (`WorkflowFiveBlocksCanvas.tsx`, `useWorkflowAutonomyContract.ts`, `StudioWorkflowHeaderBar.tsx`, `StudioFiveBlocksGrid.tsx`, `StudioWhatIfPanel.tsx`), `i18n/locales/autonomy_contract_labels.ts`, `_contextualHelpSections.ts` | Creation / Refactoring | 322 / 137 / 185 / 386 / 115 L | Modular split of `WorkflowFiveBlocksCanvas.tsx` (`785 -> 322 L`), `useWorkflowAutonomyContract.ts` hook, vertical `@orcia/api-client` wiring, FR/EN dictionaries, and `autonomy-contract` contextual help. |
| `tests/unit/test_story_7_1_autonomy_contracts.py`, `tests/security/test_story_7_1_contract_confinement_and_secrets.py`, `tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py`, `apps/web/src/__tests__/story-7-1-studio-autonomy-contract-modal-and-f5.test.tsx` & `zero-dead-buttons-and-silent-catches-audit.test.tsx` | Creation / Modification | 994 / 118 / 304 / 131 L | Full coverage of `AD-17` layers (unit + `hypothesis`, confinement/secrets/observer security, `testcontainers` PG18 `HTTP -> SQL`, Vitest + `F5` `unmount -> render` survival + zero dead buttons audit). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**:
  - **96.58%** across the 4 Story 7.1 modules (`autonomy_contracts.py` **99%**, `_autonomy_confinement.py` **99%**, `autonomous_runner.py` **96%**, `sql_autonomy_contracts.py` **89%** — `9 passed in 46.97s`, threshold $\ge 90\%$).
  - **93.39%** across the entire `orcia_core.permissions` domain (`pytest tests/unit tests/contract tests/conformance tests/security --cov=orcia_core.permissions --cov-fail-under=90`: `646 passed`; note: `1` pre-existing non-deterministic `HealthCheck.too_slow` failure on `st.emails()` in `tests/unit/test_permission_broker.py` out of scope, passing in targeted run `11 passed in 29.96s`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `All checks passed!`, `966 files already formatted`.
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 424 source files`.
  - `.venv/bin/lint-imports`: `Contracts: 5 kept, 0 broken` (`AD-19 Contracts 1..5`).
  - `.venv/bin/python scripts/export_openapi.py --check`: `0-diff` verified.
  - `pnpm site:sync && pnpm site:check`: `61/61` live capabilities with tests, synchronized manifest (`150` reports, `26` routes, `119` UI primitives).
  - `npx gitnexus@latest analyze --index-only && npx gitnexus@latest detect-changes --scope all --repo .`: `29,602 nodes | 50,888 edges | 475 clusters | 1319 flows`, `Changes: 37 files, 72 symbols | Affected processes: 30 | Risk level: critical`.

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a (Python Unit Tests & `hypothesis`)**: `tests/unit/test_story_7_1_autonomy_contracts.py` (confinement `Actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)`, `HIGH_CRITICAL` rejection, single signature without `SECOPS`, `SignedApprovalToken.issue_autonomous`, escalations, and `COMMITTED_AUTONOMOUS` vs `PAUSED_AUTONOMOUS_ESCALATION` execution, green `test_core_domain_isolation.py`).
- **Layer 1b (Frontend `Turborepo` / `Vitest`)**: `pnpm turbo run lint typecheck test` (`9/9 tasks successful`: `@orcia/api-client` 2 files / 13 tests, `@orcia/ui` 25 files, `@orcia/web` 30 files / 129 tests including `story-7-1-studio-autonomy-contract-modal-and-f5.test.tsx` with `F5` `unmount()` $\rightarrow$ `render()` survival, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, and `design-system-look-and-feel-isolation.test.tsx`).
- **Layer 2 (`testcontainers` Integration PostgreSQL 18)**: `.venv/bin/pytest tests/integration/api/test_story_7_1_autonomy_contracts_postgres18.py` (`1 passed in 20.42s`) validating Alembic `20261117_0701` (`upgrade head`, `downgrade -1`, `upgrade head`), `HTTP -> SQL` insertion into `autonomy_contracts`, `workflow_runs`, `domain_events_outbox`, and `audit_ledger`, revocation, and `09_reset_db_first_boot.py`.
- **Layer 3 (OpenAPI `0-diff` Contract)**: regeneration via `scripts/export_openapi.py` + `--check` verification (`exit 0`).
- **Security Layer**: `tests/security/test_story_7_1_contract_confinement_and_secrets.py` (`403 READ_ONLY_OBSERVER` rejection, `403` privilege escalation rejection, `0` secret leaks in tokens/Outbox/audit).

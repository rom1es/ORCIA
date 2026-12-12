# 2026-11-17 — Epic 7 Scoping & Rebaselining (Removal of `Story 7.3` Coding Agent & Creation of `ACTION_ITEM AIOPS-INCIDENT-LOOP-01`)

> **File Naming Convention (Mandatory — created BEFORE any documentation or application change)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-17-epic-7-rebasage-sans-agent-codeur-et-action-item-incident-tech-lead-report.md`

- **Date**: 2026-11-17
- **Story / Sprint Key**: `2026-11-17-epic-7-rebasage-sans-agent-codeur-et-action-item-incident` (`Epic 7 Scoping & Rebaselining` / `Amendment AD-3, AD-6 & AD-18` / `ACTION_ITEM AIOPS-INCIDENT-LOOP-01`)
- **Capability(ies)**: `CAP-201`, `CAP-202` (`status: planned` in `docs/product/capabilities.yaml`) — classification: `doc`
- **Author / Context**: ORCIA Tech Lead & System Architect (`Winston`, `Sally`, `Karim`). Pre-implementation critical study for Epic 7 (`7.0a`–`7.4`, `FR-5`, `FR-19`, `FR-22`, `FR-24`, `FR-26`, `FR-27`, `FR-29`, `NFR-OBS-1`, `NFR-SEC-4`, `AD-3`, `AD-6`, `AD-18`, `AD-23`, `UX-DR17`). Resolution of the 6 architectural, SQL, and UX fractures identified between the initial October 2026 specifications and the actual post-Epics 6, 14, 15, 17, 18, and 19 codebase state, removal of `Story 7.3` (a "coding agent / Git write / TDD Sandbox / external CI-CD" vestige contrary to ORCIA's positioning), and opening of the structured ticket `AIOPS-INCIDENT-LOOP-01`.
- **Associated Commits**: `doc/epic-7-rebase-and-aiops-action-item`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Context**: Epic 7 (`CAP-201` contracted autonomy, idempotent triggers, post-hoc supervision + `CAP-202` 12-factor / OpenShift observability foundation `AD-23`) is the last functional Epic in `backlog` status, while Epics `1..6`, `8..12`, `14..15`, and `17..19` are `done`. A full audit of the actual codebase (`bmad-scout` + `gitnexus` `repo: "ORCIA"`) conducted on 2026-11-17 revealed **6 critical fractures** between Epic 7's historical text and ORCIA's current architecture:
  1. **Fracture #1 — Fundamental Inconsistency of `Story 7.3` (`UJ-12` coding agent / Git / TDD Sandbox / deployment)**:
     - `Story 7.3` postulated that ORCIA clones application repositories, writes and executes `Red -> Green` TDD tests in a Tier 2 container, pushes code, validates in staging, and deploys to production with automatic rollback.
     - However, **Epics 14 and 18** formally established that **ORCIA manages neither source code nor deployment of the applications represented in its Workspaces**: development remains external in the developer's IDE (`wf-08-dev-external-gate.yaml`), SDLC connectors in `packages/orcia-connectors` are in-memory simulations with no Git write or CI/CD connector, `codegraph-mcp` / `gitnexus-mcp` is strictly read-only (`PermissionError` on any write), and `ContainerSandboxRunner` (`packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py:L178-L187`) in practice spawns `sys.executable -I` locally (no Podman-in-Pod compatible with OpenShift `SCC restricted`).
     - **Decision**: Remove `Story 7.3` from Epic 7's active scope and create ticket `ACTION_ITEM AIOPS-INCIDENT-LOOP-01` in `sprint-status.yaml` to address a future **closed-loop Incident Governance flow without code edits or Git writes** (Read-only contextual diagnostics -> Intent Dossier + IDE MCP Packet `/api/v1/mcp` + real HTTP Jira ticket -> `DBOS.recv` pause until Jira webhook resolution or 1-click manual action in `/processes` -> `POST_ACTION_VERIFICATION` via `LogSinkQueryPort` -> Auto-close or Reopen/Escalate ticket).
  2. **Fracture #2 — SQL Deadlock on `human_anchor_signatures` & `SECOPS` Bottleneck (`Story 7.1`, `AD-3`, `AD-6`, `AD-18`)**:
     - Migration `0015_story_3_4_human_anchors_and_arbitration.py:L31-L65` enforces `run_id NOT NULL` and `step_execution_id NOT NULL` on `human_anchor_signatures`, making it impossible to sign an Autonomy Contract ahead of any `WorkflowRun`.
     - Furthermore, requiring a systematic `SECOPS` co-signature whenever a `SERVICE_PRINCIPAL` is used became redundant after `Story 17.3` (`20261111_1703`) and `IAM-ORG-DELEGATION-01`, where only `PLATFORM_ADMIN` and `SECOPS` provision and authorize Service Accounts in `iam_accounts` / `role_permission_grants`.
     - **Decision**: Create a dedicated **`autonomy_contracts`** table, replace `SECOPS` co-signature with a single `TEAM_LEAD` or `BU_LEAD` signature protected by a dual core guard (already active and Workspace-authorized `SERVICE_PRINCIPAL` in `iam_accounts` + confinement `Allowed actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)` + immutable `audit_ledger` trace), and amend `AD-3`, `AD-6`, and `AD-18` in `ARCHITECTURE-SPINE.md`.
  3. **Fracture #3 — Studio V1 vs Process Studio V2 Duality & Autonomous `SignedApprovalToken` (`Epics 14 & 15`)**:
     - `packages/orcia-kernel`, `orcia-pack-sdlc`, and `orcia-pack-builder` were deleted in Epic 15 in favor of declarative `packs/<domain>/` and `OrciaConnectorProtocol` (`SignedApprovalToken` required before `execute_write()`).
     - On the UI side, `WorkflowTopGovernanceBar.tsx` (inherited from Story 8.5, carrying the `Triggers` button) is orphaned dead code (`incoming: {}` in GitNexus); the active Studio is `WorkflowFiveBlocksCanvas.tsx` (`/processes/studio/$workflowId`), which lacks Contracts and Triggers UI.
     - **Decision**: Unify the **"Autonomy Contract"** and **"Triggers"** `OrciaDialog` modals inside `WorkflowFiveBlocksCanvas.tsx`, delete `WorkflowTopGovernanceBar.tsx` during `Story 7.1`/`7.2`, and allow `PermissionBroker` to automatically issue a `SignedApprovalToken` scoped to the valid contract when 100% of deterministic and agentic Gates pass.
  4. **Fracture #4 — Webhook Duplication Risk with Epic 18 & Help Triggering (`Story 7.2`)**:
     - `apps/api/src/orcia_api/routers/datasource_webhooks.py` (`Story 18.2`) already implements constant-time HMAC validation and SQL deduplication (`datasource_webhook_deliveries`).
     - `workflow_triggers.trigger_type` (`0010_story_3_1`) omits `OUTBOX_EVENT`, and `workflow_runs.status` omits `PAUSED_AUTONOMOUS_ESCALATION` and `COMMITTED_AUTONOMOUS`.
     - **Decision**: Share HMAC / replay-protection verification with `Story 18.2`, genuinely enable the `trigger-dispatcher` daemon in `apps/worker/src/orcia_worker/roles.py`, and make automatic help generation on publish (`generate-and-attach-help` via `OUTBOX_EVENT`) **strictly opt-in per Workspace/Process** (disabled on Day 0).
  5. **Fracture #5 — `7.0b` Scope (Loki vs OpenSearch) & OpenShift `7.0c` Target**:
     - **Decision**: `Story 7.0b` delivers `LogSinkQueryPort`, `ElasticsearchLogSinkAdapter` (OpenSearch/Elasticsearch under `testcontainers`), and OTel OTLP export, while `LokiLogSinkAdapter` remains P2 in `OBS-LOGSINK-LOKI-01`. `Story 7.0c` locks **Kustomize** format (`infra/k8s/base` + `overlays/openshift`), multi-role `Dockerfile` + non-root `Dockerfile.web` (`SCC restricted`, `readOnlyRootFilesystem: true`, `/ready`), `ClusterLogForwarder` contract, and `sandbox-runner` as an isolated HTTP/MCP sidecar/pod with no outbound network (zero nested containers).
  6. **Fracture #6 — UX Obsolescence & Anti-Jargon Rule (`Story 7.4` vs Epics 6, 9 & 17)**:
     - `/inbox` and `/settings?tab=workflows` no longer exist; `/finops` already has 4 tabs and `/activity` hosts `audit_ledger`. Terms `Kill-Switch`, `Rollback`, `Tie-Break`, `Service Principal`, `CIRCUIT_OPEN`, `SM-A1..A3` violate the anti-jargon rule in `GEMINI.md` / `DESIGN.md`.
     - **Decision**: Integrate `SM-A1..A3` into the existing **"Human Mastery & Quality"** tab of `/finops` (**0 new tabs**, hidden when `0` autonomous runs exist), display the Cyan/Cobalt `#0284C7` badge and escape hatches in `/processes`, the `Notifications` drawer, and `ShellContextualHelpColumn.tsx`, with 100% business-facing FR microcopy (*"Automatisé sous contrat"*, *"Arrêt d'urgence"*, *"Annuler et rétablir la version précédente"*, *"Compte de service"*, *"Contrôle qualité par échantillonnage"*). <!-- markdown-english-ignore -->

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`) & Codebase Inspection**:
  - `WorkflowTopGovernanceBar` (`packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx`): `incoming: {}` (orphan component to be deleted in `Story 7.1`).
  - `packages/orcia-core/src/orcia_core/observability/logging.py:L228-L248` (`configure_structlog`), `scripts/manage.py:L314-L375` (`.orcia-run/*.log` logs), `apps/web/package.json:L22` (unused `pino`), `apps/api/src/orcia_api/routers/health.py:L15-L31` (`GET /api/v1/health`).
  - `infra/migrations/versions/0010_story_3_1_workflow_runs_triggers_and_run_lock.py`, `0015_story_3_4_human_anchors_and_arbitration.py`, `20261116_0601_story_6_1_audit_ledger_append_only.py`, `20261116_0602_story_6_2_finops_budgets_baselines_and_pauses.py`.
  - `apps/worker/src/orcia_worker/roles.py:L17-L29` & `outbox_relay.py:L34-L240`.
  - `apps/api/src/orcia_api/routers/datasource_webhooks.py:L83-L219`, `pack_builder.py:L291-L391`, `apps/web/src/features/processes/studio/WorkflowFiveBlocksCanvas.tsx:L461-L781`, `apps/web/src/features/help/ShellContextualHelpColumn.tsx:L30`.
  - Immediate impact of this scoping pass: **0 executable code changes** (documentation, Spine, backlog, and capability registry only).
- **Refactoring & Technical Debt Resolution Opportunities**:
  - Sharing the constant-time HMAC and anti-replay foundation between `datasource_webhooks.py` (`Story 18.2`) and trigger webhooks (`Story 7.2`).
  - Scheduled deletion of `WorkflowTopGovernanceBar.tsx` (Story 8.5 UI debt) and `pino` (`Story 7.0a` / `OBS-FRONT-ERRORS-01`).
  - Reusing the "Human Mastery & Quality" tab (`/finops`, `Story 6.3`) for `SM-A1..A3` without adding a 5th tab.
- **Updated Technical Debt / Backlog Tickets**:
  - Removal of `7-3-boucle-fermée-d-auto-remédiation-uj-12-diagnostic-0-90-repro` from active `epic-7` scope.
  - Creation of **`AIOPS-INCIDENT-LOOP-01`** (`P2`, `status: open`, `epic: epic-7`) in `docs/implementation-artifacts/sprint-status.yaml`.

---

## 2. Implementation Plan (Rebaselined Epic 7 Roadmap & Immediate Documentation Updates)

### 2.1 Database Schema & Alembic Migrations (Future Stories `7.1` & `7.2`)
- **Story `7.1`**: New Alembic migration creating table `autonomy_contracts` (`UUIDv7`, `workspace_id`, `workflow_def_id`, `workflow_version_sha256`, `service_principal_id` FK `iam_accounts`, `allowed_actions_jsonb`, `allowed_sources_jsonb`, `max_cost_per_run_usd`, `tie_break_policy`, `signed_by_user_id`, `signed_at`, `revoked_at`) + partial index on active contracts + `workflow_runs.status` extension (`PAUSED_AUTONOMOUS_ESCALATION`, `COMMITTED_AUTONOMOUS`) + `domain_events_outbox.event_type` (`AutonomousContractSigned`, `AutonomousEscalated`).
- **Story `7.2`**: New Alembic migration adding `'OUTBOX_EVENT'` to the `CHECK` on `workflow_triggers.trigger_type`, linking `workflow_triggers.contract_id` to `autonomy_contracts(id)`, adding `auto_help_on_publish` opt-in (default `FALSE`), and Outbox events (`TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`).
- **Story `7.4`**: Addition of `post_hoc_audit_status` / `POST_HOC_AUDIT_SAMPLE` queue + events (`PostHocSampleSelected`, `KillSwitchActivated`, `AutonomousArtifactRolledBack`).

### 2.2 Hexagonal Business Core, Observability & Workers (`packages/orcia-core/`, `apps/worker/`)
- **Story `7.0a`**: Unification of 1-line JSON `structlog.stdlib.ProcessorFormatter` on `stdout`, ECS schema (nested `ctx`), `LOG_LEVEL`, secret masking (`NFR-SEC-4` canary secret), worker configuration, and `.orcia-run/*.log` rotation (50 MB max) in `scripts/manage.py`; removal of `pino`.
- **Story `7.0b`**: `LogSinkQueryPort` in `orcia_core`, `ElasticsearchLogSinkAdapter` + `LogSinkContractTestKit` under `testcontainers`, OpenTelemetry OTLP traces (`opentelemetry-sdk`, `opentelemetry-exporter-otlp`, `fastapi`/`sqlalchemy`/`httpx` instrumentations, 0 OTel Logs exporter), and Compose profiles (`logs-elastic`, `logs-loki`).
- **Story `7.0c`**: Multi-role Python `Dockerfile` + non-root `Dockerfile.web` (`SCC restricted`, `readOnlyRootFilesystem: true`, `/tmp` `tmpfs`), Kustomize manifests (`infra/k8s/base/` + `overlays/openshift/`), `ClusterLogForwarder` contract, and isolated `sandbox-runner` HTTP internal sidecar/pod with no outbound network (zero nested containers).
- **Story `7.1`**: `AutonomyContractService` domain service (`422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE` block, single `TEAM_LEAD`/`BU_LEAD` signature without `SECOPS`, `Actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)` guard, `audit_ledger` sealing), automatic `SignedApprovalToken` issuance by `PermissionBroker` under valid contract, and end-to-end `AUTONOMOUS_CONTRACT` execution in DBOS engine (`COMMITTED_AUTONOMOUS` / `PAUSED_AUTONOMOUS_ESCALATION`).
- **Story `7.2`**: `SqlWorkflowTriggerRepository`, real `trigger-dispatcher` daemon in `apps/worker/src/orcia_worker/roles.py` (`LogSinkQueryPort` polling with `error_fingerprint_sha256` and cooldown, `@DBOS.scheduled` for `CRON`, `OUTBOX_EVENT` relay, Redis lock `NX EX 86400` + `DBOS SetWorkflowID`), `Self-Trigger Guard` (`x-orcia-origin-run-id` / `service_principal`), and opt-in wiring of `generate-and-attach-help` (`packs/orcia-docs/`).
- **Story `7.4`**: `POST_HOC_AUDIT_SAMPLE` sampling (`10–20 %`), emergency stop at `@DBOS.step` boundary (`AD-21.5`), instant `@v(N-1)` restore + `< 10 ms` Redis invalidation for `HELP_ARTICLE` cards, `SM-A1..A3` metrics computed separately from `SM-C1/C2`.
- **Deferred Action Item (`AIOPS-INCIDENT-LOOP-01`)**: Real `httpx.AsyncClient` HTTP connectors for Jira and Confluence (no Git writes), declarative incident workflow (read-only diagnostics, intent dossier, `/api/v1/mcp` MCP packet, Jira ticket, `DBOS.recv` pause + Jira webhook wakeup or local-dev 1-click manual trigger, then `POST_ACTION_VERIFICATION` in `LogSinkQueryPort` with auto-close or reopen/escalation).

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- **Stories `7.0a/7.0c`**: Access filtering on `/api/v1/health` and new `/ready` probe (`< 100 ms`, no heavy SQL).
- **Story `7.1`**: `/api/v1/workflows/{id}/autonomy-contracts` endpoints (sign, read, revoke with `403` `READ_ONLY_OBSERVER` guard, `403` anti-escalation, `422` `HIGH_CRITICAL`), `0-diff` OpenAPI 3.1 regeneration.
- **Story `7.2`**: Trigger CRUD endpoints, shared HMAC inbound webhook (`/api/v1/webhooks/triggers/{trigger_id}`), `/api/v1/triggers/alerts` endpoint (`AD-23.5`), and `MANUAL_AUTONOMOUS` trigger.
- **Story `7.4`**: Emergency stop, `@v(N-1)` restore, post-hoc sample review endpoints, and `SM-A1..A3` aggregates on `/api/v1/finops/cognitive-impact` (or dedicated attached endpoint).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- **Stories `7.1` & `7.2`**: Addition of **"Autonomy Contract"** and **"Triggers"** `OrciaDialog` modals in the header of `WorkflowFiveBlocksCanvas.tsx` (`/processes/studio/$workflowId`) with explicit opt-in for automatic help on publish, and deletion of `WorkflowTopGovernanceBar.tsx`.
- **Story `7.4`**: `AutonomousExecutionBadge` component (`@orcia/ui`, Cyan/Cobalt `--color-cobalt` `#0284C7` / background `#F0F9FF` in `tokens.css`, never Violet `#6D28D9`), trigger-grouped `Notifications` drawer, emergency stop and restore actions in `/processes` and `ShellContextualHelpColumn.tsx`, `SM-A1..A3` metrics in the existing "Human Mastery & Quality" tab of `/finops` (hidden when empty), zero banned technical jargon.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Immediate Gates for This Documentation Scoping Pass**:
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` (`ok: true`, `0 findings`).
  - `pnpm site:sync` then `pnpm site:check` (`[site:check OK]` verifying manifest, 146 Tech Lead reports, `capabilities.yaml`, and `sprint-status.yaml`).
  - Zero application code lines modified (`packages/`, `apps/api/`, `apps/worker/`, `infra/migrations/` untouched).
- **Requirements Established for Future Stories `7.0a..7.4` (`AD-17`)**:
  - **Layer 1a (`tests/unit/`, `>= 90 %`)**: canary secret masking, `LogSinkContractTestKit`, `AutonomyContractService` confinement guard, `Self-Trigger Guard`, `Decimal` `SM-A1..A3`, static anti-pattern audits.
  - **Layer 1b (`Vitest`, without `isJsdom`)**: Studio V2 modals (`Contract`, `Triggers`), `AutonomousExecutionBadge`, `F5` reload survival (`unmount`/`render`), zero dead buttons or `.catch(() => undefined)`.
  - **Layer 2 (`testcontainers` PG18 + Redis + OpenSearch)**: vertical `HTTP ➔ PG18` integration for contracts, concurrent trigger idempotency (`UNIQUE` + Redis + DBOS), `ElasticsearchLogSinkAdapter`.
  - **Layer 3 (`OpenAPI 0-diff`, `Schemathesis`, `lint-imports`)**: `5 contracts kept, 0 broken`.
  - **Layer 4 (`tests/evals/` `DeterministicCassetteLLM`)**: `UJ-11` autonomous execution with `tie_break_policy` and `generate-and-attach-help`.
  - **Security Layer (`tests/security/`)**: `403 READ_ONLY_OBSERVER` block, `422` `HIGH_CRITICAL` rejection, `SERVICE_PRINCIPAL` anti-escalation, constant-time HMAC validation, zero plaintext secrets in logs/DBOS/Outbox/ledger.
  - **Layer 5 (`Playwright` Desktop + Mobile)**: contract/trigger creation in Studio V2, emergency stop and `@v(N-1)` restore in `/processes` and contextual help.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action (Created / Modified) | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-17-epic-7-rebasage-sans-agent-codeur-et-action-item-incident-tech-lead-report.md` | Created | Tech Lead scoping and rebaselining report for Epic 7 (fractures, `AD-3`/`AD-6`/`AD-18` amendments, `Story 7.3` removal, `AIOPS-INCIDENT-LOOP-01` creation). |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Modified | `AD-3`, `AD-6`, and `AD-18` amendments (`autonomy_contracts` table, single `TEAM_LEAD`/`BU_LEAD` signature without `SECOPS` co-signature, `SignedApprovalToken`, opt-in `OUTBOX_EVENT`, removal of code/TDD Sandbox/deployment scope in `AD-18`). |
| `docs/planning-artifacts/epics.md` | Modified | Full rebaselining of Epic 7 (`Stories 7.0a, 7.0b, 7.0c, 7.1, 7.2, 7.4`), removal of `Story 7.3` with pointer to `AIOPS-INCIDENT-LOOP-01`, alignment with Studio V2 / Kustomize / Direction C without jargon. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Removed `7-3-...` from active `epic-7` scope and added detailed `AIOPS-INCIDENT-LOOP-01` entry under `action_items:`. |
| `docs/product/capabilities.yaml` | Modified | Updated `CAP-201` (`epic-7 (7-1, 7-2, 7-4, backlog)` plus note excluding code/Git writes and deferring to `AIOPS-INCIDENT-LOOP-01`). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered the report in the official index. |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Regenerated (`pnpm site:sync`) | Synchronized the showcase manifest and standalone static site after verification. |

### 3.2 Quantitative Results, Metrics & Quality
- **Architecture Spine Gate (`lint_spine.py`)**: `ok: true`, `total_findings: 0` (mechanical verification of `ARCHITECTURE-SPINE.md`, 24 architecture decisions `AD-1` to `AD-24`, 44 pinned Stack components, 0 placeholders or sequence breaks).
- **Catalog & Showcase Gate (`pnpm site:sync` & `pnpm site:check`)**:
  - `techLeadReportsCount`: `146` (including this report);
  - `activeRoutesCount`: `26`, `uiPrimitivesCount`: `119`, `installedPacksCount`: `2`, `alembicMigrationsCount`: `45`;
  - `capabilitiesCount`: `62` (`60/60` `live` capabilities with at least one referenced test, `CAP-201` and `CAP-202` in `planned` status, `45` verified at `runtime`);
  - YAML check (`yaml.safe_load` on `sprint-status.yaml` and `capabilities.yaml`): `YAML_OK`.
- **Application Isolation Scope**: **0** code lines modified in `packages/`, `apps/api/`, `apps/worker/`, `infra/migrations/`, or `apps/web/src/` (excluding automatic regeneration of `apps/web/src/generated/orciaSiteManifest.ts` via `pnpm site:sync`).

### 3.3 Full Pyramid Validation & Test Procedure (`AD-17`)
- **Static Architecture & Documentation Validation**:
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: `{"ok": true, "spine": "ARCHITECTURE-SPINE.md", "total_findings": 0}`.
  - `.venv/bin/python -c "import yaml; yaml.safe_load(open('docs/implementation-artifacts/sprint-status.yaml')); yaml.safe_load(open('docs/product/capabilities.yaml')); print('YAML_OK')"`: `YAML_OK`.
  - `pnpm site:sync` then `pnpm site:check`: `[site:check OK] Manifest (146 reports, 26 routes, 119 UI primitives) is in sync.`
- **Layers 1 to 5 (`AD-17`)**: Not applicable to a documentation-only pass; 5-layer + Security requirements for future Stories `7.0a`, `7.0b`, `7.0c`, `7.1`, `7.2`, `7.4`, and `AIOPS-INCIDENT-LOOP-01` are recorded in Section 2.5 and in the `epics.md` acceptance criteria.

## Epic 7: Contract-Governed Autonomous Agents & Workflows, 12-Factor & OpenShift Observability Foundation, Idempotent Event Triggers & Post-Hoc Governance

Enable BU Directors, Team Leads (`TEAM_LEAD` / `BU_LEAD`), SRE/Platform Engineers, and SecOps Auditors (`Claire UJ-8/UJ-11`, `Marc UJ-5`, `Karim UJ-9`, `Sophie UJ-6`) to rely beforehand on the **unified `stdout` 12-factor observability foundation (Story 7.0a)**, the **configurable log sink (`LogSinkQueryPort` with priority Elasticsearch/OpenSearch adapter) and OTel OTLP traces (Story 7.0b, `AD-23`)**, and **non-root Kustomize container deployment compliance on OpenShift with `sandbox-runner` as an isolated sidecar without Podman-in-Pod (Story 7.0c)**, then sign **Autonomy Contracts** in `autonomy_contracts` from **Process Studio V2 (`/processes/studio/$workflowId`)** on eligible workflows (`LOW_NON_CRITICAL`, `STANDARD`, single `TEAM_LEAD`/`BU_LEAD` signature without `SECOPS` co-signature, Story 7.1), idempotently trigger **autonomous Workflow Runs** (`MANUAL_AUTONOMOUS`, signed **Webhooks** shared with `Story 18.2`, **Scheduled `CRON` Tasks**, **`OUTBOX_EVENT`** with `generate-and-attach-help` help generation as **explicit opt-in** disabled on Day 0, or **Log Sink Alerts `LOG_SINK_ALERT`** via `trigger-dispatcher`, Story 7.2), and supervise these executions via the Cyan/Cobalt badge (`UX-DR17`), the `Notifications` drawer, `/processes`, the right Help Column, post-hoc sampling, and the existing "Human Mastery & Quality" tab of `/finops` with 100% business-oriented French microcopy (Story 7.4). *(The closed-loop incident governance without code modification or Git write is deferred to `ACTION_ITEM AIOPS-INCIDENT-LOOP-01`.)*

### Story 7.0a: Unified 12-Factor Logging Foundation (JSON stdout), Secret Masking & Dynamic Log Level

As a Platform / SRE Engineer or Tech Lead (`Karim UJ-9`, `Yanis UJ-3`),
I want to unify 100% of application and server log emission (FastAPI, Uvicorn, Dramatiq, DBOS, SQLAlchemy, triggers, and admin scripts) onto `stdout` in single-line JSON format via structlog's `ProcessorFormatter`, make the log level configurable via the `LOG_LEVEL` environment variable, systematically mask secrets and tokens before emission (`NFR-SEC-4`), and clean up local log management (`.orcia-run/*.log`),
So that all ORCIA processes comply with the 12-Factor methodology, eliminate raw multi-line stacktraces on `stderr`, eliminate any risk of local disk saturation, and prepare native ingestion by container log collectors without secret leakage (`NFR-SEC-4`, `NFR-OBS-1`, `AD-12`, `AD-23`, Decisions D1, D2).

**Acceptance Criteria:**

**Given** `configure_logging(service: str, log_level: str | None = None)` centralized in `packages/orcia-core/src/orcia_core/observability/logging.py`
**When** a log is emitted by the API, worker, Dramatiq, DBOS, SQLAlchemy, or Uvicorn
**Then** the event is formatted via `structlog.stdlib.ProcessorFormatter` on `stdout` under the strict rule **1 line = 1 serialized JSON event**
**And** exceptions and stacktraces are serialized in the single JSON `exception` field with zero raw multi-line output on `stderr`
**And** JSON fields follow the normalized ECS-aligned schema (`timestamp` ISO-8601 UTC, `level`, `logger`, `message`, `service`, `env`, `version`, `trace_id`, `span_id`, `workspace_id`, `run_id`, `step_id`, `ctx`)
**And** the `LOG_LEVEL` environment variable (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`; default `INFO`) is dynamically honored across all processes (`apps/api`, `apps/worker`, `scripts/`)
**And** routine HTTP infrastructure probes (`/api/v1/health`, `/ready`) are filtered from access logs to prevent unnecessary saturation.

**Given** the presence of secrets, temporary passwords, JWT tokens, or PAT tokens in data structures
**When** a log is emitted
**Then** the structlog masking processor systematically replaces sensitive values with an anonymized mask, verified in CI by the canary secret test (`NFR-SEC-4`).

**Given** the local development environment (`scripts/manage.py`) and `apps/web/package.json`
**When** local processes are started
**Then** `.orcia-run/*.log` files enforce bounded automatic rotation (`RotatingFileHandler` max 50 MB) or redirect to `stdout`
**And** the unused `pino` dependency in `apps/web/package.json` is removed
**And** `lint-imports` passes with `0` violations and unit tests cover $\ge 90\%$ of the logging foundation (`AD-17`, `AD-23`).

### Story 7.0b: Configurable Log Sink (`LogSinkQueryPort`), Priority Elasticsearch / OpenSearch Adapter, OTel OTLP Traces & Compose Profiles

As a System Architect or SRE Engineer (`Winston`, `Karim`),
I want to abstract read access to the log sink behind the `LogSinkQueryPort` port, implement the priority production adapter `ElasticsearchLogSinkAdapter` (compatible with Elasticsearch and OpenSearch without proprietary APIs) validated by the shared `LogSinkContractTestKit` contract kit, export OpenTelemetry distributed traces via standard OTLP protocol to `OTEL_EXPORTER_OTLP_ENDPOINT`, and provide dev Docker Compose profiles (`logs-elastic`, `logs-loki`),
So that application code remains completely decoupled from the log sink, infrastructure switching is guaranteed by the 4 reversibility invariants without overloading CI (`LokiLogSinkAdapter` remaining deferred as P2 in `OBS-LOGSINK-LOKI-01`), and `Story 7.2` (`LOG_SINK_ALERT`) then `AIOPS-INCIDENT-LOOP-01` (`POST_ACTION_VERIFICATION`) have their query foundation ready (`FR-23`, `FR-24`, `FR-29`, `NFR-OBS-1`, `AD-12`, `AD-18`, `AD-23`, Decisions D3, D4, D6, D7, D9, D10).

**Acceptance Criteria:**

**Given** the abstract `LogSinkQueryPort` (`query_logs`, `count_errors`, `healthcheck`) in the hexagonal domain of `orcia-core`
**When** the priority adapter `ElasticsearchLogSinkAdapter` (`opensearch-py` / `elasticsearch-py`) is instantiated
**Then** it passes the reusable shared contract test kit `LogSinkContractTestKit` under `testcontainers` (OpenSearch/Elasticsearch) — a kit ready to validate `LokiLogSinkAdapter` later via `OBS-LOGSINK-LOKI-01`
**And** the active adapter is selected at the Composition Root (API `lifespan` / worker `on_startup`) via the `LOG_SINK_BACKEND=elasticsearch|loki|none` environment variable (default `none` if unconfigured).

**Given** OpenTelemetry instrumentation of the Python processes (`opentelemetry-sdk`, `opentelemetry-exporter-otlp`, `fastapi`, `sqlalchemy`, `httpx` instrumentations)
**When** requests and workflow steps execute
**Then** spans and traces are exported via standard OTLP protocol to `OTEL_EXPORTER_OTLP_ENDPOINT` (or cleanly disabled if `OTEL_TRACES_EXPORTER=none`)
**And** the current `trace_id` and `span_id` are deterministically injected into the structlog context of every emitted JSON log
**And** no OTel Logs exporter is instantiated in Python code (strict compliance with 12-factor JSON stdout emission).

**Given** the 4 reversibility invariants (`AD-23`)
**When** the architecture is audited
**Then** (1) logs are emitted solely on JSON stdout, (2) traces use standard OTLP, (3) `error_fingerprint_sha256`, deduplication, and masking live 100% in ORCIA code (zero alerting logic in the collector), and (4) sink reads pass exclusively through `LogSinkQueryPort`
**And** `infra/docker/docker-compose.yml` includes the optional `--profile logs-elastic` (OpenSearch/Elasticsearch + Grafana) and `--profile logs-loki` (Loki + Grafana) profiles
**And** `lint-imports` passes with `0` violations and unit and integration tests cover $\ge 90\%$ (`AD-17`, `AD-23`).

### Story 7.0c: OpenShift Deployment Compliance & Readiness (Non-Root Dockerfiles, Kustomize SCC Restricted, Read-Only FS, `/ready` Probe & `ClusterLogForwarder` Contract)

As a Platform / DevOps Engineer or SecOps (`Karim UJ-9`, `Sophie UJ-6`),
I want to deliver multi-role non-root Dockerfiles (Python `Dockerfile` + `Dockerfile.web`), **Kustomize** manifests (`infra/k8s/base/` and `infra/k8s/overlays/openshift/`) compliant with OpenShift SCC `restricted` (arbitrary non-root UID, `readOnlyRootFilesystem: true`, `tmpfs` `/tmp`), isolate `sandbox-runner` as an **internal HTTP/MCP sidecar/pod with zero outbound network (zero Podman-in-Pod / nested container)**, expose the `/ready` probe (`< 100 ms`), and formalize the integration contract with `ClusterLogForwarder` toward Elasticsearch/OpenSearch,
So that ORCIA containers are deployable on an enterprise OpenShift cluster with the highest hardening level, zero elevated privileges, zero persistent storage for technical logs, and zero dependency on privileged `user namespaces` (`FR-28`, `NFR-SEC-1`, `NFR-OBS-1`, `AD-9`, `AD-12`, `AD-19`, `AD-23`, Decision D8).

**Acceptance Criteria:**

**Given** the `Dockerfile`s (multi-role Python `Dockerfile` + static Vite `Dockerfile.web`) and Kustomize manifests (`infra/k8s/base/` + `infra/k8s/overlays/openshift/`)
**When** ORCIA containers (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`, `web`) run under OpenShift SCC `restricted`
**Then** the containers run successfully under an arbitrary non-root Linux UID (`securityContext.runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`)
**And** the root filesystem is mounted read-only (`readOnlyRootFilesystem: true`), with the only writable directories being in-memory `tmpfs` volumes mounted on `/tmp` (`sizeLimit: 64Mi` / `256Mi` for `sandbox-runner`)
**And** `sandbox-runner` operates in a dedicated internal HTTP/MCP sidecar/pod with no outbound network interface/egress (isolated `NetworkPolicy`, zero Podman-in-Pod or nested container)
**And** no log or state file is written to the pod's filesystem.

**Given** container health probes
**When** OpenShift queries `livenessProbe` (`GET /api/v1/health`) and `readinessProbe` (`GET /ready`)
**Then** both probes respond in `< 100 ms` without triggering heavy SQL queries or generating noisy access log entries.

**Given** the OpenShift Logging (`ClusterLogForwarder`) component deployed on the target cluster
**When** logs emitted on `stdout` by ORCIA pods are collected
**Then** the platform integration contract document (`OPS-OPENSHIFT-LOGGING-01`) specifies: (1) enabling `structuredTypeKey` for native parsing of ORCIA's JSON output, (2) creating the service account / API key restricted to read-only access on the ORCIA namespace's Elasticsearch index for `LogSinkQueryPort`, (3) the egress `NetworkPolicy` permitting outbound flows to enterprise Elasticsearch and OTel/Tempo collector, and (4) mandatory pre-emission secret masking inside the pod (`NFR-SEC-4`)
**And** rootless container validation tests, `/ready` probe checks, and Kustomize static validation pass (`AD-17`, `AD-23`).

### Story 7.1: Signed Autonomy Contract (`autonomy_contracts`), Scoped Service-Principal Identity, Studio V2 Modal & `AUTONOMOUS_CONTRACT` Regime

As a Team Lead or BU Director (`Marc UJ-5`, `Claire UJ-8`),
I want to declare and sign an Autonomy Contract on an eligible Workflow (`LOW_NON_CRITICAL` or `STANDARD`) directly from **Process Studio V2 (`/processes/studio/$workflowId`)**, attach an existing `service_principal` authorized on the Space in `iam_accounts`, and enable the `AUTONOMOUS_CONTRACT` regime,
So that repetitive, analytical (`UJ-11`), or documentary (`generate-and-attach-help` in `packs/orcia-docs/`, classified `LOW_NON_CRITICAL`) processes can run end to end without synchronous human intervention or `SECOPS` bureaucratic bottlenecks, while formally blocking unsupervised autonomy on `HIGH_CRITICAL` processes (`FR-5`, `FR-22`, `FR-29`, `AD-3`, `AD-6`, `AD-18`, `AD-19`, `Principle D.4`).

**Acceptance Criteria:**

**Given** the Alembic migration creating the dedicated **`autonomy_contracts`** table (`UUIDv7`, `workspace_id`, `workflow_def_id`, `workflow_version_sha256`, `service_principal_id` FK `iam_accounts`, `allowed_actions_jsonb`, `allowed_sources_jsonb`, `max_cost_per_run_usd`, `tie_break_policy`, `signed_by_user_id`, `signed_at`, `revoked_at`), extending `workflow_runs.status` (`PAUSED_AUTONOMOUS_ESCALATION`, `COMMITTED_AUTONOMOUS`) and Epic 7 Outbox events (`AutonomousContractSigned`, `AutonomousEscalated`), and a *Workflow* registered in Process Studio V2
**When** a user attempts to activate `execution_regime: AUTONOMOUS_CONTRACT` on a `HIGH_CRITICAL` workflow
**Then** the API rejects the request with `HTTP 422 ERR_CRITICAL_WORKFLOW_REQUIRES_HUMAN_GATE` (`AD-18`, `FR-29`)
**And** on a `LOW_NON_CRITICAL` workflow (such as `packs/orcia-docs/workflows/generate-and-attach-help`) or `STANDARD` workflow, activation requires a single signature in `autonomy_contracts` by a `TEAM_LEAD` or `BU_LEAD` of the scope (without `SECOPS` co-signature, `AD-6`, `AD-18`), under a dual automatic engine guard: (1) the `SERVICE_PRINCIPAL` must already be active and authorized on the Space in `iam_accounts` (provisioned by `PLATFORM_ADMIN`/`SECOPS`), and (2) the confinement invariant `Allowed actions ⊆ Rights(Signer) ∩ Rights(SERVICE_PRINCIPAL)` is verified (`HTTP 403` otherwise) and sealed in `audit_ledger`
**And** the **`OrciaDialog` "Autonomy Contract"** modal is integrated directly into the header of `WorkflowFiveBlocksCanvas.tsx` (`/processes/studio/$workflowId`) and the orphaned `WorkflowTopGovernanceBar.tsx` component is deleted.

**Given** a *Workflow Run* executing under `AUTONOMOUS_CONTRACT` (`UJ-11` or `generate-and-attach-help`)
**When** all *Deterministic Gates* (`PASS`, including `validate_help_article`) and *Agentic Gates* (`agentic_score >= 0.85`, `fact_verification >= 0.90`, `0` ontology conflicts, `0` `[STALE_WARNING]`) are passed
**Then** `PermissionBroker` automatically issues a `SignedApprovalToken` strictly scoped to actions authorized by the valid contract for `OrciaConnectorProtocol.execute_write()`, the Run finalizes its deliverable, and executes only the authorized actions with status `COMMITTED_AUTONOMOUS`
**And** if a Gate threshold is not met, the contract is revoked, or a conflict arises, the Run immediately suspends the write action and escalates to the owning team (`PAUSED_AUTONOMOUS_ESCALATION`) via `domain_events_outbox`
**And** the action passes through `ConnectorInvoker` (per-connector circuit breaker, `idempotency_key`), the `service_principal` is evaluated under verb `execute` (`AD-21`) with only `SecretRef`s resolved by `SecretProviderPort` (`NFR-SEC-4`)
**And** `lint-imports` passes with `0` violations and unit (`pytest` + `hypothesis`) and vertical `HTTP ➔ PostgreSQL 18` integration tests (`testcontainers` PG18 + Redis) cover $\ge 90\%$ of the module (`AD-17`, `AD-19`).

### Story 7.2: Idempotent Event Triggers (`WEBHOOK`, `LOG_SINK_ALERT`, `CRON`, `OUTBOX_EVENT`, `MANUAL_AUTONOMOUS`), Deduplication & Anti-Loop Protection (*Self-Trigger Guard*)

As a Platform / SRE Engineer or BU Director (`Karim UJ-9`, `Claire UJ-11`),
I want to register scheduled (`CRON`) or event-driven (`WEBHOOK` shared HMAC, `LOG_SINK_ALERT` querying `LogSinkQueryPort` delivered in `Story 7.0b`, or internal `OUTBOX_EVENT` for automatic help generation in **explicit opt-in** disabled on Day 0) autonomous triggers from the **"Triggers"** modal of Process Studio V2, executed by the real `trigger-dispatcher` daemon and equipped with a strict idempotency key (`DBOS SetWorkflowID`), a cooldown window, and an anti-self-triggering guard,
So that periodic analytical reports (`UJ-11`), opt-in help article updates (`Principle D.4`), and log error monitoring launch automatically without ever creating duplicates on retries, surprise Day-0 LLM costs, or infinite loop storms (`FR-24`, `FR-26`, `FR-29`, `AD-12`, `AD-18`, `AD-19`, `AD-23`).

**Acceptance Criteria:**

**Given** `Story 7.0b` delivered (`LogSinkQueryPort`, `AD-23`), the Alembic migration adding `'OUTBOX_EVENT'` to the `CHECK` of `workflow_triggers.trigger_type`, linking `workflow_triggers.contract_id` to `autonomy_contracts(id)`, and adding the opt-in flag `auto_help_on_publish DEFAULT FALSE` + Outbox events (`TriggerFired`, `SelfTriggerBlocked`, `TriggerCircuitOpened`), and the **`OrciaDialog` "Triggers"** modal in `WorkflowFiveBlocksCanvas.tsx` (`/processes/studio/$workflowId`)
**When** two identical events (same `X-Webhook-Delivery-Id`, same `error_fingerprint_sha256` within `cooldown_window_seconds`, same `@vX.Y.Z` version publication, or same `CRON` window) or a retry arrive simultaneously
**Then** the real `trigger-dispatcher` daemon (`apps/worker/src/orcia_worker/roles.py`, `AD-19`) and `SqlWorkflowTriggerRepository` orchestrate: for `LOG_SINK_ALERT`, periodic polling of `LogSinkQueryPort` (decision D5, `AD-23`, plus fallback webhook `/api/v1/triggers/alerts`) with pure-Python `error_fingerprint_sha256` computation; for `WEBHOOK`, constant-time HMAC validation and anti-replay **factored with the `Story 18.2` foundation** (`datasource_webhooks.py`); for `CRON`, `@DBOS.scheduled` scheduling; and for `OUTBOX_EVENT`, triggering `generate-and-attach-help` (`packs/orcia-docs/`) only if **explicit opt-in** is enabled on the Space or Process (disabled by default on Day 0)
**And** `DBOS SetWorkflowID("<trigger_id>:<idempotency_key>")`, the atomic Redis lock `SET lock:trigger:{trigger_id}:{idempotency_key} NX EX 86400`, and the PostgreSQL `UNIQUE (trigger_id, trigger_idempotency_key)` constraint guarantee that only a single `workflow_run` is created (`AD-18`).

**Given** a Webhook, Outbox, or log sink event whose sender is ORCIA's `service_principal` or which carries the `x-orcia-origin-run-id` marker
**When** the trigger receiver inspects the event
**Then** the **Self-Trigger Guard** ignores the event and publishes loop prevention to `domain_events_outbox` toward `audit_ledger`
**And** if the trigger exceeds `max_runs_per_hour`, `max_daily_cost_usd`, or `max_consecutive_failures` (default `3`), its status automatically transitions to `CIRCUIT_OPEN` with an SSE alert in `< 500 ms`
**And** connector errors are classified via the `orcia_kernel.errors` taxonomy: only transient errors are retried by `ConnectorInvoker`, while functional errors increment `max_consecutive_failures` without automatic retry
**And** `lint-imports` passes with `0` violations and `Vitest` (`F5` survival of the Studio V2 modal), unit, and concurrency integration tests (`testcontainers` PG18 + Redis) cover $\ge 90\%$ of the dispatcher and routers (`AD-17`, `AD-19`, `AD-23`).

> **Rebaselining Note (2026-11-17)**: The former `Story 7.3` ("coder agent / Git write / application TDD Sandbox / external CI-CD" track) was removed from ORCIA's active scope because ORCIA manages neither source code nor deployment of the applications represented in Spaces (cf. Epics 14 & 18). The closed-loop need on incidents detected in logs **without code modification or Git writes** is tracked in action item **`AIOPS-INCIDENT-LOOP-01`** of `docs/implementation-artifacts/sprint-status.yaml`.

### Story 7.4: Autonomous Run UX Supervision (`AutonomousExecutionBadge`, `UX-DR17`), Emergency Exits, Post-Hoc Sampling & `SM-A1..A3` Metrics

As a BU Director, Team Lead, or SecOps Auditor (`Claire UJ-8/UJ-11`, `Marc UJ-5`, `Sophie UJ-6`),
I want to visually distinguish any run or help article produced without a human (`AutonomousExecutionBadge` Cyan/Cobalt `#0284C7`), inspect these executions grouped by trigger in the `Notifications` drawer and on `/processes`, trigger in 1 click **Emergency Stop** and **Cancel / Restore Previous Version** (including inside `ShellContextualHelpColumn.tsx` for `HELP_ARTICLE` cards), audit a fraction of autonomous runs via post-hoc sampling, and track `SM-A1..A3` indicators in the existing **"Human Mastery & Quality"** tab of `/finops` with 100% business-oriented French microcopy,
So that opening up to autonomous workflows preserves the portal's cognitive clarity (Hick's Law, 0 new tab in `/finops`), audit transparency, and immediate human control with zero technical jargon in the UI (`FR-27`, `FR-29`, `AD-19`, `AD-21`, `AD-22`, `UX-DR17`, `Principle D.4`, `SM-C1`, `SM-C2`, `SM-A1`, `SM-A2`, `SM-A3`).

**Acceptance Criteria:**

**Given** a *Workflow Run* or *Artifact* (including a `HELP_ARTICLE` card displayed in the right contextual help column `ShellContextualHelpColumn.tsx`) produced under `AUTONOMOUS_CONTRACT`
**When** it is displayed in `/processes`, the `Notifications` drawer, or the right contextual help column
**Then** the **`AutonomousExecutionBadge` (`UX-DR17` in `@orcia/ui`)** component renders in Cyan/Cobalt using CSS tokens from `tokens.css` (`#0284C7` / background `#F0F9FF`, **never** in Violet `#6D28D9` reserved for `HumanLedAnchorCard`) with the business label *"Automated under contract"* and the trigger name, nominal runs are grouped by trigger inside a collapsed block in the `Notifications` drawer (only escalations, suspended triggers, and post-hoc quality control draws surface at priority), and the **"Emergency Stop"** (effective at the next `@DBOS.step` boundary, `AD-21.5`) and **"Cancel & restore previous version"** (instantly restoring `@v(N-1)` in `catalog_items` and invalidating the Redis cache in `< 10 ms` for help articles) actions are immediately accessible without any internal jargon (`Kill-Switch`, `Rollback`, `Service Principal`, `CIRCUIT_OPEN`, `SM-A1..A3` banned in UI copy).

**Given** the **`Costs & Activity` (`/finops`)** screen and its existing **"Human Mastery & Quality"** tab (`Story 6.3`)
**When** governance indicators are computed and displayed
**Then** no 5th tab is added to `/finops`, interactive indicators `SM-C1` and `SM-C2` remain strictly isolated on interactive runs and Human Gates without being skewed by autonomous runs, and the 3 autonomy indicators **`SM-A1` (Autonomous escalation rate)**, **`SM-A2` (Post-control cancellation / restoration rate, target $< 1\%$)**, and **`SM-A3` (Average cost & lead-time savings per automated execution)** are displayed in **"Human Mastery & Quality"** (cleanly hidden while `0` autonomous executions exist) with a visual alert if `SM-A2 >= 1%` and a review panel for randomly sampled runs (`10–20 %`)
**And** `lint-imports` passes with `0` violations, the zero-dead-buttons / zero-jargon audit passes, and unit (`pytest`, `Vitest` with `F5` survival), integration (`testcontainers` PG18), and E2E (`Playwright` Desktop + Mobile) tests cover $\ge 90\%$ of `UX-DR17`, emergency stop, `@v(N-1)` restoration, and `SM-A1..A3` metrics (`AD-17`, `AD-19`, `AD-22`).

# 2026-11-15 — Architecture Decision: Unified 12-Factor Logging & Configurable Log Sink (AD-23)

> **File Naming Convention (Mandatory — created BEFORE any documentation/specification changes)**:
> `docs/implementation-artifacts/tech-lead-reports/2026-11-15-adr-journalisation-puits-de-logs-tech-lead-report.md`

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-adr-journalisation-puits-de-logs` (`ADR AD-23` / Observability Prerequisite for Epic 7 & OpenShift Target Deployment)
- **Capability(ies)**: `CAP-202` (created, `status: planned`) linked to `CAP-201` (Epic 7) and `CAP-200` (Epic 6) — classification: `doc`
- **Author / Context**: Winston (System Architect) & ORCIA Tech Lead. Formalization of architecture decision AD-23 covering unified 12-factor logging on `stdout`, decoupling of the configurable log sink (`LogSinkQueryPort`), OpenTelemetry distributed traces (OTLP standard), the 4 strict reversibility invariants, and compliance for non-root container deployment on OpenShift (OpenShift Logging / `ClusterLogForwarder`). Preparation of the split into Stories 7.0a, 7.0b, and 7.0c to unblock Stories 7.2 and 7.3.
- **Associated Commits**: `doc/adr-23-logging-and-log-sink`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Context**: In the context of orchestrating complex processes and autonomous self-remediation planned in Epic 7 (notably Story 7.2 `LOG_SINK_ALERT` and Story 7.3 `POST_ACTION_VERIFICATION`), the system must be able to monitor and query technical error logs to trigger corrective actions and verify the absence of residual errors after deployment. Furthermore, ORCIA's production deployment target is an enterprise OpenShift cluster imposing strict operational constraints (`restricted` SCC, arbitrary non-root UID, read-only root filesystem containers `readOnlyRootFilesystem: true`, shared collection by `ClusterLogForwarder` toward a platform Elasticsearch/OpenSearch sink).
- **Problem Statement & Current State (factual findings as of 2026-11-15)**:
  1. *Heterogeneous and partial emission*: `structlog` in JSON is configured only in the API (`apps/api/src/orcia_api/main.py:L71`). Workers (`apps/worker`), the trigger dispatcher, and admin scripts (`scripts/manage.py`, `infra/scripts/maintenance/*`) are not unified. The worker runs with the standard library's default console format, without systematic secret masking (`NFR-SEC-4`). The log level is hardcoded to `INFO` (`orcia_core/observability/logging.py:L238`), with no way to adjust it dynamically via an environment variable (`LOG_LEVEL`).
  2. *Stderr and multi-line stacktraces*: Uvicorn and Dramatiq emit plain-text logs to `stderr`, causing stacktraces to split into multiple unstructured lines during collection.
  3. *Mixed streams and local retention without rotation*: In local development, `scripts/manage.py` concatenates `stdout` and `stderr` into flat `.orcia-run/*.log` files with no rotation (`RotatingFileHandler` absent), creating a disk saturation risk. `docker-compose.yml` defines no `logging:` block with `max-size`.
  4. *Gaping hole in OpenTelemetry traces*: The OTel component only uses in-memory `NonRecordingSpan` (`otel_sqlalchemy.py`). No complete `TracerProvider` or OTLP exporter is wired. The `opentelemetry-sdk` and `opentelemetry-instrumentation-fastapi` dependencies are missing from `pyproject.toml`, even though mentioned in `ARCHITECTURE-SPINE.md` L319.
  5. *Web frontend*: `pino` is declared in `apps/web/package.json` but is never imported; React errors are only emitted via `console.error` in the browser console without server reporting.
  6. *Planning gap blocking Epic 7*: Stories 7.2 (`LOG_SINK_ALERT`) and 7.3 (`POST_ACTION_VERIFICATION`) assume the existence of a queryable log sink, without any infrastructure or architecture story defining or implementing it.
- **Arbitration Objectives**:
  - Define a 12-factor observability architecture where **the application is completely agnostic of the log storage tool**.
  - Guarantee 1 line = 1 JSON unification on `stdout` for 100% of processes (api, worker, triggers, scripts, Uvicorn, Dramatiq, SQLAlchemy).
  - Provide an abstract query port (`LogSinkQueryPort`) decoupled from the sink, with a primary adapter for the production target (Elasticsearch / OpenSearch via `opensearch-py` / `elasticsearch-py`) and a local dev alternative (Loki via LogQL).
  - Keep business logic (anomaly detection, SHA-256 fingerprinting, deduplication, cooldown) inside ORCIA, without depending on proprietary sink alerts (Watcher or Loki Ruler).
  - Establish the 4 reversibility invariants ensuring an infrastructure switch (OTel Collector ↔ Vector, Loki ↔ Elasticsearch) within 2 to 3 infra days without touching application code.
  - Break down the work into 3 ordered User Stories (7.0a, 7.0b, 7.0c) preceding Stories 7.1..7.4 of Epic 7.

### 1.2 Exploration, GitNexus Impact Analysis, Factoring & Technical Debt
- **GitNexus Impact Analysis (`repo: "ORCIA"`)**:
  - Impacted symbols:
    - `packages/orcia-core/src/orcia_core/observability/logging.py`: `configure_structlog` function and secret masking.
    - `apps/api/src/orcia_api/main.py`: API lifespan assembly point.
    - `apps/worker/src/orcia_worker/main.py`: worker startup assembly point.
    - `scripts/manage.py`: local log management.
    - `apps/api/src/orcia_api/routers/triggers.py` & `apps/worker/src/orcia_worker/actors/`: consumption points for Stories 7.2 and 7.3.
  - Risk level: **Medium to High** on overall observability, but **Zero immediate regressive impact on application code** since this work is strictly limited to documentation, the ADR (`AD-23`), Spine updates, and Story planning in Epic 7.
- **Factoring Opportunities & File Size Control**:
  - Centralize all logging configuration in `orcia_core.observability.logging`: a single function `configure_logging(service_name: str, log_level: str | None = None)` reusable by the API, workers, and infra scripts.
  - Use `structlog.stdlib.ProcessorFormatter` to format as unified JSON on `stdout`, including logs emitted by the Python stdlib (`logging`), Uvicorn, Dramatiq, DBOS, and SQLAlchemy.
  - Define the `LogSinkQueryPort` port in `orcia_core/ports/` (or `orcia_core/observability/ports.py`), strictly complying with hexagonal architecture (`AD-19`, no Elasticsearch or Loki dependency in the core).
- **Technical Debt Tickets & Backlog Split Created**:
  - `Story 7.0a`: Unified 12-factor logging foundation (stdout JSON, LOG_LEVEL, stdlib ProcessorFormatter, secret masking, configured worker, scripts, .orcia-run rotation).
  - `Story 7.0b`: Configurable log sink (`LogSinkQueryPort`), primary Elasticsearch adapter, OTel traces (SDK + OTLP standard), and Compose profiles (`logs-loki`, `logs-elastic`).
  - `Story 7.0c`: Preparation of target OpenShift containerized deployment (restricted SCC, read-only FS, arbitrary UID, liveness/readiness probes, ConfigMap/Secret, documented ClusterLogForwarder contract).
  - `action_items` entries in `sprint-status.yaml`:
    1. `LokiLogSinkAdapter` for alternative dev stack if not finalized in 7.0b.
    2. Frontend error telemetry (`POST /api/v1/telemetry/client-errors`) and cleanup of the `pino` dependency.
    3. Formal `ClusterLogForwarder` integration contract with the OpenShift platform team.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- No transactional data schema changes required for baseline observability (logs flow through `stdout` and the external sink).
- For subsequent Story 7.2 / 7.3: existing tables `workflow_triggers` (`trigger_type: LOG_SINK_ALERT`) and `domain_events_outbox` already cover the need. No SQL migration needed as part of this arbitration.

### 2.2 Hexagonal Core Domain, Observability & Workers (`packages/orcia-core/`, `apps/worker/`)
- `packages/orcia-core/src/orcia_core/observability/`:
  - `logging.py`: Addition of `configure_logging(service: str)` unifying structlog and standard library logging via `ProcessorFormatter`. Support for `LOG_LEVEL` (default `INFO`, configurable via env var). Strict masking of secrets (`SecretRef`, tokens, passwords) before emission.
  - Simplified ECS (Elastic Common Schema) layout:
    - `timestamp` (ISO-8601 UTC)
    - `level` (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    - `logger` (emitting module name)
    - `message` (main event text)
    - `service` (api, worker, trigger-dispatcher, script)
    - `env` (dev, test, staging, prod)
    - `version` (application version)
    - `trace_id` (W3C TraceContext 128-bit hex)
    - `span_id` (64-bit hex)
    - `workspace_id`, `run_id`, `step_id` (when present in context)
    - `ctx` (dictionary grouping additional attributes to prevent sink mapping explosion)
    - `exception` (traceback serialized onto 1 JSON line on error)
  - `ports.py` (or `orcia_core/ports/log_sink.py`):
    - Definition of `LogSinkQueryPort` protocol:
      - `query_logs(query: LogQuery) -> list[LogEntry]`
      - `count_errors(fingerprint: str, window_seconds: int) -> int`
      - `healthcheck() -> bool`
  - `adapters/elasticsearch_sink.py`:
    - `ElasticsearchLogSinkAdapter` implementation using the OpenSearch/Elasticsearch-compatible client (`opensearch-py` or `elasticsearch-py`).
    - Time- and namespace/service-bounded querying.
  - `adapters/loki_sink.py`:
    - `LokiLogSinkAdapter` (LogQL) implementation for the optional local dev environment.
- `apps/worker/src/orcia_worker/main.py`:
  - Immediate call to `configure_logging("worker")` on startup (`on_startup`).
- `apps/api/src/orcia_api/main.py`:
  - Replacement of the previous partial call with `configure_logging("api")`.
  - Filtering of regular probe HTTP requests (`/api/v1/health`, `/ready`) to avoid polluting access logs.

### 2.3 Backend API Layer, Distributed Traces & Contracts (`apps/api/`, `packages/api-client/`)
- **OpenTelemetry Traces**:
  - Initialization of `TracerProvider` with `BatchSpanProcessor` toward `OTLPSpanExporter` (`opentelemetry-exporter-otlp`) targeting `OTEL_EXPORTER_OTLP_ENDPOINT`.
  - Cleanly disableable via `OTEL_TRACES_EXPORTER=none` in test/local environments.
  - Automatic instrumentation via `opentelemetry-instrumentation-fastapi`, `opentelemetry-instrumentation-sqlalchemy`, and `opentelemetry-instrumentation-httpx`.
  - Automatic correlation: extraction of current `trace_id` and `span_id` for injection into the `structlog` context of each emitted log.
  - **Strict prohibition** of an OTel Logs exporter in application code: logs exit solely via JSON `stdout` (12-factor rule).

### 2.4 User Interface & Experience (`apps/web/`)
- Removal or cleanup plan for the unused `pino` dependency in `apps/web/package.json`.
- Recording as an `action_item` of the `POST /api/v1/telemetry/client-errors` endpoint (RFC 9457, rate-limited, token/secret masking) to capture production React errors and inject them into the API's `stdout` stream.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - Unit test of `ProcessorFormatter` and 1-line JSON serialization (no newlines inside the exception field).
  - Unit test of `LOG_LEVEL` enforcement.
  - Unit test of canary secret masking in logs (`NFR-SEC-4`).
  - Shared abstract contract test `LogSinkContractTestKit` validating `LogSinkQueryPort` implementations.
- **Layer 2 (Integration on Real Infrastructure `tests/integration/`)**:
  - Integration test of `ElasticsearchLogSinkAdapter` with ephemeral `testcontainers` Elasticsearch / OpenSearch container.
  - Integration test of `LokiLogSinkAdapter` with ephemeral Loki container.
- **Layer 3 (OpenAPI 3.1 Contracts & `lint-imports`)**:
  - Strict compliance with import contracts (`orcia_core` imports no infrastructure client SDK directly in `domain/` or `ports/`).
- **Security Layer (`tests/security/`)**:
  - Test for absolute absence of JWT token, PAT secret, or API key in JSON events emitted to stdout (canary secret test).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-15-adr-journalisation-puits-de-logs-tech-lead-report.md` | Created | Official Tech Lead architectural framing and planning report. |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Modified | Added AD-23 (Unified 12-factor logging, configurable log sink, decoupled port, OTLP traces, OpenShift compliance); updated conventions line 304; updated Stack table (OTel, Elasticsearch/OpenSearch, Grafana/Loki/Collector versions); linked AD-18, FR-23, FR-29. |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md` | Modified | Updated §3.8 (reference to AD-23 for LOG_SINK_ALERT and POST_ACTION_VERIFICATION via LogSinkQueryPort) and §6.3 (unified observability, OTLP OTel traces, 4 reversibility invariants, OpenShift Logging integration). |
| `docs/planning-artifacts/epics.md` | Modified | Added Stories 7.0a, 7.0b, 7.0c in Epic 7; updated Stories 7.2 and 7.3 with dependency on 7.0b and decision D5; updated FR Coverage Map. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Added keys 7-0a, 7-0b, 7-0c with `backlog` status; added the 3 action items (LokiLogSinkAdapter, frontend telemetry/pino, OpenShift ClusterLogForwarder contract). |
| `docs/product/capabilities.yaml` | Modified | Added capability `CAP-202` (`status: planned`) linked to ADR `2026-11-15-adr-journalisation-puits-de-logs`. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered the report entry in the official index. |

### 3.2 Metrics, Numbers & Quality
- **Architecture & Spine Rules**:
  - Architecture Decision AD-23 adopted and numbered strictly ascending and monotonic (`AD-22 -> AD-23`).
  - No mandatory fields omitted (`Binds`, `Prevents`, `Rule` rigorously structured).
  - No unpinned variables in the `## Stack` table (all entries have their pinned version).
  - Zero orphan `TBD`, `TODO`, `FIXME` placeholders introduced.
  - Mechanical validation via the `lint_spine.py` equivalent: `0 finding`, `ok: true`.
- **Capability Registry Alignment (`capabilities.yaml`)**:
  - Capability `CAP-202` properly typed with `status: planned` and reference `origin_ref: 2026-11-15-adr-journalisation-puits-de-logs`.
  - Complete coverage and guaranteed consistency with `epics.md`.

### 3.3 Validation & Test Procedure Across the Full Pyramid (`AD-17`)
- **Static Documentation & Architecture Verification**:
  - Check of YAML and Markdown syntax across modified files.
  - Compliance with application code isolation: 0 lines of executable code modified (strict compliance with the BMAD Architect directive).
  - Cross-consistency check across `ARCHITECTURE-SPINE.md`, `architecture.md`, `epics.md`, `sprint-status.yaml`, `capabilities.yaml`, and the reports registry.

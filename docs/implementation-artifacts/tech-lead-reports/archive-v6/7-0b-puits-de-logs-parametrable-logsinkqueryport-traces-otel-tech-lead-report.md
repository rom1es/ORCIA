# Story 7.0b — Configurable Log Sink (`LogSinkQueryPort`), Priority Elasticsearch / OpenSearch Adapter, OTel OTLP Traces & Compose Profiles

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-0b-puits-de-logs-parametrable-logsinkqueryport-traces-otel` (`Epic 7` / Configurable Observability Foundation & OTLP Traces)
- **Capability(ies)**: `CAP-202` (existing in `docs/product/capabilities.yaml`, `partial` after 7.0a → enriched in 7.0b; remains `partial` until 7.0c OpenShift) — classification: `feature` (`AGENTS.md` §5)
- **Author / Context**: Tech Lead / Senior Dev — Hexagonal abstraction for read access to the log sink (`LogSinkQueryPort`), priority OpenSearch/Elasticsearch adapter over REST JSON (`ElasticsearchLogSinkAdapter`), deterministic `compute_error_fingerprint_sha256` calculation, OpenTelemetry OTLP distributed traces (`opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http`, `fastapi`, `sqlalchemy`, `httpx` instrumentations), API/Worker Composition Root wiring, and Docker Compose profiles (`logs-elastic`, `logs-loki`) (`FR-23`, `FR-24`, `FR-29`, `NFR-OBS-1`, `NFR-SEC-4`, `AD-12`, `AD-18`, `AD-19`, `AD-23`).
- **Associated Commits**: *(managed by the parent orchestrator after validation)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current behavior**:
  - `Story 7.0a` established unified 12-Factor logging on `stdout` (single-line ECS-aligned `JSON` via `structlog` + `ProcessorFormatter`, secret masking, and `trace_id` propagation).
  - However, `.venv` currently contains only `opentelemetry-api==1.45.1` without `opentelemetry-sdk`, without an OTLP exporter, and without automatic instrumentations (`fastapi`, `sqlalchemy`, `httpx`). Logs emitted under `TracerProvider` do not yet benefit from OTLP export or ASGI/SQL/HTTPX auto-instrumentation.
  - There is no hexagonal `LogSinkQueryPort` nor any adapter to query the log sink (`query_logs`, `count_errors`, `healthcheck`), which blocks implementing `Story 7.2` (`LOG_SINK_ALERT`) and `AIOPS-INCIDENT-LOOP-01` (`POST_ACTION_VERIFICATION`).
  - `infra/docker/docker-compose.yml` declares neither the optional `--profile logs-elastic` / `--profile logs-loki` profiles nor Docker `json-file` log rotation (`max-size: "50m"`, `max-file: "3"`).
- **Expected behavior**:
  - Pure hexagonal port `LogSinkQueryPort` + immutable models `LogQuery` / `LogEntry` + `NoopLogSinkAdapter` accessible via `orcia_core.ports.log_sink` (zero SDK/framework imports, compliant with Contract 3 `import-linter`).
  - Deterministic error fingerprint calculation `compute_error_fingerprint_sha256(service, exception_type, top_frame) -> "sha256:<64-hex>"` and `extract_top_frame` 100% on the ORCIA side (`AD-23` Invariant 3).
  - Priority `ElasticsearchLogSinkAdapter` compatible with OpenSearch 2.x and Elasticsearch 8.x via `httpx.AsyncClient` over standard REST JSON (`/_search`, `/_count`, `/_cluster/health`), protected by an SSRF URL guard and optional authentication via `SecretRef` / `SecretProviderPort` (zero secret leaks, zero silent `except Exception:`).
  - OpenTelemetry distributed traces via `configure_tracing(...)` (`OTEL_TRACES_EXPORTER=otlp|console|none`, `OTEL_EXPORTER_OTLP_ENDPOINT`) and `instrument_runtime(app, engine)` — without **ever** instantiating a `LoggerProvider` or `OTLPLogExporter` (`AD-23` Invariant 1), while preserving active spans in `bind_trace_context` and injecting `trace_id`/`span_id` into `structlog`.
  - Exclusive wiring at the Composition Root (`initialize_app_services` / `app_lifespan` + `get_log_sink_port` in `apps/api/src/orcia_api/dependencies/`, and worker initialization in `apps/worker/`) via `build_log_sink_from_env(...)` (`LOG_SINK_BACKEND=elasticsearch|loki|none`, default `none`).
  - Compose profiles `--profile logs-elastic` (`opensearchproject/opensearch:2.19.1` + `grafana/grafana:11.5.1`) and `--profile logs-loki` (`grafana/loki:3.4.1` + `grafana/grafana:11.5.1`) + `json-file` rotation `50m`/`3` on application services.
- **`ARCHITECTURE-SPINE.md` Constraints (`AD-19`, `AD-23`)**:
  - `orcia_core.ports` and `orcia_core.observability` are in **layer 5** of Contract 2 `[tool.importlinter]` (`domain | ports | config | observability | storage`): neither can import layers `1..4`, nor import each other across layer-5 siblings. Shared pure primitives (`LogQuery`, `LogEntry`, `LogSinkQueryPort`, `NoopLogSinkAdapter`) are therefore placed in `orcia_core.kernel.log_sink_ports` (layer 6) and cleanly re-exported by `orcia_core.ports.log_sink` and `orcia_core.ports` (following the existing pattern of `secret_ports.py` / `ecs_formatter.py` and `ports.py` / `storage/claim_check.py`).
  - Contract 3 (`orcia_core.kernel`, `orcia_core.domain`, `orcia_core.ports`): zero SDK/framework imports (`httpx`, `opentelemetry-sdk`, `fastapi`, `sqlalchemy`, etc.).
  - Alignment of resolved `opentelemetry-*` versions in `ARCHITECTURE-SPINE.md` (`## Stack`) to guarantee `lint_spine.py` = `0 findings`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact`, `gitnexus_query` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `configure_logging` (`packages/orcia-core/src/orcia_core/observability/logging.py:199-271`): `impactedCount: 2` (`configure_structlog`, `ensure_logging_configured`), risk `LOW`; however `bind_trace_context` (`logging.py:106-148`) is invoked by `TraceContextMiddleware` (`apps/api/src/orcia_api/middleware/trace_and_error.py:52`) and workers (`broker.py`, `outbox_relay.py`, `dbos_workflow_runner.py`, `docling_indexer.py`, `codegraph_indexer.py`, `rag_reindexer.py`).
    - *Critical finding*: when a real OTel `TracerProvider` span is active (`span.is_recording() == True`), `bind_trace_context` attached a `NonRecordingSpan` over the active span and `ecs_formatter._resolve_active_trace_fields` prioritized `_trace_ctx_var` over `otel_trace.get_current_span()`. The targeted adjustment preserves any active recording span in `otel_context` and dynamically resolves `trace_id`/`span_id` from the active span while keeping `workspace_id`/`run_id`/`step_id`.
  - `app_lifespan` & `initialize_app_services` (`apps/api/src/orcia_api/dependencies/core_and_lifespan.py:118-350`): single Composition Root (`apps/api/src/orcia_api/main.py:10,86,94` and all `dependencies/*.py`). `app.state.http_client` (shared `httpx.AsyncClient`) is already initialized on line 295: injecting `app.state.log_sink = build_log_sink_from_env(http_client=app.state.http_client)` and starting/stopping `configure_tracing` / `instrument_runtime` / `shutdown_tracing` integrates there with zero import-time singletons.
  - `configure_broker` (`apps/worker/src/orcia_worker/broker.py:62`) and `roles.py:main` (`apps/worker/src/orcia_worker/roles.py:19`): worker initialization entry points where `configure_tracing` must be called idempotently according to `ORCIA_WORKER_ROLE`.
- **Exploration & Key Metrics (Environment & Dependencies)**:
  - Dry-run resolution `uv pip install --dry-run` validated: `opentelemetry-sdk==1.45.2`, `opentelemetry-exporter-otlp-proto-http==1.45.2`, `opentelemetry-instrumentation-fastapi==0.66b2`, `opentelemetry-instrumentation-sqlalchemy==0.66b2`, `opentelemetry-instrumentation-httpx==0.66b2`.
  - `logging.py` is `318` lines; creating dedicated files `< 250` lines (`kernel/log_sink_ports.py`, `ports/log_sink.py`, `observability/fingerprint.py`, `observability/tracing.py`, `observability/errors.py`, `observability/_internal/url_guard.py`, `observability/_internal/elasticsearch_sink.py`, `observability/log_sink_factory.py`) keeps the entire modular subsystem under the `330`-line mark.
  - Docker is available locally (`DOCKER_OK`), enabling execution of the real `testcontainers` integration test with `opensearchproject/opensearch:2.19.1`.
- **Refactoring & Technical Debt Opportunities**:
  - Reuse of the `LogSinkContractTestKit` contract test suite in `tests/conformance/log_sink_contract_kit.py` to uniformly validate `FakeInMemoryLogSinkAdapter` (`tests/unit/fakes/fake_log_sink.py`), `ElasticsearchLogSinkAdapter` (MockTransport and real OpenSearch container), and later `LokiLogSinkAdapter` (`OBS-LOGSINK-LOKI-01`, which remains `status: open` P2 in `sprint-status.yaml`).
  - Reusable SSRF guard `is_safe_observability_endpoint_url` / `validate_safe_log_sink_url` in `observability/_internal/url_guard.py` (zero duplication in `elasticsearch_sink.py` and `tracing.py`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- Not applicable (`Story 7.0b` does not modify any PostgreSQL table or Alembic migration).

### 2.2 Hexagonal Domain Core, Observability & Workers (`packages/orcia-core/`, `apps/worker/`)
- **`uv` Dependencies & `ARCHITECTURE-SPINE.md`**:
  - Declare `opentelemetry-sdk`, `opentelemetry-exporter-otlp-proto-http`, `opentelemetry-instrumentation-fastapi`, `opentelemetry-instrumentation-sqlalchemy`, `opentelemetry-instrumentation-httpx` in `pyproject.toml`, `packages/orcia-core/pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml` (plus `httpx>=0.28.0` in `packages/orcia-core/pyproject.toml`), sync via `uv`, and align `ARCHITECTURE-SPINE.md` (`## Stack`, `lint_spine.py` = `0 findings`).
- **Pure Hexagonal Port & Errors**:
  - `packages/orcia-core/src/orcia_core/kernel/log_sink_ports.py` (`< 160` L): immutable dataclasses `LogQuery`, `LogEntry`, `@runtime_checkable` protocol `LogSinkQueryPort` (`query_logs`, `count_errors`, `healthcheck`), and `NoopLogSinkAdapter`.
  - `packages/orcia-core/src/orcia_core/ports/log_sink.py` (`< 60` L) and re-exports in `ports/__init__.py` and `orcia_kernel/ports.py` (0 SDK/framework imports, Contract 3 compliant).
  - `packages/orcia-core/src/orcia_core/observability/errors.py` (`< 90` L): `UnsafeLogSinkUrlError`, `UnsupportedLogSinkBackendError`, `LogSinkQueryFailedError` inheriting from `OrciaDomainError` with FR/EN catalog registered in `ERROR_CATALOG`.
- **Error Fingerprint, SSRF Guard & OpenSearch/Elasticsearch Adapter**:
  - `packages/orcia-core/src/orcia_core/observability/fingerprint.py` (`< 110` L): `extract_top_frame` and `compute_error_fingerprint_sha256(service, exception_type, top_frame) -> "sha256:<64-hex>"`.
  - `packages/orcia-core/src/orcia_core/observability/_internal/url_guard.py` (`< 80` L): strict Cloud Metadata blocking (`169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`, `0.0.0.0`, `::`, `user:pass@`), allowing `localhost`, `127.0.0.1`, `.local`, `.internal`.
  - `packages/orcia-core/src/orcia_core/observability/_internal/elasticsearch_sink.py` (`< 260` L): `ElasticsearchLogSinkAdapter` over `httpx.AsyncClient` standard REST JSON (`POST /{index}/_search`, `POST /{index}/_count`, `GET /_cluster/health`), optional auth via `SecretRef`/`SecretProviderPort`, structured logs on any network/HTTP error (0 silent `except Exception:`).
- **OpenTelemetry OTLP Traces & Composition Root Factory**:
  - `packages/orcia-core/src/orcia_core/observability/tracing.py` (`< 220` L): `configure_tracing`, `instrument_runtime`, `shutdown_tracing` (zero `LoggerProvider` / `OTLPLogExporter`).
  - `packages/orcia-core/src/orcia_core/observability/log_sink_factory.py` (`< 90` L): `build_log_sink_from_env` (`LOG_SINK_BACKEND=elasticsearch|loki|none`, default `none`).
  - `packages/orcia-core/src/orcia_core/observability/logging.py` & `_internal/ecs_formatter.py`: deterministic correlation with active `TracerProvider` spans (`trace_id` 32 hex, `span_id` 16 hex) without overwriting an ongoing recording span.
- **Workers (`apps/worker/`)**:
  - Idempotent OTel initialization in `apps/worker/src/orcia_worker/broker.py` and `roles.py:main`.

### 2.3 Backend API Layer, Security, Contracts & Compose (`apps/api/`, `infra/docker/`)
- `apps/api/src/orcia_api/errors/registry.py`: registration of `UnsafeLogSinkUrlError`, `UnsupportedLogSinkBackendError`, `LogSinkQueryFailedError`.
- `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`, `orchestration_and_settings.py`, `__init__.py`: injection of `app.state.log_sink` in `initialize_app_services`, lifecycle `configure_tracing` / `instrument_runtime` / `shutdown_tracing` in `app_lifespan`, and provider `get_log_sink_port(request)`.
- `infra/docker/docker-compose.yml`: optional profiles `logs-elastic` (`opensearchproject/opensearch:2.19.1` + `grafana/grafana:11.5.1`) and `logs-loki` (`grafana/loki:3.4.1` + `grafana/grafana:11.5.1`), and `logging: driver: "json-file", options: { max-size: "50m", max-file: "3" }` block on application services.
- No modification to public HTTP routes or the `@orcia/api-client` TypeScript SDK.

### 2.4 User Interface & Experience (`apps/web/`)
- Not applicable (`Story 7.0b` exclusively covers backend observability infrastructure and Compose).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`tests/unit/`, $\ge 90\%$ on `orcia_core/observability`)**:
  - `tests/unit/fakes/fake_log_sink.py`: `FakeInMemoryLogSinkAdapter` implementing `LogSinkQueryPort`.
  - `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py`: `compute_error_fingerprint_sha256` & `extract_top_frame`, SSRF guard (`169.254.169.254`, `fe80::`, `metadata.google.internal`, `100.100.100.200` vs `.local`/`.internal`/`localhost`), `ElasticsearchLogSinkAdapter` with `httpx.MockTransport` (`/_search`, `/_count`, `/_cluster/health`, logged HTTP/network errors), `build_log_sink_from_env` (`none` / `elasticsearch` / `loki` -> explicit error), `configure_tracing` (`none` / `otlp` / `console`), real `TracerProvider` correlation $\rightarrow$ `trace_id`/`span_id` in `structlog` JSON, static check `0` `OTLPLogExporter`/`LoggerProvider` (`AD-23` 4 invariants), `docker-compose.yml` profiles, and `get_log_sink_port` provider.
- **Layer 2 (`tests/integration/test_story_7_0b_opensearch_log_sink_container.py`)**:
  - Execution of `LogSinkContractTestKit` against a real `testcontainers` `opensearchproject/opensearch:2.19.1` container with indexing of real ECS logs via `httpx`.
- **Layer 3 (`tests/conformance/log_sink_contract_kit.py`, `lint-imports`, `lint_spine.py`)**:
  - Reusable `LogSinkContractTestKit` validating `FakeInMemoryLogSinkAdapter` and `ElasticsearchLogSinkAdapter`.
  - `lint-imports` (`5 contracts kept, 0 broken`) and `lint_spine.py` (`total_findings == 0`).
- **Security Layer (`tests/security/`)**:
  - Verification of the SSRF guard and non-leakage of secrets (`SecretRef` / `SecretProviderPort`) in `ElasticsearchLogSinkAdapter` (with `# pragma: allowlist secret` on fixtures).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Concise Description |
| :--- | :--- | :--- |
| `pyproject.toml`, `packages/orcia-core/pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml` | Modification | Declaration of OpenTelemetry dependencies (`opentelemetry-sdk>=1.45.2`, `opentelemetry-exporter-otlp-proto-http>=1.45.2`, `fastapi`, `sqlalchemy`, `httpx` instrumentations `>=0.66b2`) and `httpx>=0.28.0` in `orcia-core`. |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Modification | Alignment of `## Stack` on resolved OTel versions (`1.45.2` / `0.66b2`). |
| `packages/orcia-core/src/orcia_core/kernel/log_sink_ports.py` & `src/orcia_kernel/log_sink_ports.py` | Creation | Pure contracts `LogQuery` (`limit <= 200`), `LogEntry`, `LogSinkQueryPort`, `NoopLogSinkAdapter` (0 SDK imports). |
| `packages/orcia-core/src/orcia_core/ports/log_sink.py` & `ports/__init__.py` | Creation / Modif. | Pure hexagonal facade `orcia_core.ports.log_sink` compliant with Contract 3 `import-linter`. |
| `packages/orcia-core/src/orcia_core/observability/errors.py` | Creation | Bilingual errors `UnsafeLogSinkUrlError`, `UnsupportedLogSinkBackendError`, `LogSinkQueryFailedError` (RFC 9457). |
| `packages/orcia-core/src/orcia_core/observability/fingerprint.py` | Creation | Deterministic `extract_top_frame` & `compute_error_fingerprint_sha256` (`sha256:<64-hex>`). |
| `packages/orcia-core/src/orcia_core/observability/_internal/url_guard.py` | Creation | Shared anti-SSRF guard (`169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`). |
| `packages/orcia-core/src/orcia_core/observability/_internal/elasticsearch_sink.py` | Creation | `ElasticsearchLogSinkAdapter` REST JSON (`/_search`, `/_count`, `/_cluster/health`) compatible with OpenSearch 2.x & Elasticsearch 8.x, leak-free `SecretRef` auth, and structured error logging. |
| `packages/orcia-core/src/orcia_core/observability/tracing.py` | Creation | `configure_tracing` (`otlp \| console \| none`), `instrument_runtime` (`FastAPI`, `SQLAlchemy`, `HTTPX`), `shutdown_tracing` (0 `LoggerProvider`/`OTLPLogExporter`). |
| `packages/orcia-core/src/orcia_core/observability/log_sink_factory.py` & `observability/__init__.py` | Creation / Modif. | `build_log_sink_from_env` (`LOG_SINK_BACKEND=elasticsearch\|none`, explicit rejection of P2-deferred `loki`). |
| `packages/orcia-core/src/orcia_core/observability/logging.py` & `_internal/ecs_formatter.py` | Modification | Preservation of active `TracerProvider` spans in `bind_trace_context` and correlation of `trace_id`/`span_id` in ECS JSON. |
| `apps/api/src/orcia_api/errors/registry.py`, `dependencies/core_and_lifespan.py`, `orchestration_and_settings.py`, `__init__.py` | Modification | Composition Root wiring (`app.state.log_sink`, `get_log_sink_port`, `configure_tracing`, `instrument_runtime`, `shutdown_tracing`) and RFC 9457 registry. |
| `apps/worker/src/orcia_worker/broker.py` & `roles.py` | Modification | Idempotent OTel tracing initialization and HTTPX instrumentation on worker startup. |
| `infra/docker/docker-compose.yml` | Modification | `--profile logs-elastic` (`opensearch:2.19.1` + `grafana:11.5.1`), `--profile logs-loki` (`loki:3.4.1` + `grafana:11.5.1`) profiles and `json-file` rotation (`50m`, `3` files). |
| `tests/unit/fakes/fake_log_sink.py`, `tests/conformance/log_sink_contract_kit.py`, `test_log_sink_conformance.py`, `tests/unit/test_story_7_0b_log_sink_and_otel_tracing.py`, `tests/security/test_story_7_0b_log_sink_security.py`, `tests/integration/test_story_7_0b_opensearch_log_sink_container.py` | Creation | Exclusive fake in `tests/unit/fakes/`, `LogSinkContractTestKit` contract kit, unit tests, SSRF/secrets security tests, and real `opensearchproject/opensearch:2.19.1` container integration test. |
| `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Modification | `7-0b` transitioned to `done`, `CAP-202` enriched, report indexed, and site catalog synchronized (`pnpm site:sync`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `96.91%` (branches + statements, $\ge 90\%$ threshold met: `660` statements, `11` missed) on `packages/orcia-core/src/orcia_core/observability` (`632 passed` across `tests/unit` + `tests/conformance` + `tests/security`), plus `1 passed` on `tests/integration/test_story_7_0b_opensearch_log_sink_container.py` (`opensearchproject/opensearch:2.19.1`).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `All checks passed!`, `951 files already formatted`
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 417 source files`
  - `lint-imports`: `Contracts: 5 kept, 0 broken` (`459` analyzed files, `3057` dependencies)
  - `lint_spine.py`: `{"ok": true, "total_findings": 0}`
  - `npx gitnexus@latest analyze --index-only && npx gitnexus@latest detect-changes --scope all --repo .`: `20 files, 17 symbols, 673 affected processes` (explained by extending the Composition Root `initialize_app_services` / `app_lifespan`).

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a — Python Unit Tests (`pytest`)**: `compute_error_fingerprint_sha256` & `extract_top_frame`, SSRF guard (`169.254.169.254`, `fe80::1`, `metadata.google.internal`, `100.100.100.200`, `0.0.0.0`), upstream errors logged via `structlog`, `build_log_sink_from_env` (`none`/`elasticsearch`/`loki`), `configure_tracing` (`none`/`otlp`/`console`), real `TracerProvider` correlation $\rightarrow$ `trace_id`/`span_id`, AST verification of `0` `OTLPLogExporter`/`LoggerProvider`, and Compose YAML validation.
- **Layer 2 — Real Container Integration Test (`testcontainers` OpenSearch `2.19.1`)**: `tests/integration/test_story_7_0b_opensearch_log_sink_container.py` (`1 passed in 49.40s`) indexing real ECS JSON documents via `httpx` and validating `LogSinkContractTestKit` against the ephemeral OpenSearch cluster.
- **Layer 3 — Contract Kit & Boundaries (`tests/conformance/`, `lint-imports`, `lint_spine.py`)**: `LogSinkContractTestKit` symmetrically validated on `FakeInMemoryLogSinkAdapter` and `ElasticsearchLogSinkAdapter`.
- **Security Layer (`tests/security/test_story_7_0b_log_sink_security.py`)**: validation of non-leakage of `SecretRef` tokens during `401` HTTP errors and Cloud Metadata SSRF blocking.
- **Layer 5 — Site & Documentation Guard (`pnpm site:sync && pnpm site:check`, `scripts/check_implementation_docs.py`)**: validated after documentation closure.

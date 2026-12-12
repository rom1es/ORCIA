# Story 7.0a — Unified 12-Factor Logging Foundation (JSON stdout), Secret Masking & Dynamic Log Level

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-0a-socle-de-journalisation-unifie-12-factor-json-stdout` (`Epic 7` / 12-Factor Observability Foundation)
- **Capability(ies)**: `CAP-202` (existing in `docs/product/capabilities.yaml`, `planned` → `partial` after 7.0a) — classification: `hygiene` (`AGENTS.md` §5)
- **Author / Context**: Tech Lead / Senior Dev — Implementation of the unified 12-Factor logging foundation on `stdout` (single-line ECS-aligned `JSON`), recursive secret masking (`NFR-SEC-4`), dynamic `LOG_LEVEL`, HTTP health probe filtering (`/api/v1/health`, `/ready`), bounded rotation at `50 MB` in `scripts/manage.py`, and removal of `pino` in `apps/web/package.json` (`NFR-OBS-1`, `AD-12`, `AD-23`, Decisions D1, D2).
- **Associated Commits**: *(managed by the parent orchestrator after validation)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current behavior**:
  - `packages/orcia-core/src/orcia_core/observability/logging.py` (`248` lines) configures `structlog` via `PrintLoggerFactory()` and a hardcoded static level (`20` / `INFO`), without unifying standard library `logging` loggers (`uvicorn`, `uvicorn.error`, `uvicorn.access`, `dramatiq`, `dbos`, `sqlalchemy`).
  - Exceptions and stacktraces emitted via `stdlib logging` or ASGI/worker servers output as multi-line plain text to `stderr`, breaking the 12-Factor contract and native ingestion by container collectors (`ClusterLogForwarder`, Vector, OTel Collector).
  - The current JSON schema emits `"event"` flatly without ECS normalization (`message`, `service`, `env`, `version`, `logger`, grouping dynamic attributes under `ctx` to prevent Elasticsearch/OpenSearch mapping explosion).
  - Several existing call sites in `packages/` and `apps/` use `%s` positional formatting (`logger.warning("...: %s", exc)`) which requires `structlog.stdlib.PositionalArgumentsFormatter()` and `LoggerFactory()`.
  - `scripts/manage.py` opens `.orcia-run/<component>.log` via `log_path.open("ab")` without a size cap or rotation, exposing the local machine to disk saturation risk.
  - `apps/web/package.json` declares the unused dependency `"pino": "^9.6.0"` (absent from `apps/web/src/`).
- **Expected behavior**:
  - `configure_logging(service: str = "api", log_level: str | None = None, env: str | None = None, version: str = "0.1.0")` unifies `structlog` and `stdlib logging` onto a single `StreamHandler(sys.stdout)` via `structlog.stdlib.ProcessorFormatter`, guaranteeing **1 line = 1 ECS-aligned JSON event** (`timestamp`, `level`, `logger`, `message`, `service`, `env`, `version`, `trace_id`, `span_id`, `workspace_id`, `run_id`, `step_id`, `exception` flattened into a single string, `ctx`), and **0 raw stacktraces on `stderr`**.
  - `LOG_LEVEL` (`DEBUG | INFO | WARNING | ERROR | CRITICAL`, default `INFO`) dynamically drives all processes (`apps/api`, `apps/worker`, `scripts/`).
  - `HealthProbeLogFilter` suppresses regular HTTP access logs (`< 400`) on `/api/v1/health` and `/ready` while retaining `>= 400` (`4xx`/`5xx`) errors.
  - `mask_secrets_processor` recursively masks secrets (`password`, `token`, `secret`, `api_key`, `authorization`, `bearer`, `pat`, `jwt`, `ORCIA_BOOTSTRAP_TOKEN`, `Bearer ...`, `eyJ...`, `sk-...`, `SecretRef`) in `message`, `ctx`, and `exception`.
  - `scripts/manage.py` applies rotation bounded to `50 MB` max (`RotatingFileHandler(maxBytes=50 * 1024 * 1024, backupCount=3)` or bounded async stream/helper when spawning local daemons) and `pino` is removed from `apps/web/package.json`.
- **`ARCHITECTURE-SPINE.md` Constraints (`AD-19`, `AD-23`)**:
  - `orcia_core.observability` is in **layer 5** of Contract 2 `[tool.importlinter]`: it may **only** import `orcia_core.kernel` (layer 6) — zero imports from `permissions`, `catalog`, `orchestration`, `audit_finops`, `gates`, `orcia_api`, `orcia_worker`, or `orcia_connectors`.
  - Strict preservation of backward compatibility for `configure_structlog()` and `get_logger(name: str = "orcia")` (and `caplog`/`capsys` compatibility in existing tests).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `configure_structlog` (`packages/orcia-core/src/orcia_core/observability/logging.py:228-242`): `impactedCount: 0` in the static call graph (`staleness: 3 commits behind`), but `grep` confirms `apps/api/src/orcia_api/main.py:72,78`, `tests/unit/test_orcia_core_and_api.py:53,173`, and `tests/unit/test_story_4_2_agentic_gates_and_secrets.py:39,235`. Retained as an alias calling `configure_logging(service="api")`.
  - `get_logger` (`packages/orcia-core/src/orcia_core/observability/logging.py:245-248`): `risk: HIGH`, `impactedCount: 44` (`22` direct depth-1 calls in `audit_finops`, `bootstrap`, `orchestration`, `rag`, `gates`; `14` at depth 2; `8` at depth 3; `4` affected processes in `apps/api/src/orcia_api/routers/blackboard_and_engine.py`). In addition, `grep` identifies `7` calls with `%s` positional formatting (`sql_datasource_freshness.py`, `sql_connector_circuit.py`, `datasource_webhooks.py`, `codegraph_indexer.py`) and `test_epic_18_sources_and_codegraph_security.py` uses `caplog` on the root logger.
  - Architectural consequence: `get_logger(name)` must use `structlog.get_logger(name)` with `structlog.stdlib.LoggerFactory()`, `PositionalArgumentsFormatter()`, and allow `orcia.*` to propagate to `root` (to preserve `caplog`), while isolating `uvicorn`, `uvicorn.error`, `uvicorn.access`, `dramatiq`, `dbos`, and `sqlalchemy` (`propagate = False`, `handlers = [handler]`).
- **Exploration & File Sizes**:
  - `logging.py` is currently `248` lines; extracting ECS formatting, `LOG_LEVEL` resolution, `HealthProbeLogFilter`, and enhanced masking into `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` keeps each module under `280` lines.
  - `apps/web/package.json` contains `"pino": "^9.6.0"` (line 22) and `0` imports of `pino` in `apps/web/src/` and `apps/web/scripts/`.
  - `tests/security/test_epic_18_sources_and_codegraph_security.py` uses `caplog` and `tests/unit/test_story_4_2_agentic_gates_and_secrets.py` uses `capsys`: using a dynamic proxy to the current `sys.stdout` inside the `StreamHandler` ensures `capsys` capture even after prior initialization.
- **Refactoring & Technical Debt Opportunities**:
  - Extraction of pure primitives into `_internal/ecs_formatter.py` (`resolve_log_level`, `HealthProbeLogFilter`, `scrub_sensitive_text`, `scrub_sensitive_dict`, `mask_secrets_processor`, `build_ecs_event_processor`, `build_json_processor_formatter`).
  - Reusable helper in `scripts/manage.py` (`_RotatingLogPipe` / `append_bounded_process_log` backed by `logging.handlers.RotatingFileHandler(maxBytes=50 * 1024 * 1024, backupCount=3)`) to bound combined `stdout`/`stderr` output of local daemons to `50 MB`.
  - Zero new technical debt generated; `CAP-202` will continue to be tracked for Stories `7.0b` and `7.0c`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- Not applicable (`Story 7.0a` does not modify any PostgreSQL table or Alembic migration).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `scripts/`)
- `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` (`< 280` lines):
  - `resolve_log_level(explicit_level: str | None = None) -> int` reading `explicit_level or os.environ.get("LOG_LEVEL", "INFO")` (supporting `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`, defaulting to `INFO` if missing or invalid).
  - `HealthProbeLogFilter(logging.Filter)` filtering regular HTTP accesses (`status < 400` or without error status) on `/api/v1/health` and `/ready`, while letting any `>= 400` or `levelno >= WARNING` entry pass.
  - `scrub_sensitive_text`, `scrub_sensitive_dict`, `register_sensitive_secret_value`, `clear_sensitive_secret_values`, and `mask_secrets_processor`: recursive masking of sensitive keys (`password`, `token`, `secret`, `api_key`, `authorization`, `bearer`, `pat`, `jwt`, `ORCIA_BOOTSTRAP_TOKEN`, `SecretRef`, etc.) and inline patterns (`Bearer ...`, `Basic ...`, `eyJ...`, `sk-...`, `ghp_...`, `pat_...`, `CANARY_SECRET_...`, `ORCIA_BOOTSTRAP_TOKEN=...`, `password=...`, etc.) in `message`, `ctx`, and `exception`.
  - Single-line ECS normalization (`build_ecs_normalizer(service, env, version)`) guaranteeing keys `timestamp` (ISO-8601 UTC), `level`, `logger`, `message`, `service`, `env`, `version`, `trace_id`, `span_id`, `workspace_id`, `run_id`, `step_id`, `exception` (flattened single string when present), and `ctx` (isolated dynamic keys).
  - Stdlib + `structlog` only (strict compliance with Contract 2 layer 5 `lint-imports` — zero domain imports).
- `packages/orcia-core/src/orcia_core/observability/logging.py` (`< 250` lines):
  - Retain `TraceContext`, `generate_trace_id`, `generate_span_id`, `resolve_or_create_trace_id`, `bind_trace_context`, `clear_trace_context`, `get_current_trace_context`, `get_current_trace_id`.
  - Implement `configure_logging(service: str = "api", log_level: str | None = None, env: str | None = None, version: str = "0.1.0") -> None` configuring `structlog.configure(...)` (`wrap_for_formatter`, `PositionalArgumentsFormatter`, `LoggerFactory`) and attaching a single `logging.StreamHandler` on `stdout` (dynamic proxy to `sys.stdout` compatible with `capsys`) equipped with the JSON `ProcessorFormatter` and `HealthProbeLogFilter` on `root`, `uvicorn`, `uvicorn.error`, `uvicorn.access`, `dramatiq`, `dbos`, and `sqlalchemy` (`propagate = False` on these third-party loggers, while leaving `orcia.*` propagating to `root` for `caplog`).
  - Retain `configure_structlog() -> None` (alias to `configure_logging(service="api")`) and `get_logger(name: str = "orcia") -> structlog.stdlib.BoundLogger`.
- `packages/orcia-core/src/orcia_core/observability/__init__.py`:
  - Export `configure_logging` and `resolve_log_level` in addition to existing exports.
- `apps/worker/src/orcia_worker/` (`broker.py`, `roles.py`, `outbox_relay.py`, `dbos_workflow_runner.py`, `docling_indexer.py`, `codegraph_indexer.py`, `rag_reindexer.py`):
  - Configure `configure_logging(service=os.environ.get("ORCIA_WORKER_ROLE", "worker"))` at entry-point/actor startup and in `roles.py:main()` without breaking `docling_indexer` lazy isolation (Contract 5 `lint-imports`).
- `scripts/manage.py`:
  - Replace `log_path.open("ab")` with a bounded local logging helper backed by `RotatingFileHandler(maxBytes=50 * 1024 * 1024, backupCount=3)` (with `ORCIA_MANAGE_LOG_STDOUT=1` option or redirection capped at `50 MB` max without blocking the detached daemon).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`)
- `apps/api/src/orcia_api/main.py`: replace `configure_structlog()` with `configure_logging(service="api")`.
- `scripts/run_api.py`: call `configure_logging(service="api")` at startup and pass `log_config=None` to `uvicorn.run(...)` to prevent Uvicorn from overwriting the `ProcessorFormatter`.
- No modification to HTTP OpenAPI 3.1 schemas or the `@orcia/api-client` SDK.

### 2.4 User Interface & Experience (`apps/web/`)
- `apps/web/package.json` & `pnpm-lock.yaml`: removal of unused dependency `"pino": "^9.6.0"` followed by `pnpm install`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - Creation of `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` covering: **1 line = 1 valid JSON** on `stdout` (`0` multi-line output on `stderr`) for `structlog`, `uvicorn.access`, `dramatiq`, `sqlalchemy.engine`, `dbos`; exception serialization flattened in `exception`; presence of ECS fields (`timestamp`, `level`, `logger`, `message`, `service`, `env`, `version`, `trace_id`, `span_id`, `workspace_id`, `run_id`, `step_id`, `ctx`); dynamic `LOG_LEVEL` (`DEBUG`, `WARNING`, `ERROR`, default `INFO`); `/api/v1/health` and `/ready` filtering (`200` filtered, `500` preserved); `50 MB` bounded rotation in `scripts/manage.py`; absence of `pino` in `apps/web/package.json`.
  - Non-regression of existing tests (`test_orcia_core_and_api.py`, `test_story_4_2_agentic_gates_and_secrets.py`, `test_codebase_architectural_anti_patterns_audit.py`).
- **Layer 1b (Frontend TS `Vitest`)**: `pnpm turbo run lint typecheck test`.
- **Layer 3 (`lint-imports`)**: `5 contracts kept, 0 broken`.
- **Security Layer (`tests/security/`)**:
  - Creation of `tests/security/test_story_7_0a_log_secret_masking.py` validating the **canary secret** (`NFR-SEC-4`) injected into `structlog`, `stdlib`, `ctx`, `ORCIA_BOOTSTRAP_TOKEN`, `Bearer`, `eyJ...`, `sk-...`, `SecretRef`, and a Python exception: `0` plaintext leaks in `stdout` and `stderr`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Concise Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` | Creation (`293` L) | Pure ECS building blocks: `resolve_log_level`, `HealthProbeLogFilter`, enhanced `mask_secrets_processor` / `scrub_sensitive_*` (`password`, `token`, `secret`, `api_key`, `authorization`, `bearer`, `pat`, `jwt`, `ORCIA_BOOTSTRAP_TOKEN`, `eyJ...`, `sk-...`, `SecretRef`), `build_ecs_normalizer`, `build_json_processor_formatter`. |
| `packages/orcia-core/src/orcia_core/observability/logging.py` | Modification (`295` L) | Replacement of `PrintLoggerFactory` with `configure_logging(service, log_level, env, version)` unifying `structlog` + stdlib (`root`, `uvicorn`, `uvicorn.error`, `uvicorn.access`, `dramatiq`, `dbos`, `sqlalchemy`) on `stdout` via `_DynamicStdoutStream`, reactivation of loggers disabled by `fileConfig`, `ensure_logging_configured`, retention of `configure_structlog()` and `get_logger()`. |
| `packages/orcia-core/src/orcia_core/observability/__init__.py` | Modification | Export of `configure_logging`, `ensure_logging_configured`, `HealthProbeLogFilter`, and `resolve_log_level`. |
| `apps/api/src/orcia_api/main.py` | Modification | Replacement of `configure_structlog()` with `configure_logging(service="api")`. |
| `scripts/run_api.py` | Modification | Call to `configure_logging(service="api")` and `uvicorn.run(..., log_config=None)`. |
| `apps/worker/src/orcia_worker/` (`broker.py`, `roles.py`, `outbox_relay.py`, `dbos_workflow_runner.py`, `docling_indexer.py`, `codegraph_indexer.py`, `rag_reindexer.py`) | Modification | Logging configuration `ensure_logging_configured` / `configure_logging(service=os.environ.get("ORCIA_WORKER_ROLE", ...))` in CLI entry points and actors without breaking `docling` isolation. |
| `scripts/manage.py` | Modification | `create_bounded_log_handler` helper (`RotatingFileHandler`, `maxBytes=50 * 1024 * 1024`, `backupCount=3`) + `ORCIA_MANAGE_LOG_STDOUT=1` support. |
| `apps/web/package.json` & `pnpm-lock.yaml` | Modification | Removal of unused dependency `"pino"` and lockfile update (`pnpm install`). |
| `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` | Creation | Unit tests (single-line ECS JSON `stdout`, 0 `stderr`, JSON `exception`, `LOG_LEVEL`, `HealthProbeLogFilter`, `50 MB` rotation, absence of `pino`, `roles.py`). |
| `tests/security/test_story_7_0a_log_secret_masking.py` | Creation | Canary secret test (`NFR-SEC-4`) on `structlog`, `stdlib`, `ctx`, `ORCIA_BOOTSTRAP_TOKEN`, `Bearer`, `eyJ...`, `sk-...`, `SecretRef`, and Python exception. |
| `docs/implementation-artifacts/sprint-status.yaml` & `docs/product/capabilities.yaml` | Modification | `epic-7: in-progress`, `7-0a-...: done`, `CAP-202` updated (`status: partial`, `verification: runtime`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**:
  - `packages/orcia-core/src/orcia_core/observability/`: **`96.79%`** (`328` stmts, `5` miss, `108` branches, `9` brpart — `logging.py` at `99%`, `ecs_formatter.py` at `94%`, `otel_sqlalchemy.py` at `100%`) across `tests/unit/test_story_7_0a_*`, `tests/security/test_story_7_0a_*`, `test_story_3_2b_*`, and `test_orcia_core_and_api.py` (`25 passed`).
  - Targeted Story 7.0a + anti-patterns + secrets unit/security suite (`73 passed`); full suite `pytest tests/unit tests/security`: `603 passed`, `1` isolated out-of-scope failure under load (`test_pack_builder_fastapi_endpoints`, which passes `4 passed` in dedicated run; overall unit+security coverage alone without PG18 `tests/integration/` on `packages/orcia-core` is `84.46%` due to SQL adapters tested in Layer 2).
  - Frontend (`pnpm turbo run lint typecheck test`): **`9/9` tasks succeeded** (`@orcia/web`: `29` files, `128` tests `passed`).
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `0` errors (`935` compliant files).
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 408 source files`.
  - `lint-imports`: `5 contracts kept, 0 broken` (`451` files, `3005` dependencies).
  - `pnpm site:sync && pnpm site:check`: `OK` (`146` -> `147` reports after addition, `60/60` live capabilities tested).
  - `gitnexus detect-changes --scope all --repo .`: `Changes: 16 files, 18 symbols | Affected processes: 0 | Risk level: low`.

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a & 1b (Python Unit & Vitest)**: `test_story_7_0a_unified_ecs_logging_and_masking.py` (single-line ECS JSON, flattened exceptions, `LOG_LEVEL`, `/api/v1/health` and `/ready` filter, `50 MB` rotation, `roles.py`, `pino` removal) + `pnpm turbo run lint typecheck test`.
- **Layer 3 (Contracts & Isolation)**: `lint-imports` (`5/5` contracts kept) and `test_codebase_architectural_anti_patterns_audit.py`.
- **Security Layer (`tests/security/`)**: `test_story_7_0a_log_secret_masking.py` (`0` canary secret leaks on `stdout` and `stderr`) + non-regression `test_epic_18_sources_and_codegraph_security.py`.

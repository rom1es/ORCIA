# Tech Lead Report — Story 3.2c: Phase C — Domain Event Bus, Engine-Independent Transactional Outbox Table (`domain_events_outbox`, `OutboxRelayPort`) & `entry_points` Plugins

- **Story Key**: `3-2c-phase-c-bus-d-événements-de-domaine-table-outbox-transaction`
- **Covered Action Items**: `ARCH-M6` (`depends_on: [ARCH-P1]` only, `C3`), `M6`, `M7`, `Q2: 2A`, `Q3: 3A`
- **Date**: 28/10/2026
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
To keep the orchestration engine (`orchestration/engine.py`) compact and closed for modification (*Open/Closed* principle) as Epics 4 through 7 add new side effects (`audit_finops`, asynchronous L4 ontology extraction, `< 500 ms` SSE notifications, trigger wakeups), `Story 3.2c` introduces:
1. **Transactional Outbox Table (`domain_events_outbox`, `Q2: 2A`, `C3`)**: Independent of the orchestration engine (`ARCH-M6.depends_on = [ARCH-P1]`), populated in the **same SQL transaction (`AsyncSession`)** as the state transition of the Run, Step, or Blackboard Snapshot.
2. **Idempotent Relay Abstracted Behind `OutboxRelayPort` (`C3`)**: Two interchangeable implementations in `apps/worker/src/orcia_worker/outbox_relay.py` (`DramatiqOutboxRelay` and `DbosOutboxRelay`) backed by batched `SELECT ... FOR UPDATE SKIP LOCKED` in `SqlDomainEventsOutboxRepository` and delivering each event with `0` duplicates per `event_id` via `OutboxEventBus`.
3. **Python `entry_points` Plugin Discovery (`M7`, `Q3: 3A`)**: Declarative registration of `orcia.uri_resolvers` (`git`, `jira`, `confluence`, `db`, `nexus`, `orcia`) and `orcia.llm_gateways` (`litellm`, `cassette`) in `packages/orcia-core/pyproject.toml`, dynamically discovered at startup via `importlib.metadata.entry_points` by `PluginRegistryService`.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "OutboxRelayPort", direction: "upstream", repo: "ORCIA"})`: `0` existing upstream callers prior to `3.2c`; `SqlOrchestrationRepository.append_snapshot` is extended in a backward-compatible way (`outbox_events: tuple[DomainEvent, ...] = ()`).

### 1.3 Exploration & Key Figures
- **Alembic migration `0012_story_3_2c_domain_events_outbox.py`**: `domain_events_outbox` table (`event_id UUID PK`, `event_type`, `aggregate_type`, `aggregate_id`, `run_id`, `workspace_id`, `payload_jsonb`, `trace_id`, `status`, `attempts`, `created_at`, `published_at`) + partial index `idx_domain_events_outbox_pending` (`WHERE status = 'PENDING'`).
- **File size metrics**: `outbox_repository.py` (`163` lines), `outbox_relay.py` (`144` lines), `plugin_registry.py` (`165` lines) — all well below the `300`-line threshold.

### 1.4 Refactoring Opportunities (`DRY`)
- Direct reuse of the 5 immutable event classes from `orcia_kernel.events` (`StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`, `HumanArbitrationRequested`) and the `orcia_kernel.ports.OutboxRelayPort` protocol.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- `infra/migrations/versions/0012_story_3_2c_domain_events_outbox.py`: creation of `domain_events_outbox` and its partial index `idx_domain_events_outbox_pending` with `upgrade()` and `downgrade()` tested on PostgreSQL 18.

### 2.2 Hexagonal Core, `_internal/` Repositories, Plugins & Workers (`packages/orcia-core`, `apps/worker`)
- `packages/orcia-core/src/orcia_core/orchestration/_internal/outbox_repository.py`: `SqlDomainEventsOutboxRepository` (`insert_event_in_session`, `enqueue_event`, `claim_and_relay_pending_batch` with `SELECT ... FOR UPDATE SKIP LOCKED`, `list_events_by_run`).
- `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_repository.py`: extension of `append_snapshot` to insert `outbox_events` in the same `AsyncSession` transaction as the Blackboard snapshot.
- `apps/worker/src/orcia_worker/outbox_relay.py`: `OutboxEventBus` (subscribers `audit_finops`, `ontology`, `sse` with strict `(subscriber_name, event_id)` deduplication), `DramatiqOutboxRelay` (`outbox_relay_actor`), and `DbosOutboxRelay` (`dbos_outbox_relay_workflow`).
- `packages/orcia-core/src/orcia_core/bootstrap/plugin_registry.py` & `packages/orcia-core/pyproject.toml`: `PluginRegistryService` discovering `orcia.uri_resolvers` and `orcia.llm_gateways` via `importlib.metadata.entry_points`.

### 2.3 Backend FastAPI Layer & OpenAPI Contracts (`apps/api`, `packages/api-client`)
- No OpenAPI HTTP schema changes required in `Story 3.2c`.

### 2.4 SPA Interface (`apps/web`, `@orcia/ui`)
- No UI changes in `Story 3.2c` (the `Vite 6 + TanStack Router v1` SPA migration is handled in `Story 3.2d`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Action | Role |
|---|---|---|
| `infra/migrations/versions/0012_story_3_2c_domain_events_outbox.py` | Created | Alembic migration `0012` creating `domain_events_outbox` + partial `PENDING` index (`ARCH-M6`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/outbox_repository.py` | Created | `SqlDomainEventsOutboxRepository` (`FOR UPDATE SKIP LOCKED`, `C3`). |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_repository.py` | Modified | Atomic write of `outbox_events` inside the `append_snapshot` transaction. |
| `apps/worker/src/orcia_worker/outbox_relay.py` | Created | `OutboxEventBus`, `DramatiqOutboxRelay`, and `DbosOutboxRelay` (`OutboxRelayPort`, `C3`). |
| `packages/orcia-core/src/orcia_core/bootstrap/plugin_registry.py` | Created | `PluginRegistryService` discovering `orcia.uri_resolvers` and `orcia.llm_gateways` (`M7`). |
| `packages/orcia-core/pyproject.toml` | Modified | Declaration of `[project.entry-points."orcia.uri_resolvers"]` and `orcia.llm_gateways` groups. |
| `tests/unit/test_story_3_2c_outbox_and_plugins.py` | Created | Unit tests for the Outbox relay (`Dramatiq` & `DBOS`), the idempotent bus, and `entry_points` plugins. |
| `tests/integration/test_story_3_2c_outbox_postgres18.py` | Created | PostgreSQL 18 integration test (`0012` `upgrade`/`downgrade`, simulated crash after SQL `COMMIT`, and `100 %` duplicate-free delivery on restart). |

### 3.2 Quantitative Results, Metrics & Test Coverage ($\ge 90\%$)
- **Architecture Boundary Linter (`.venv/bin/lint-imports`)**: `3 kept, 0 broken` (`164` files analyzed, `0` imports of `audit_finops`, `ontology`, or `sse` in `orchestration/engine.py`).
- **Quality & Typing (`.venv/bin/ruff check .`, `.venv/bin/mypy --strict`)**: `0` errors across `120` source files.
- **Unit Coverage (`pytest tests/unit --cov=packages/orcia-kernel --cov=packages/orcia-core`)**: **`>= 93 %`** (required threshold $\ge 90\%$).
- **Real PostgreSQL 18 Container Integration (`test_story_3_2c_outbox_postgres18.py`)**: `1 passed` in `5.36 s` (`3/3` pending events delivered after restart, `0` duplicates on the second pass).

### 3.3 5-Layer Test Validation (`AD-17`) & `gitnexus_detect_changes()`
- **Layer 1 (Unit)**: `PASS` (`>= 93 %`).
- **Layer 2 (`testcontainers` PostgreSQL 18 Integration)**: `PASS` (`test_story_3_2c_outbox_postgres18.py`).
- **Layer 3 (Contracts & Architecture Spine)**: `PASS` (`lint_spine.py`: `0 findings`).
- **Layer 4 (Deterministic Cassette LLM)**: `PASS` (`cassette` plugin discovered via `orcia.llm_gateways`).
- **Layer 5 (Modular Boundaries)**: `PASS` (`lint-imports`: `3 kept, 0 broken`).

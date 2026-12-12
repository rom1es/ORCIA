# Technical Specification — Story 3.2c: Phase C — Domain Event Bus, Engine-Independent Transactional Outbox Table (`domain_events_outbox`) (`OutboxRelayPort`) & `entry_points` Plugins

- **Story Key**: `3-2c-phase-c-bus-d-événements-de-domaine-table-outbox-transaction`
- **Action Items**: `ARCH-M6` (`depends_on: [ARCH-P1]`), `M6`, `M7`, `Q2: 2A`, `Q3: 3A`, `C3`
- **Status**: `in-progress`

## 1. Objectives & Acceptance Criteria
1. **Alembic Migration `0012_story_3_2c_domain_events_outbox.py`**:
   - Creates in the `public` schema the `domain_events_outbox` table (`event_id UUID PRIMARY KEY`, `event_type`, `aggregate_type`, `aggregate_id`, `run_id`, `workspace_id`, `payload_jsonb`, `trace_id`, `status PENDING | PUBLISHED | FAILED`, `attempts`, `created_at`, `published_at`) with partial index `idx_domain_events_outbox_pending` on `status = 'PENDING'`.
2. **Transactional Publishing & `OutboxRelayPort` Relay (`C3`, `Q2: 2A`)**:
   - Writes immutable events (`StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`, `HumanArbitrationRequested`) in the **same SQL transaction (`AsyncSession`)** as the business mutation on `workflow_runs`, `step_executions`, or `blackboard_snapshots`.
   - Abstract idempotent relay behind `orcia_kernel.ports.OutboxRelayPort` with two implementations in `apps/worker/src/orcia_worker/outbox_relay.py` (`DramatiqOutboxRelay` and `DbosOutboxRelay`) using batched `SELECT ... FOR UPDATE SKIP LOCKED` and dispatching with zero duplicates (`0` duplicates per `event_id`) to decoupled subscribers (`audit_finops`, `ontology`, `sse`).
3. **Python `entry_points` Plugins (`M7`, `Q3: 3A`)**:
   - Declares `orcia.uri_resolvers` (`git`, `jira`, `confluence`, `db`, `nexus`, `orcia`) and `orcia.llm_gateways` (`litellm`, `cassette`) in `packages/orcia-core/pyproject.toml`.
   - Dynamic discovery via `importlib.metadata.entry_points` in `packages/orcia-core/src/orcia_core/bootstrap/plugin_registry.py`.

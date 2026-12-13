# Story 5.1 — Unified Notification Center (Personal & Team) & Atomic Claim + DEC-CONC-01

- **Date**: `2026-10-30`
- **Story / Sprint Key**: `5-1-centre-de-notifications-unifié-individuel-équipe-prise-en-ch` (`Epic 5`, including `DEC-CONC-01`)
- **Author / Context**: Implementation of the Unified Inbox (`task_notifications`), atomic presence lock (`lock:step:{step_execution_id}` `NX EX 900`), real-time SSE stream `/api/v1/events/stream` (`< 500 ms`), `@orcia/ui` component `<PresenceClaimPill />` (`UX-DR9`), and `ResourceLeasePort` with monotonic fencing tokens (`DEC-CONC-01`, `FR-2`, `NFR-PERF-2`, `AD-4`, `AD-19`, `AD-20`).
- **Associated Commits**: `working-tree`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Without real-time coordination among peers on the same team, two contributors risk arbitrating or editing the same paused step simultaneously (`WAITING_FOR_HUMAN_GATE`, `WAITING_FOR_HUMAN_ARBITRATION`, `WAITING_FOR_HUMAN_ANCHOR`), causing write conflicts and wasted cognitive effort.
- Likewise, at the multi-workflow orchestration level (`SUB_WORKFLOW` or parallel runs), two executions may attempt to concurrently modify the same shared resource (`resource_uri`) or trigger a parent-child deadlock (*cyclic wait*).

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `OutboxEventBus` (`apps/worker/src/orcia_worker/outbox_relay.py`): added the `"notifications"` subscriber (`notifications_queue`) with no breaking impact on the 4 existing subscribers (`search_indexer`, `sse_broadcaster`, `finops_projector`, `webhook_dispatcher`).
  - `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`): enriched with `<PresenceClaimPill />` and `ALL | PERSONAL | TEAM` filters.
- **Factorization Opportunities & Volume Control**:
  - Strict separation into 3 business modules `< 370` lines in `packages/orcia-core/src/orcia_core/orchestration/`:
    1. `presence_and_sse.py` (`335` lines): ports, Redis/SSE adapters, and `TaskNotificationEntity`.
    2. `notifications_and_claims.py` (`368` lines): `UnifiedNotificationAndClaimService` and idempotent Outbox consumption.
    3. `resource_leases.py` (`231` lines): `ResourceLeaseService` (`DEC-CONC-01`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/0021_story_5_1_task_notifications_and_resource_leases.py`)
- Addition of `claimed_by_user_id UUID` and `claimed_at TIMESTAMPTZ` on `step_executions`.
- Creation of `task_notifications` (`UUIDv7`, indexes on `(workspace_id, status)` and `(target_team_id, status)`).
- Creation of `resource_leases` (`UUIDv7`, `resource_uri UNIQUE`, `fencing_token BIGINT NOT NULL CHECK (fencing_token >= 1)`, `holder_run_id`, `holder_parent_run_id`).
- Full reversibility tested via `downgrade("0020_story_4_4_contract")` then `upgrade("head")` on `pgvector/pgvector:pg18`.

### 2.2 Hexagonal Business Core & Workers (`packages/orcia-kernel/`, `packages/orcia-core/`, `apps/worker/`)
- `orcia_kernel.connector_ports.ResourceLeasePort`: neutral lease protocol with monotonic fencing tokens (`DEC-CONC-01`).
- `ResourceLeaseService`: canonical sorted acquisition (`sorted(set(resource_uris))`), monotonic increment per `resource_uri`, `409 ERR_STALE_FENCING_TOKEN` rejection, and immediate parent-child cyclic wait detection (`409 ERR_CYCLIC_RESOURCE_WAIT_DETECTED`).
- `UnifiedNotificationAndClaimService`: atomic lock `lock:step:{step_execution_id}` (`NX EX 900`), expiration / `Force Unclaim` after 15 min (`900 s`), `403 ERR_OBSERVER_MODE_READ_ONLY` rejection, and `< 500 ms` SSE broadcast.

### 2.3 API Backend Layer (`apps/api/`)
- Endpoints in `apps/api/src/orcia_api/routers/inbox_and_leases.py`:
  - `GET /api/v1/inbox/notifications`
  - `POST /api/v1/tasks/{task_id}/claim` & `POST /api/v1/tasks/{task_id}/release`
  - `POST /api/v1/runs/{run_id}/steps/{step_id}/claim`
  - `GET /api/v1/events/stream` (`text/event-stream`)
  - `POST /api/v1/resource-leases/acquire` & `POST /api/v1/resource-leases/fenced-write`

### 2.4 Direction C User Interface (`packages/ui/` & `apps/web/`)
- `<PresenceClaimPill />` (`packages/ui/src/primitives/PresenceClaimPill.tsx`): 3 states (`UNCLAIMED`, `CLAIMED_BY_ME`, `CLAIMED_BY_PEER` with `0.85` opacity and `Forcer la libération (15m)` button).
- `InboxFeaturePanel` (`apps/web/src/features/inbox/index.tsx`): `Toutes / Individuelles / Équipe` filters, amber badge, and interactive claim handling.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0021_story_5_1_task_notifications_and_resource_leases.py` | Created | `task_notifications`, `resource_leases` tables and `claimed_*` columns on `step_executions` |
| `packages/orcia-kernel/src/orcia_kernel/connector_ports.py` | Modified | Added `ResourceLeaseRecord` and `ResourceLeasePort` (`DEC-CONC-01`) |
| `packages/orcia-core/src/orcia_core/orchestration/presence_and_sse.py` | Created | `StepPresenceLockPort`, `SseBroadcastPort`, `TaskNotificationEntity` ports/adapters |
| `packages/orcia-core/src/orcia_core/orchestration/notifications_and_claims.py` | Created | `UnifiedNotificationAndClaimService` (Outbox, Claim, 15m Release, Observer Guard) |
| `packages/orcia-core/src/orcia_core/orchestration/resource_leases.py` | Created | `ResourceLeaseService` (canonical sorting, monotonic fencing, `SUB_WORKFLOW` deadlock detection) |
| `apps/api/src/orcia_api/routers/inbox_and_leases.py` | Created | REST + SSE routes `/api/v1/inbox/*`, `/api/v1/tasks/*`, `/api/v1/events/stream`, `/api/v1/resource-leases/*` |
| `packages/ui/src/primitives/PresenceClaimPill.tsx` | Created | `<PresenceClaimPill />` component (`UX-DR9`) |
| `tests/unit/test_story_5_1_notifications_claim_and_resource_leases.py` | Created | Unit, API, SSE, and PG18 `testcontainers` migration tests |

### 3.2 Quantitative Results, Metrics & Quality
- **Measured SSE broadcast**: `< 2 ms` in memory (target `< 500 ms` `NFR-PERF-2`).
- **`test_story_5_1_notifications_claim_and_resource_leases.py` tests**: `4 passed` (including `pgvector/pgvector:pg18`).

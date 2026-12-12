# Technical Specification — Story 5.1: Unified Notification Center (Individual & Team), Atomic Claiming (`Claim`), `< 500 ms` SSE Presence Lock & `DEC-CONC-01` (`ResourceLeasePort`)

- **Story Key**: `5-1-centre-de-notifications-unifié-individuel-équipe-prise-en-ch`
- **Related Action Item**: `DEC-CONC-01` (Amendment A2 — `ResourceLeasePort`, `resource_leases` table, monotonic fencing token, canonical acquisition order & parent-child `SUB_WORKFLOW` cyclic wait detection)
- **Epic**: Epic 5 — Real-Time Notification Center (`< 500ms`), Multi-Run Supervision, Unified Multi-Level Workspace Control Center (`/workspaces`) & Mobile Companion Experience
- **References**: `FR-2`, `FR-7`, `AD-4`, `AD-17`, `AD-19`, `UX-DR2`, `UX-DR9`, `UX-DR11`, `NFR-PERF-2`, `DEC-CONC-01`

## 1. Functional & Architectural Objectives

1. **Alembic Migration `0021_story_5_1_task_notifications_and_resource_leases.py`**:
   - Creation of the `task_notifications` table (`id` UUIDv7 PK, `workspace_id`, `target_team_id`, `target_user_id`, `run_id`, `step_execution_id`, `notification_type`, `scope_kind`, `title`, `summary`, `status`, `claimed_by_user_id`, `claimed_by_display_name`, `claimed_at`, `lock_expires_at`, `source_event_id` UNIQUE for Outbox idempotency, `created_at`).
   - Addition of `claimed_by_user_id UUID NULL` and `claimed_at TIMESTAMPTZ NULL` to `step_executions` (`ALTER TABLE step_executions ADD COLUMN IF NOT EXISTS ...`).
   - Creation of the `resource_leases` table (`id` UUIDv7 PK, `resource_uri` UNIQUE, `resource_class`, `holder_run_id`, `holder_root_run_id`, `holder_parent_run_id`, `holder_step_execution_id`, `fencing_token` monotonic BIGINT `> 0`, `acquired_at`, `expires_at`).
2. **Unified Notification Center, Outbox Subscriber & `< 500 ms` SSE Atomic Presence Lock (`AD-4`, `UX-DR9`, `UX-DR11`)**:
   - Idempotent Outbox subscriber automatically creating a notification in `task_notifications` from `HumanArbitrationRequested`, `GateEvaluated`, `StepCompleted` (`WAITING_FOR_HUMAN_*`), or authorization/staleness alerts (`0` duplicates per `source_event_id`).
   - Atomic claiming (`POST /api/v1/tasks/{task_id}/claim` and `POST /api/v1/runs/{run_id}/steps/{step_id}/claim`) acquiring `SET lock:step:{step_execution_id} {user_id} NX EX 900`, persisting `claimed_by_user_id`, and broadcasting `task.claim.locked` over Redis Pub/Sub `channel:workspace:{ws_id}` and `/api/v1/events/stream` in `< 500 ms`.
   - Support for `Force Unclaim` after `15 minutes` (`900 s`) of inactivity or by a `TEAM_LEAD` / `PLATFORM_ADMIN`.
3. **Shared Resource Leases, Fencing Token & Parent-Child Cycle Detection (`DEC-CONC-01`, `AD-4`)**:
   - Definition of `ResourceLeasePort` in `orcia_kernel.connector_ports` (re-exported in `orcia_kernel.ports`).
   - Implementation of `ResourceLeaseService` (in-memory and PostgreSQL 18 SQL `resource_leases`) guaranteeing:
     - a strictly monotonic fencing token (`fencing_token`) rejecting any write to a connector carrying a stale token (`ERR_STALE_FENCING_TOKEN` `HTTP 409`),
     - multi-resource acquisition in **canonical order** (`sorted(set(resource_uris))`) to eliminate cross deadlocks,
     - immediate detection of **parent-child cyclic waits (`SUB_WORKFLOW`)** when a child sub-workflow attempts to acquire a lease held by a waiting ancestor (`ERR_CYCLIC_RESOURCE_WAIT_DETECTED` `HTTP 409`),
     - automatic takeover of an expired lease (`expires_at <= now`) with `fencing_token` increment.
4. **`@orcia/ui` `<PresenceClaimPill />` Component (`UX-DR9`) & `InboxFeaturePanel` (`apps/web/src/features/inbox/`)**:
   - States `UNCLAIMED` (`Claim`), `CLAIMED_BY_ME` (`🔒 Claimed by you` + `Release`), `CLAIMED_BY_PEER` (`🔒 In progress: {name}`, `85%` opacity, + `Force Takeover (15m)`).
   - Filters by scope (*All*, *Mine*, *My Team*) and by type, with an `aria-live="polite"` region.

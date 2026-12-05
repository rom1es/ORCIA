- source_plan: `docs/implementation-artifacts/tickets/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Wire `AssistantProcessLauncherService` in-memory fallback (`_execute_in_process_until_wait_async`) to `AdaptiveHumanGateService` via DI port when DBOS durable backend is unavailable.
  evidence: `assistant_process_launcher.py:247-272` has no `human_service` dependency injected; adding a new public constructor parameter is outside the current story's diff scope.
- source_plan: `docs/implementation-artifacts/tickets/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Add an Alembic partial unique index on `gate_evaluations (run_id, step_execution_id) WHERE gate_type = 'HUMAN' AND status = 'PENDING_HUMAN_REVIEW'` to eliminate concurrent DBOS bridge TOCTOU races.
  evidence: `human_gate_bridge.py` performs application-level deduplication; adding a PG18 partial unique index requires a new Alembic DDL migration outside this story's scope.
- source_plan: `docs/implementation-artifacts/tickets/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md`
  summary: Purge residual hardcoded `PAYBUILD-101` / `MCIA-101` issues from `AtlassianJiraConnector._issues` (`orcia_connectors/adapters/atlassian_jira.py:37-44`).
  evidence: `ACTION_ITEM-33.2` AC (`R-CORE-10`) targets `MultiProjectJiraStagedActionService` (`jira_actions.py`), whereas `AtlassianJiraConnector` is an outside-scope connector adapter.

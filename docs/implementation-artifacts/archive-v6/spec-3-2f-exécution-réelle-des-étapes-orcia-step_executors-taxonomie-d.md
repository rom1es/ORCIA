# Implementation Specification — Story 3.2f: Real Step Execution (`orcia.step_executors`), Connector Error Taxonomy (`ConnectorInvoker`) & Finance Vertical Validation (`DEC-P0-EXEC`, `PROC-01`)

- **Story Key**: `3-2f-exécution-réelle-des-étapes-orcia-step_executors-taxonomie-d`
- **Covered Action Items**: `DEC-P0-EXEC` (`P0`), `PROC-01` (`P0`)
- **Prior Gap Closure**: Formal closure of gap `EC-1` documented in the `Story 3.2b` Tech Lead report ([`3-2b-...-tech-lead-report.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/tech-lead-reports/3-2b-persistance-sqlalchemy-async-et-instrumentation-opentelemetry-tech-lead-report.md)).
- **Status**: `done`

---

## 1. Acceptance Criteria (`AC-F1` to `AC-F6`)

- **`AC-F1` (`PROC-01`, `P0-3`)**: Dynamic registry `orcia.step_executors` (`StepExecutorPort` in `orcia_kernel.ports`) and 6 real executors (`AGENT` via `LLMPort` / `DeterministicCassetteLLM`, `SKILL`, `SUB_WORKFLOW`, `HUMAN_TASK` with pause `WAITING_FOR_HUMAN_ARBITRATION` and resume via `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/resume`, `HTTP_ACTION` via `ConnectorInvoker`, `POST_ACTION_VERIFICATION`).
- **`AC-F2`**: Complete removal of simulated strings (`0` occurrences of `simulated` in `packages/orcia-core/src/orcia_core/orchestration/`) and removal of `_recover_pending_workflows` and `_ACTIVE_ENGINE` (`0` occurrences in `packages/` and `apps/`).
- **`AC-F3` & `AC-F4`**: `ConnectorInvoker` (`packages/orcia-core/src/orcia_core/orchestration/connector_invoker.py`) and connector error taxonomy (`TransientInfraError(retry_after_s)`, `RateLimitedError`, `UpstreamTimeoutError`, `FunctionalConnectorError`, `PolicyDeniedError`, `PermanentInfraError`) with `Retry-After` honoring, `0` retries on `FunctionalConnectorError` / `PolicyDeniedError` (transitions to `WAITING_FOR_HUMAN_ARBITRATION`), circuit breaker per `(connector_scheme, target_host)` (`CLOSED` $\to$ `OPEN` $\to$ `HALF_OPEN`), preservation of `idempotency_key` across retries, budget accounting (`max_agent_retries`, `max_cost_usd`), and secret scrubbing (`NFR-SEC-4`).
- **`AC-F5`**: Non-SDLC vertical validation "Invoice Reconciliation" (Finance / Invoice Reconciliation) executed end-to-end to `COMPLETED` in `core-without-sdlc` mode (`tests/fixtures/plugins/finance_reconciliation_plugin.py`).
- **`AC-F6`**: 5-layer quality (`AD-17`), unit coverage $\ge 90\%$, `lint-imports` (`0 broken`), `mypy --strict` (`0 issue`), real PostgreSQL 18 container test (`tests/integration/test_story_3_2f_real_api_run_and_restart_postgres18.py`).

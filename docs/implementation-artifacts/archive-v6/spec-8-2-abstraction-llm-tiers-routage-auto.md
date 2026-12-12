# Implementation Specification — Story 8.2: LLM Cognitive Tiers Abstraction (`simple|medium|complex|auto`), Effort & Deterministic Routing (`AD-21`, `PROC-01`)

- **Story Key**: `8-2-abstraction-llm-tiers-routage-auto`
- **Epic**: `Epic 8` (`AD-21`, `AD-10`, `AD-12`, `PROC-01`)

## 1. Acceptance Criteria & Invariants
1. **Abstract Cognitive Tiers & Effort (`UX-DR17`)**:
   - Workflows and the user interface exclusively handle `inference_tier IN ('simple', 'medium', 'complex', 'auto')` and `effort IN ('default', 'fast', 'balanced', 'deep')`; no physical model name is hardcoded in DAGs.
2. **Deterministic `auto` Escalation & DBOS Idempotency (`inference_attempts`)**:
   - In `auto` mode, `simple -> medium -> complex` escalation persists each sub-attempt in `inference_attempts` via an idempotency key `"{run_id}:{step_execution_id}:attempt-{idx}"`.
   - During DBOS replay after a crash/restart, already recorded attempts are re-read without re-invoking the LLM.
3. **`AD-10` Orthogonality, Hierarchical Quotas & Pinning (`409`)**:
   - `assert_model_orthogonality` check between generator model and evaluator model.
   - Hierarchical budget ceilings (`GLOBAL -> BU -> TEAM -> WORKSPACE`).
   - Deletion of a mapping pinned by an active run is rejected with `HTTP 409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS` (`reject`, `drain`, `force` modes).
4. **`PROC-01` Proof**:
   - Complete durable cycle verified: start -> `auto` escalation (`simple` -> `medium`) -> human arbitration pause -> replay after restart (`0` LLM duplicates) -> resume -> `COMPLETED`.

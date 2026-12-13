# Implementation Specification — Story 8.1: 6-Verb Hierarchical Authorization Model (`RBAC/ABAC`), Bounded Delegation & Anti-Lockout (`AD-21`)

- **Story Key**: `8-1-modele-habilitations-rbac-abac-actions-hierarchie`
- **Epic**: `Epic 8` (`AD-21`)
- **Covered Action Items**: `ACTION_ITEM-8.1` (priority `DENY` & `inheritance_block`), `ACTION_ITEM-8.2` (contextual ABAC conditions on `execute`), `ACTION_ITEM-8.3` (`hidden_when_unauthorized` `HTTP 404` vs passive discovery `locked: true`)

## 1. Acceptance Criteria & Invariants
1. **6 Atomic Verbs (`create, read, update, delete, execute, grant`)**:
   - Hierarchical evaluation along `org -> bu -> team -> workspace -> pack -> resource`.
   - Explicit `DENY` takes precedence over any inherited or direct `ALLOW` (`ACTION_ITEM-8.1`).
   - `inheritance_block: true` cuts off upward inheritance on `C3` confidential scopes (`ACTION_ITEM-8.1`).
2. **ABAC Conditions on `execute` (`ACTION_ITEM-8.2`)**:
   - Evaluation of `allowed_environments` / `env` and `max_tokens_per_run`.
3. **Isolation of `execute` without `read` & Opacity (`ACTION_ITEM-8.3`)**:
   - A subject with `execute` without `read` can execute the resource, but any attempt to read its secret configuration raises `HTTP 403 ERR_SECRET_CONFIG_READ_DENIED`.
   - `hidden_when_unauthorized: true` raises `HTTP 404 ERR_RESOURCE_NOT_FOUND` (no existence leak).
   - Otherwise, passive discovery returns `locked: true`, `can_request_access: true`, and allows emitting `AccessRequested` to `domain_events_outbox`.
4. **Delegation Confinement (`grant`) & Anti-Lockout (`AD-21`)**:
   - $\text{Delegated Rights} \subseteq \text{Held Rights}$: any escalation attempt raises `HTTP 403 ERR_GRANT_ESCALATION_FORBIDDEN`.
   - Forbidden to delete or revoke the last active `PLATFORM_ADMIN` or disable the last authentication method (`HTTP 422 ERR_ADMIN_LOCKOUT_PREVENTED`).
   - Revocation at `@DBOS.step` boundary (`enforce_step_boundary_execution_guard`).

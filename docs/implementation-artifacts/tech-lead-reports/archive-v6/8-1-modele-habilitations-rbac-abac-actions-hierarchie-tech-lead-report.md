# Story 8.1 — 6-Verb Hierarchical Authorization Model (`RBAC/ABAC`), Bounded Delegation & Anti-Lockout (`AD-21`)

- **Date**: 2026-10-30
- **Story / Sprint Key**: `8-1-modele-habilitations-rbac-abac-actions-hierarchie` (`Epic 8`)
- **Author / Context**: Enterprise governance with 6 atomic verbs (`create, read, update, delete, execute, grant`), closure of tickets `ACTION_ITEM-8.1` (`DENY` precedence & `inheritance_block`), `ACTION_ITEM-8.2` (ABAC conditions on `execute`), and `ACTION_ITEM-8.3` (`hidden_when_unauthorized` `HTTP 404` vs passive discovery `locked: true`), delegation confinement (`grant`), anti-lockout (`422`), and revocation at `@DBOS.step` boundary (`AD-6`, `AD-19`, `AD-21`).
- **Associated Commits**: `Epic 8`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- The initial 5-catalog-permission model covered basic discovery and execution, but post-Day 0 governance (`/settings/*`) required a unified 6-verb model (`create, read, update, delete, execute, grant`) evaluated hierarchically along `org -> bu -> team -> workspace -> pack -> resource`.
- It was also necessary to guarantee strict isolation between `execute` and `read` on secrets, mathematical confinement of delegation ($\text{Delegated rights} \subseteq \text{Held rights}$), prevention of any administrator self-lockout (`ERR_ADMIN_LOCKOUT_PREVENTED`), and effective revocation at the boundary of each `@DBOS.step`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Analysis performed on `orcia_core.permissions` (`evaluator.py`, `errors.py`, `service.py`) with `repo: "ORCIA"`; non-breaking extension via `hierarchical_rbac.py`.
- **Exploration & Key Metrics (Database / Containers / Benchmark)**:
  - `role_permission_grants` table indexed on `(subject_type, subject_id, scope_path)` and partial index on `effect = 'DENY' OR inheritance_block = TRUE`.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - Full closure of `ACTION_ITEM-8.1`, `ACTION_ITEM-8.2`, and `ACTION_ITEM-8.3` in `HierarchicalRbacService`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py`:
  - `role_permission_grants` table (`UUIDv7`, `subject_type`, `subject_id`, `scope_path`, `verb`, `effect`, `inheritance_block`, `conditions_jsonb`, `hidden_when_unauthorized`, `granted_by_user_id`).

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py`:
  - `HierarchicalRbacService` (`resolve_effective_verbs`, `evaluate_resource_access`, `delegate_grant`, `revoke_grant`, `enforce_step_boundary_execution_guard`, `request_access`).
  - Outbox events `PermissionGranted`, `PermissionRevoked`, and `AccessRequested` in `packages/orcia-kernel/src/orcia_kernel/events.py`.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/settings_and_studio.py`:
  - `POST /api/v1/settings/iam/evaluate` and `POST /api/v1/settings/iam/grants` with RFC 9457 envelopes (`403 ERR_GRANT_ESCALATION_FORBIDDEN`, `403 ERR_SECRET_CONFIG_READ_DENIED`, `404 ERR_RESOURCE_NOT_FOUND`, `422 ERR_ADMIN_LOCKOUT_PREVENTED`).

### 2.4 User Interface & Experience (`apps/web/`)
- `packages/ui/src/primitives/PermissionGuard.tsx`:
  - Declarative guard supporting `hiddenWhenUnauthorized` and the passive locked state with Outbox access request triggering.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py` | Created | `role_permission_grants` table and indexes |
| `packages/orcia-core/src/orcia_core/permissions/hierarchical_rbac.py` | Created | 6-verb RBAC/ABAC engine, bounded delegation, anti-lockout |
| `packages/ui/src/primitives/PermissionGuard.tsx` | Created | `<PermissionGuard />` UI primitive |
| `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` | Created | Unit, Hypothesis, and HTTP tests for Story 8.1 |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `91.48%` ($\ge 90\%$ required).
- **Static Quality & Architecture**: `ruff` (`0 warnings`), `mypy --strict` (`0 errors`), `lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0 findings`).

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layers 1 to 5**: `DENY` / `inheritance_block` precedence invariants proven with Hypothesis, OpenAPI 3.1 `0-diff` contracts + Schemathesis validated, Vitest tests on `<PermissionGuard />` passing.

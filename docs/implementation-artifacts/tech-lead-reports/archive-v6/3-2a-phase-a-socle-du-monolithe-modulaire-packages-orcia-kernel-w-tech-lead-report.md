# Tech Lead Report — Analysis & Implementation: Story 3.2a (Phase A — Modular Monolith Foundation `packages/orcia-kernel`, 4-Package `uv` Workspace, Breaking the 3 Cycles, `schemas/` & `<domain>/errors.py` Decoupling, Single Composition Root & `import-linter` Guardrail)

- **Story / Ticket ID**: `3-2a-phase-a-socle-du-monolithe-modulaire-packages-orcia-kernel-w`
- **Parent Epic**: `Epic 3 — Cockpit "Human-Led", Adaptive Assistant Agent, Durable Orchestration Engine & Fractal Sub-Workflows (SUB_WORKFLOW <= 3)`
- **Open Date**: `2026-10-27`
- **Close Date**: `2026-10-27`
- **Author (Role)**: `Tech Lead / Senior Developer Agent`
- **Status**: `Done`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Functional Context & Business Problem
The stack audit ([`stack-review-2026-10-27.md`](../../planning-artifacts/research/stack-review-2026-10-27.md), gaps `E2`, `E4`) and the modularity analysis ([`modularity-analysis-2026-10-27.md`](../../planning-artifacts/research/modularity-analysis-2026-10-27.md), tracks `M1..M5`) revealed that the initial implementation of Epics 1, 2, and early Epic 3 relied on a single root `pyproject.toml` without an automated architecture guardrail (`import-linter`), resulting in growing cross-cutting coupling:
1. **Three cross-domain dependency cycles in `packages/orcia-core`**:
   - `blackboard` $\leftrightarrow$ `orchestration` (`blackboard/models.py` imported `WorkflowExecutionRegime` and `WorkflowStepType` from `orchestration/models.py`, while `orchestration/engine.py` imported `blackboard/models.py` and `blackboard/store.py`).
   - `catalog` $\leftrightarrow$ `bootstrap` (`catalog/__init__.py` imported `DEFAULT_CATALOG_ITEM_SEEDS`, `DEFAULT_CUSTOMIZATION_OVERRIDE_SEEDS`, `DEFAULT_WORKFLOW_DEFINITION_SEEDS` from `bootstrap/seeder.py`, while `bootstrap` imported `catalog`).
   - `permissions` $\leftrightarrow$ `bootstrap` (`permissions/__init__.py` imported `DEFAULT_ORG_UNIT_SEEDS`, `DEFAULT_WORKSPACE_DATASOURCE_SEEDS`, `DEFAULT_WORKSPACE_SEEDS` from `bootstrap/seeder.py` and `permissions/broker.py` imported `bootstrap/permission_broker_seeds.py`, while `bootstrap` imported `permissions`).
2. **`CRITICAL` hotspot on `domain/exceptions.py`** (`378` lines, **59 direct dependent symbols** across 35 files), forcing every domain to modify a single central file.
3. **HTTP layer leakage into the domain core**: 10 REST Pydantic schema files (`2 060` lines) housed in `packages/orcia-core/src/orcia_core/schemas/` instead of `apps/api/src/orcia_api/schemas/`.
4. **Three module-load singletons instantiated** in `apps/api/src/orcia_api/routers/{auth,catalog,orchestration}.py` (`_DEFAULT_AUTH_SERVICE`, `_DEFAULT_CATALOG_SERVICE`, `_DEFAULT_ORCHESTRATION_SERVICE`) and `InMemory*` classes mixed into production code.

### 1.2 GitNexus Impact Analysis & Existing Code Mapping
- **GitNexus commands executed (`repo: "ORCIA"`)**:
  - `gitnexus_impact({target: "OrciaDomainError", direction: "upstream", repo: "ORCIA"})` $\rightarrow$ **`risk: CRITICAL`**, `impactedCount: 59` direct callers (`d=1`) spread across 35 files (`catalog`, `permissions`, `bootstrap`, `ontology`, `rag`, `orchestration`, `blackboard`, `apps/api`).
  - `gitnexus_impact({target: "orchestration/engine.py", direction: "upstream", repo: "ORCIA"})` $\rightarrow$ `risk: LOW`, `impactedCount: 3` (`orchestration/__init__.py`, `orchestration/run_lock_service.py`, `orchestration/seeds.py`).
- **Mitigation against the `CRITICAL` risk on `OrciaDomainError`**:
  - Extraction of the root class `OrciaDomainError`, `LocalizedErrorCopy`, `ERROR_CATALOG`, `resolve_locale`, and `get_localized_error_text` into `packages/orcia-kernel/src/orcia_kernel/errors.py`.
  - Creation of a `<domain>/errors.py` module across the 9 domains of `packages/orcia-core` (`permissions/errors.py`, `catalog/errors.py`, `bootstrap/errors.py`, `ontology/errors.py`, `rag/errors.py`, `orchestration/errors.py`, `blackboard/errors.py`, `gates/errors.py`, `audit_finops/errors.py`) inheriting from `orcia_kernel.errors.OrciaDomainError`.
  - Creation of the centralized RFC 9457 HTTP registry in `apps/api/src/orcia_api/errors/registry.py`.

### 1.3 Key Figures & Volume
- **Target `uv` packages (`Q1 = 1A`)**: `4` packages (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api`, `apps/worker`).
- **HTTP schema files moved (`M3`)**: `10` files (`2 060` lines) transferred from `packages/orcia-core/src/orcia_core/schemas/` to `apps/api/src/orcia_api/schemas/`.
- **Cross-domain cycles eliminated (`M1`, `M2`)**: `3 -> 0`.
- **`_DEFAULT_*_SERVICE` singletons in routers (`M5`)**: `3 -> 0`.

---

## 2. Implementation Plan (Target Architecture)

### 2.1 Data Schema & Alembic Migrations
- No SQL migrations in `Story 3.2a` (Phase A = pure modular restructuring with `0` infrastructure changes; SQLAlchemy 2.1 persistence and Outbox table `0012` are delivered in `3.2b` and `3.2c`).

### 2.2 Shared Kernel `packages/orcia-kernel` & Breaking the 3 Cycles (`packages/orcia-core`)
- **`packages/orcia-kernel/src/orcia_kernel/`** (`0` domain dependencies, `0` framework):
  - `ids.py`: `new_uuid7()`, `new_uuid7_str()`, `is_valid_uuid7()`, `extract_uuid7_timestamp_ms()`, `compute_bytes_sha256()`.
  - `enums.py`: `StepExecutionStatus`, `StepExecutionState`, `WorkflowStepType`, `WorkflowExecutionRegime`, `MemlogMarkerType`, `SnapshotBranchStatus`, `SupportedLocale`, `DEFAULT_LOCALE`, `ExecutionMode`.
  - `errors.py`: `OrciaDomainError`, `LocalizedErrorCopy`, `ERROR_CATALOG`, `register_domain_error_catalog()`, `resolve_locale()`, `get_localized_error_text()`, and cross-cutting errors (`ResourceNotFoundError`, `ValidationDomainError`, `ObserverModeReadOnlyError`, `ScopeAccessDeniedError`, `HumanAnchorRequiredError`, `ReadSourceDeniedError`, `ModelOrthogonalityViolationError`).
  - `events.py`: `DomainEvent`, `StepCompleted`, `ArtifactProduced`, `GateEvaluated`, `RunTerminated`, `HumanArbitrationRequested`.
  - `ports.py`: `ClockPort`, `ObjectStoragePort`, `BlackboardPort`, `OutboxRelayPort`, `LLMPort`, `SandboxPort`.
- **Breaking the 3 cycles in `packages/orcia-core/src/orcia_core/`**:
  1. `blackboard/models.py` imports `StepExecutionStatus`, `WorkflowExecutionRegime`, `WorkflowStepType`, `MemlogMarkerType`, `SnapshotBranchStatus` from `orcia_kernel.enums` (`0` imports from `orchestration`).
  2. `catalog/seeds.py` holds `CatalogItemSeed`, `WorkflowDefinitionSeed`, `CustomizationOverrideSeed` and their `DEFAULT_*_SEEDS` tuples (`0` imports from `bootstrap` in `catalog`).
  3. `permissions/seeds.py` holds `OrgUnitSeed`, `WorkspaceSeed`, `WorkspaceDatasourceSeed`, `PermissionBrokerPolicySeed`, `PermissionBrokerTicketSeed` and their `DEFAULT_*_SEEDS` tuples (`0` imports from `bootstrap` in `permissions`).

### 2.3 Backend API Layer, HTTP Schemas, RFC 9457 Registry & Composition Root (`apps/api/`)
- **`apps/api/src/orcia_api/schemas/`**: hosts the 10 HTTP/OpenAPI DTO modules (`auth_and_org.py`, `blackboard.py`, `bootstrap.py`, `catalog.py`, `ontology_and_rag.py`, `orchestration.py`, `permission_broker.py`, `problem_details.py`, `shell.py`, `__init__.py`).
- **`apps/api/src/orcia_api/errors/registry.py`**: RFC 9457 HTTP registry mapping `OrciaDomainError` and the 21 per-domain errors to `ProblemDetails`.
- **`apps/api/src/orcia_api/dependencies.py` & `main.py`**: single Composition Root with `app_lifespan` / `initialize_app_services` initializing `app.state` and `get_*_service` injected into all routers (`0` `_DEFAULT_*_SERVICE` singletons).
- **`tests/unit/fakes/in_memory_stores.py`**: isolation of `InMemoryCasObjectStore`, `InMemoryRevocationStore`, `InMemoryOutboxRelay`, `InMemoryObjectStorageFake`, `DeterministicClockFake`, and `InMemorySandboxFake`.
- **`import-linter` contracts (`pyproject.toml`)**: automated verification of layer ordering (`orcia_api / orcia_worker -> orcia_core -> orcia_kernel`), absence of cross-domain cycles, and prohibition of frameworks in `orcia_kernel` and `orcia_core.domain` / `orcia_core.ports`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created, Moved, or Modified Files

| File | Action | Lines | Role |
| :--- | :--- | :---: | :--- |
| `packages/orcia-kernel/pyproject.toml` | Created | `17` | `orcia-kernel` package manifest (`uuid-utils` + stdlib). |
| `packages/orcia-kernel/src/orcia_kernel/{__init__,ids,enums,errors,events,ports}.py` | Created | `895` (`6` files, max `230` l.) | Pure shared kernel (`UUIDv7`, `SHA-256`, cross-cutting enums, `OrciaDomainError`, Outbox events, `BlackboardPort` / `OutboxRelayPort` / `LLMPort` / `ObjectStoragePort` / `SandboxPort` / `ClockPort` ports). |
| `packages/orcia-core/pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml`, `pyproject.toml` | Created / Modified | `258` | 4-package `uv` workspace + 3 `import-linter` contracts (`AD-19`). |
| `packages/orcia-core/src/orcia_core/<domain>/errors.py` (`9` domains) | Created | `348` (`9` files, max `75` l.) | Decentralized domain exceptions inheriting from `OrciaDomainError` (`domain/exceptions.py` deleted). |
| `packages/orcia-core/src/orcia_core/{catalog,permissions}/seeds.py` | Created | `580` (`2` files, max `297` l.) | Reference seeds moved back into `catalog` and `permissions` to eliminate cycles with `bootstrap`. |
| `apps/api/src/orcia_api/schemas/*.py` (`10` files) | Moved | `2 060` | HTTP/OpenAPI schemas moved out of `packages/orcia-core` into `apps/api`. |
| `apps/api/src/orcia_api/errors/{__init__,registry}.py` | Created | `175` | Centralized RFC 9457 HTTP registry (`21` error classes mapped). |
| `apps/api/src/orcia_api/dependencies.py` & `main.py` | Created / Modified | `229` | Single Composition Root (`app_lifespan`, `initialize_app_services`, `get_*_service`); removal of the `3` `_DEFAULT_*_SERVICE` singletons in routers. |
| `tests/unit/fakes/{__init__,in_memory_stores}.py` | Created | `149` | Isolation of `InMemory*` stores and adapters for unit tests. |
| `tests/unit/test_story_3_2a_modular_monolith_kernel.py` | Created | `314` | Unit and architectural test suite covering `AC1..AC7`. |

### 3.2 Metrics & Test Coverage

- **`import-linter` contracts (`.venv/bin/lint-imports`)**: `142 files analyzed, 593 dependencies — 3 contracts kept, 0 broken`.
- **Quality & Strict Typing**:
  - `.venv/bin/ruff check .`: `0` errors.
  - `.venv/bin/ruff format --check .`: `241 files already formatted`.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 104 source files`.
- **Unit Coverage (`.venv/bin/pytest tests/unit --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90`)**:
  - `54 passed` (`0` failures).
  - Global coverage: **`94.56 %`** ($\ge 90\%$ required), including **`99.0 %`** on `packages/orcia-kernel`.
- **OpenAPI `0-diff` Contract & TypeScript Tests (`pnpm turbo run lint typecheck test`)**:
  - `.venv/bin/python scripts/export_openapi.py --check`: `0-diff` verified.
  - `.venv/bin/pytest tests/contract -q`: `2 passed`.
  - `pnpm turbo run lint typecheck test`: `9/9 tasks successful` (`25/25` Vitest tests passed).
- **GitNexus graph analysis (`gitnexus_detect_changes`)**: `67` modified/moved files verified, `0` remaining cross-domain cycles.

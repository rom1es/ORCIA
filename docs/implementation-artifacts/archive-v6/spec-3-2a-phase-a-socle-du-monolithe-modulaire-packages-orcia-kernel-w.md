---
title: 'Story 3.2a: Phase A — Modular Monolith Foundation (packages/orcia-kernel), 4-Package uv Workspace, Breaking the 3 Cycles, Decoupling schemas/ & <domain>/errors.py, Single Composition Root & import-linter Guardrail'
type: 'feature'
created: '2026-10-27'
status: 'done'
route: 'dispatch'
baseline_commit: '16703ba' # pragma: allowlist secret
review_loop_iteration: 1
context:
  - '{project-root}/AGENTS.md'
  - '{project-root}/docs/implementation-artifacts/epic-3-context.md'
  - '{project-root}/docs/planning-artifacts/sprint-change-proposal-2026-10-27.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The Python repository currently groups `packages/orcia-core`, `apps/api`, and `apps/worker` into a single `pyproject.toml` without mechanical enforcement of architectural boundaries (`E4`). GitNexus analysis identified a `CRITICAL` hotspot on `orcia_core/domain/exceptions.py` (59 direct dependents), 3 dependency cycles across business domains (`blackboard ↔ orchestration`, `catalog ↔ bootstrap`, `permissions ↔ bootstrap`), 10 HTTP schema files (`orcia_core/schemas/`, `2,060` lines) coupled to the business core, and 3 import-time singletons (`_DEFAULT_*_SERVICE`) in FastAPI routers (`E2`, `M1..M5`).

**Approach:** Extract the kernel package `packages/orcia-kernel` (`orcia_kernel`: `ids.py`, `enums.py`, `errors.py`, `events.py`, `ports.py` including `OutboxRelayPort` and `BlackboardPort`), structure the 4-package `uv` workspace (`packages/orcia-kernel`, `packages/orcia-core`, `apps/api`, `apps/worker`), break the 3 cross-domain cycles (`catalog/seeds.py`, `permissions/seeds.py`, `orcia_kernel.enums`), move the 10 HTTP DTO files into `apps/api/src/orcia_api/schemas/`, split domain exceptions per domain in `<domain>/errors.py` with a centralized RFC 9457 HTTP registry in `apps/api/src/orcia_api/errors/registry.py`, isolate `InMemory*` stores into `tests/unit/fakes/`, remove the 3 `_DEFAULT_*_SERVICE` singletons in favor of a single Composition Root (`lifespan` + `apps/api/src/orcia_api/dependencies.py`), and lock the whole structure via `import-linter` (`lint-imports` at `0` violations).

## Boundaries & Constraints

**Always:**
- Ensure `packages/orcia-kernel` (`orcia_kernel`) imports no domain from `orcia_core` and no framework (`fastapi`, `sqlalchemy`, `dramatiq`, `dbos`, `redis`, `litellm`).
- Eliminate the 3 cross-domain cycles (`blackboard ↔ orchestration`, `catalog ↔ bootstrap`, `permissions ↔ bootstrap`).
- Move the 10 HTTP schema files to `apps/api/src/orcia_api/schemas/` and define domain errors in `packages/orcia-core/src/orcia_core/<domain>/errors.py` inheriting from `orcia_kernel.errors.OrciaDomainError`.
- Wire all services in the Composition Root (`lifespan` in `apps/api/src/orcia_api/main.py` and `Depends(get_*_service)` in `apps/api/src/orcia_api/dependencies.py`), with no `_DEFAULT_*_SERVICE` singleton instantiated at import time in routers.
- Isolate `InMemory*` implementations in `tests/unit/fakes/`.
- Pass `.venv/bin/lint-imports` (`import-linter`) with `0` broken contracts.

**Never:**
- Never import `orcia_api` or `orcia_worker` from `orcia_core` or `orcia_kernel`.
- Never leave a cycle between peer domains of `orcia_core`.
- Never break OpenAPI 3.1 routes or existing unit tests for Stories `1.1..3.2`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| `import-linter` check (`lint-imports`) | Complete import graph (`orcia_kernel`, `orcia_core`, `orcia_api`, `orcia_worker`) | `0 broken contracts` across the 4 contracts (`layers`, `domain_cycles`, `internal_encapsulation`, `forbidden_frameworks`) | Blocking failure (`exit code != 0`) on forbidden import |
| Per-domain RFC 9457 error resolution | `<domain>/errors.py` exception raised in a business service | `apps/api/src/orcia_api/errors/registry.py` and `trace_and_error.py` produce localized (`fr`/`en`) `application/problem+json` envelope with `trace_id` | Fallback `500 ERR_INTERNAL_SERVER_ERROR` if unknown error |
| FastAPI Composition Root (`lifespan` + `Depends`) | HTTP request on `/api/v1/auth/*`, `/api/v1/catalog/*`, `/api/v1/orchestration/*` | Services resolved from `request.app.state` via `orcia_api.dependencies.get_*_service` (`0` `_DEFAULT_*_SERVICE` singleton in routers) | Safe lazy initialization on `app.state` if called outside lifespan |
| `orcia_kernel` primitives (`ids`, `enums`, `events`, `ports`, `errors`) | Calling `new_uuid7_str()`, `compute_bytes_sha256()`, creating immutable Outbox events (`StepCompleted`, etc.) | Monotonic UUIDv7 generation, deterministic SHA-256 hashing, frozen serializable events | Typed `OrciaDomainError` |

</frozen-after-approval>

## Code Map

- `packages/orcia-kernel/pyproject.toml` & `packages/orcia-kernel/src/orcia_kernel/{__init__,ids,enums,errors,events,ports}.py` -- Minimal shared kernel (`0` business dependency).
- `packages/orcia-core/pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml`, `pyproject.toml` -- 4-package `uv` workspace and `import-linter` configuration.
- `packages/orcia-core/src/orcia_core/{permissions,catalog,bootstrap,ontology,rag,orchestration,blackboard}/errors.py` -- Per-domain business exceptions inheriting from `orcia_kernel.errors.OrciaDomainError`.
- `packages/orcia-core/src/orcia_core/catalog/seeds.py` & `packages/orcia-core/src/orcia_core/permissions/seeds.py` -- Seed extraction to break the `catalog ↔ bootstrap` and `permissions ↔ bootstrap` cycles.
- `apps/api/src/orcia_api/schemas/` -- The 10 HTTP/OpenAPI schema modules moved out of `orcia_core`.
- `apps/api/src/orcia_api/errors/registry.py` & `apps/api/src/orcia_api/dependencies.py` -- RFC 9457 HTTP registry and FastAPI Composition Root.
- `tests/unit/fakes/in_memory_stores.py` -- `InMemoryCasObjectStore` and `InMemoryRevocationStore` isolated for unit tests.
- `tests/unit/test_story_3_2a_modular_monolith_kernel.py` -- Unit test suite dedicated to Story 3.2a (`orcia_kernel`, cycle breaking, `lint-imports`, Composition Root, RFC 9457 registry).

## Tasks & Acceptance

**Execution:**
- [ ] `packages/orcia-kernel/` -- Create the `orcia-kernel` package (`ids.py`, `enums.py`, `errors.py`, `events.py`, `ports.py` with `BlackboardPort`, `OutboxRelayPort`, `LLMPort`, `ObjectStoragePort`, `SandboxPort`, `ClockPort`).
- [ ] `pyproject.toml`, `packages/orcia-core/pyproject.toml`, `apps/api/pyproject.toml`, `apps/worker/pyproject.toml` -- Configure the 4-package `uv` workspace, align minimum versions (`P3`), and declare `import-linter` contracts (`P4`).
- [ ] `packages/orcia-core/src/orcia_core/{catalog,permissions}/seeds.py` & `blackboard/models.py` -- Break the 3 cross-domain cycles (`M1`, `M2`).
- [ ] `packages/orcia-core/src/orcia_core/<domaine>/errors.py` & `apps/api/src/orcia_api/errors/registry.py` -- Split `domain/exceptions.py` by domain and centralize the RFC 9457 HTTP registry (`M4`).
- [ ] `apps/api/src/orcia_api/schemas/` -- Move the 10 HTTP schema files from `packages/orcia-core/src/orcia_core/schemas/` to `apps/api/src/orcia_api/schemas/` (`M3`).
- [ ] `apps/api/src/orcia_api/dependencies.py`, `main.py` & `tests/unit/fakes/` -- Remove the 3 `_DEFAULT_*_SERVICE` singletons in routers, wire `lifespan` + `Depends(get_*_service)`, and isolate `InMemory*` in `tests/unit/fakes/` (`M5`).
- [ ] `tests/unit/test_story_3_2a_modular_monolith_kernel.py` -- Verify via automated tests `orcia_kernel`, absence of cycles, `lint-imports` (`0` violations), error registry, and coverage $\ge 90\%$.

**Acceptance Criteria:**
- Given the 4-package `uv` workspace (`orcia-kernel`, `orcia-core`, `orcia-api`, `orcia-worker`), when `lint-imports` runs, then layer ordering (`orcia_kernel <- orcia_core <- orcia_api/orcia_worker`), absence of the 3 cross-domain cycles, encapsulation of `_internal/`, and absence of frameworks in `orcia_kernel` pass with `0` violations.
- Given the HTTP schemas moved to `apps/api/src/orcia_api/schemas/` and errors in `<domain>/errors.py`, when the FastAPI API starts via `lifespan` and `dependencies.py`, then no router instantiates a `_DEFAULT_*_SERVICE` singleton at import time and the OpenAPI 3.1 contract remains at `0 diff`.

## Verification

**Commands:**
- `.venv/bin/lint-imports` -- expected: `0 broken contracts`
- `.venv/bin/ruff check . && .venv/bin/ruff format --check .` -- expected: `0 errors`
- `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker` -- expected: `Success: no issues found`
- `.venv/bin/pytest --cov=packages/orcia-kernel --cov=packages/orcia-core --cov-fail-under=90` -- expected: `passed, coverage >= 90%`
- `pnpm turbo run lint typecheck test` -- expected: `0 errors`

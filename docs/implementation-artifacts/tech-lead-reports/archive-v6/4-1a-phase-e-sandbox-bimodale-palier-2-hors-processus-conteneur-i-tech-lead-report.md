# Tech Lead Implementation Report — Story 4.1a: Phase E — Out-of-Process Tier 2 Bimodal Sandbox (`gVisor/Rootless` Isolated Container, `< 60 s`, `1024 MB`, `--network=none`) & Separation of the 5 Deployment Roles (`Docling` Isolation)

- **Story Key**: `4-1a-phase-e-sandbox-bimodale-palier-2-hors-processus-conteneur-i`
- **Associated Action**: `ARCH-P5`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunk-Based Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **Date**: `2026-10-30`
- **Author**: Tech Lead / Senior Dev (`Amelia`, `Sophie` & `Karim`)
- **Status**: `done`
- **Architecture & UX References**: `FR-17`, `FR-29`, `AD-9`, `AD-18`, `AD-19`, `P5`, `M8`, `M9`, `Q3: 3A`, `Q5`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business & Technical Context and Problem Statement
The Tier 1 Sandbox (`TIER_1_WASM`, `< 5,000 ms`, `256 MB`, delivered in `Story 4.1`) is ideal for pure deterministic validations (JSON/YAML schemas, ontology axioms, static *Pattern Drift* detection). However, running unit test suites (`pytest`, `vitest`), type checkers (`mypy`, `tsc`), or linters (`ruff`) as part of heavy Deterministic Gates and the closed-loop TDD auto-remediation cycle (`Red -> Green`, `UJ-12`) requires a higher time and memory budget (`< 60 s`, `1,024 MB`) as well as a full isolated networkless POSIX execution environment (`--network=none`) without depending on host Linux `user namespaces` on Kubernetes (`bubblewrap`).

At the same time, modularity analysis (`M9`, `AD-19`) revealed that loading `Docling 2.91.0` (and its PDF vision/layout models) inside the same process as the FastAPI API or the `DBOS Transact` orchestration worker risks degrading real-time latency (`SSE < 500 ms`, step transition `< 1 s`).

`Story 4.1a` (`ARCH-P5`) resolves both issues:
1. **Out-of-Process Bimodal Sandbox (Tier 1 + Tier 2)**:
   - Implementation of `ContainerSandboxRunner` and `infra/sandbox/tier2_runner.py` for Tier 2 (`TIER_2_CONTAINER`: `--network=none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=256m`, `--memory=1024m`, `--cpus=2.0`, `--pids-limit=64`, hardware timeout `< 60,000 ms`, read-only CAS mount), allowing execution of `pytest`, `ruff`, `mypy`, `tsc`, and `vitest` and certification of a TDD sequence `Red` (failure reproducing the bug before the patch) $\rightarrow$ `Green` (`100%` pass after the patch).
   - Implementation of `BimodalSandboxAdapter` dynamically routing `TIER_1_WASM` to `SubprocessTier1SandboxAdapter` (`< 5 s / 256 MB`) and `TIER_2_CONTAINER` to `ContainerSandboxRunner` (`< 60 s / 1,024 MB`).
2. **Separation of the 5 Operational Deployment Roles & `Docling` Isolation**:
   - Declaration of the optional extra `orcia-worker[indexing]` in `apps/worker/pyproject.toml`.
   - Lazy loading in `apps/worker/src/orcia_worker/__init__.py` and creation of `apps/worker/src/orcia_worker/roles.py` defining the 5 roles (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`).
   - Update of `infra/docker/docker-compose.yml` with the 5 deployment roles and addition of **`import-linter` Contract 5** forbidding any import of `docling` or `orcia_worker.docling_indexer` from `orcia_api`, `orcia_core.orchestration`, and `orcia_worker.dbos_workflow_runner`.

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_context({name: "SubprocessTier1SandboxAdapter", repo: "ORCIA"})` & `gitnexus_impact({target: "SubprocessTier1SandboxAdapter", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`2` importing files in `orcia_core/gates/`). Introducing `ContainerSandboxRunner` and `BimodalSandboxAdapter` in `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py` extends `SandboxPort` without breaking any existing callers.

### 1.3 Exploration & Key Figures
- **Tier 2 Isolation Constraints (`AD-9`, `P5`)**:
  - Container arguments: `--network=none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=256m`, `--memory=1024m`, `--cpus=2.0`, `--pids-limit=64`, `--security-opt=no-new-privileges:true`.
  - Hardware timeout: `60,000 ms` (`exit_code = 124` $\rightarrow$ `UpstreamTimeoutError`).
  - Supported tools (whitelist of executables allowed in Tier 2): `pytest`, `ruff`, `mypy`, `tsc`, `vitest`.

### 1.4 Factorization Opportunities (`DRY`) & Technical Debt
- Reuse of `classify_sandbox_failure` (`packages/orcia-core/src/orcia_core/gates/sandbox.py`) to uniformly classify timeouts (`124` $\rightarrow$ `UpstreamTimeoutError`) and isolation violations (`126`, `137` $\rightarrow$ `PolicyDeniedError`) across Tiers 1 and 2.

---

## 2. Implementation Plan

### 2.1 Worker Packaging, `import-linter` & `docker-compose.yml` (`apps/worker/`, `infra/docker/`, `pyproject.toml`)
- Update of `apps/worker/pyproject.toml` with `[project.optional-dependencies] indexing = ["docling>=2.91.0", "tree-sitter>=0.24.0"]`.
- Creation of `apps/worker/src/orcia_worker/roles.py` formalizing the 5 roles (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`) and isolating `docling_indexer` from `worker-orchestration` loading.
- Update of `infra/docker/docker-compose.yml` with the 5 application services.
- Addition of Contract 5 in `pyproject.toml` (`AD-19 Contract 5: API and Orchestration never import docling`).

### 2.2 Out-of-Process Tier 2 Runner & TDD `Red -> Green` Verifier (`infra/sandbox/tier2_runner.py`, `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py`)
- Creation of `infra/sandbox/tier2_runner.py`: out-of-process isolated runner for `TIER_2_CONTAINER` mounting the CAS snapshot read-only, copying the test workspace into an ephemeral `256 MB` `/tmp`, blocking network (`socket` disabled -> `exit_code 126`), capping RAM at `1,024 MB` (`exit_code 137`), and executing `pytest`/`ruff`/`mypy`/`tsc`/`vitest` or a full TDD `Red -> Green` cycle.
- Creation of `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py`: `ContainerSandboxRunner`, `BimodalSandboxAdapter`, `TddRemediationCheckInput`, `TddRemediationCheckResult`.
- Integration of `BimodalSandboxAdapter` into `DeterministicGateService` and `SkillStepExecutor`.

### 2.3 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Addition of `POST /api/v1/gates/sandbox/tier2/tdd-verify` and `GET /api/v1/gates/sandbox/deployment-roles` routes in `apps/api/src/orcia_api/routers/gates.py` and `schemas/gates.py`.
- Regeneration of the OpenAPI 3.1 SDK (`0-diff`).

### 2.4 Unit & Integration Tests (`tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py`)
- Verification of Tier 2 isolation (`--network=none`, `--read-only`, `--tmpfs`, `--memory=1024m`, `--pids-limit=64`, timeout `< 60 s`), real `pytest` `Red -> Green` execution on a read-only CAS snapshot, the 5 deployment roles, and `lint-imports` Contract 5 isolating `Docling`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created or Modified Files

| File | Action | Lines | Role & Responsibility |
| :--- | :--- | :---: | :--- |
| `infra/sandbox/tier2_runner.py` | Created | `265` | Out-of-process Tier 2 runner (`TIER_2_CONTAINER`: `--network=none` $\rightarrow$ `exit_code 126`, `1,024 MB` memory cap $\rightarrow$ `exit_code 137`, ephemeral `256 MB` `/tmp`, `pytest`/`ruff`/`mypy`/`tsc`/`vitest` tools, TDD `Red -> Green` cycle on read-only CAS snapshot). |
| `packages/orcia-core/src/orcia_core/gates/tier2_sandbox.py` | Created | `346` | `ContainerSandboxSpec`, `build_tier2_container_cli_args`, `ContainerSandboxRunner`, `BimodalSandboxAdapter`, `TddRemediationCheckInput`/`Result`, and canonical specification of the 5 operational deployment roles (`CANONICAL_DEPLOYMENT_ROLES`, `verify_role_process_isolation`). |
| `apps/worker/src/orcia_worker/roles.py` | Created | `23` | Entry point for worker-side operational roles (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`). |
| `apps/worker/src/orcia_worker/__init__.py` | Modified | `42` | Lazy loading (`__getattr__`) of `docling_indexer` so that `api`, `worker-orchestration`, `trigger-dispatcher`, and `sandbox-runner` roles never load `Docling` into `sys.modules`. |
| `apps/worker/pyproject.toml` | Modified | `27` | Declaration of the optional extra `[project.optional-dependencies] indexing = ["docling>=2.91.0", "tree-sitter>=0.24.0"]`. |
| `pyproject.toml` | Modified | `149` | Addition of **`import-linter` Contract 5** (`AD-19 Contract 5: API and Orchestration never import docling (Story 4.1a)`). |
| `infra/docker/docker-compose.yml` | Modified | `124` | Declaration of the 5 application services matching the 5 deployment roles (`api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`). |
| `packages/orcia-core/src/orcia_core/gates/deterministic.py` | Modified | `265` | Default wiring to `BimodalSandboxAdapter` and addition of `verify_tdd_red_green()`. |
| `apps/api/src/orcia_api/schemas/gates.py` | Modified | `223` | HTTP/OpenAPI transport schemas `Tier2TddRemediationVerifyRequest`/`Response` and `DeploymentRoleListResponse`. |
| `apps/api/src/orcia_api/routers/gates.py` | Modified | `135` | Endpoints `POST /api/v1/gates/sandbox/tier2/tdd-verify` (with `READ_ONLY_OBSERVER` guard) and `GET /api/v1/gates/sandbox/deployment-roles`. |
| `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py` | Created | `191` | Test suite covering the Tier 1/Tier 2 Bimodal Sandbox, network/FS/timeout/memory isolation, closed-loop TDD `Red -> Green` on an immutable CAS snapshot, the 5 deployment roles, and `Docling` isolation. |

### 3.2 Validation of the 5 Test Layers (`AD-17`) & Quality

- **Layer 1 — Static Quality & Modular Boundaries (`AD-19`)**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0` errors.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `Success: no issues found in 144 source files`.
  - `.venv/bin/lint-imports`: `5 contracts kept, 0 broken` (including the new **Contract 5** isolating `Docling`).
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: `0 findings`.
- **Layer 2 — Unit Tests & Global Coverage (`>= 90%`)**:
  - `.venv/bin/pytest tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py`: `3 passed`.
  - Global coverage across `packages/orcia-kernel` + `packages/orcia-core`: **`91.93%`** (`>= 90%` required), including **`91%`** on `gates/tier2_sandbox.py` and **`98%`** on `gates/deterministic.py`.
- **Layer 3 — Out-of-Process Integration & CAS Immutability**:
  - Real isolated subprocess execution (`infra/sandbox/tier2_runner.py`) of `pytest` and `ruff` on a read-only CAS snapshot (`0o555`), verifying that no CAS file is altered after the `Red -> Green` cycle.
- **Layer 4 — OpenAPI 3.1 Contracts & TypeScript Turborepo (`0-diff`)**:
  - `.venv/bin/python scripts/export_openapi.py`: `@orcia/api-client` SDK regenerated (`0-diff`).
  - `pnpm turbo run lint typecheck test`: `9/9` tasks succeeded.
- **Layer 5 — Post-Implementation GitNexus Graph Analysis**:
  - `gitnexus analyze` + `gitnexus_detect_changes({scope: "all", repo: "ORCIA"})`: graph up to date with no boundary regression.

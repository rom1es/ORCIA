# Tech Lead Analysis & Implementation Report — Story 11.4: System Business Pack `packages/orcia-pack-builder` (Processes 1 to 4, *What-If* Simulation, Tier 1b `Starlark` Certification `< 2 ms` & Workspace Promotion)

> **Status**: `DONE`
> **Date**: `2026-10-31`
> **Author**: Tech Lead / Senior Dev Agent
> **References**: [`epics.md` (Story 11.4)](../../planning-artifacts/epics.md#L1333-L1349) · [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md) · [`DESIGN.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md) · [`EXPERIENCE.md`](../../planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md)

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Coding)

### 1.1 Functional Context & Problem Statement
To enable ORCIA to expand into new business domains (Finance, Legal, HR, Retail, Ops, Cyber) without polluting `orcia-kernel` or `orcia-core` (`AD-20`) and without ever compiling third-party tools to WASI (`AD-9`), **Story 11.4** delivers the System Business Pack **`packages/orcia-pack-builder`** bundling **4 specialized agents** (`@Architecte-Métier-Pack`, `@Ingénieur-Prompt-et-Workflow`, `@Certificateur-Sécurité-et-Sandbox`, `@Rédacteur-Documentation-Orcia`) and the **first 4 governed processes**:
1. **Process 1 (`create-business-pack`)**:
   - Requires a **`✍️ Ancrage Humain Violet`** business intent (`human_authored_required: true`, $\ge 30$ characters, otherwise rejected with `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED` `AD-3`);
   - Structures the **`DIRECTIVE ➔ NORM ➔ MECHANISM`** causal chain of the base glossary (`AD-7`), human profiles, agents, and processes;
   - Validates the `pack.yaml` manifest in Tier 1a Sandbox (`< 5 s`) and all `.star` business rules in Tier 1b (`StarlarkMechanismSandbox` `< 2 ms`);
   - Generates the complete directory tree of a target Business Pack (`packages/orcia-pack-{pack_slug}/`) with `0` writes to `packages/orcia-kernel` or `packages/orcia-core` (`AD-20`).
2. **Process 2 (`evolve-business-pack`)**:
   - Executes ***What-If*** impact simulation (`ImpactSimulator`, `AD-7`) to identify all Workspaces and Processes impacted by the new `@vX.Y.Z` version without ever altering the `run-lock.json` of active runs.
3. **Process 3 (`certify-pack-tool`)**:
   - Primarily certifies deterministic business rules via **`StarlarkMechanismSandbox`** (**Tier 1b `starlark-pyo3` + linear $O(n)$ anti-ReDoS `< 2 ms`** on `passing_test_payload` / `failing_test_payload` vectors);
   - Or executes TDD tests and security audits for a heavy tool inside **`sandbox-runner` Tier 2** (`TIER_2_CONTAINER`, `gVisor/Podman rootless --network=none < 60 s`, `AD-9`).
4. **Process 4 (`export-from-workspace-to-pack`)**:
   - Automatically scrubs any local reference (`workspace_id`, `local://`, `SecretRef`, internal emails/URLs) before promoting a proven agent, process, norm, or Starlark mechanism from a Workspace into a new revision of the Business Pack.

### 1.2 GitNexus Impact Analysis
- **Query `gitnexus_query({query: "pack-builder ImpactSimulator StarlarkMechanismSandbox pack.yaml create-business-pack", repo: "ORCIA"})`**:
  - Identifies `StarlarkMechanismSandbox` (`packages/orcia-core/src/orcia_core/gates/_internal/starlark_sandbox.py`), `DnaStarlarkAndGlossaryLifecycleService` (`Story 11.2`), and `orcia_pack_sdlc` (`packages/orcia-pack-sdlc/src/orcia_pack_sdlc/__init__.py`).
- **Analysis `gitnexus_impact({target: "StarlarkMechanismSandbox", direction: "upstream", repo: "ORCIA"})`**:
  - `LOW` risk (`2` upstream callers: `gates/__init__.py` and `dna_starlark_and_glossary_lifecycle.py`).

### 1.3 Refactoring Opportunities & Size Control
- Creation of the isolated Python package `packages/orcia-pack-builder/` (`src/orcia_pack_builder/__init__.py`, `pack.yaml`, `pyproject.toml`) registered in `pyproject.toml` and verified by `import-linter` (`AD-20 Contract 4` extended to forbid any import of `orcia_pack_builder` from `orcia_kernel` or `orcia_core`).
- Creation of the orchestration service `packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py` (`< 390` lines) directly reusing `StarlarkMechanismSandbox`.

---

## 2. Implementation Plan

### 2.1 System Package `packages/orcia-pack-builder` (`AD-20`)
- Declarative manifest `packages/orcia-pack-builder/pack.yaml` and Python package `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py` declaring the 4 specialized agents and 5 governed processes (`create-business-pack`, `evolve-business-pack`, `certify-pack-tool`, `export-from-workspace-to-pack`, `generate-and-attach-help`).

### 2.2 Hexagonal Core (`packages/orcia-core`)
- Module [`pack_builder_processes.py`](../../../../packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py):
  - `PackBuilderSystemService` implementing:
    - `create_business_pack(...)` (Process 1: mandatory violet human anchor, `DIRECTIVE ➔ NORM ➔ MECHANISM` DNA chain, Tier 1a manifest validation `< 5 s` + Tier 1b `.star` rules `< 2 ms`, generation of the `packages/orcia-pack-{slug}/` tree without touching `orcia-kernel`/`orcia-core`);
    - `evolve_business_pack_what_if(...)` (Process 2: *What-If* impact report by Workspace/Process and strict preservation of active `run-lock.json` files);
    - `certify_pack_tool(...)` (Process 3: `TIER_1B_STARLARK` certification `< 2 ms` on `PASS`/`FAIL` vectors or `TIER_2_CONTAINER` `--network=none < 60 s`);
    - `export_from_workspace_to_pack(...)` (Process 4: deterministic scrubbing of workspace IDs, `SecretRef`, and `local://` paths prior to promotion).

### 2.3 FastAPI Backend (`apps/api`)
- Pydantic v2 schemas [`epic11_pack_builder.py`](../../../../apps/api/src/orcia_api/schemas/epic11_pack_builder.py) and router [`epic11_pack_builder.py`](../../../../apps/api/src/orcia_api/routers/epic11_pack_builder.py) exposing `/api/v1/pack-builder/manifest`, `/api/v1/pack-builder/processes/create-pack`, `/api/v1/pack-builder/processes/evolve-what-if`, `/api/v1/pack-builder/processes/certify-tool`, `/api/v1/pack-builder/processes/export-from-workspace`.

### 2.4 Direction C SPA Interface (`@orcia/ui`)
- Primitive [`PackBuilderProcessesStudioView.tsx`](../../../../packages/ui/src/primitives/PackBuilderProcessesStudioView.tsx) displaying the 4 specialized agents, the Violet Human Anchor (`#6D28D9`), the 4 studio processes, the *What-If* report, and the Tier 1b / Tier 2 test certificate.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created / Modified Files
| File | Kind | Role |
| :--- | :--- | :--- |
| `packages/orcia-pack-builder/pack.yaml` | Created | Declarative manifest for the system pack `orcia-pack-builder` |
| `packages/orcia-pack-builder/pyproject.toml` | Created | Metadata and `entry_points` (`orcia.packs`) of the system pack |
| `packages/orcia-pack-builder/src/orcia_pack_builder/__init__.py` | Created | Definition of the 4 agents and 5 governed processes (`AD-20`) |
| `packages/orcia-core/src/orcia_core/orchestration/pack_builder_processes.py` | Created | `PackBuilderSystemService` (Processes 1 to 4) |
| `apps/api/src/orcia_api/schemas/epic11_pack_builder.py` | Created | Story 11.4 Pydantic v2 HTTP/OpenAPI schemas |
| `apps/api/src/orcia_api/routers/epic11_pack_builder.py` | Created | FastAPI `/api/v1/pack-builder/*` endpoints |
| `packages/ui/src/primitives/PackBuilderProcessesStudioView.tsx` | Created | Direction C primitive for the `orcia-pack-builder` Studio |
| `tests/unit/test_epic_11_story_11_4_pack_builder_processes.py` | Created | Unit tests for Processes 1 to 4 + `AD-20` isolation |
| `tests/integration/test_story_11_4_pack_builder_postgres18_s3.py` | Created | PostgreSQL 18 + SeaweedFS S3 (`testcontainers`) integration tests |

### 3.2 5-Layer Test Validation (`AD-17`) & Boundaries (`AD-19` / `AD-20`)
- `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: `0` errors.
- `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core packages/orcia-pack-sdlc packages/orcia-pack-builder apps/api apps/worker`: `0` errors.
- `.venv/bin/lint-imports`: `5 contracts kept, 0 broken` (`orcia_pack_builder` included in `AD-19` and `AD-20` isolation contracts).
- `.venv/bin/pytest tests/unit/test_epic_11_story_11_4_pack_builder_processes.py tests/integration/test_story_11_4_pack_builder_postgres18_s3.py`: 100% green.
- `pnpm turbo run lint typecheck test`: 100% green.

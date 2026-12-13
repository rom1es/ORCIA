# Implementation Specification — Story 4.1a: Phase E — Bimodal Out-of-Process Tier 2 Sandbox (`gVisor/Rootless < 60 s / 1024 MB / --network=none`) & Separation of the 5 Deployment Roles (`Docling` Isolation)

- **Story Key**: `4-1a-phase-e-sandbox-bimodale-palier-2-hors-processus-conteneur-i`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunked Cognitive Validation & Execution Ecosystem
- **Related Actions**: `ARCH-P5`
- **Status**: `done`
- **References**: `FR-17`, `FR-29`, `AD-9`, `AD-18`, `AD-19`, `P5`, `M8`, `M9`, `Q3: 3A`, `Q5`

---

## 1. Objective & Scope

1. **Tier 2 Out-of-Process Sandbox (`TIER_2_CONTAINER`, `ContainerSandboxRunner` & `BimodalSandboxAdapter`, `infra/sandbox/tier2_runner.py`)**:
   - Complements the Tier 1 Sandbox (`TIER_1_WASM`, `< 5,000 ms`, `256 MB`) with an out-of-process Tier 2 runner (`TIER_2_CONTAINER`, `< 60,000 ms`, `1,024 MB`, `--network=none`, `--read-only`, `--tmpfs /tmp:rw,noexec,nosuid,size=256m`, `--cpus=2.0`, `--pids-limit=64`, `runsc` gVisor runtime in Kubernetes or rootless `podman`/`docker`).
   - Mounts the CAS snapshot (`SeaweedFS`) read-only and executes heavy verification tools (`pytest`, `ruff`, `mypy`, `tsc`, `vitest`) needed by TDD self-remediation loops (`Red -> Green`, `UJ-12`).
   - Formally verifies the TDD cycle (`Red`: the test reproducing the bug fails before the fix with `exit_code != 0`; `Green`: the test passes at `100%` after applying the fix with `exit_code == 0`).
2. **Separation of the 5 Operational Deployment Roles & `Docling` Isolation (`M9`, `AD-19`)**:
   - `apps/worker/pyproject.toml` declares the optional extra `orcia-worker[indexing]` (`docling>=2.91.0`, `tree-sitter>=0.24.0`).
   - `apps/worker/src/orcia_worker/roles.py` formalizes and validates the **5 deployment roles** run from the same container image:
     1. `api` (FastAPI REST + SSE, without `Docling`).
     2. `worker-orchestration` (DBOS Transact + Outbox Relay, without `Docling`).
     3. `worker-indexing` (Dramatiq + `orcia-worker[indexing]` with `Docling` + `tree-sitter`).
     4. `trigger-dispatcher` (Webhooks, Log Sink, Cron).
     5. `sandbox-runner` (Wasmtime Tier 1 `< 5 s` & Isolated Container Tier 2 `< 60 s`).
   - `infra/docker/docker-compose.yml` configures the 5 corresponding application services.
   - `pyproject.toml` adds **`import-linter` Contract 5** (`AD-19 Contract 5: API and Orchestration never import docling`) ensuring `orcia_api`, `orcia_core.orchestration`, and `orcia_worker.dbos_workflow_runner` never import `docling` or `orcia_worker.docling_indexer`.

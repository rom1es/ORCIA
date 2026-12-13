# Story 18.4 — `docker-compose.yml` Infrastructure (Isolated `:ro` `gitnexus-mcp`), Capabilities Registry (`CAP-180`) & `AD-17` Validation

- **Date**: `2026-11-14`
- **Story / Sprint Key**: `18-4-infrastructure-docker-compose-gitnexus-mcp-volume-dedie-et-registre-capacites` (`Epic 18`)
- **Capability(ies)**: `CAP-054`, `CAP-080`, `CAP-180` — classification: `feature` / `hygiene`
- **Author / Context**: Hardening and integration into `infra/docker/docker-compose.yml` of the `gitnexus-mcp` MCP sidecar (`ghcr.io/abhigyanpatwari/gitnexus:latest`, `mcp --http --port 8095`) with strict privilege separation (`worker-indexing` writes to the `gitnexus_graphs` volume, `gitnexus-mcp` mounts it read-only `:ro` on an isolated internal network `codegraph-internal` with no Git tokens and no host-exposed port, `Arbitrages 5A` & `6A`), full registration of `CAP-180` and route/API surfaces in `docs/product/capabilities.yaml`, update of `docs/implementation-artifacts/tech-lead-reports/README.md`, `/showcase` sync (`pnpm site:sync && pnpm site:check`), and end-to-end validation of the `AD-17` pyramid (Layers 1 to 5 + Security).
- **Associated Commits**: `feat(epic-18): Story 18.4 - sidecar docker gitnexus-mcp lecture seule, registre CAP-180 et validation complete AD-17`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Isolation & Sovereign Deployment (`Arbitrage 5A` & `6A`)**:
  1. `infra/docker/docker-compose.yml` (`142` lines) orchestrates 8 containers (`postgres`, `redis`, `seaweedfs`, `api`, `worker-orchestration`, `worker-indexing`, `trigger-dispatcher`, `sandbox-runner`) but does not yet have a dedicated volume or `gitnexus-mcp` sidecar.
  2. To guarantee zero attack surface on Git secrets (`NFR-SEC`), `gitnexus-mcp` must hold no secrets (`GITLAB_TOKEN` / `GITHUB_TOKEN`), must have neither outbound Internet access nor host-published ports, and must mount `/data/graphs` read-only (`:ro`).
  3. **`pnpm site:check` Governance** (`infra/scripts/capabilities_registry.py:L84-L102`): every route added in `apps/web/src/router.tsx` (`/workspaces/$wsId`, `/workspaces/$wsId/sources`) and every new FastAPI router (`datasource_webhooks.py`, `codegraph_mcp.py`) must be explicitly attached to a `status: live` capability backed by tests in `docs/product/capabilities.yaml`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **Impact Analysis (`infra/docker/docker-compose.yml`, `capabilities_registry.py`)**:
  - Verified real image: `ghcr.io/abhigyanpatwari/gitnexus:latest` executing `mcp --http --port 8095` with `GITNEXUS_STORAGE_ROOT=/data/graphs` and `GITNEXUS_CONTENT_RETENTION=symbol`.
  - The `DEVOPS-HELM-01` ticket already tracked in `sprint-status.yaml` covers Kubernetes Helm industrialization for all 9 services (zero single-service orphan Helm manifest in `Epic 18`).
- **Line-Count Debt Resolution (`<= 350` lines)**:
  - `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` (`421` lines): extract `WorkspaceSourceAttachCodegraphFields.tsx` (`<= 200` lines) to bring the modal under `300` lines.
  - `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py` (`394` lines): extract `sourcegraph_provider.py` (`<= 220` lines) to keep all connector files under `300` lines.

---

## 2. Implementation Plan

### 2.1 Data Schema & Infrastructure (`infra/docker/docker-compose.yml`, `.env.example`)
- Added named volume `gitnexus_graphs:` and internal network `codegraph-internal:` (`internal: true`).
- `worker-indexing` service: RW mount `gitnexus_graphs:/data/graphs`, variables `GITNEXUS_STORAGE_ROOT=/data/graphs`, `GITNEXUS_CONTENT_RETENTION=symbol`.
- `gitnexus-mcp` service:
  - `image: ghcr.io/abhigyanpatwari/gitnexus:latest`
  - `command: ["mcp", "--http", "--port", "8095"]`
  - `volumes: ["gitnexus_graphs:/data/graphs:ro"]`
  - `networks: [codegraph-internal]` (internal network only, zero `ports:`)
  - Zero Git token variables; shares only `ORCIA_CODEGRAPH_INTERNAL_TOKEN`
  - Hardening: `read_only: true`, `tmpfs: ["/tmp:size=64m"]`, `security_opt: ["no-new-privileges:true"]`, `healthcheck`.
- `api` & `worker-orchestration` services: connected to `codegraph-internal` (in addition to the application network), variables `CODEGRAPH_MCP_ENDPOINT=http://gitnexus-mcp:8095/mcp`, `CODEGRAPH_PROVIDER=${CODEGRAPH_PROVIDER:-gitnexus}`, `ORCIA_CODEGRAPH_INTERNAL_TOKEN`.
- Documented in `.env.example` (zero hardcoded secrets).

### 2.2 Core & Infrastructure Tests (`tests/unit/infra/`, `tests/security/`)
- `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py`: parses actual YAML of `infra/docker/docker-compose.yml` and verifies `internal: true` network isolation, `:ro` mount on `gitnexus-mcp` vs RW on `worker-indexing`, absence of exposed `ports:`, and absence of Git tokens in `gitnexus-mcp`.
- `tests/security/test_epic_18_sources_and_codegraph_security.py`: consolidated Red-Team tests for Epic 18 (SSRF `422` connectors & worker, constant-time HMAC webhook `401`, `403 ERR_OBSERVER_MODE_READ_ONLY` rejection, `403 ERR_CODEGRAPH_WORKSPACE_LEAD_REQUIRED` rejection, `workspace_id` confinement and anti-path-traversal on `codegraph_read_span` + disk purge, zero canary secrets in HTTP responses and logs).

### 2.3 Capabilities Registry, Documentation & `/showcase` Sync
- `docs/product/capabilities.yaml`:
  - Updated `CAP-054` and `CAP-080`.
  - Created **`CAP-180`** (`status: live`, `verification: runtime`, `fr: [FR-17, FR-23, FR-24, FR-34, FR-35]`, `origin: epic`, `origin_ref: epic-18 (18-1..18-4)`), declaring `/workspaces/$wsId`, `/workspaces/$wsId/sources`, `workspace_datasources.py`, `datasource_webhooks.py`, `codegraph_mcp.py`, migrations `20261114_1801` / `20261114_1802`, and all associated test files.
- `docs/implementation-artifacts/tech-lead-reports/README.md`: indexed the 4 reports (`Story 18.1` through `Story 18.4`).
- `pnpm site:sync` then `pnpm site:check`.

### 2.4 Full `AD-17` Validation
- Global execution of all Python & TypeScript CI gates: `ruff`, `mypy --strict`, `lint-imports`, `lint_spine.py`, `export_openapi.py --check`, `pytest --cov=packages/orcia-core --cov=packages/orcia-connectors --cov-fail-under=90`, PostgreSQL 18 integration (`18.1` + `18.2`), `pnpm turbo run lint typecheck test`, `pnpm site:sync && pnpm site:check`, and `npx gitnexus analyze`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed & Modified Files

| File | Kind | Lines | Role & Responsibility |
| :--- | :--- | :--- | :--- |
| `infra/docker/docker-compose.yml` | Infra | `188` | Sovereign deployment of `gitnexus-mcp` sidecar (`ghcr.io/abhigyanpatwari/gitnexus:latest`), named volume `gitnexus_graphs:`, isolated network `codegraph-internal` (`internal: true`), container hardening (`:ro`, `read_only: true`, `no-new-privileges:true`). |
| `.env.example` | Config | `94` | Code Graph variable documentation (`CODEGRAPH_PROVIDER`, `CODEGRAPH_MCP_ENDPOINT`, `GITNEXUS_STORAGE_ROOT`, `GITNEXUS_CONTENT_RETENTION`, `ORCIA_CODEGRAPH_INTERNAL_TOKEN`). |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachCodegraphFields.tsx` | UI | `115` | Extracted component dedicated to the GitNexus section (`OrciaSwitch`, auth mode, owner user) and form utilities (`FormInput`, `modalInputStyle`). |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachSyncFields.tsx` | UI | `128` | Extracted component dedicated to RAG sync and identity referent (`target scope`, `target ref`, `sync mode`, `identity`). |
| `apps/web/src/features/workspaces/sources/WorkspaceSourceAttachModal.tsx` | UI | `279` | Master modal trimmed under 300 lines (`279` lines), wired to sub-components without contract breakage or DOM regression. |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/sourcegraph_provider.py` | Connector | `128` | Alternative Sourcegraph SCIP provider extracted under 130 lines. |
| `packages/orcia-connectors/src/orcia_connectors/codegraph/providers.py` | Connector | `299` | GitNexus provider and factory reduced under 300 lines (`299` lines) with strict public re-exports. |
| `tests/unit/infra/test_story_18_4_docker_compose_gitnexus_isolation.py` | Infra Test | `117` | Real YAML validation of volume isolation, `internal: true` network, `:ro`, absence of ports, and absence of Git tokens. |
| `tests/security/test_epic_18_sources_and_codegraph_security.py` | Red-Team Test | `262` | Consolidated Epic 18 Red-Team suite (8-vector anti-SSRF, constant-time HMAC-SHA256, 403 `READ_ONLY_OBSERVER`, 403 Workspace Lead, 6-vector anti-path traversal and confined purge, zero canary leak). |
| `docs/product/capabilities.yaml` | Governance | `598` | Formal registration of `CAP-180` (`status: live`, `verification: runtime`), traceability for 5 FRs, SPA routes, and API. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Index | `154` | Indexed Story 18.4 in the permanent Tech Lead report history. |
| `docs/implementation-artifacts/sprint-status.yaml` | Sprint | `1124` | Transitioned `18-4-...` and `epic-18` to `done`. |

### 3.2 Quantitative Results & CI Metrics

- **Ruff (Linter & Formatter)**:
  - `ruff check .`: `All checks passed!`
  - `ruff format --check .`: `736 files already formatted`
- **Mypy (`--strict`)**:
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 315 source files`
- **Architecture & Modulith (`lint-imports`, `lint_spine.py`)**:
  - `lint-imports`: `Contracts: 5 kept, 0 broken` (`AD-19`, `AD-20`, `AD-22`)
  - `lint_spine.py`: `total_findings: 0`
- **OpenAPI Contracts (`0-diff`)**:
  - `python scripts/export_openapi.py --check`: exit code `0` (zero divergence)
- **Unit, Security & Coverage Tests**:
  - Epic 18 unit & Red-Team suite: `110 passed, 0 failed` in `43.20s`
  - Codegraph connector coverage: `models.py` `98%`, `providers.py` `98%`, `sourcegraph_provider.py` `96%`, `codegraph_mcp.py` `96%`
- **PostgreSQL 18 Integration Tests (Testcontainers)**:
  - `test_story_18_1_workspace_sources_postgres18.py`: `PASSED`
  - `test_story_18_2_webhooks_outbox_and_freshness_postgres18.py`: `PASSED`
- **Frontend & Design System Tests (`turbo run lint typecheck test`)**:
  - `@orcia/api-client`, `@orcia/ui`, `@orcia/web`: `Tasks: 9 successful, 9 total` (15 Vitest test files, 74 tests passed)
- **Capabilities Registry & Showcase (`site:sync && site:check`)**:
  - `57/57` live capabilities with tests (0 orphans)
  - `site:check OK` (118 reports, 26 routes, 99 UI primitives)
- **File Line Counts (`<= 350` lines)**:
  - `WorkspaceSourceAttachModal.tsx`: `279` lines (`< 300` target met)
  - `WorkspaceSourceAttachCodegraphFields.tsx`: `115` lines
  - `WorkspaceSourceAttachSyncFields.tsx`: `128` lines
  - `providers.py`: `299` lines (`< 350` target met)
  - `sourcegraph_provider.py`: `128` lines
  - `docker-compose.yml`: `188` lines

### 3.3 Formal Closure of Epic 18

Epic 18 is completely delivered, verified, and compliant with all architectural requirements (`AD-17`, `AD-19`, `AD-20`, `Arbitrages 1A` through `6A`). The GitNexus sidecar operates strictly read-only on a dedicated volume without secret leakage, the freshness engine ensures differential reconciliation, and the 5-tool `codegraph-mcp` contract is directly operational inside architecture review workflows.

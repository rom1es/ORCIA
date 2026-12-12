# Story 7.0c — OpenShift Deployment Compliance & Readiness (Non-Root Dockerfiles, Kustomize SCC Restricted, Read-Only FS, `/ready` Probe & `ClusterLogForwarder` Contract)

- **Date**: 2026-11-17
- **Story / Sprint Key**: `7-0c-conformite-deploiement-openshift-et-clusterlogforwarder` (`Epic 7` / Observability & OpenShift Deployment Foundation)
- **Capability(ies)**: `CAP-202` — classification: `feature`
- **Author / Context**: Preparation and compliance hardening of ORCIA containers and manifests for production deployment on an OpenShift SCC `restricted` platform (`FR-28`, `NFR-SEC-1`, `NFR-OBS-1`, `AD-9`, `AD-12`, `AD-19`, `AD-23`, Decision `D6`/`D8`).
- **Associated Commits**: *(in progress — managed by the orchestrator after validation)*

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Current situation**:
  - `apps/api/src/orcia_api/routers/health.py` exposes only `GET /api/v1/health` (`livenessProbe`), with no `GET /ready` or `GET /api/v1/ready` (`readinessProbe`) route.
  - In `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py`, `HealthProbeLogFilter` filters `/api/v1/health` and `/ready`, but not yet `/api/v1/ready`.
  - `apps/worker/src/orcia_worker/roles.py` only verifies module isolation (`verify_role_process_isolation`) and exits with code `0`, without a real internal HTTP/async daemon for `sandbox-runner` or `--serve` service loop for `worker-orchestration` / `trigger-dispatcher`.
  - The repository does not yet contain `infra/docker/Dockerfile`, `infra/docker/Dockerfile.web`, Kustomize manifests `infra/k8s/base/` + `infra/k8s/overlays/openshift/`, or the platform integration contract `docs/operations/openshift-clusterlogforwarder-contract.md`.
- **Expected behavior**:
  - `GET /ready` (at root) and `GET /api/v1/ready` probes responding in `< 100 ms` with zero heavy SQL queries (`status: "ready"`, `version`, `trace_id`, lightweight `app.state` initialization check), filtered when status `< 400` by `HealthProbeLogFilter`, with regenerated OpenAPI 3.1 schema + `@orcia/api-client` SDK (`0-diff`).
  - Internal `sandbox-runner` sidecar/pod (`apps/worker/src/orcia_worker/sandbox_daemon.py` + `roles.py --role sandbox-runner --serve`) running as an async HTTP server on `ORCIA_SANDBOX_HOST:ORCIA_SANDBOX_PORT` (`8096`), executing `tier1_runner.py` in an isolated `-I` subprocess with writes exclusively under `/tmp`, zero nested `podman`/`docker` (`AD-9`), optional constant-time internal token (`X-Orcia-Sandbox-Token`), and `egress: []` network policy.
  - Non-root Dockerfiles compatible with arbitrary OpenShift UIDs (`chgrp -R 0 && chmod -R g=u`, `USER 10001:0` Python and `nginxinc/nginx-unprivileged:1.27-alpine` `101:0` on port `8080` for the Vite frontend) and hardening of the `app-roles` services in `infra/docker/docker-compose.yml` (`read_only: true`, `no-new-privileges:true`, `tmpfs /tmp`).
  - Kustomize manifests `infra/k8s/base/` + `infra/k8s/overlays/openshift/` compliant with OpenShift SCC `restricted` (strict absence of hardcoded `runAsUser`/`fsGroup` in the overlay, `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]`, `emptyDir` on `/tmp`, isolated `NetworkPolicy` on `sandbox-runner`, TLS Edge `Route`), and contractual document `docs/operations/openshift-clusterlogforwarder-contract.md` (`OPS-OPENSHIFT-LOGGING-01`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `apps/api/src/orcia_api/routers/health.py:get_health`: `impactedCount = 0` (`epistemic: exact` on Python graph; mounted in `apps/api/src/orcia_api/main.py` via `health_router` and consumed over HTTP by `packages/api-client/src/domains/authAndShell.ts`, `apps/web/playwright.config.ts`, `apps/web/e2e/00-stack-smoke.spec.ts`, and unit tests). Adding `GET /ready` and `GET /api/v1/ready` via a second `APIRouter` in `health.py` preserves `100%` backward compatibility on `/api/v1/health`.
  - `apps/worker/src/orcia_worker/roles.py:main`: `impactedCount = 2` (`risk: LOW`, `direct: 1` in `roles.py`, `depth 2` in `apps/worker/src/orcia_worker/__init__.py`). Tests `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py` and `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` invoke `roles.main(["--role", ...])` without `--serve` and expect an immediate `0` return. Introducing an explicit `--serve` flag (plus `--once`) guarantees zero regressions in existing tests while allowing real daemon execution in containers.
  - `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py:HealthProbeLogFilter`: `impactedCount = 51` (`risk: MEDIUM`, `direct: 3`: `logging.py`, `tracing.py`, `elasticsearch_sink.py`). Extending `_HEALTH_PROBE_PATH_RE` to include `/api/v1/ready` alongside `/api/v1/health` and `/ready` alters no public signature and preserves all existing call sites.
- **Exploration & Key Figures**:
  - No `uv.lock` at repository root: `infra/docker/Dockerfile` must not use `COPY uv.lock` or `uv sync --frozen`, but instead install the workspace via `uv sync --no-dev` (and copy `pyproject.toml`, `packages/`, `apps/`, `infra/sandbox/`, `scripts/`).
  - Modified file sizes kept well below the `300–400` line threshold (`health.py < 120` L, `roles.py < 220` L, `sandbox_daemon.py < 240` L).
  - `capabilities_registry.py` check: `health` is listed in `coverage_exemptions` of `docs/product/capabilities.yaml`; keeping the probes in `routers/health.py` avoids introducing an uncovered router.
- **Refactoring & Technical Debt Opportunities**:
  - Factor out readiness response construction into a shared `_build_readiness_response(request)` helper used by both `/ready` and `/api/v1/ready`.
  - Reuse `infra/sandbox/tier1_runner.py` from `sandbox_daemon.py` via `sys.executable -I` (zero duplication of Tier 1 network/filesystem jail logic).
  - Reuse `configure_logging`, `configure_tracing`, and `instrument_runtime` in `roles.py` for all `--serve` roles.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- No PostgreSQL schema changes or Alembic migrations required for Story 7.0c (the `/ready` probe runs zero heavy SQL queries and deliverables cover the health API, sandbox sidecar, containerization, and Kustomize).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`, `infra/docker/`, `infra/k8s/`, `docs/operations/`)
- `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py`:
  - Expand `_HEALTH_PROBE_PATH_RE` to filter `/api/v1/health`, `/ready`, and `/api/v1/ready` when HTTP status is `< 400` and level `< WARNING`.
- `apps/worker/src/orcia_worker/sandbox_daemon.py` (`< 240` lines):
  - Async HTTP/1.1 `asyncio.start_server` on `ORCIA_SANDBOX_HOST:ORCIA_SANDBOX_PORT` (`0.0.0.0:8096`).
  - `GET /health` -> `200 {"status": "ok", "role": "sandbox-runner"}`.
  - `POST /execute-tier1` -> constant-time check (`hmac.compare_digest`) on `X-Orcia-Sandbox-Token` if `ORCIA_SANDBOX_INTERNAL_TOKEN` is set (`401`/`403` otherwise), ephemeral scratch directory exclusively under `/tmp` (`ORCIA_SANDBOX_TMP_DIR`), bounded isolated execution `python -I infra/sandbox/tier1_runner.py` (`<= 5 s`), guaranteed cleanup of temp directory, zero nested `podman`/`docker` (`AD-9`).
- `apps/worker/src/orcia_worker/roles.py` (`< 220` lines):
  - Addition of `--serve`, `--once`, `--host`, `--port` options: immediate verification mode kept as default for backward compatibility with `Story 4.1a` / `Story 7.0a` tests, `--serve` mode starting the real loop for `sandbox-runner` (`serve_sandbox_daemon`), `worker-orchestration` (durable/outbox loop with clean `SIGINT`/`SIGTERM` shutdown), and `trigger-dispatcher` (loop ready for `Story 7.2`).
- `infra/docker/Dockerfile`, `infra/docker/Dockerfile.web`, `infra/docker/docker-compose.yml`:
  - Non-root multi-role Python `Dockerfile` (`python:3.12-slim` + `uv`, `chgrp -R 0 /app && chmod -R g=u /app`, `HOME=/tmp`, `USER 10001:0`, `--no-access-log`).
  - Multi-stage `Dockerfile.web` (`node:24-alpine` + `pnpm` -> `nginxinc/nginx-unprivileged:1.27-alpine` `USER 101:0`, port `8080`, nginx pid/temp under `/tmp` for `readOnlyRootFilesystem: true`).
  - `docker-compose.yml`: hardening of the 5 `app-roles` services (`user: "10001:0"`, `read_only: true`, `no-new-privileges:true`, `tmpfs` `/tmp`, `--serve` on worker roles).
- `infra/k8s/base/` & `infra/k8s/overlays/openshift/` & `docs/operations/openshift-clusterlogforwarder-contract.md`:
  - Complete Kustomize base (`kustomization.yaml`, `configmap.yaml`, `secret-template.yaml` with zero hardcoded secrets, `deployment-*.yaml`, `service-*.yaml`, `networkpolicy-sandbox-runner.yaml` with `egress: []`, and `networkpolicy-runtime-egress.yaml`).
  - OpenShift overlay (`kustomization.yaml`, `patch-scc-*.yaml` with zero hardcoded `runAsUser`/`fsGroup`, TLS Edge `route-web.yaml` & `route-api.yaml`, annotations/labels).
  - Contract `OPS-OPENSHIFT-LOGGING-01` documenting the 4 `AD-23.8` commitments.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/shell.py`: addition of `ReadinessResponse`.
- `apps/api/src/orcia_api/routers/health.py` & `apps/api/src/orcia_api/main.py`: exposure of `GET /ready` (root) and `GET /api/v1/ready` (`< 100 ms`, zero SQL, `trace_id`, lightweight `app.state` check, `503` Problem Details if uninitialized).
- `packages/api-client/`: deterministic regeneration via `.venv/bin/python scripts/export_openapi.py` + `--check` verification (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/`)
- No React/UI routes or components modified (`Dockerfile.web` + non-root Nginx configuration to serve the static `apps/web/dist` bundle on port `8080`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py`: tests for `GET /ready` and `GET /api/v1/ready` (`200`, `< 100 ms`, `503` if `app.state` uninitialized, `HealthProbeLogFilter` filtering), real tests of `sandbox_daemon.py` on `127.0.0.1:0` (`401`/`403`/`200` token auth, `/tmp` isolation, cleanup, `roles.py --serve --once`), and full structural validation of Dockerfiles, `docker-compose.yml`, Kustomize YAML manifests (`base` + `overlays/openshift`), and the `ClusterLogForwarder` contract.
  - Enhancement of `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` to cover `/api/v1/ready` in `HealthProbeLogFilter`.
- **Layer 3 (OpenAPI 3.1 `0-diff` Contracts & `lint-imports`)**: `scripts/export_openapi.py --check`, `lint-imports` (`5 contracts kept, 0 broken`), `tests/contract/`.
- **Security Layer (`tests/security/`)**: `detect-secrets` non-regression on `secret-template.yaml` and fixtures, verification of non-root / `readOnlyRootFilesystem` / `capabilities.drop: ALL` / `egress: []`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Concise Description |
| :--- | :--- | :--- |
| `apps/api/src/orcia_api/schemas/shell.py` | Modification | Addition of `ReadinessResponse` schema (`status`, `version`, `trace_id`, `initialized`). |
| `apps/api/src/orcia_api/routers/health.py` | Modification | Exposure of `GET /ready` (`probe_router`) and `GET /api/v1/ready` (`< 100 ms`, zero SQL, RFC 9457 `503 ERR_API_NOT_READY` if uninitialized). |
| `apps/api/src/orcia_api/main.py` | Modification | Mounting of `health_probe_router` to expose `/ready` at root. |
| `packages/orcia-core/src/orcia_core/observability/_internal/ecs_formatter.py` | Modification | Extension of `HealthProbeLogFilter` to filter `/api/v1/health`, `/ready`, and `/api/v1/ready` on `< 400` responses. |
| `apps/worker/src/orcia_worker/sandbox_daemon.py` | Creation | Internal async HTTP/1.1 daemon (`GET /health`, `POST /execute-tier1`) running `tier1_runner.py` under `python -I` and `/tmp` without Podman-in-Pod (`271` L). |
| `apps/worker/src/orcia_worker/roles.py` | Modification | Support for `--serve`, `--once`, `--host`, `--port` for `sandbox-runner`, `worker-orchestration`, and `trigger-dispatcher` (`108` L). |
| `infra/docker/Dockerfile` | Creation | Non-root Python 3.12 image (`USER 10001:0`, `uv sync --no-dev`, `chgrp -R 0 /app && chmod -R g=u /app`, `HOME=/tmp`, `--no-access-log`). |
| `infra/docker/Dockerfile.web` & `infra/docker/nginx.conf` | Creation | Multi-stage Vite 6 build + `nginxinc/nginx-unprivileged:1.27-alpine` (`USER 101:0`, port `8080`, `pid` and caches under `/tmp`). |
| `infra/docker/docker-compose.yml` | Modification | Hardening of the 5 `app-roles` services (`user: "10001:0"`, `read_only: true`, `no-new-privileges:true`, `tmpfs /tmp`, `--serve`). |
| `infra/k8s/base/*` | Creation | Single-document Kustomize base (`kustomization.yaml`, `configmap.yaml`, `secret-template.yaml`, 6 `deployment-*.yaml`, 3 `service-*.yaml`, `networkpolicy-sandbox-runner.yaml` `egress: []`, `networkpolicy-runtime-egress.yaml`). |
| `infra/k8s/overlays/openshift/*` | Creation | Single-document OpenShift SCC `restricted` overlay (`kustomization.yaml`, 6 `patch-scc-*.yaml` with zero hardcoded `runAsUser`/`fsGroup`, TLS Edge `route-web.yaml` & `route-api.yaml`). |
| `docs/operations/openshift-clusterlogforwarder-contract.md` | Creation | Platform contract `OPS-OPENSHIFT-LOGGING-01` recording the 4 `AD-23.8` commitments. |
| `packages/api-client/openapi.json`, `src/generated/schema.ts`, `src/generated/shell.ts` | Regeneration | Regenerated OpenAPI 3.1 SDK (`0-diff` verified by `scripts/export_openapi.py --check`). |
| `tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py` & `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py` | Creation / Modification | Coverage of `/ready`, `/api/v1/ready`, `sandbox_daemon.py`, `roles.py --serve --once`, Dockerfiles, Compose, Kustomize, and `ClusterLogForwarder` contract. |

### 3.2 Quantitative Results, Metrics & Quality
- **Test Coverage**: `96.91%` on `packages/orcia-core/src/orcia_core/observability` (`639 passed`, `0` failures across `tests/unit`, `tests/contract`, `tests/conformance`, `tests/security`).
- **Measured Performance**: `GET /ready` and `GET /api/v1/ready` probes verified `< 100 ms` with zero SQL queries.
- **Static Quality & Architecture**:
  - `ruff check .` & `ruff format --check .`: `0 warning / 0 error` (`955` files).
  - `mypy --strict` (`packages/orcia-core`, `packages/orcia-connectors`, `apps/api`, `apps/worker`): `0 error` (`418` files).
  - `pnpm turbo run lint typecheck test`: `9/9` tasks succeeded (`@orcia/api-client`, `@orcia/ui`, `@orcia/web` — `29` files, `128` Vitest tests).
  - `lint-imports`: `5 contracts kept, 0 broken`.
  - `scripts/export_openapi.py --check`: `0-diff`.
  - `lint_spine.py`: `ok: true, 0 findings`.
  - `gitnexus detect-changes --scope all --repo .`: `12 files, 23 symbols`, `Affected processes: 0`, `Risk level: low`.

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a & 1b — Python & TS Unit Tests**: `pytest tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py` (validation of `/ready` probes, `sandbox_daemon.py` on `127.0.0.1:0`, `--serve --once`, structural validation of Dockerfiles / Compose / Kustomize YAML / `ClusterLogForwarder` contract) + `pnpm turbo run lint typecheck test` (`9/9`).
- **Layer 3 — API & Architecture Contracts**: `scripts/export_openapi.py --check` (`0-diff`), `tests/contract/test_openapi_contract.py` (`Schemathesis`), `lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0 findings`).
- **Security Layer (`tests/security/` & `detect-secrets`)**: `detect-secrets-hook --baseline .secrets.baseline` (`0` plaintext secrets in `secret-template.yaml` and test fixtures), verification of `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `capabilities.drop: ["ALL"]`, `egress: []` on `sandbox-runner`, and absence of hardcoded `runAsUser`/`fsGroup` in `infra/k8s/overlays/openshift/`.
- **Registry & Catalog Closure**: `sprint-status.yaml` (`7-0c-...: done`), `docs/product/capabilities.yaml` (`CAP-202: status: live, verification: runtime`), `pnpm site:sync && pnpm site:check` verified.

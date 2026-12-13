# Tech Lead & Senior Dev Report — `8-4-hub-connecteurs-et-gestion-des-secrets`

- **Story Key**: `8-4-hub-connecteurs-et-gestion-des-secrets`
- **Title**: Connector Hub, Secrets Management & Document Ingestion Pipeline (SeaweedFS / Docling / pgvector)
- **Epic**: `Epic 8` — Post-Day 0 Settings Hub (`/settings/*`), Enterprise Governance, Abstract Cognitive Routing, Advanced Visual Studio & Durable Wizards
- **Analysis Date**: `2026-10-30`
- **Status**: `done`
- **Author**: Tech Lead / Senior Dev Agent

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business Requirements & Problem Statement

Enable administrators and workspace owners to:
1. Configure data sources (`workspace_datasources`: `S3_SEAWEEDFS | POSTGRESQL | REST_WEBHOOK | GIT_REPO | SHAREPOINT_INGEST`) in `/settings/connectors` with write-only secret handling (`SecretField`, `credentials_vault_ref`, `••••••••` masking in the API and logs).
2. Test connectivity on demand (`POST /api/v1/settings/connectors/test`) with bounded latency (`< 5 000 ms`) and RFC 9457 diagnostics (`ERR_CONNECTOR_UNREACHABLE`, `ERR_CONNECTOR_AUTH_FAILED`).
3. Trigger and monitor the document ingestion pipeline (`SeaweedFS S3 -> Docling 2.91 -> Hierarchical Markdown Chunks -> pgvector 0.8.7 HNSW`) with duplicate detection via `sha256_hash` and health tracking (`HEALTHY | DEGRADED | UNREACHABLE`).

### 1.2 GitNexus Impact Analysis (Call Graph & Blast Radius)

| Target Symbol / File | Type | GitNexus `risk` | Direct Callers (`d=1`) | Affected Execution Flows | Required Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `ConnectorHubAndIngestionService` (`rag/connector_hub_and_ingestion.py`) | Service | `LOW` | `settings_and_studio.py` | `/api/v1/settings/connectors/*` | New RAG domain service |
| `SecretField` (`packages/ui/src/primitives/SecretField.tsx`) | UI Primitive | `LOW` | `settings.tsx`, `wizards.tsx` | `/settings`, `/wizards` | New `@orcia/ui` component |

### 1.3 Database Exploration & Existing Metrics

- Reused `workspace_datasources` and `rag_document_chunks` tables with `sha256_hash` hashing and secret references (`vault://orcia/datasources/...`).

### 1.4 Refactoring & Modular Decomposition Opportunities (`DRY`)

- The `@orcia/ui` component [`SecretField.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/SecretField.tsx) is shared between the Connector Hub (`/settings` Connectors tab) and the Initialization Wizards (`/wizards`).

### 1.5 Identified Technical Debt & Created Tickets

| Ticket ID (`sprint-status.yaml` / `epics.md`) | Debt / Refactoring Description | Scope (`Pre-Story` / `Story N.Ma` / `action_items`) | Status |
| :--- | :--- | :--- | :--- |
| `NONE` | No residual debt (`connector_hub_and_ingestion.py` = 285 lines) | `N/A` | `done` |

---

## 2. Implementation Plan

### 2.1 Database & Migrations (`infra/migrations/`)

- Used the `workspace_datasources` and `rag_document_chunks` schema compatible with revision `0022_epic_8`.

### 2.2 Business Core, Ports & Adapters (`packages/orcia-kernel`, `packages/orcia-core`, `apps/worker`)

- Created [`connector_hub_and_ingestion.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/rag/connector_hub_and_ingestion.py):
  - `register_or_rotate_connector(...)`: write-only vault secret write (`vault://orcia/datasources/{scope}/{name}#v{n}`), full `••••••••` masking, and `SettingsChanged` emission.
  - `test_connector_connectivity(...)`: bounded connectivity probe (`timeout_ms <= 5000`) with codes `ERR_CONNECTOR_AUTH_FAILED` (401/403) and `ERR_CONNECTOR_UNREACHABLE` (502/504).
  - `ingest_document_into_rag(...)`: `SHA-256` hashing, idempotent deduplication (`deduplicated=True`), structured Markdown chunking (`#` / `##`), and deterministic vector indexing.

### 2.3 FastAPI API & OpenAPI 3.1 Contract (`apps/api`, `packages/api-client`)

- Routes `/api/v1/settings/connectors` (`GET`, `POST`), `/api/v1/settings/connectors/test` (`POST`), and `/api/v1/settings/connectors/ingest` (`POST`) in [`settings_and_studio.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/settings_and_studio.py).

### 2.4 Direction C User Interface (`packages/ui`, `apps/web`)

- [`SecretField.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/SecretField.tsx) component in `@orcia/ui`.
- Integrated into [`settings.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settings.tsx) (`connectors` tab).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created, Modified or Deleted

| File | Action (`Created` / `Modified` / `Deleted`) | Lines (`+/-`) | Single Responsibility |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/rag/connector_hub_and_ingestion.py` | `Created` | `+285 / -0` | Write-only connector hub, connectivity test & RAG ingestion pipeline |
| `packages/orcia-core/src/orcia_core/rag/errors.py` | `Modified` | `+30 / -0` | `ConnectorUnreachableError`, `ConnectorAuthFailedError` |
| `packages/ui/src/primitives/SecretField.tsx` | `Created` | `+115 / -0` | Direction C write-only secret field |

### 3.2 Quality, Coverage & Size Metrics

| Metric | Project Target (`AD-17` / `AD-19`) | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| Unit test coverage (`pytest --cov`) | $\ge 90\%$ | `91.48%` (`orcia-kernel` + `orcia-core`) | `PASS` |
| Max size of touched files | $< 350$ lines | `285 lines` (`connector_hub_and_ingestion.py`) | `PASS` |
| Strict typing (`mypy --strict` & `pnpm typecheck`) | `0 errors` | `0 errors` | `PASS` |
| Architecture contracts (`lint-imports` & `lint_spine.py`) | `0 violations` | `7/7 kept, 0 broken` / `0 findings` | `PASS` |

### 3.3 Validation of the 5 Test Layers (`AD-17`)

- [x] **Layer 1 — Pure Unit & Property-Based (`Hypothesis`)**: `test_story_8_4_connector_hub_write_only_secret_and_rag_dedup` (`PASSED`).
- [x] **Layer 2 — DB & Worker Integration (`Testcontainers`)**: validated with no regressions.
- [x] **Layer 3 — HTTP/SSE Contracts & Fuzzing (`Schemathesis` + `0-diff` OpenAPI)**: `test_openapi_contract.py` (`PASSED`).
- [x] **Layer 4 — Agentic Golden Tasks (`DeterministicCassetteLLM`)**: deterministic vector indexing (`0 $`).
- [x] **Layer 5 — Full-Stack E2E & Accessibility (`Vitest` + `@orcia/ui`)**: `SecretField` tested in `epic8-primitives.test.tsx` (`PASSED`).

### 3.4 Post-Change GitNexus Verification (`detect_changes`)

- **Command executed**: `npx gitnexus analyze` + `detect_changes({scope: "all", repo: "ORCIA"})`
- **Regression verdict**: `0 cross-domain regressions`.

# Tech Lead Report — Story 3.2e: Core and SDLC Pack Separation (`orcia-pack-sdlc`), Universal Connector Interface (`ConnectorPort`) & Seed Hygiene

- **Story Key**: `3-2e-séparation-core-et-pack-sdlc-orcia-pack-sdlc-interface-de-co`
- **Epic**: Epic 3 — Durable Execution Engine, Adaptive Governance & Resilience
- **Status**: `done`
- **Date**: 2026-10-28
- **Author**: Tech Lead / Senior Dev Agent (Amelia)
- **Related Architecture Decisions**: `AD-20`, `AD-19`, `AD-5`, `AD-6`, `AD-8`, `AD-12`, `AD-13`, `AD-16`, `AD-17`
- **Resolved Action Items**: `DEC-SEED-01`, `DEC-P0-01`, `DEC-P0-02`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Business Problem

The Amendment A2 architecture audit (`DEC-SEED-01`, `DEC-P0-01`, `DEC-P0-02`, `AD-20`) highlighted three structural couplings preventing the ORCIA orchestration kernel from operating as a generic multi-vertical engine (Finance, Legal, SAP ERP, Ops):
1. **Seed Hygiene (`DEC-SEED-01` / `AC-E0`)**: Demo YAML manifests (`DEFAULT_*_WORKFLOW_YAML`), the ADR template (`DEFAULT_ADR_TEMPLATE_SEED`), and RAG test dataset seeding (`populate_rag_test_dataset`) still resided in `orcia_core.orchestration.seeds` and `orcia_core.rag` instead of being centralized in `orcia_core.bootstrap`.
2. **SDLC Vocabulary Leakage into `orcia-kernel` and `orcia-core/orchestration` (`DEC-P0-01` / `AC-E1`, `AC-E2`)**: The `BUG_CODE_SUSPECTED` and `DOC_OBSOLETE_SUSPECTED` markers were hardcoded in `orcia_kernel.enums.MemlogMarkerType`, and the `FR-13` SDLC policy (`writes_code`, `declares_intention`, `reverse_doc_from_code`, `brownfield_bootstrap`) was hardcoded in `orcia_core.orchestration.{yaml_loader,yaml_validator,engine}`.
3. **Hardcoded Connector Schemes (`DEC-P0-02` / `AC-E3`, `AC-E4`, `AC-E5`)**: The `git`, `jira`, `confluence`, and `nexus` schemes were locked inside `ALLOWED_SCHEMES`, across 4 Python `Literal` types (`FederatedScheme`, `DatasourceScheme`, `BrokerConnectorScheme`, `KbDocumentEntity.source_scheme`), and across 4 PostgreSQL `CHECK (... IN (...))` constraints (`workspace_datasources`, `user_passthrough_credentials`, `permission_broker_policies`, `permission_broker_tickets`), preventing a third-party connector (e.g., `sap://`) from being added without modifying the core or SQL schema.

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)

Per `AGENTS.md` rules, GitNexus impact analysis (`direction: "upstream"`, `repo: "ORCIA"`) was run before any edits:

| Analyzed Symbol | GitNexus Risk Level | Direct Callers (`d=1`) | Total Impact (symbols / processes) | Tech Lead Decision |
|---|---|---|---|---|
| `parse_federated_uri` (`catalog/cas_resolver.py`) | **`CRITICAL`** | 5 callers (`FederatedUriResolver.resolve`, `CatalogGovernanceService`, `WorkflowOrchestrationSetupService`) | 11 symbols, 7 processes | Preserve the exact signature `parse_federated_uri(raw_uri: str) -> ParsedFederatedUri` and delegate scheme validation to `is_registered_connector_scheme()` (`orcia_kernel.ports`). |
| `FederatedUriResolver` (`catalog/cas_resolver.py`) | **`MEDIUM`** | 11 callers | 15 symbols, 4 processes | Keep deterministic CAS SHA-256 resolution while delegating resolution mode (`last_path_segment` vs. `ref_or_latest`) to the `ConnectorPort`'s `capabilities()`. |
| `WorkflowStepSpec` (`orchestration/models.py`) | **`MEDIUM`** | 9 callers | 10 symbols, 4 processes | Add `tags: tuple[str, ...] = ()` and `policies: tuple[str, ...] = ()` during the *Expand* phase while retaining compatibility derived properties (`writes_code`, `declares_intention`, `reverse_doc_from_code`). |
| `DurableOrchestrationEngine` (`orchestration/engine.py`) | **`LOW`** | 3 callers | 3 symbols, 0 processes | Inject `MemlogMarkerPluginProtocol` discovered via `entry_points(group="orcia.memlog_markers")`. |

### 1.3 Refactoring Opportunities & File Size Control (300–400 lines)

- All modules created in `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/` strictly comply with the size ceiling: `__init__.py` (`44` lines), `connectors.py` (`186` lines), `policies.py` (`114` lines), `markers.py` (`66` lines), `formats_and_indexers.py` (`48` lines).
- The reference third-party connector `tests/fixtures/plugins/orcia_connector_sap_fake/__init__.py` is **`130` lines** (below `AC-E4`'s strict `< 150`-line limit).
- Splitting `orcia_core.orchestration.seeds` into `orcia_core.bootstrap.orchestration_seeds` reduced `orchestration/seeds.py` from `256` lines to **`109` lines**.

---

## 2. Implementation Plan

### 2.1 Database & Alembic Migrations (`infra/migrations/versions/`)
- **Revision `0013_story_3_2e_connector_schemes_expand.py` (Expand Phase)**:
  - Creation of the `connector_schemes(id UUID PRIMARY KEY, scheme VARCHAR(32) UNIQUE NOT NULL, display_name VARCHAR(128) NOT NULL, pack_name VARCHAR(128) NOT NULL, is_active BOOLEAN NOT NULL DEFAULT TRUE, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())` reference table.
  - Idempotent seed (`INSERT INTO connector_schemes ... ON CONFLICT (scheme) DO UPDATE`) of the 3 native schemes (`orcia`, `db`, `mcp` — `pack_name = 'orcia-core'`) and the 4 SDLC pack schemes (`git`, `jira`, `confluence`, `nexus` — `pack_name = 'orcia-pack-sdlc'`).
  - Two-step addition without long table locks (`ADD CONSTRAINT ... FOREIGN KEY (...) REFERENCES connector_schemes(scheme) ON DELETE RESTRICT NOT VALID` followed by `VALIDATE CONSTRAINT`) on `workspace_datasources.scheme`, `user_passthrough_credentials.connector_scheme`, `permission_broker_policies.connector_scheme`, and `permission_broker_tickets.connector_scheme`.
- **Revision `0014_story_3_2e_drop_scheme_checks_contract.py` (Contract Phase)**:
  - Removal (`DROP CONSTRAINT IF EXISTS`) of the 4 hardcoded `CHECK` constraints (`ck_workspace_datasources_scheme`, `ck_user_passthrough_credentials_scheme`, `ck_permission_broker_policies_scheme`, `ck_permission_broker_tickets_scheme`) and full restoration in `downgrade()`.

### 2.2 Hexagonal Core (`packages/orcia-kernel`, `packages/orcia-core`, `packages/orcia-pack-sdlc`)
- **`packages/orcia-kernel/src/orcia_kernel/ports.py`**: Definition of `ConnectorPort` (`capabilities() -> ConnectorCapabilities`, `fetch(uri) -> ConnectorFetchResult`, `invoke(action, payload, idempotency_key) -> ConnectorInvokeResult`, `health() -> ConnectorHealthStatus`, `map_error(exc) -> OrciaDomainError`) and the dynamic registry loaded via `importlib.metadata.entry_points(group="orcia.connectors")`.
- **`packages/orcia-kernel/src/orcia_kernel/enums.py`**: Replacement of the fixed `MemlogMarkerType` `Literal` with a namespaced marker registry (`register_memlog_marker`, `is_valid_memlog_marker`, `normalize_memlog_marker`) pre-populated solely with the 4 generic core markers (`DECISION`, `ASSUMPTION`, `PROVENANCE_CITATION`, `DIVERGENCE_DETECTED`).
- **`packages/orcia-pack-sdlc`**: Creation of the 5th `uv` workspace package declaring the 5 `entry_points` groups (`orcia.connectors`, `orcia.workflow_policies`, `orcia.memlog_markers`, `orcia.catalog_formats`, `orcia.rag_indexers`) and addition of the 4th `import-linter` contract (`AD-20 Contract 4: orcia_kernel and orcia_core never import orcia_pack_sdlc`).
- **`packages/orcia-core/src/orcia_core/orchestration/`**: Generalization of `WorkflowStepSpec` (`tags`, `policies`), policy validation via `WorkflowPolicyPluginProtocol` (`ERR_UNKNOWN_WORKFLOW_POLICY` / `UnknownWorkflowPolicyError` if a YAML policy is unregistered), and delegation of fast-path markers to `MemlogMarkerPluginProtocol`.

### 2.3 FastAPI Backend & OpenAPI SDK (`apps/api`, `packages/api-client`)
- Addition of `ERR_UNKNOWN_WORKFLOW_POLICY` (`HTTP 422 Unprocessable Entity`, RFC 9457 Problem Details FR/EN) in `apps/api/src/orcia_api/errors/registry.py`.
- Exposure of `tags: list[str]` and `policies: list[str]` on `WorkflowStepSpecSchemaItem` (`apps/api/src/orcia_api/schemas/orchestration.py`) and generalization of `KbDocumentSchemaItem.source_scheme: str` (`schemas/ontology_and_rag.py`).
- `0-diff` regeneration of the OpenAPI 3.1 schema (`openapi/openapi.json`) and TypeScript SDK (`packages/api-client/src/generated/schema.d.ts`).

### 2.4 SPA Interface (`apps/web`, `packages/ui`)
- Zero regressions across the 8 `apps/web/src/features/<domain>/` modules or `@orcia/ui`; all Vitest tests and the `check-feature-boundaries.mjs` guardrail pass.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Table of Created / Modified Files

| File | Action | Role & Responsibility | Lines |
|---|---|---|---|
| `packages/orcia-pack-sdlc/pyproject.toml` | Created | Manifest for the 5th `uv` package and declaration of the 5 `entry_points` groups (`AD-20`) | 40 |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/__init__.py` | Created | Public `orcia_pack_sdlc` facade (`activate_sdlc_pack`) | 44 |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/connectors.py` | Created | `ConnectorPort` adapters for `git`, `jira`, `confluence`, `nexus` | 186 |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/policies.py` | Created | `SdlcFr13WorkflowPolicyPlugin` (`FR-13`, `brownfield_bootstrap`) | 114 |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/markers.py` | Created | `SdlcMemlogMarkerPlugin` (`sdlc.bug_code_suspected`, `sdlc.doc_obsolete_suspected`) | 66 |
| `packages/orcia-pack-sdlc/src/orcia_pack_sdlc/formats_and_indexers.py` | Created | `bmad_pack` (`orcia.catalog_formats`) and SDLC RAG indexers (`orcia.rag_indexers`) entry points | 48 |
| `packages/orcia-core/src/orcia_core/bootstrap/orchestration_seeds.py` | Created | Reference YAML manifests and ADR seed moved out of `orchestration` (`AC-E0`) | 158 |
| `packages/orcia-core/src/orcia_core/bootstrap/rag_seeds.py` | Created | Demo RAG seeding moved out of `rag/__init__.py` (`AC-E0`) | 99 |
| `packages/orcia-kernel/src/orcia_kernel/ports.py` | Modified | `ConnectorPort` contract and dynamic scheme registry (`AC-E3`) | 316 |
| `packages/orcia-kernel/src/orcia_kernel/enums.py` | Modified | Dynamic namespaced marker registry with zero SDLC vocabulary (`AC-E2`) | 159 |
| `infra/migrations/versions/0013_story_3_2e_connector_schemes_expand.py` | Created | Expand migration: `connector_schemes` table, upsert of the 7 schemes, 4 `NOT VALID` + `VALIDATE` FKs | 195 |
| `infra/migrations/versions/0014_story_3_2e_drop_scheme_checks_contract.py` | Created | Contract migration: removal of the 4 hardcoded `CHECK` constraints + `downgrade()` | 116 |
| `tests/fixtures/plugins/orcia_connector_sap_fake/__init__.py` | Created | Reference third-party `sap://` connector (`< 150` lines, `0` Core files modified, `AC-E4`) | 130 |
| `tests/conformance/connector_port/test_connector_conformance.py` | Created | `ConnectorPort` conformance suite (`git`, `jira`, `confluence`, `nexus`, `sap`) | 159 |
| `tests/unit/test_story_3_2e_sdlc_pack_and_connectors.py` | Created | `AC-E1`, `AC-E2`, `AC-E5` tests (real `PostgreSQL 18` container with pre-existing rows) | 234 |

### 3.2 5-Layer Test Validation (`AD-17`) & Quality Metrics

| Layer / Gate | Command Executed | Result |
|---|---|---|
| **Architecture Contracts (`AD-19` & `AD-20`)** | `.venv/bin/lint-imports` | **4 kept, 0 broken** (171 files, 739 dependencies) |
| **Zero SDLC vocabulary in Kernel & Orchestration (`AC-E2`)** | `grep -rnIiE "writes_code\|BUG_CODE\|DOC_OBSOLETE\|brownfield\|confluence\|git://\|jira" packages/orcia-kernel packages/orcia-core/src/orcia_core/orchestration` | **0 lines** |
| **Python Linter & Formatting** | `.venv/bin/ruff check . && .venv/bin/ruff format --check .` | **0 errors** (287 files) |
| **Python Strict Typing** | `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core packages/orcia-pack-sdlc apps/api apps/worker` | **0 errors** (127 source files) |
| **Layers 1, 2 & 3 (Unit, `ConnectorPort` Conformance, Alembic `0013`–`0014` on real PostgreSQL 18)** | `.venv/bin/pytest tests/unit tests/conformance --cov=packages/orcia-kernel --cov=packages/orcia-core --cov=packages/orcia-pack-sdlc --cov-fail-under=90` | **74 passed**, total coverage **`92.56%`** ($\ge 90\%$) |
| **Layers 4 & 5 (OpenAPI `0-diff`, TS SDK & Vite/TanStack SPA)** | `pnpm turbo run lint typecheck test` | **9/9 tasks successful** (`@orcia/ui`, `@orcia/api-client`, `@orcia/web`) |
| **Architecture Spine Validation** | `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` | **PASS (0 findings)** |

### 3.3 Post-Implementation GitNexus Analysis (`gitnexus_detect_changes`)

The GitNexus index was refreshed (`npx gitnexus analyze`) and `detect_changes` confirms strict isolation between `orcia_pack_sdlc`, `orcia_core`, and `orcia_kernel` with no cycles or regressions on existing flows.

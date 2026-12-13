# Story 16.1 — Hexagonal Ports & The 4 Surgical Exploration Primitives (`packages/orcia-connectors` & `/api/v1/sources/inspect-lines`)

- **Date**: 2026-11-11
- **Story / Sprint Key**: `16-1-quatre-primitives-exploration-chirurgicale-et-ports-hexagonaux` (`Epic 16`)
- **Capability(ies)**: `CAP-160` — classification: `feature`
- **Author / Context**: Core Platform & AI Runtime Team — Implementation of the line-slice surgical exploration foundation (`#Lstart-end`, strict cap `<= 250` lines) behind a pure hexagonal port `SurgicalExplorerPort` (`AD-19`, `AD-20`), with anti-*Confused Deputy* `READ_SOURCE` governance (`FR-20`, `FR-22`), Path Traversal / SSRF protection (`NFR-SEC-1`, `NFR-SEC-4`), and HTTP endpoints `/api/v1/sources/inspect-lines` + `/api/v1/sources/surgical-explore` (`CAP-160`).
- **Associated Commits**: *(to be completed in Section 3 after atomic commit)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Business & technical opportunity**: As part of Epic 16 (*Reflexive Orchestration*), `Mon Assistant`, `Mes Agents`, and *Goal-driven processes* must be able to explore Space documentary sources, declarative packs, and repositories surgically (state check, hierarchical outline, snippet search, targeted `#L1-200` line reading) without saturating the LLM context window with entire files, while allowing the user to inspect the exact lines read in `<SourceLineInspectorDrawer />` (Story 16.4).
- **Expected vs. current behavior**:
  - Currently, catalog or RAG reads return either full documents or fixed vector chunks without bounded `#Lstart-end` interactive addressing or unified structural exploration primitives.
  - The expected behavior introduces **4 read-only primitives** (`check_resource_state`, `outline_resource_structure`, `search_workspace_snippets`, `inspect_resource_lines`) exposed behind a pure hexagonal port `SurgicalExplorerPort` in `packages/orcia-core/src/orcia_core/ports/surgical_explorer_port.py`, implemented by `SurgicalContextExplorer` in `packages/orcia-connectors/src/orcia_connectors/surgical.py`, and served by FastAPI (`GET /api/v1/sources/inspect-lines` and `POST /api/v1/sources/surgical-explore`).
- **Specific constraints from `ARCHITECTURE-SPINE.md` & invariants**:
  - **Hexagonal Isolation (`AD-19` Contracts 1..3 & `AD-20` Contract 4)**: `orcia_core` never imports `orcia_connectors`, `fastapi`, `sqlalchemy`, `dbos`, `redis`, `dramatiq`, or `litellm`.
  - **Domain Isolation (`CA-9.1.1` / `test_core_domain_isolation.py`)**: Zero occurrences of SDLC keywords (`jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd`) in `packages/orcia-core/src/orcia_core/`.
  - **`READ_SOURCE` Governance (`CA-16.1.2`)**: If the caller lacks the `READ_SOURCE` authorization on the resource or space (or if the resource is `CONFIDENTIAL_RESTRICTED` / masked by the *Permission Broker*), zero source lines leak (`lines=[]`, `snippets=[]`, `outline=[]`); the explorer returns a governed observation with `redacted=True`, `redacted_reason="READ_SOURCE_REQUIRED"`, and `permission_request_hint`.
  - **Path Traversal & SSRF Security**: Strict rejection of `..`, null bytes `\x00`, absolute paths outside allowed roots (`packs/`, `docs/`, `specs/` or registered virtual schemes `pack://`, `catalog://`, `orcia://`), and systematic rejection of Cloud Metadata SSRF targets (`169.254.169.254`, `169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`) via `ValidationDomainError` / `PolicyDeniedError` (**RFC 9457 Problem Details** envelope with `trace_id`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus_query("PermissionBroker READ_SOURCE is_safe_llm_endpoint_url ports connectors dependencies")`: identifies existing inspection chains `proc_1002_inspect_catalog_reso` (`inspect_catalog_resource` in `org_and_workspaces.py:L91-116`) and `proc_995_get_catalog_resource` (`get_catalog_resource_source` in `org_and_workspaces.py:L125-147`), as well as the SSRF guard `is_safe_llm_endpoint_url` (`assistant_llm_providers.py:L57-77`).
  - `gitnexus_context({name: "is_safe_llm_endpoint_url"})`: confirms blocked hosts (`169.254.169.254`, `100.100.100.200`, `metadata.google.internal`, IPv4/IPv6 link-local `fe80::/10`). We implement a standalone SSRF/URI guard without an `orcia_api` dependency inside `orcia_connectors/surgical.py`.
  - `gitnexus_impact({target: "MatrixPermissionEvaluator", direction: "upstream"})`: `impactedCount: 17` (`d=1: 8`, `d=2: 5`, `d=3: 4`), risk `MEDIUM` — we consume `MatrixPermissionEvaluator` and `PermissionBrokerService` read-only via callback/policy injection in `apps/api/src/orcia_api/dependencies/workspace_and_packs.py`, without modifying the signature of `MatrixPermissionEvaluator`.
- **Exploration & Key Figures (Size of affected files)**:
  - `packages/orcia-core/src/orcia_core/ports/__init__.py`: `18` lines.
  - `packages/orcia-connectors/src/orcia_connectors/__init__.py`: `97` lines.
  - `apps/api/src/orcia_api/dependencies/core_and_lifespan.py`: `385` lines $\rightarrow$ **do not bloat this file**; we place the `get_surgical_explorer_service` provider in `apps/api/src/orcia_api/dependencies/workspace_and_packs.py` (currently `106` lines).
  - `apps/api/src/orcia_api/main.py`: `106` lines.
  - All newly created files will strictly respect the `< 350` lines per file limit.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - Extracted extension-normalized badge resolution (`M↓`, `Y`, `TS`, `PY`, `JSON`, `SQL`, `DOC`) and `Analyzed {badge} {filename} #L{start}-{end}` formatting directly into the `orcia_connectors/surgical.py` adapter with a typed contract `SurgicalFileBadgeCode` in `orcia_core/ports/surgical_explorer_port.py`, so `NonDeterministicReflexiveRuntime` (Story 16.2) and `<SourceLineInspectorDrawer />` (Story 16.4) consume the exact same structure without UI-side re-parsing.
  - Explicit registration of `PolicyDeniedError` in `DOMAIN_ERROR_CLASSES` (`apps/api/src/orcia_api/errors/registry.py`) to ensure direct, uniform HTTP `403 ERR_POLICY_DENIED` RFC 9457 resolution.
  - No additional technical debt ticket required: the `< 350` line modular split is natively respected across every layer.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- **No Alembic migration required for Story 16.1**: the 4 surgical exploration primitives operate in governed read-only mode over declarative repositories (`packs/`, `docs/`, `specs/`) and resolved resources (`pack://`, `catalog://`, `orcia://`), with no additional SQL transactional writes.

### 2.2 Hexagonal Core & Connectors (`packages/orcia-core/`, `packages/orcia-connectors/`)
- **`packages/orcia-core/src/orcia_core/ports/surgical_explorer_port.py`** (and re-export in `orcia_core/ports/__init__.py`):
  - `MAX_SURGICAL_LINES: Final[int] = 250`.
  - `SurgicalPrimitiveName(StrEnum)`: `CHECK_RESOURCE_STATE = "check_resource_state"`, `OUTLINE_RESOURCE_STRUCTURE = "outline_resource_structure"`, `SEARCH_WORKSPACE_SNIPPETS = "search_workspace_snippets"`, `INSPECT_RESOURCE_LINES = "inspect_resource_lines"`.
  - `SurgicalFileBadgeCode = Literal["M↓", "Y", "TS", "PY", "DOC", "JSON", "SQL"]`.
  - Pydantic v2 models (`ConfigDict(extra="forbid")`):
    - `SurgicalLineEntry(line_number: int, content: str)`
    - `SurgicalOutlineNode(kind: str, title: str, line_number: int, level: int = 1)`
    - `SurgicalSnippetMatch(resource_uri: str, display_filename: str, file_badge_code: SurgicalFileBadgeCode, start_line: int, end_line: int, excerpt: str)`
    - `SurgicalObservation` grouping `kind`, `resource_uri`, `display_filename`, `file_badge_code`, `formatted_badge`, `exists`, `start_line`, `end_line`, `total_lines`, `lines`, `outline`, `snippets`, `check_label`, `summary`, `sha256`, `redacted: bool = False`, `redacted_reason: str | None = None`, `permission_request_hint: str | None = None`.
  - `@runtime_checkable class SurgicalExplorerPort(Protocol)` exposing `async def execute_primitive(...) -> SurgicalObservation` and `async def inspect_lines(...) -> SurgicalObservation`.
  - Zero forbidden external dependencies and zero business terms forbidden by `test_core_domain_isolation.py`.
- **`packages/orcia-connectors/src/orcia_connectors/surgical.py`** (+ extraction/security submodule if needed to stay `< 350` lines, and export in `orcia_connectors/__init__.py`):
  - `SurgicalContextExplorer` implementing `SurgicalExplorerPort`:
    1. **URI Validation, Anti-Traversal & Anti-SSRF**: rejection of `..`, `\x00`, `http(s)://` URLs targeting link-local IP / Cloud Metadata (`169.254.169.254`, `169.254.0.0/16`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`), arbitrary `file://` URIs, and absolute paths outside allowed roots (`packs/`, `docs/`, `specs/`, or injected roots, plus `pack://<slug>/...`, `catalog://...`, `orcia://...`). Raises `ValidationDomainError` (`422`) or `PolicyDeniedError` (`403`).
    2. **`READ_SOURCE` Governance**: accepts both a call-level flag `has_read_source: bool` and an optional policy callback `read_source_authorizer(uri, workspace_id, actor_id) -> tuple[bool, str | None]`. On denial, immediately returns a redacted `SurgicalObservation` (`redacted=True`, `redacted_reason="READ_SOURCE_REQUIRED"`, `lines=[]`, `outline=[]`, `snippets=[]`, `sha256=None`, `permission_request_hint=...`).
    3. **`check_resource_state`**: checks existence, computes `sha256` and `total_lines`, and populates `check_label` + `summary`.
    4. **`outline_resource_structure`**: extracts Markdown headings (`#`..`####`), 1st and 2nd level YAML/JSON keys, and Python/TypeScript `class`/`def`/`async def`/`function`/`export` declarations with exact 1-indexed line numbers without catastrophic regexes.
    5. **`search_workspace_snippets`**: case-insensitive literal/substring search (zero ReDoS, linear complexity $O(N)$, results capped by `max_results <= 50`) across authorized text files in scope, returning `SurgicalSnippetMatch` items numbered `#Lstart-end`.
    6. **`inspect_resource_lines`**: 1-indexed inclusive read capped at `MAX_SURGICAL_LINES = 250` (`actual_end = min(total_lines, start_line + 249, end_line)`), badge resolution (`M↓`, `Y`, `TS`, `PY`, `JSON`, `SQL`, `DOC`), and `formatted_badge = f"Analyzed {badge} {filename} #L{actual_start}-{actual_end}"`.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)
- **`apps/api/src/orcia_api/schemas/reflexive_execution.py`**:
  - Pydantic v2 HTTP DTOs (`ConfigDict(extra="forbid")`): `SurgicalLineEntrySchema`, `SurgicalOutlineNodeSchema`, `SurgicalSnippetMatchSchema`, `SurgicalInspectLinesResponse`, `SurgicalExploreRequest`, `SurgicalExploreResponse`.
  - Added `"reflexive_execution"` to `SCHEMA_DOMAIN_MODULES` in `scripts/export_openapi.py`.
- **`apps/api/src/orcia_api/dependencies/workspace_and_packs.py` & `__init__.py`**:
  - Provider `get_surgical_explorer_service(request: Request) -> SurgicalExplorerPort` attached to `request.app.state.surgical_explorer_service` (zero `_DEFAULT_*` import-time singletons).
- **`apps/api/src/orcia_api/routers/sources_surgical.py`** (mounted in `apps/api/src/orcia_api/main.py`):
  - `GET /api/v1/sources/inspect-lines` (`uri`, `start_line: int = 1`, `end_line: int = 200`, `workspace_id: str | None = None`, `persona_key: str | None = None`): resolves the `READ_SOURCE` authorization context (authenticated user / catalog ACL `evaluate_catalog_resource` / `CONFIDENTIAL_RESTRICTED` workspace / test/local `X-Orcia-Read-Source: denied` simulation or restriction header), calls `explorer.inspect_lines(...)`, and returns `SurgicalInspectLinesResponse` with `trace_id`.
  - `POST /api/v1/sources/surgical-explore`: executes one of the 4 read-only primitives via `explorer.execute_primitive(...)` and returns `SurgicalExploreResponse`.
  - Registered `PolicyDeniedError` in `apps/api/src/orcia_api/errors/registry.py`.
- **`packages/api-client/`**:
  - Deterministic regeneration via `.venv/bin/python scripts/export_openapi.py` producing `openapi.json`, `src/generated/schema.ts`, and the new shard `src/generated/reflexive_execution.ts` (`--check` at `0-diff`).
- **`docs/product/capabilities.yaml`**:
  - Updated `CAP-160` (`status: partial`, added `api: "/api/v1/sources/inspect-lines + /api/v1/sources/surgical-explore (sources_surgical.py)"` in `surfaces` and referenced test suites).

### 2.4 User Interface & Experience (`apps/web/`)
- No new React components in Story 16.1 (`<AgentExecutionTrace />` and `<SourceLineInspectorDrawer />` are scheduled for Story 16.4).
- Enriched `apps/web/e2e/00-stack-smoke.spec.ts` to validate end-to-end through the Vite $\rightarrow$ FastAPI proxy on the real E2E stack (`PG18 + Redis + FastAPI`) the surgical inspection `GET /api/v1/sources/inspect-lines?uri=docs/product/capabilities.yaml&start_line=1&end_line=40` (`200 OK`, `40` lines, `Y` badge) and RFC 9457 blocking of `../`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**:
  - `tests/unit/connectors/test_surgical_context_explorer.py`: tests the 4 primitives, strict `250`-line cap, `M↓`/`Y`/`TS`/`PY`/`JSON`/`SQL`/`DOC` badges, `isinstance(explorer, SurgicalExplorerPort)` compliance, `READ_SOURCE` masking (`redacted=True`, `0` leaked lines), and Path Traversal / SSRF rejections.
  - `tests/unit/core/test_core_domain_isolation.py` & `tests/unit/test_codebase_architectural_anti_patterns_audit.py`: strict domain isolation and AST non-regression.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `tests/integration/`)**:
  - `tests/integration/api/test_story_16_1_sources_surgical_api.py`: vertical `AsyncClient` test + real PostgreSQL 18 container (`testcontainers-python`) on `GET /api/v1/sources/inspect-lines` (`docs/product/capabilities.yaml` `#L1-50`, `packs/sdlc/pack.yaml`), `POST /api/v1/sources/surgical-explore`, SQL `SELECT` verification on PostgreSQL 18, RFC 9457 envelopes (`application/problem+json` + `trace_id`), and `READ_SOURCE` masking on black-box resource (`res-blackbox-security-agent` / `READ_SOURCE` denied).
- **Layer 3 (OpenAPI 3.1 `0-diff` Contracts, `lint-imports` & `lint_spine.py`)**:
  - `.venv/bin/python scripts/export_openapi.py --check`, `.venv/bin/lint-imports` (`5 contracts kept, 0 broken`), `lint_spine.py` (`0 findings`).
- **Layer 4 (AI Evals)**: Zero LLM regression (`$0` external calls).
- **Security / Red-Team Layer**: Anti-*Confused Deputy* (`READ_SOURCE`) validation, Path Traversal rejection (`../`, null bytes, external absolute paths), and SSRF rejection (`169.254.169.254`, `fe80::1`, `metadata.google.internal`, `100.100.100.200`).
- **Layer 5 (Bi-Server Playwright Browser E2E)**:
  - Real execution of `apps/web/e2e/00-stack-smoke.spec.ts` (`--project=desktop-cockpit`) verifying `GET /api/v1/sources/inspect-lines` via the Vite $\rightarrow$ FastAPI proxy on the real E2E stack.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Developed & Modified
| File | Type (Creation / Modification) | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/ports/surgical_explorer_port.py` | Creation (`135` lines) | Pure hexagonal port `@runtime_checkable class SurgicalExplorerPort(Protocol)`, `MAX_SURGICAL_LINES = 250` constant, `SurgicalPrimitiveName` enum, and strict Pydantic v2 models (`ConfigDict(extra="forbid")`) `SurgicalLineEntry`, `SurgicalOutlineNode`, `SurgicalSnippetMatch`, `SurgicalObservation`. |
| `packages/orcia-core/src/orcia_core/ports/__init__.py` | Modification (`37` lines) | Public re-export of `SurgicalExplorerPort` and surgical exploration contracts. |
| `packages/orcia-core/src/orcia_core/orchestration/agents_and_skills_models.py` | Modification (isolation fix) | Replaced default MCP tool keys with agnostic identifiers to maintain `0` business vocabulary leaks in `orcia_core`. |
| `packages/orcia-connectors/src/orcia_connectors/_surgical_parsers.py` | Creation (`264` lines) | URI security guards (rejection of null bytes, `..`, `file://`, SSRF `169.254.169.254` / `fe80::/10` / `metadata.google.internal` / `100.100.100.200`), badge resolution (`M↓`, `Y`, `TS`, `PY`, `JSON`, `SQL`, `DOC`), and structural outline extractors (`MD`, `YAML`, `JSON`, `PY` AST + fallback, `TS`). |
| `packages/orcia-connectors/src/orcia_connectors/_surgical_observations.py` | Creation (`185` lines) | Pure builders for `SurgicalObservation` (SHA-256 state, outline, 1-indexed slice capped at `250` lines, contextualized `#Lstart-end` snippets, and `READ_SOURCE_REQUIRED` masked observation). |
| `packages/orcia-connectors/src/orcia_connectors/surgical.py` | Creation (`322` lines) | Governed adapter `SurgicalContextExplorer` implementing the 4 primitives in non-blocking read-only mode (`asyncio.to_thread`) over allowed roots (`packs`, `docs`, `specs` + virtual `pack://` / Catalog URIs). |
| `packages/orcia-connectors/src/orcia_connectors/__init__.py` | Modification | Public export of `SurgicalContextExplorer` and its parsing/security utilities. |
| `apps/api/src/orcia_api/schemas/reflexive_execution.py` | Creation (`88` lines) | Strict OpenAPI 3.1 DTOs (`SurgicalExploreRequest`, `SurgicalObservationResponse`, `SurgicalLineResponse`, `SurgicalOutlineNodeResponse`, `SurgicalSnippetResponse`). |
| `apps/api/src/orcia_api/routers/sources_surgical.py` | Creation (`156` lines) | FastAPI router exposing `GET /api/v1/sources/inspect-lines` and `POST /api/v1/sources/surgical-explore` with authentication check and `READ_SOURCE` propagation. |
| `apps/api/src/orcia_api/dependencies/workspace_and_packs.py` & `__init__.py` | Modification (`176` lines) | Composition Root injection `get_surgical_explorer_service` wired to the Federated Catalog and RBAC matrix (`CONFIDENTIAL_RESTRICTED`, `READ_SOURCE`). |
| `apps/api/src/orcia_api/errors/registry.py` & `apps/api/src/orcia_api/main.py` | Modification | Registered `PolicyDeniedError` in the RFC 9457 registry and mounted `sources_surgical_router`. |
| `scripts/export_openapi.py`, `packages/api-client/src/generated/reflexive_execution.ts`, `packages/api-client/src/domains/reflexiveExecution.ts`, `packages/api-client/src/index.ts` | Modification / Creation | Regenerated `reflexive_execution` OpenAPI shard (`0-diff`) and typed TypeScript client (`inspectSourceLines`, `executeSurgicalPrimitive`). |
| `tests/unit/connectors/test_surgical_context_explorer.py` & `tests/unit/core/test_core_domain_isolation.py` | Creation (`367` lines) / Modification | Comprehensive unit tests for the 4 primitives, `250`-line cap, `READ_SOURCE` masking, Path Traversal/SSRF guards, and addition of `orcia_core/ports` to the domain isolation scope. |
| `tests/integration/api/test_story_16_1_sources_surgical_api.py` | Creation (`253` lines) | Vertical integration tests FastAPI + PostgreSQL 18 (`testcontainers`) verifying `GET /inspect-lines`, `POST /surgical-explore`, RFC 9457 envelopes (`trace_id`), and `READ_SOURCE` masking. |
| `apps/web/e2e/00-stack-smoke.spec.ts` & `docs/product/capabilities.yaml` | Modification | Real Playwright E2E validation via Vite $\rightarrow$ FastAPI proxy on the full stack and update of `CAP-160` (`status: partial`, `surfaces.api`, and `tests`). |

### 3.2 Quantitative Results, Metrics & Quality
- **Controlled file sizes**: all created application files are strictly `< 350` lines (`surgical_explorer_port.py`: `135` l., `_surgical_observations.py`: `185` l., `_surgical_parsers.py`: `264` l., `surgical.py`: `322` l., `reflexive_execution.py`: `88` l., `sources_surgical.py`: `156` l.).
- **Story 16.1 unit coverage**: **`92.44%`** (`>= 90%` required; `surgical_explorer_port.py`: `100%`, `_surgical_observations.py`: `100%`, `_surgical_parsers.py`: `95%`).
- **Static analysis & hexagonal boundaries**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors** (`670` compliant files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** across `273` source files.
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`**.
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `lint_spine.py`: **`0` findings** (`ok: true`).

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & 1b (Python & TypeScript/Vitest Unit Tests)**:
  - Python: `13 passed` across domain isolation (`test_core_domain_isolation.py`), AST anti-patterns (`test_codebase_architectural_anti_patterns_audit.py`), and surgical exploration (`test_surgical_context_explorer.py`, coverage `92.44%`).
  - TypeScript Monorepo (`pnpm turbo run lint typecheck test`): **`9/9` green tasks** (`53 passed` in `@orcia/web`).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18`)**:
  - `.venv/bin/pytest tests/integration/api/test_story_16_1_sources_surgical_api.py`: **`2 passed`** against a real ephemeral `pgvector/pgvector:pg18` container (`SELECT current_setting('server_version_num') >= 180000`), validating the `250`-line cap, the 4 primitives, `READ_SOURCE` masking (`redacted=True`, `lines=[]`), and RFC 9457 rejections (`422 ERR_VALIDATION_FAILED`, `403 ERR_POLICY_DENIED`).
- **Layer 3 & Security**: `0-diff` OpenAPI 3.1 contracts, `lint-imports` (`5/5`), and systematic blocking of Path Traversal (`../`, `%2e%2e`, `\x00`, `/etc/passwd`, `file://`) and SSRF (`169.254.169.254`, `fe80::1`, `metadata.google.internal`, `100.100.100.200`) vectors.
- **Layer 5 (Real Bi-Server Playwright E2E)**:
  - `pnpm --filter @orcia/web exec playwright test e2e/00-stack-smoke.spec.ts --project=desktop-cockpit`: **`3 passed (26.1s)`** on the real PostgreSQL 18 + Redis 7.4 + Alembic `head` + FastAPI + Vite + Chromium stack, confirming `200 OK` (`40` lines, `Y` badge) on `/api/v1/sources/inspect-lines` and `422 application/problem+json` on `../pyproject.toml`.
- **Post-Implementation GitNexus Audit**:
  - `npx gitnexus analyze` (`21,006` nodes, `35,681` edges).
  - `gitnexus_impact({target: "SurgicalContextExplorer", direction: "upstream"})`: `impactedCount = 4` (`>= 1` outside `tests/`, zero orphan adapters).
  - `gitnexus_detect_changes({scope: "all"})`: `changed_files = 16`, `changed_count = 26`, `affected_count = 112` (clean wiring in `create_app`).

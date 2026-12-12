# Story 16.2 — `NonDeterministicReflexiveRuntime` Engine (Pure `asyncio`, Real SSE Streaming & `F5`-Surviving `WritePreviewCard` *Suspend/Resume*)

- **Date**: 2026-11-11
- **Story / Sprint Key**: `16-2-moteur-reflexif-non-deterministe-asyncio-sse-et-suspend-resume` (`Epic 16`)
- **Capability(ies)**: `CAP-160` — classification: `feature`
- **Author / Context**: Core Platform & AI Runtime Team — Implementation of the non-deterministic reflexive orchestration engine `NonDeterministicReflexiveRuntime` in 100% pure `asyncio` (zero DBOS system tables), aligned with the 2 locked effort modes (`Standard` vs `Approfondi`), featuring real-time SSE streaming (`THOUGHT_DELTA`, `ANSWER_TOKEN_DELTA`, `#Lstart-end` surgical trace events), strict separation of `■ Arrêter` vs `Synthétiser maintenant`, bounded delegation (`max_delegation_depth = 1`), *Stateless Suspend/Resume* pause on `WritePreviewCard` surviving `F5` (PostgreSQL 18 `reflexive_execution_sessions` TTL `24h` + `SignedApprovalToken`), and `ClaimCheckPointer` archiving (`FR-1`, `FR-14`, `FR-20`, `FR-22`, `FR-24`, `FR-33`, `FR-36`, `AD-17`, `AD-19`, `AD-20`).
- **Associated Commits**: *(to be completed in Section 3 after atomic commit)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Business & technical opportunity**: `Mon Assistant`, `Mes Agents`, and *Goal-driven (adaptive) processes* require an adaptive `Think -> Act -> Observe` reasoning loop with minimal latency (immediate TTFT over SSE streaming, `#Lstart-end` surgical exploration via `SurgicalExplorerPort`) without paying the transactional DBOS step-logging cost for every micro-read action.
- **Expected vs. current behavior**:
  - Following Story 16.1 (`5768a12`), ORCIA has the `SurgicalExplorerPort` port and the 4 read-only primitives (`SurgicalContextExplorer`), but not yet the `NonDeterministicReflexiveRuntime` engine, lightweight `reflexive_execution_sessions` session persistence, or the `/api/v1/executions/*` REST/SSE routes.
  - Story 16.2 delivers:
    1. Pure hexagonal ports `ReflexiveLlmPort`, `ReflexiveEventStreamPort`, `ReflexiveSessionStorePort`, and `ReflexiveWriteGatePort` in `orcia_core/ports/reflexive_runtime_ports.py`.
    2. Schemas `ProcessOrchestrationType`, `ReflexiveRuntimeConfig` (unified on `Standard` `(4 turns, 8_000 tokens)` and `Approfondi` `(25 turns, 48_000 tokens)`), `TraceEventKind`, `AgentTraceEvent`, `ReflexiveTurnDecision`, `PendingWritePreviewSpec`, and `ReflexiveSessionSnapshot` (TTL `24h`) in `orcia_core/agents/reflexive_schemas.py`.
    3. The `NonDeterministicReflexiveRuntime` engine (`orcia_core/agents/reflexive_runtime.py`) in 100% pure `asyncio` (zero `@DBOS.workflow` / `@DBOS.step`), handling `cancel_execution` (`0` extra LLM calls) vs `request_synthesize_now` (`force_final = True`), bounded delegation at `max_delegation_depth = 1` over a shared token budget, *Stateless Suspend/Resume* on `WritePreviewCard` immediately releasing the ASGI coroutine, and final archiving via `ClaimCheckStorageService.store_artifact()`.
    4. PostgreSQL 18 migration `20261111_01_reflexive_execution_sessions.py`, SQL (`SqlReflexiveSessionStore`), SSE/Redis (`ReflexiveEventStreamBroker`), and Write-Preview (`ConnectorReflexiveWriteGateAdapter`) adapters, as well as the FastAPI router `executions_trace.py` and the OpenAPI 3.1 `@orcia/api-client` SDK (`0-diff`).
- **Specific constraints from `ARCHITECTURE-SPINE.md` & `GEMINI.md`**:
  - **Hexagonal Isolation (`AD-19` Contracts 1..3 & `AD-20` Contract 4)**: `orcia_core.ports` imports neither external SDKs nor higher-layer modules (`agents`, `workflows`, `storage`); `orcia_core` never imports `orcia_connectors` and contains no forbidden business keywords (`jira`, `confluence`, `git_branch`, `wsjf`, `rovo`, `copilot`, `safe`, `prd`).
  - **4 FastAPI/SSE Invariants (`GEMINI.md` §4)**: Zero synchronous HTTP/DB clients in `routers/` (`TID251`), real `AsyncIterator` SSE streaming preserving `\n` and Markdown indentation verbatim (**zero `.split(" ")`**), provider/language agnosticism, zero silent `except Exception:`.
  - **RBAC Security & Write Governance**: `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection on all mutations (`POST`), and cryptographic `SignedApprovalToken` (`HMAC-SHA256` + `payload_sha256`) verification before any external write execution during `approve-write`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - `gitnexus_query("ClaimCheckStorageService SurgicalExplorerPort SignedApprovalToken ObserverModeReadOnlyError StreamingResponse")`: identifies the `run_bounded_workflow_v2` / `apply_hitl_signal_to_run` flows consuming `ClaimCheckStorageService` and `verify_signed_approval_token`.
  - `gitnexus_context({name: "ClaimCheckStorageService"})`: confirms the synchronous non-blocking I/O signature `store_artifact(*, run_id, step_id, iteration, content, mime_type) -> ClaimCheckPointer` (`s3://orcia-artifacts/...`, 64-char `sha256`).
  - `gitnexus_impact({target: "SurgicalExplorerPort", direction: "upstream"})`: `impactedCount = 2`, risk `LOW` (`SurgicalContextExplorer`, `orcia_core/ports/__init__.py`).
  - `gitnexus_impact({target: "SignedApprovalToken", direction: "upstream"})`: `impactedCount = 11`, risk `MEDIUM` (`orcia_connectors/protocol.py` + 5 enterprise connectors + `bounded_workflow_v2.py`) — we reuse `WritePreviewCard`, `SignedApprovalToken`, and `verify_signed_approval_token` without modifying their signatures in `orcia_connectors/reflexive_write_gate.py`.
  - `gitnexus_impact({target: "ObserverModeReadOnlyError", direction: "upstream"})`: `impactedCount = 87`, risk `MEDIUM` — standardized pattern (`user.platform_role in ("OBSERVER", "BU_DIRECTOR")` or `access_mode == "READ_ONLY_OBSERVER"` $\rightarrow$ `403 ERR_OBSERVER_MODE_READ_ONLY`).
- **Exploration & Key Figures (Database & Size)**:
  - Latest Alembic revision: `20261108_0910` (`20261108_0910_declarative_packs_and_workflows_v2.py`). The new migration `20261111_01_reflexive_execution_sessions.py` chains cleanly with `down_revision = "20261108_0910"`.
  - File size control: `apps/api/src/orcia_api/dependencies/workspace_and_packs.py` is already `178` lines; to strictly respect the `< 350` lines ceiling on every file, we create a dedicated module `apps/api/src/orcia_api/dependencies/reflexive_execution.py` re-exported by `dependencies/__init__.py`.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - Extracted `(max_turns, max_budget_tokens)` budget resolution from `EffortLevel` directly onto `ReflexiveRuntimeConfig` so `Mon Assistant`, `Mes Agents`, and `ProcessExecutionDispatcher` (Story 16.3) share a single source of truth.
  - Cleanly split `packages/orcia-core/src/orcia_core/agents/` into short, cohesive modules (`reflexive_schemas.py`, `reflexive_runtime.py`, `llm_adapter.py`, `_internal/sql_reflexive_sessions.py`, `_internal/redis_event_stream.py`), each `< 350` lines.
  - No additional technical debt ticket required.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/20261111_01_reflexive_execution_sessions.py`)
- Revision `20261111_01` (`down_revision = "20261108_0910"`), raw SQL via `op.execute(sa.text(...))` (zero ORM imports):
  - Table `reflexive_execution_sessions`:
    - `execution_id VARCHAR(128) PRIMARY KEY` (UUIDv7 string compatible)
    - `workspace_id VARCHAR(128) NULL`
    - `actor_slug VARCHAR(128) NOT NULL`
    - `orchestration_mode VARCHAR(32) NOT NULL DEFAULT 'non_deterministic'`
    - `effort_level VARCHAR(32) NOT NULL DEFAULT 'default'`
    - `status VARCHAR(32) NOT NULL` (`RUNNING`, `WAITING_WRITE_PREVIEW`, `COMPLETED`, `CANCELLED`, `FAILED`)
    - `snapshot_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb`
    - `created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
    - `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
    - `expires_at TIMESTAMPTZ NOT NULL` (TTL `24h`)
  - Composite B-Tree index `ix_reflexive_exec_sessions_ws_status_updated` on `(workspace_id, status, updated_at DESC)` for rehydration and supervision queries `< 5 ms`.
  - Full reversibility verified by integration test (`downgrade` then `upgrade head`).
  - Explicit addition of `"reflexive_execution_sessions"` to `ORDERED_MUTABLE_TABLES_TO_CLEAR` in `infra/scripts/maintenance/09_reset_db_first_boot.py`.

### 2.2 Hexagonal Core & Connectors (`packages/orcia-core/`, `packages/orcia-connectors/`)
- **`pyproject.toml` & `tests/unit/core/test_core_domain_isolation.py`**:
  - Added `agents` at the top of `AD-19 Contract 2` (`"bootstrap | orchestration | packs | agents"`).
  - Added `ORCIA_CORE_SRC / "agents"` to `isolated_packages` in `test_core_domain_isolation.py`.
- **`packages/orcia-core/src/orcia_core/ports/reflexive_runtime_ports.py`** (re-exported in `orcia_core/ports/__init__.py`):
  - Pure contract models (`ConfigDict(extra="forbid")`, zero dependencies on `agents`/`workflows`/`connectors`): `TraceEventKind`, `AgentTraceEvent`, `PendingWritePreviewSpec`, `ReflexiveWriteApprovalInput`, `ReflexiveLlmChunk`, `ReflexiveTurnInput`, `ReflexiveTurnDecision`.
  - `@runtime_checkable` Protocols: `ReflexiveLlmPort`, `ReflexiveEventStreamPort`, `ReflexiveSessionStorePort`, `ReflexiveWriteGatePort`.
- **`packages/orcia-core/src/orcia_core/agents/reflexive_schemas.py`**:
  - `ProcessOrchestrationType(StrEnum)` (`NON_DETERMINISTIC`, `DETERMINISTIC_DBOS`).
  - `ReflexiveRuntimeConfig` aligned with `EffortLevel` (`Standard` $\rightarrow$ `4` turns / `8_000` tokens; `Approfondi` $\rightarrow$ `25` turns / `48_000` tokens).
  - `ReflexiveScratchpadEntry`, `ReflexiveSessionSnapshot` (including `artifact_pointer: ClaimCheckPointer | None` and `expires_at_utc` at `+24h`).
- **`packages/orcia-core/src/orcia_core/agents/reflexive_runtime.py`**:
  - `NonDeterministicReflexiveRuntime` in 100% pure `asyncio` (zero DBOS):
    - `Think -> Act -> Observe` loop invoking `SurgicalExplorerPort`, publishing `AgentTraceEvent` and `THOUGHT_DELTA` / `ANSWER_TOKEN_DELTA` chunks without altering `\n` or indentation.
    - `cancel_execution(execution_id)` (`status="CANCELLED"`, `LOOP_CANCELLED`, `0` additional LLM calls) vs `request_synthesize_now(execution_id)` (`force_final=True`).
    - Bounded delegation (`max_delegation_depth = 1`): a delegated sub-agent executes with `allow_sub_agent_delegation=False` and debits the parent's `tokens_used` budget.
    - *Stateless Suspend/Resume* pause on `propose_external_write_preview`: calls `ReflexiveWriteGatePort.prepare_write_preview(...)`, emits `WRITE_PREVIEW_REQUESTED`, persists `ReflexiveSessionSnapshot` (`WAITING_WRITE_PREVIEW`, TTL `24h`), and **immediately releases the coroutine**.
    - `resume_after_write_decision(...)`: reloads the snapshot, checks `24h` TTL expiration, executes the signed write (`SignedApprovalToken`) if `approved=True` or logs the human rejection reason in `scratchpad` if `approved=False`, then resumes at `turn + 1` until `COMPLETED` + `ClaimCheckStorageService.store_artifact()`.
- **Infrastructure adapters (`orcia_core/agents/_internal/` & `orcia_connectors/`)**:
  - `orcia_core/agents/llm_adapter.py`: `GatewayReflexiveLlmAdapter` wired to `LlmGatewayPort` (`DeterministicCassetteLLM` / `LiteLLMAdapter`) with stream chunking preserving `\n` and Markdown indentation.
  - `orcia_core/agents/_internal/sql_reflexive_sessions.py`: `SqlReflexiveSessionStore` on PostgreSQL 18 (`AsyncSession` via `session_maker` + clean in-memory fallback strictly outside DB in pure unit tests).
  - `orcia_core/agents/_internal/redis_event_stream.py`: `ReflexiveEventStreamBroker` (real-time `AsyncIterator` + history replay + optional Redis Pub/Sub publishing).
  - `packages/orcia-connectors/src/orcia_connectors/reflexive_write_gate.py`: `ConnectorReflexiveWriteGateAdapter` preparing `WritePreviewCard` and enforcing `verify_signed_approval_token` before `execute_write`.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`, `packages/api-client/`)
- **`apps/api/src/orcia_api/routers/executions_trace.py`** (injected via `dependencies/reflexive_execution.py` and mounted in `main.py`):
  - `READ_ONLY_OBSERVER` guard (`403 ERR_OBSERVER_MODE_READ_ONLY`) on all 4 `POST` routes.
  - `POST /api/v1/executions/reflexive`: starts (inline or as a background task `run_in_background`) a reflexive execution.
  - `GET /api/v1/executions/{execution_id}`: returns the persisted `ReflexiveSessionSnapshot` (`F5` survival).
  - `GET /api/v1/executions/{execution_id}/trace-stream`: `async def` returning a real `StreamingResponse` SSE `text/event-stream` via `AsyncIterator`.
  - `POST /api/v1/executions/{execution_id}/synthesize-now`: sets `force_final = True` (and finalizes if running / resumes).
  - `POST /api/v1/executions/{execution_id}/cancel`: cancels immediately (`CANCELLED`, `LOOP_CANCELLED`).
  - `POST /api/v1/executions/{execution_id}/approve-write`: approves (with verification or governed issuance of `SignedApprovalToken`) or rejects a `WritePreviewCard` and resumes the loop.
- **OpenAPI 3.1 Schemas & TypeScript SDK (`0-diff`)**:
  - Enriched `apps/api/src/orcia_api/schemas/reflexive_execution.py`, exported `.venv/bin/python scripts/export_openapi.py` (`--check` `0-diff`), and enriched `packages/api-client/src/domains/reflexiveExecution.ts`.
  - Updated `CAP-160` in `docs/product/capabilities.yaml`.

### 2.4 User Interface & Experience (`apps/web/`)
- Visual components `<AgentExecutionTrace />` and `<SourceLineInspectorDrawer />` belong to Story 16.4; the typed `@orcia/api-client` already exposes all methods as of Story 16.2 (`startReflexiveExecution`, `getReflexiveExecution`, `buildReflexiveTraceStreamUrl`, `synthesizeReflexiveExecutionNow`, `cancelReflexiveExecution`, `decideReflexiveWritePreview`).
- Enriched `apps/web/e2e/00-stack-smoke.spec.ts` and ran full E2E verification on `00-stack-smoke.spec.ts` + `02-assistant-streaming-and-folders.spec.ts`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a & 1b (Python & TS Unit Tests)**: `tests/unit/core/test_non_deterministic_reflexive_runtime.py`, `tests/unit/core/test_core_domain_isolation.py`, `tests/unit/test_codebase_architectural_anti_patterns_audit.py` + `pnpm turbo run lint typecheck test`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18`)**: `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` on a real `pgvector/pgvector:pg18` container (testing `upgrade`/`downgrade`/`upgrade` of `20261111_01`, direct SQL `SELECT` on `reflexive_execution_sessions`, `F5` survival, `approve-write` $\rightarrow$ `COMPLETED` + `ClaimCheckPointer` resume, SSE `/trace-stream`, `synthesize-now`, `cancel`, and `403 ERR_OBSERVER_MODE_READ_ONLY`).
- **Layer 3 (OpenAPI 3.1 `0-diff` Contracts, `lint-imports` & `lint_spine.py`)**: `export_openapi.py --check`, `lint-imports` (`5/5`), `lint_spine.py` (`0 findings`).
- **Layer 4 & Security**: Zero paid external calls (`DeterministicCassetteLLM`), `403 ERR_POLICY_DENIED` rejection on forged `SignedApprovalToken`, and `403 ERR_OBSERVER_MODE_READ_ONLY` in observer mode.
- **Layer 5 (Real Bi-Server Playwright E2E)**: Real execution on `e2e/00-stack-smoke.spec.ts` and `e2e/02-assistant-streaming-and-folders.spec.ts` (`--project=desktop-cockpit`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Developed & Modified

| File | Action & Size | Responsibility |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/ports/reflexive_runtime_ports.py` & `ports/__init__.py` | Creation (`250` l.) | Pure hexagonal ports (`@runtime_checkable` `Protocol`): `ReflexiveLlmPort`, `ReflexiveSessionStorePort`, `ReflexiveEventStreamPort`, `ReflexiveWriteGatePort`, `AgentTraceEvent`, `TraceEventKind` (`13` typed events), and `PendingWritePreviewSpec` (`0` SDK/framework imports). |
| `packages/orcia-core/src/orcia_core/agents/errors.py` | Creation (`58` l.) | Domain exceptions for the `agents` bounded context (`ReflexiveSessionExpiredError`, `ReflexiveInvalidStateError` inheriting from `OrciaDomainError`). |
| `packages/orcia-core/src/orcia_core/agents/reflexive_schemas.py` | Creation (`224` l.) | Pydantic v2 schemas (`ProcessOrchestrationType`, `ReflexiveRuntimeConfig` with 2 locked modes `Standard` `(4 turns, 8,000 tokens)` and `Approfondi` `(25 turns, 48,000 tokens)`, `ReflexiveScratchpadEntry`, `ReflexiveSessionSnapshot` with `24 h` TTL). |
| `packages/orcia-core/src/orcia_core/agents/_runtime_helpers.py` | Creation (`206` l.) | Pure builders for initial snapshot, delegated sub-session (`delegation_depth = 1`, sub-delegation disabled), turn entries, and `SurgicalObservation` conversion. |
| `packages/orcia-core/src/orcia_core/agents/_runtime_turn_actions.py` | Creation (`313` l.) | Real streaming of `thought_delta` / `answer_token_delta` preserving `\n`, surgical execution, stateless `WAITING_WRITE_PREVIEW` suspension, `WritePreviewCard` application (`SignedApprovalToken` or human rejection), and `ClaimCheckPointer` (`SHA-256`) archiving. |
| `packages/orcia-core/src/orcia_core/agents/reflexive_runtime.py` | Creation (`343` l.) | Pure `asyncio` `NonDeterministicReflexiveRuntime` engine (`0` DBOS decorators/tables), strict separation of `cancel_execution` (`■ Arrêter`, `0` extra LLM turns) vs `request_synthesize_now` (`Synthétiser maintenant` $\rightarrow$ `force_final = True`), bounded delegation `depth <= 1` on shared budget, and `resume_after_write_decision`. |
| `packages/orcia-core/src/orcia_core/agents/llm_adapter.py` | Creation (`195` l.) | Agnostic `GatewayReflexiveLlmAdapter` wired to `LlmGatewayPort` (`LiteLLMAdapter` / `DeterministicCassetteLLM`, character-slice chunking preserving every `\n` and indentation). |
| `packages/orcia-core/src/orcia_core/agents/_internal/sql_reflexive_sessions.py` | Creation (`163` l.) | PostgreSQL 18 adapter `SqlReflexiveSessionStore` (`UUIDv7` `id` + `execution_id`, `INSERT ... ON CONFLICT (execution_id) DO UPDATE`, `F5` survival). |
| `packages/orcia-core/src/orcia_core/agents/_internal/redis_event_stream.py` & `agents/__init__.py` | Creation (`145` l. / `66` l.) | `ReflexiveEventStreamBroker` adapter (Redis 7.4 `RPUSH` + `PUBLISH` with `24 h` TTL and `asyncio.Queue` fallback without duplication across `WAITING_WRITE_PREVIEW` followed by `COMPLETED`). |
| `packages/orcia-connectors/src/orcia_connectors/reflexive_write_gate.py` & `__init__.py` | Creation (`161` l.) | `ConnectorReflexiveWriteGateAdapter` (`OrciaConnectorProtocol` + cryptographic `HMAC-SHA256` `SignedApprovalToken` + `payload_sha256` verification before any external write). |
| `infra/migrations/versions/20261111_01_reflexive_execution_sessions.py` & `09_reset_db_first_boot.py` | Creation (`62` l.) & Mod. | Reversible raw-SQL Alembic migration (`upgrade` / `downgrade` to `20261108_0910`, `UUIDv7` PK, workspace/status and expiration index) + addition to `ORDERED_MUTABLE_TABLES_TO_CLEAR`. |
| `apps/api/src/orcia_api/dependencies/reflexive_execution.py`, `errors/registry.py`, `schemas/reflexive_execution.py`, `routers/executions_trace.py` & `main.py` | Creation (`111` l. / `255` l. / `330` l.) & Mod. | Composition Root `Depends` injection, RFC 9457 registration (`409` / `410`), and 6 `/api/v1/executions/*` REST/SSE routes with `403 ERR_OBSERVER_MODE_READ_ONLY` guard on all mutations. |
| `packages/api-client/src/generated/reflexive_execution.d.ts` & `src/domains/reflexiveExecution.ts` | Regeneration (`0-diff`) & Mod. (`113` l.) | Automatic OpenAPI 3.1 regeneration and typed SDK methods (`startReflexiveExecution`, `getReflexiveExecution`, `buildReflexiveTraceStreamUrl`, `synthesizeReflexiveExecutionNow`, `cancelReflexiveExecution`, `decideReflexiveWritePreview`). |
| `tests/unit/core/test_non_deterministic_reflexive_runtime.py`, `tests/unit/core/test_reflexive_llm_stream_and_gate_adapters.py` & `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` | Creation | Layer 1a TDD suites (`9` reflexive unit tests + AST/domain isolation) and Layer 2 (`2` full scenarios on `pgvector/pgvector:pg18` + `redis:7.4.2-alpine`). |
| `pyproject.toml`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/sprint-status.yaml` & `tech-lead-reports/README.md` | Modification | `AD-19` (`agents`) contract, `CAP-160` update (`executions_trace.py`, `20261111_01`, tests), transition of `16-2` to `done` and `16-3` to `ready-for-dev`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Controlled file sizes (`< 350` lines per source file)**: `reflexive_runtime_ports.py` (`250` l.), `reflexive_schemas.py` (`224` l.), `_runtime_helpers.py` (`206` l.), `_runtime_turn_actions.py` (`313` l.), `reflexive_runtime.py` (`343` l.), `llm_adapter.py` (`195` l.), `sql_reflexive_sessions.py` (`163` l.), `redis_event_stream.py` (`145` l.), `reflexive_write_gate.py` (`161` l.), `schemas/reflexive_execution.py` (`255` l.), `routers/executions_trace.py` (`330` l.).
- **Story 16.2 unit coverage**: **`93.48%`** (`>= 90%` required; `reflexive_runtime_ports.py`: `100%`, `reflexive_write_gate.py`: `100%`, `agents/errors.py`: `100%`, `reflexive_schemas.py`: `98%`, `llm_adapter.py`: `94%`).
- **Static analysis, strict typing & modular boundaries**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors** (`689` compliant files).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **`0` errors** across `287` source files.
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`AD-19` & `AD-20`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff`**.
  - `lint_spine.py`: **`0` findings** (`ok: true`).

### 3.3 Full-Pyramid Validation & Test Procedure (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & 1b (Python & TypeScript/Vitest Unit Tests)**:
  - Python: **`17 passed`** (`93.48%` coverage) across `test_core_domain_isolation.py`, `test_codebase_architectural_anti_patterns_audit.py`, `test_non_deterministic_reflexive_runtime.py`, and `test_reflexive_llm_stream_and_gate_adapters.py` (zero DBOS imports in `orcia_core.agents`, separation of `cancel_execution` vs `request_synthesize_now`, bounded delegation `depth <= 1` on shared budget, `0` coroutines blocked in RAM on `WAITING_WRITE_PREVIEW`, `PolicyDeniedError` rejection on forged `SignedApprovalToken`, and `24 h` TTL expiration).
  - TypeScript Monorepo (`pnpm turbo run lint typecheck test`): **`9/9` green tasks** (`134 passed` total: `73` `@orcia/ui`, `8` `@orcia/api-client`, `53` `@orcia/web`).
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18 + Redis 7.4`)**:
  - `.venv/bin/pytest tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py -v`: **`2 passed` (`12.41s`)** against real ephemeral `pgvector/pgvector:pg18` and `redis:7.4.2-alpine` containers, verifying Alembic reversibility (`upgrade head` $\rightarrow$ `downgrade 20261108_0910` $\rightarrow$ `upgrade head`), direct SQL `SELECT` on `reflexive_execution_sessions` (`Guardrail #2`), `F5` survival on a fresh `create_app()` instance, `HTTP 403 ERR_POLICY_DENIED` rejection on a forged token, `approve-write` $\rightarrow$ `COMPLETED` resume with `ClaimCheckPointer`, real `/trace-stream` SSE flow preserving `\n` + Redis 7.4 history, Day 0 reset (`09_reset_db_first_boot.py`), and `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY` rejection in observer mode.
- **Layer 5 (Real Bi-Server Playwright E2E)**:
  - `pnpm --filter @orcia/web exec playwright test e2e/00-stack-smoke.spec.ts e2e/02-assistant-streaming-and-folders.spec.ts --project=desktop-cockpit`: **`6 passed, 1 skipped (38.9s)`** on the real bi-server stack (PostgreSQL 18 + Redis 7.4 + FastAPI + Vite + Chromium).
- **Post-Implementation GitNexus Audit (`Guardrail #1`)**:
  - `npx gitnexus analyze` (`21,545` nodes, `36,837` edges).
  - `gitnexus_impact({target: "SqlReflexiveSessionStore", direction: "upstream"})`: active non-test caller confirmed via `orcia_core.agents` $\rightarrow$ `apps/api/src/orcia_api/dependencies/reflexive_execution.py` (`0` orphan SQL adapters).
  - `pnpm site:sync && pnpm site:check` & `check_implementation_docs.py`: **`0` errors**.

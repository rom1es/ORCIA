# [2026-11-15 — End-of-Epic 19 Fixes: Final Architecture Review Findings (VALIDATE)]

- **Date**: 2026-11-15
- **Story / Sprint Key**: `2026-11-15-epic-19-correctifs-revue-architecture` (`Epic 19` / `VALIDATE`)
- **Capability(ies)**: `CAP-190` (AI Model Hub & Semantic Embeddings) — classification: `hygiène`
- **Author / Context**: Tech Lead & Senior Dev (`bmad-dev-worker`). Rigorous resolution of the 2 blocking findings and the major and minor findings identified during Winston's final architecture review of Epic 19 (`VALIDATE`).
- **Associated Commits**: to be completed in Section 3.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
The Epic 19 architecture review issued a **GO WITH RESERVATIONS** verdict with 2 blocking issues and several technical debt items:
1. **[BLOCKER B1] Incorrect decryption key in the Dramatiq worker `rag_reindexer.py`**:
   - `cipher = PassthroughVaultCipher(master_key=b"0" * 32)` was hardcoded on line 59.
   - In production, API keys are encrypted with `ORCIA_PASSTHROUGH_MASTER_KEY` (resolved from the environment or `config.py`).
   - Any background reindexing job attempting to decrypt an embedding model's API key systematically crashed with an AES-GCM `InvalidTag` exception.
2. **[BLOCKER B2] Violation of decision D12 on `GET /api/v1/search`**:
   - The `GET /api/v1/search` route in `portal_and_help.py` silently caught `NoActiveEmbeddingModelError` and `RagReindexInProgressError` and fell back to `query_embedding = None`, serving purely lexical V1 results (`200 OK`).
   - Decision D12 and the spec strictly forbid any lexical degraded mode when no embedding model is configured or during an active/failed reindexing job. The route must raise 422 `ERR_NO_ACTIVE_EMBEDDING_MODEL` or 503 `ERR_RAG_REINDEX_IN_PROGRESS`.
3. **[MAJOR M4] `/threads/{thread_id}/turns` route and Assistant routes not protected uniformly**:
   - The collaborative `/threads/{thread_id}/turns` route triggered a turn without checking RAG readiness or embedding model availability.
   - Need to extract a single FastAPI dependency (`require_rag_available`) injected on all routes triggering an Assistant turn or RAG search, paired with an audit test that inspects the FastAPI app and fails if any Assistant/RAG route lacks this dependency.
4. **[MAJOR M1] In-memory fallback `InMemoryReindexManager` in production**:
   - In `dependencies/portal_and_assistant.py` and `routers/_ai_models_reindex_helpers.py`, a fallback to `default_in_memory_reindex_manager` existed when `request.app.state.db_engine` was `None`.
   - Violation of `GEMINI.md` policy (*"keep InMemory\* stores exclusively under tests/unit/fakes/"*).
   - Solution: move `InMemoryReindexManager` under `tests/unit/fakes/in_memory_reindex.py` and enforce exclusive use of PostgreSQL via `get_or_create_shared_db_engine(request)` in production.
5. **[MAJOR M2] Strict duplication of chat URL routing between `ai_models_connection.py` and `assistant_llm_providers.py`**:
   - URL normalization and protocol detection functions (`_is_anthropic`, `_is_gemini_native`, `_normalize_chat_url`, `_build_legacy_local_chat_url`) were duplicated line for line.
   - Solution: extract into a pure module `packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py` (framework-free) reused by `ai_models_connection.py` and `apps/api/src/orcia_api/routers/assistant_llm_providers.py`.
6. **[MAJOR M3] Missing model isolation clause in `search_hybrid_rrf` (`sql_repository.py`)**:
   - The hybrid RRF query lacked a filter on `c.embedding_model_id = :active_model_id`.
   - Theoretical risk of computing cosine distance across heterogeneous vector spaces if chunks from previous models coexisted.
   - Solution: parameter `embedding_model_id: str | None = None` with SQL clause `AND (:active_model_id IS NULL OR c.embedding_model_id = CAST(:active_model_id AS uuid) OR c.embedding IS NULL)`.
7. **[MINOR m1 & m2] Worker HTTP client leak and `sql_reindex.py` line count**:
   - Unclosed `httpx.AsyncClient` in `rag_reindexer.py` -> add `finally: await http_client.aclose()`.
   - `sql_reindex.py` (588 lines) exceeded the 400-line limit in `GEMINI.md` policy -> modular split into `sql_reindex_jobs.py` and `sql_reindex_chunks.py`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis**:
  - `execute_rag_reindex_worker_job_async`: impacts the Dramatiq worker `apps/worker/src/orcia_worker/rag_reindexer.py`.
  - `get_embedding_port` / `require_rag_available`: impacts `portal_and_assistant.py`, `portal_and_help.py`, `assistant.py`, `assistant_workspace.py`, `assistant_workspace_folders.py`, `ontology_and_rag.py`.
  - `search_hybrid_rrf`: impacts `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` and calling routers.
  - `normalize_chat_completions_url` / URL helpers: impacts `ai_models_connection.py` and `assistant_llm_providers.py`.
- **Refactoring Opportunities & Line-Count Control**:
  - Extraction of `ai_models_urls.py` in `orcia_core`, eliminating 60 lines of duplication.
  - Splitting `sql_reindex.py` (588 lines) into `sql_reindex_jobs.py` (~280 lines) and `sql_reindex_chunks.py` (~300 lines).
  - Centralization of the `require_rag_available` dependency ensuring no route reimplements its own locking logic.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No new schema migration required: the `kb_chunks` (`embedding_model_id`, `embedding_generated_at` columns) and `rag_reindex_jobs` tables are already created and reversibility-tested by revisions `20261115_2206` and `20261115_2307`.

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`)
1. **Extraction of `ai_models_urls.py` (`packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py`)**:
   - Pure module without external dependencies.
   - Functions: `is_anthropic_provider`, `is_gemini_native_provider`, `normalize_chat_completions_url`, `build_legacy_local_chat_url`.
   - Reused in `ai_models_connection.py` and re-exported for compatibility.
2. **Model isolation clause in `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py`**:
   - Add `embedding_model_id: str | None = None` parameter to `search_hybrid_rrf`.
   - Inject SQL parameter `:active_model_id` and clause `AND (:active_model_id IS NULL OR c.embedding_model_id = CAST(:active_model_id AS uuid) OR c.embedding IS NULL)`.
3. **Modular split of `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex.py`**:
   - `sql_reindex_jobs.py`: creation, completion, failure, and reading of reindexing jobs.
   - `sql_reindex_chunks.py`: fetching unindexed chunks, batch updating chunks with embedding and `model_id`, queuing pending ingestions.
   - `sql_reindex.py`: facade module re-exporting the entire public API under 40 lines.
4. **Dramatiq Worker Fix (`apps/worker/src/orcia_worker/rag_reindexer.py`)**:
   - Resolve AES-256-GCM master key via `get_env("ORCIA_PASSTHROUGH_MASTER_KEY", "orcia-story-1-2-aes256gcm-master-key-2026")`.
   - Support an optional `vault_cipher: PassthroughVaultCipherProtocol | None = None` parameter.
   - Strict `httpx.AsyncClient` management with closure via `try ... finally: await http_client.aclose()`.
5. **Relocation of `InMemoryReindexManager`**:
   - Remove from `packages/orcia-core/src/orcia_core/rag/reindex.py`.
   - Create `tests/unit/fakes/in_memory_reindex.py` with `InMemoryReindexManager`.
   - Export in `tests/unit/fakes/__init__.py`.

### 2.3 Backend API, Security & Contracts Layer (`apps/api/`)
1. **Creation of the unified `require_rag_available` dependency (`apps/api/src/orcia_api/dependencies/portal_and_assistant.py`)**:
   - Use `get_or_create_shared_db_engine(request)` to check operational RAG status via `check_rag_operational_on_conn(conn)` on PostgreSQL 18.
   - Resolve active GLOBAL model via `get_active_global_embedding_model_pg18`.
   - Raise `RagReindexInProgressError` (503) and `NoActiveEmbeddingModelError` (422).
   - Return the active `EmbeddingPort`.
2. **Strict protection of `GET /api/v1/search` (`apps/api/src/orcia_api/routers/portal_and_help.py`)**:
   - Inject `_embedding_port: Annotated[EmbeddingPort, Depends(require_rag_available)]`.
   - Remove the `try ... except (NoActiveEmbeddingModelError, RagReindexInProgressError): query_embedding = None` block: no search, not even lexical, is allowed if RAG is unavailable or has no model.
3. **Protection of `/threads/{thread_id}/turns` (`apps/api/src/orcia_api/routers/assistant_workspace_folders.py`)**:
   - Inject `_embedding_port: Annotated[EmbeddingPort, Depends(require_rag_available)]`.
4. **Harmonization of Assistant/RAG routes**:
   - Verify and inject `require_rag_available` on `/assistant/chat`, `/assistant/chat/stream`, `/assistant/three-speed/turn`, `/assistant/three-speed/stream`, `/ontology-rag/rag/search`, `/ontology-rag/rag/index-db-ddl`.
5. **Alignment of `assistant_llm_providers.py`**:
   - Import URL helpers from `orcia_core.orchestration.ai_models_urls`.
6. **Removal of all `default_in_memory_reindex_manager` usage in production**:
   - In `_ai_models_reindex_helpers.py`, systematically resolve via `get_or_create_shared_db_engine(request)`.

### 2.4 User Interface & Experience (`apps/web/`)
- No UI regression: HTTP 422 `ERR_NO_ACTIVE_EMBEDDING_MODEL` and HTTP 503 `ERR_RAG_REINDEX_IN_PROGRESS` errors are already mapped to Direction C banners and disabled interactive controls.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Unit Tests)**:
  - Unit test for decryption with the real master key in `rag_reindexer.py`.
  - Audit test enumerating all FastAPI Assistant and RAG routes and asserting the presence of `require_rag_available` (or `get_embedding_port`).
  - Isolation test for `InMemoryReindexManager` under `tests/unit/fakes/in_memory_reindex.py`.
  - Unit test for `ai_models_urls.py`.
- **Layer 2 (PostgreSQL 18 Integration)**:
  - Test `GET /api/v1/search` returning 422 without a model and 503 during a reindexing job.
  - Test `search_hybrid_rrf` filtering with two different models verifying vector isolation.
  - Test execution of Dramatiq worker `execute_rag_reindex_worker_job_async` with API key encrypted via `ORCIA_PASSTHROUGH_MASTER_KEY`.
- **Layer 3 (API Contracts & Lint)**:
  - Verify `ruff`, `mypy --strict`, `lint-imports` (zero violations).

---

## 3. Summary of Changes & Results (Post-Implementation)
### 3.1 Summary Table of Created and Modified Files

| File | Action Type | Scope | Role & Justification |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_urls.py` | Created | Hexagonal core | Pure framework-agnostic URL normalization and protocol detection functions (M2) |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_connection.py` | Modified | Hexagonal core | Removed duplication, delegated to `ai_models_urls.py` |
| `apps/api/src/orcia_api/routers/assistant_llm_providers.py` | Modified | FastAPI API | Reused URL helpers from `ai_models_urls.py` |
| `apps/worker/src/orcia_worker/rag_reindexer.py` | Modified | Dramatiq worker | Used real `ORCIA_PASSTHROUGH_MASTER_KEY` master key and closed HTTP client (B1, m1) |
| `tests/unit/fakes/in_memory_reindex.py` | Created | Test fakes | Moved `InMemoryReindexManager` out of production code (M1) |
| `tests/unit/fakes/__init__.py` | Modified | Test fakes | Exported `InMemoryReindexManager` fake for unit tests |
| `packages/orcia-core/src/orcia_core/rag/reindex.py` | Modified | RAG core | Removed `InMemory*` classes from production code |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_repository.py` | Modified | RAG storage | Added `embedding_model_id = <active_model>` filter in the vector branch (M3) |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_chunks.py` | Created | RAG storage | Split SQL chunk batch operations (< 160 lines) (m2) |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_jobs.py` | Created | RAG storage | Split SQL job management (< 300 lines) (m2) |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex_lifecycle.py` | Created | RAG storage | Split lifecycle and outbox handling (< 170 lines) (m2) |
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_reindex.py` | Modified | RAG storage | Unified facade without duplication (< 40 lines) |
| `apps/api/src/orcia_api/dependencies/portal_and_assistant.py` | Modified | API injection | Extracted `require_rag_available` dependency and removed in-memory fallback (M1, M4) |
| `apps/api/src/orcia_api/dependencies/__init__.py` | Modified | API injection | Exported `require_rag_available` |
| `apps/api/src/orcia_api/routers/_ai_models_reindex_helpers.py` | Modified | FastAPI API | Enforced exclusive use of PostgreSQL in production |
| `apps/api/src/orcia_api/routers/portal_and_help.py` | Modified | FastAPI API | Protected `GET /api/v1/search` with 422 and 503 without lexical swallow (B2) |
| `apps/api/src/orcia_api/routers/assistant_workspace_folders.py` | Modified | FastAPI API | Protected `/threads/{id}/turns` via `require_rag_available` (M4) |
| `apps/api/src/orcia_api/routers/assistant.py` | Modified | FastAPI API | Protected `/chat` and `/chat/stream` via `require_rag_available` (M4) |
| `apps/api/src/orcia_api/routers/assistant_workspace.py` | Modified | FastAPI API | Protected `/three-speed/turn` and `/stream` via `require_rag_available` (M4) |
| `apps/api/src/orcia_api/routers/ontology_and_rag.py` | Modified | FastAPI API | Protected `/rag/search` and `/rag/index-db-ddl` via `require_rag_available` (M4) |
| `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` | Created | Layer 1 Unit | Automated audit of all FastAPI Assistant & RAG routes (M4) |
| `tests/unit/test_rag_reindexer_vault_cipher_and_http_closure.py` | Created | Layer 1 Unit | Decryption with real master key and worker httpx closure (B1, m1) |
| `tests/unit/test_story_19_7_rag_reindexing_and_blocking.py` | Modified | Layer 1 Unit | Adapted tests to use the isolated in-memory fake |
| `tests/unit/test_story_19_5_ai_models_usage_and_uniqueness.py` | Modified | Layer 1 Unit | Used isolated fake manager |
| `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` | Modified | Layer 2 Integration | 3 new PG18 tests: 422/503 HTTP search, worker decryption, RRF vector isolation |

### 3.2 Gate Results and Validation of the 5 AD-17 Layers

- **Ruff linter**: `All checks passed!` (`.venv/bin/ruff check .`).
- **Ruff formatter**: `847 files already formatted` (`.venv/bin/ruff format --check .`).
- **Lint-imports**: `Contracts: 5 kept, 0 broken` (`.venv/bin/lint-imports`).
- **Mypy strict**: `Success: no issues found in 357 source files` (`.venv/bin/mypy packages/orcia-core/src apps/api/src apps/worker/src packages/orcia-connectors/src`).
- **Layer 1 (Unit & audit tests)**: 76 tests passed (`76 passed in 21.36s`).
  - `test_assistant_and_rag_routes_require_rag_guard_audit.py`: validates that 100% of RAG and Assistant routes enforce `require_rag_available`.
  - `test_rag_reindexer_vault_cipher_and_http_closure.py`: validates decryption with the real master key and HTTP client closure.
  - `test_codebase_architectural_anti_patterns_audit.py`: 0 anti-pattern violations.
- **Layer 2 (PostgreSQL 18 integration tests)**: 6 tests passed on ephemeral testcontainer (`6 passed in 19.52s`).
  - Validated HTTP 422 `ERR_NO_ACTIVE_EMBEDDING_MODEL` and HTTP 503 `ERR_RAG_REINDEX_IN_PROGRESS` on `GET /api/v1/search`.
  - Validated API key decryption by the worker using `ORCIA_PASSTHROUGH_MASTER_KEY` persisted in PG18.
  - Validated strict vector isolation by `embedding_model_id` in `SqlHybridRagRepository.search_hybrid_rrf`.
- **Line-count check**: No file exceeds 300 lines (`sql_reindex_jobs.py` = 293 lines, `sql_reindex_lifecycle.py` = 165 lines, `sql_reindex_chunks.py` = 153 lines, `sql_reindex.py` = 34 lines).

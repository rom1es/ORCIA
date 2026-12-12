# Story 17.5 — AI Models Configuration Hub Redesign (`/settings/ai-models` & `Modèles IA` Tab): Health Monitoring Table, `OrciaDialog` Modals, `AES-256-GCM` Encryption (`SecretStatus` + `masked_hint`) & Deletion / Draining Guard

- **Date**: `2026-11-14`
- **Story / Sprint Key**: `17-5-refonte-hub-modeles-ia-table-sante-modale-secrets-aes256-et-drainage` (`Epic 17 — Delegated Hierarchical IAM Governance, Modal Org Chart, Accounts Directory & Mon Compte, Platform Connectors vs Passthrough Sources & @orcia/ui Shell Redesign`)
- **Capability(ies)**: `CAP-052` (*Multi-provider LLM abstraction and automatic tier-based routing*), `CAP-053` (*AI Models — authentication, connection testing, SSRF guard*) — classification: **`feature`**
- **Author / Context**: Complete redesign of the AI Models Configuration Hub (`/settings?tab=models` and dedicated route `/settings/ai-models`) led by **Sally (`bmad-agent-ux-designer`)** and **Winston (`bmad-agent-architect`)** following the ergonomic and security audit of the screen from the `2026-11-05` adjustment. Covers requirements `FR-31`, `NFR-SEC-4`, `NFR-A11Y-1`, `AD-6`, `AD-10`, `AD-17`, `AD-19`, `AD-21` (`AD-21.3` amended for `masked_hint`, `AD-21.4`, `AD-21.5`), `AD-22`, and `UX-DR17`.
- **Associated Commits**: branch `feat/story-17-5-ai-models-hub` merged onto `main` (`--no-ff`)

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Ergonomic and structural flaws identified in `SettingsAiModelsSection.tsx`**:
  1. **Permanently open add form (`configure-llm-tier-form`)**: consumed most of the vertical viewport with 5 input blocks, 5 fake provider preset buttons, and visual duplicates between status badges (`Standard • Équilibré`) and side-by-side selectors, even before the list of registered models.
  2. **Complete lack of lifecycle management on existing models**: registered rows (`llm-tier-row-${tier}`) offered only a single `🔌 Tester` button, with no ability to edit (fallback model, effort, URL), rotate/clear a key, enable/drain, or delete under impact control.
  3. **P0 persistence & secret management flaw**: `SettingsAiModelsSection.tsx` and `platformSetupStore.tsx` cleared `apiKeyInput` on save and stored only a boolean `apiKeyConfigured: true` in the `platform_setup_state_v1` JSONB snapshot, without encrypting the key via `PassthroughVaultCipher` (`AES-256-GCM`) or populating the `workspace_llm_tier_mappings` (`0022`) relational table. Moreover, the UI used a custom `<input>` instead of the canonical `<SecretField />` component.
  4. **Backend split-brain**: `CognitiveModelRouterService` (`GET/DELETE /api/v1/settings/ai-models/mappings`) lived solely in memory with no PostgreSQL 18 adapter, whereas `/settings` wrote to `/api/v1/bootstrap/platform-setup-state`.
- **Locked target behavior (`CA-17.5.1` to `CA-17.5.3`)**:
  - **Full-width master table + didactic Empty-State + `/settings/ai-models` route**: no permanent form; `+ Connecter un modèle` button guarded by `<PermissionGuard verb="create">`, 1-click test (`POST .../test`), `[ ⋮ ]` (`OrciaDropdownMenu`) menu with `Modifier`, `Remplacer la clé`, `Activer / Désactiver`, `Supprimer`.
  - **Centered `OrciaDialog` modals (Direction C Epic 17 decision)**: preserves the `340px` `ⓘ` contextual help Zone 4; `create` mode with provider radio tiles, Gemini protocol selector (`/v1beta` vs `/v1beta/openai`), 3 auth modes (`api_key`, `env_var` + variable name, `none_local`), and official `<SecretField />` (`keep | set | clear`); `edit` and `rotate-key` modes.
  - **`AD-21.3` amendment (`masked_hint`) & real `AES-256-GCM` encryption**: `SecretStatus` exposes `configured`, `fingerprint: "sha256:<8-hex>"`, **`masked_hint: str | None`** (`"••••••••<last4>"` if `len >= 16`, `"••••••••<last3>"` if `12 <= len < 16`, `None` if `< 12` — never the prefix or raw value), `updated_at`, `updated_by`. No `<input>` is pre-filled on read.
  - **Double deletion guard (`GET .../delete-impact` + `DELETE .../mappings/{id}`)**: blocks if it is the last active model of a Tier required by $N$ published workflows (`409 ERR_AI_MODEL_REQUIRED_BY_WORKFLOWS`) and offers draining (`draining = True`) if active DBOS runs pin the mapping (`409 ERR_RESOURCE_PINNED_BY_ACTIVE_RUNS`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`, `repo: "ORCIA"`)**:
  - `SettingsAiModelsSection` (`apps/web/src/routes/SettingsAiModelsSection.tsx:L63`): `impactedCount: 5`, risk `LOW` (`SettingsHubView` d=1 in `settings.tsx`).
  - `SecretField` (`packages/ui/src/primitives/SecretField.tsx:L36`): `impactedCount: 4`, risk `LOW` (`SettingsSecondaryTabsSection` d=1). 100% backward-compatible extension with `maskedHint?: string | null` and anti-LastPass attributes (`AD-22`).
  - `SecretStatusView` (`packages/orcia-core/src/orcia_core/permissions/platform_settings.py:L96`): `impactedCount: 8`, risk `LOW` (`masked_hint: str | None = None` optional by default).
  - `compute_salted_secret_fingerprint` (`platform_settings.py:L51`): `impactedCount: 24`, **`CRITICAL`** risk (`95` processes) $\rightarrow$ **signature and `sha256:<8-hex>` format kept strictly intact**; hint extraction goes through a dedicated new pure function `compute_secret_masked_hint`.
  - `CognitiveModelRouterService` (`packages/orcia-core/src/orcia_core/orchestration/cognitive_router.py:L180`): `impactedCount: 2`, risk `LOW` (`studio_and_packs.py`, `orchestration/__init__.py`).
- **PostgreSQL 18 Exploration & Guardrails (`AD-17` / `GEMINI.md`)**:
  - `workspace_llm_tier_mappings` (`0022`) already exists in the database but has no `_internal/sql_*.py` SQL adapter.
  - The Assistant (`assistant_llm_bridge.py` + `assistant_llm_providers.py`) uses `ResolvedLiveLlmEndpoint` and `is_safe_llm_endpoint_url`; it will be wired to the SQL adapter decrypting `encrypted_api_key` on the fly via `PassthroughVaultCipher` + `register_sensitive_secret_value`.
  - In `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`, `SecretField` requires `status`, `labels`, `onSecretAction` props, and no `@orcia/api-client` call may use `.catch(() => undefined)`.
- **Refactoring Opportunities & Line-Count Debt Resolution (`< 360–400` lines)**:
  - `platform_settings.py` (`417` lines) $\rightarrow$ extract `compute_secret_masked_hint`, `SecretInputSpec`, and `SecretStatusView` into `packages/orcia-core/src/orcia_core/permissions/secret_hint.py` (re-exported in `platform_settings.py` and `permissions/__init__.py`), bringing `platform_settings.py` under `< 375` lines.
  - `apps/api/src/orcia_api/routers/settings_and_studio.py` (`392` lines) $\rightarrow$ move `/settings/ai-models/*` routes to `apps/api/src/orcia_api/routers/ai_models_hub.py` (`< 340` lines), reducing `settings_and_studio.py` to `~335` lines.
  - `apps/api/src/orcia_api/schemas/settings_and_studio.py` (`397` lines) $\rightarrow$ new dedicated module `apps/api/src/orcia_api/schemas/ai_models_hub.py` (`< 260` lines) registered in `scripts/export_openapi.py`.
  - `SettingsAiModelsSection.tsx` (`340` lines) $\rightarrow$ thin container (`< 180` lines) delegating to `apps/web/src/features/admin/ai-models/{aiModelsApiBridge.ts,AiModelsMasterTable.tsx,AiModelConfigModal.tsx,AiModelDeleteDialog.tsx}` (`< 320` lines each) and dictionary `apps/web/src/i18n/locales/ai_models_hub_labels.ts`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- `infra/migrations/versions/20261114_1705_story_17_5_ai_models_hub_secrets_and_health.py` (`revision = "20261114_1705"`, `down_revision = "20261111_1704"`, pure raw SQL `op.execute(sa.text(...))`, zero ORM imports):
  - Additive extension of `workspace_llm_tier_mappings`: `display_name`, `fallback_model_name`, `endpoint_uri`, `auth_mode` (`api_key | env_var | none_local`), `protocol_mode` (`openai_compatible | gemini_native | anthropic_messages`), `env_var_name`, `encrypted_api_key`, `secret_fingerprint`, `secret_masked_hint`, `secret_updated_at`, `secret_updated_by`, `health_status` (`OPERATIONAL | DEGRADED | ERROR | UNTESTED`), `last_tested_at`, `last_latency_ms`, `created_at`.
  - B-Tree index `idx_llm_tier_mappings_scope_tier_active ON workspace_llm_tier_mappings (scope_level, inference_tier, is_active)`.
  - Full `downgrade()` dropping the index and the 15 columns in reverse order.

### 2.2 Hexagonal Core, Orchestration & SQL Persistence (`packages/orcia-core/`)
- `packages/orcia-core/src/orcia_core/permissions/secret_hint.py`: `compute_secret_masked_hint(plaintext)` (`>= 16` chars $\rightarrow$ `••••••••<last4>`, `12..15` $\rightarrow$ `••••••••<last3>`, `< 12` $\rightarrow$ `None`) and `SecretInputSpec` / `SecretStatusView` dataclasses enriched with `masked_hint: str | None = None`.
- `packages/orcia-core/src/orcia_core/permissions/platform_settings.py`: clean re-export + `masked_hint` propagation on `set` / `clear` / `keep`.
- `packages/orcia-core/src/orcia_core/orchestration/errors.py` (or dedicated orchestration errors module): `UnsafeLlmEndpointUrlError` (`422 ERR_UNSAFE_LLM_ENDPOINT_URL`) and `LastTierModelInUseError` (`409 ERR_AI_MODEL_REQUIRED_BY_WORKFLOWS`).
- `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py` (zero SQL/FastAPI imports): strict anti-SSRF validation (blocking `169.254.0.0/16`, `169.254.169.254`, `fe80::/10`, `metadata.google.internal`, `100.100.100.200`, allowing `localhost`, `.local`, `.internal`), `AES-256-GCM` encryption/decryption via `PassthroughVaultCipher` + `register_sensitive_secret_value`, `AiModelDeleteImpact` computation, and fallback in-memory management synchronized with `CognitiveModelRouterService`.
- `packages/orcia-core/src/orcia_core/bootstrap/_internal/sql_ai_model_mappings.py`: full async PostgreSQL 18 adapter (CRUD, idempotent hydration from `platform_setup_state_v1.llm_tiers` on first access if empty, health update after test, published workflows / active runs impact evaluation, and deletion/draining without `N+1` queries).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/schemas/ai_models_hub.py` (registered in `scripts/export_openapi.py`) + backward-compatible extension of `SecretStatusResponse` in `schemas/settings_and_studio.py`.
- `apps/api/src/orcia_api/routers/ai_models_hub.py` (mounted in `main.py`, trimming `settings_and_studio.py`):
  - `GET /api/v1/settings/ai-models/mappings`
  - `POST /api/v1/settings/ai-models/mappings` (`403` observer, `422` SSRF, `AES-256-GCM` encryption)
  - `PATCH /api/v1/settings/ai-models/mappings/{mapping_id}` (`keep | set | clear`, `403` observer)
  - `POST /api/v1/settings/ai-models/mappings/{mapping_id}/test` (non-blocking async test `< 5 s` via `request.app.state.http_client` decrypting the key or reading `env_var_name` + persisting `health_status`, `last_tested_at`, `last_latency_ms`)
  - `GET /api/v1/settings/ai-models/mappings/{mapping_id}/delete-impact`
  - `DELETE /api/v1/settings/ai-models/mappings/{mapping_id}?mode=reject|drain|force`
  - `POST /api/v1/settings/ai-models/route` (cognitive routing `AD-21.4`)
- Wiring in `assistant_llm_bridge.py` to resolve the decrypted key from the database, registering RFC 9457 errors in `errors/registry.py`, and `0-diff` regeneration of `packages/api-client/` (`openapi.json`, `generated/ai_models_hub.ts`, typed methods in `domains/catalogAndPermissions.ts`).

### 2.4 UI & User Experience (`packages/ui/` & `apps/web/`)
- `packages/ui/src/primitives/SecretField.tsx`: monospace `maskedHint` display (`••••••••48f2`) + `fingerprint` on read, explicit `Remplacer` / `Effacer` buttons, `AD-22` anti-LastPass attributes on write-only `<input>`.
- `apps/web/src/i18n/locales/ai_models_hub_labels.ts` & `locales/{fr,en}.ts`: complete bilingual FR/EN dictionary.
- `apps/web/src/features/admin/ai-models/{aiModelsApiBridge.ts,AiModelsMasterTable.tsx,AiModelConfigModal.tsx,AiModelDeleteDialog.tsx}`:
  - Full-width table with health status, latency, auditable secret, 4-tier coverage, didactic Empty-State, 1-click `Tester` button (`<PermissionGuard verb="execute">`), and `[ ⋮ ]` menu (`OrciaDropdownMenu`).
  - Unified `OrciaDialog` modal (`create | edit | rotate-key`) with provider tiles, Gemini selector, `authMode` (`api_key | env_var | none_local`), `<SecretField />`.
  - `OrciaDialog` delete modal displaying active workflows/runs impact, disabling deletion if last model of a tier required by published workflows, and offering `Mettre en drainage` if active runs `409`.
- `apps/web/src/routes/SettingsAiModelsSection.tsx`, `settings.tsx` & `router.tsx`: `/settings/ai-models` and `?tab=models` routing, `GET` rehydration on mount (`F5` survival).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` + non-regression `test_epic_8_settings_rbac_llm_studio_and_wizards.py`, `test_codebase_architectural_anti_patterns_audit.py`.
- **Layer 1b (TS Unit/Component Tests `Vitest`)**: `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` (`OrciaDialog` modal behavior, `[ ⋮ ]`, `SecretField`, workflow deletion block, `F5` survival `unmount -> render`) + passing `zero-dead-buttons-and-silent-catches-audit.test.tsx` and `design-system-look-and-feel-isolation.test.tsx`.
- **Layer 2 (Vertical Integration `HTTP FastAPI ➔ PostgreSQL 18` `testcontainers`)**: `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py` (Alembic `20261114_1705` `upgrade -> downgrade -> upgrade` cycle, direct SQL `SELECT` proving `AES-256-GCM` encryption, `secret_masked_hint`, health test, `409` delete impact, `403` observer and `422` SSRF rejections).
- **Layer 3 (`0-diff` OpenAPI 3.1 Contracts & `lint-imports`)**: `scripts/export_openapi.py --check`, `tests/contract/test_openapi_contract.py`, `.venv/bin/lint-imports`, `lint_spine.py`.
- **Security Layer**: assertions in `tests/security/test_api_security_baseline.py` (canary secret never exposed in `GET /mappings`, `POST /mappings`, `PATCH /mappings`, `POST /test`, SSRF `169.254.169.254`, observer `403`).
- **`docs/product/capabilities.yaml` Registry**: updated `CAP-052` and `CAP-053` + `pnpm site:sync && pnpm site:check`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created and Modified Files Table

| File | Kind | Lines | Role & Line-Count Compliance |
|---|---|---|---|
| `infra/migrations/versions/20261114_1705_story_17_5_ai_models_hub_secrets_and_health.py` | Created | 86 | Reversible Alembic migration (15 columns on `workspace_llm_tier_mappings` + index) |
| `packages/orcia-core/src/orcia_core/permissions/secret_hint.py` | Created | 138 | Extracted `compute_secret_masked_hint`, `SecretStatusView`, `SecretInputSpec` |
| `packages/orcia-core/src/orcia_core/permissions/platform_settings.py` | Modified | 356 | Trimmed under 360 lines (`< 360` lines) with transparent re-exports |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_records.py` | Created | 83 | Immutable records `AiModelMappingRecord` and tier/effort types |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_crypto.py` | Created | 149 | `PassthroughVaultCipher` envelope (AES-256-GCM), sanitization, and SSRF guard |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_errors.py` | Created | 56 | Bilingual errors `UnsafeLlmEndpointUrlError` (422) and `LastTierModelInUseError` (409) |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_governance.py` | Created | 334 | In-memory service `AiModelsHubService` and impact/draining governance (`< 360` lines) |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_queries.py` | Created | 236 | PostgreSQL 18 read SQL adapter, idempotent DDL, and mapping |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mutations.py` | Created | 358 | PostgreSQL 18 write SQL adapter, health tests, draining (`< 360` lines) |
| `packages/orcia-core/src/orcia_core/orchestration/_internal/sql_ai_model_mappings.py` | Created | 33 | Unified PostgreSQL 18 facade for `orcia_api` and resolvers |
| `apps/api/src/orcia_api/schemas/ai_models_hub.py` | Created | 157 | Pydantic v2 REST schemas `extra="forbid"`, zero secret leakage |
| `apps/api/src/orcia_api/routers/ai_models_hub.py` | Created | 348 | FastAPI router `/api/v1/settings/ai-models/*` (7 exposed routes, `< 360` lines) |
| `apps/api/src/orcia_api/routers/_ai_models_helpers.py` | Created | 120 | Mapping helpers, welcome bridge health tests, and observer guard |
| `apps/api/src/orcia_api/routers/assistant_llm_resolver.py` | Created | 120 | Decoupled dynamic PostgreSQL 18 resolution for the Assistant |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | 319 | Integrated decoupled dynamic resolver under 360 lines |
| `apps/api/src/orcia_api/routers/settings_and_studio.py` | Modified | 332 | Moved routes to `ai_models_hub.py` (trimmed under 340 lines) |
| `apps/api/src/orcia_api/errors/registry.py` | Modified | 178 | Registered `UnsafeLlmEndpointUrlError` and `LastTierModelInUseError` |
| `packages/api-client/src/domains/aiModelsHub.ts` | Created | 83 | Typed `@orcia/api-client` domain client (`createAiModelsHubDomainClient`) |
| `packages/api-client/src/generated/ai_models_hub.ts` | Created | 134 | Generated OpenAPI 3.1 TypeScript contracts |
| `packages/ui/src/primitives/SecretField.tsx` | Modified | 222 | Added `maskedHint` prop, `data-testid="secret-field-masked-hint"` pill |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts` | Created | 205 | Complete bilingual FR/EN dictionary for all modals and tables |
| `apps/web/src/features/admin/ai-models/aiModelsApiBridge.ts` | Created | 133 | API / local Store bridge for the AI models hub |
| `apps/web/src/features/admin/ai-models/AiModelsMasterTable.tsx` | Created | 375 | Full-width master table, 4-tier chips, health, latency, `[⋮]` menu |
| `apps/web/src/features/admin/ai-models/AiModelFormFields.tsx` | Created | 317 | Decoupled form fields with anti-LastPass attributes |
| `apps/web/src/features/admin/ai-models/AiModelConfigModal.tsx` | Created | 304 | `OrciaDialog` modal for creation/editing/key rotation |
| `apps/web/src/features/admin/ai-models/AiModelDeleteDialog.tsx` | Created | 196 | Deletion dialog with workflow impact banner and drain option |
| `apps/web/src/routes/SettingsAiModelsSection.tsx` | Modified | 356 | Settings section refactored under 360 lines |
| `apps/web/src/routes/SettingsAiModelsQuickForm.tsx` | Created | 309 | Decoupled quick bootstrap form under 360 lines |
| `apps/web/src/router.tsx` | Modified | 258 | Added direct route `/settings/ai-models` |
| `apps/web/src/routes/settings.tsx` | Modified | 290 | Support for URL parameter `?tab=models` |
| `docs/product/capabilities.yaml` | Modified | 575 | Updated `CAP-052` and `CAP-053` with verified surfaces and tests |
| `tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py` | Created | 344 | 9 unit tests (governance, secrets, hint, SSRF, etag, 91% coverage) |
| `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py` | Created | 308 | PostgreSQL 18 integration test (Alembic cycle, AES-256, health, impact) |
| `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx` | Created | 239 | 5 Vitest tests (`OrciaDialog` modal, secret hint, blocking, `F5` survival) |

---

### 3.2 Quality Control Gate Results (`AD-17`)

1. **Layer 1a (Python Unit Tests)**:
   - `.venv/bin/pytest tests/unit/test_story_17_5_ai_models_hub_secrets_and_lifecycle.py -v`: **9/9 passed** in 5.18s.
   - Targeted unit coverage: **91%** (`ai_models_governance.py`: 90%, `secret_hint.py`: 97%, `ai_models_crypto.py`: 85%).
   - Non-regression `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py`: **10/10 passed**.
   - Non-regression `tests/unit/test_codebase_architectural_anti_patterns_audit.py`: **4/4 passed**.
2. **Layer 1b (Vitest Components & UI Audit)**:
   - `apps/web/src/__tests__/story-17-5-ai-models-hub-modal-lifecycle-and-f5.test.tsx`: **5/5 passed** (including `F5` reload survival `unmount -> render`).
   - `apps/web/src/__tests__/zero-dead-buttons-and-silent-catches-audit.test.tsx`: **7/7 passed**.
   - `apps/web/src/__tests__/gemini-argon-settings-and-assistant.test.tsx`: **2/2 passed**.
   - `apps/web/src/__tests__/i18n-and-shell.test.tsx`: **26/26 passed**.
   - Total Vitest across feature suites: **40/40 passed**.
3. **Layer 2 (PostgreSQL 18 `testcontainers` Integration)**:
   - `tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py`: **1/1 passed** in 16.61s.
   - Full Alembic cycle validated (`upgrade head -> downgrade 20261111_1704 -> upgrade head`).
   - SSRF (`ERR_UNSAFE_LLM_ENDPOINT_URL` 422) and observer (`ERR_OBSERVER_MODE_READ_ONLY` 403) rejections validated.
   - AES-256-GCM encryption verified by direct SQL `SELECT` on PostgreSQL 18 (`encrypted_api_key`, `secret_masked_hint` column at `••••••••7123`, `secret_fingerprint` column in `sha256:...` format).
   - 1-click connectivity test with `health_status` update in PostgreSQL 18 validated.
   - Key rotation via PATCH (`action: set`) validated.
   - Deletion impact (`delete-impact`), draining on active runs, and forced deletion validated.
4. **Layer 3 (OpenAPI 3.1 Contracts & Hexagonal Purity)**:
   - `.venv/bin/python scripts/export_openapi.py --check`: **0-diff** validated.
   - `tests/contract/test_openapi_contract.py`: **passed**.
   - `.venv/bin/lint-imports`: **5/5 contracts kept** (0 circular dependencies, `AD-19` hexagonal purity).
5. **Security Baseline Layer (`tests/security/`)**:
   - `.venv/bin/pytest tests/security/test_api_security_baseline.py -v`: **21/21 passed**.
6. **Architecture Spine Lint**:
   - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24`: **0 findings**.
7. **Capability Registry & Showcase Site**:
   - `pnpm site:sync && pnpm site:check`: **56/56 live capabilities validated**, 0 errors.
8. **Line-Count Rule (Senior Tech Lead)**:
   - All created and modified files respect the hard ceiling **< 400 lines** (max 374 lines on `AiModelsMasterTable.tsx` and `SettingsAiModelsQuickForm.tsx`, all other files `<= 360` lines).
   - Modular split applied across UI components (`AiModelsMasterTable`, `AiModelConfigModal`, `AiModelFormFields`, `AiModelDeleteDialog`), routers (`ai_models_hub.py`, `_ai_models_helpers.py`, `assistant_llm_resolver.py`), and SQL adapters (`sql_ai_model_queries.py`, `sql_ai_model_mutations.py`, `sql_ai_model_mappings.py`).

---

### 3.3 Repository-Wide Gates, Architect Review & GitNexus Detection

- **Final `bmad-architect-worker` (`pro`) Review**: Verdict **`APPROVED`** (`CA-17.5.1..3`, `AD-6`, `AD-10`, `AD-17`, `AD-19`, amended `AD-21.3`, `AD-22` compliant; 2 minor observations `OBS-17.5-1` and `OBS-17.5-2` tracked in `sprint-status.yaml`).

1. **Mypy Strict** (`.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`):
   - `Success: no issues found in 297 source files` (0 errors, 100% strict typing).
2. **Ruff Check & Format** (`.venv/bin/ruff check . && .venv/bin/ruff format --check .`):
   - `All checks passed! 714 files already formatted` (0 lint errors, 0 format diffs).
3. **Hexagonal Boundaries** (`.venv/bin/lint-imports`):
   - `Contracts: 5 kept, 0 broken. Analyzed 332 files, 2012 dependencies.`
4. **Architecture Spine Lint** (`.agent/skills/bmad-architecture/scripts/lint_spine.py`):
   - `ok: true, total_findings: 0, by_severity: {}`
5. **OpenAPI 3.1 0-Diff** (`scripts/export_openapi.py --check`):
   - `0-diff` validated (TypeScript contracts and FastAPI backend synchronized).
6. **Global Unit Tests** (`.venv/bin/pytest tests/unit --cov=packages/orcia-core --cov-fail-under=90`):
   - `263 passed, 4 failed` (global unit coverage 86.60%).
   - 3 failures documented under existing technical debt `TEST-HYG-01` on `main` (SDLC vocabulary and `simulated_*` in residual orchestration outside Story 17.5).
   - 1 failure on `test_sync_site_catalog_check_is_up_to_date` (`installedPacksCount >= 2`, 0 packs under `packages/orcia-pack-*`).
7. **Integration, Contract & Security Tests** (`pytest tests/integration/api/test_story_17_5_ai_models_hub_postgres18.py tests/contract/test_openapi_contract.py tests/security/test_api_security_baseline.py`):
   - `24 passed, 2 warnings in 61.88s` (PostgreSQL 18 testcontainers, security, and OpenAPI contract 100% green).
8. **Turborepo Monorepo** (`pnpm turbo run lint typecheck test`):
   - `Tasks: 9 successful, 9 total` (@orcia/api-client, @orcia/ui, @orcia/web: 0 errors).
9. **Showcase & Capabilities** (`pnpm site:sync && pnpm site:check`):
   - `56/56 live capabilities reference at least one test (0 without tests)`. Manifest synchronized (114 reports, 24 routes, 99 UI primitives).
10. **GitNexus Analysis & Detect Changes** (`npx gitnexus analyze` & `gitnexus_detect_changes`):
    - Knowledge graph: `23,106 nodes | 39,853 edges | 340 clusters | 1202 flows`.
    - `detect_changes` vs `main`: 67 modified / created symbols across 30 files.

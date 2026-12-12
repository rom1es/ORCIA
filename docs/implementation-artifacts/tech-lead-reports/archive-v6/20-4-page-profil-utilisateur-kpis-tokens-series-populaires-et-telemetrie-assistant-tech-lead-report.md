# Story 20.4 — Dedicated "My Profile" Page (`/profile`, ChatGPT Style: Identity, 4 Token/Streak KPIs & Popular Items) & `My Assistant` Token Telemetry

- **Date**: 2026-11-17
- **Story / Sprint Key**: `20-4-page-profil-utilisateur-kpis-tokens-series-populaires-et-telemetrie-assistant` (`Epic 20`, prepares `ACTION_ITEM-20.1`)
- **Capability(ies)**: `CAP-065`, `CAP-069` (new capability to create in `docs/product/capabilities.yaml`) — classification: `feature | ux`
- **Author / Context**: Design of the dedicated `Profile` view (accessible from the `Profil` entry and the header of the bottom-left `Mon Compte` popover) based on the provided ChatGPT model: identity/roles/BU & Team memberships, 4 KPIs (`Total des tokens`, `Pic de tokens`, `Série la plus longue`, `Série en cours`), and `Agents, Processus & Outils populaires` block, powered by PostgreSQL 18 (`audit_ledger`, `workflow_runs`, `step_executions`) and completed by actual recording of tokens consumed in `Mon Assistant`. The 12-month Heatmap and Advanced Statistics table are deferred to `ACTION_ITEM-20.1` following user arbitration. Covers `FR-25`, `FR-32`, `AD-17`, `AD-19`.
- **Associated Commits**: *(in implementation)*

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
1. **Absence of a personal `Profile` screen in the application**:
   - No `/profile` route exists in `apps/web/src/router.tsx`.
   - No personal aggregation endpoint (`GET /api/v1/users/me/profile-summary`) exists: FinOps queries (`sql_finops_dashboard.py`) aggregate by scope (`GLOBAL | BU | TEAM | WORKSPACE`), never by user (`actor_id` / `initiated_by_user_id`).
2. **Blind spots in `Mon Assistant` token consumption**:
   - `assistant_llm_providers.py:L56-L62, L145-L183, L276-L339` does not send `"stream_options": {"include_usage": True}` on OpenAI-compatible streams and does not extract `usage` (`input_tokens`/`output_tokens`).
   - `assistant_background_turns.py` and `assistant_workspace.py` only write to in-memory `PROMPT_TELEMETRY_LOG` and never insert `ASSISTANT_TURN_COMPLETED` into `audit_ledger`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **SQL constraints verification (`audit_ledger`)**:
  - `audit_ledger.event_type` (`VARCHAR(64) NOT NULL`) has no `CHECK` constraint in DB; `ASSISTANT_TURN_COMPLETED` inserts directly via `SqlAuditLedgerService.record_entry` (trigger-protected append-only table). No additional Alembic migration required for Story 20.4.
- **Line-Count Control (`< 350` L per file)**:
  - `assistant_workspace.py` is already `391` L and `assistant_llm_providers.py` `343` L.
  - Planned split:
    1. Create lightweight helper `apps/api/src/orcia_api/routers/_assistant_usage_telemetry.py` (`< 160 L`) to normalize `usage` extraction (real or deterministic fallback `max(1, len(text) // 4)` marked `usage_source: "estimated"`) and persist `ASSISTANT_TURN_COMPLETED` in `SqlAuditLedgerService` without bloating `assistant_workspace.py` or `assistant_background_turns.py`.
    2. Create `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_user_profile_stats.py` (`< 240 L`) and `packages/orcia-core/src/orcia_core/audit_finops/user_profile_service.py` (`< 160 L`, pure consecutive-days streak calculation `longest_streak_days` / `current_streak_days`).
    3. Create `apps/api/src/orcia_api/routers/user_profile.py` (`< 160 L`) and `apps/api/src/orcia_api/schemas/user_profile.py` (`< 140 L`).
    4. Create `packages/ui/src/primitives/UserProfileOverviewPage.tsx` (`< 240 L`) and `apps/web/src/routes/profile.tsx` (`< 160 L`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- **No new Alembic migration required**: relies on `audit_ledger`, `workflow_runs`, `step_executions`, `org_units`, `iam_accounts`, and `users`.

### 2.2 Hexagonal Domain Core (`packages/orcia-core/src/orcia_core/audit_finops/`)
- `user_profile_service.py` (pure domain, 0 framework dependencies):
  - `compute_activity_streaks(active_dates_desc, today)`: computes `longest_streak_days` and `current_streak_days` (active streak if `today` or `today - 1 day` is active).
  - Models `UserProfileSummary`, `PopularUsageItem` (`item_type: "AGENT" | "PROCESS" | "SKILL" | "TOOL"`, `item_key`, `title`, `usage_count`, `target_route`).
- `_internal/sql_user_profile_stats.py`:
  - Queries strictly confined to `(actor_id = :user_id OR LOWER(actor_email) = LOWER(:user_email))` on `audit_ledger` and `initiated_by_user_id = :user_id` on `workflow_runs` + `step_executions`:
    - `total_tokens = SUM(input_tokens + output_tokens)`
    - `peak_daily_tokens = MAX(daily_sum)`
    - Distinct UTC activity dates (`DATE(created_at AT TIME ZONE 'UTC')`) for streak calculation.
    - Top 5 `popular_items` aggregated from `step_executions` / `audit_ledger` (empty list `[]` on Day 0).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `routers/assistant_llm_providers.py`, `routers/_assistant_usage_telemetry.py`, `assistant_background_turns.py`, `assistant_workspace.py`:
  - Enabled `"stream_options": {"include_usage": True}` on OpenAI-compatible streaming + extraction of `usage` / `usageMetadata` (with deterministic `estimated` fallback if streamed provider does not emit `usage`).
  - Asynchronous persistence of `ASSISTANT_TURN_COMPLETED` in `SqlAuditLedgerService` (`actor_type="HUMAN"`, `actor_id`, `actor_email`, `workspace_id`, `model_id`, `input_tokens`, `output_tokens`, `latency_ms`).
- `schemas/user_profile.py` & `routers/user_profile.py` (registered in `main.py`):
  - `GET /api/v1/users/me/profile-summary` (authenticated only, identity never parameterizable via query param: anti-IDOR by construction).
- Regenerated `@orcia/api-client` SDK (`scripts/export_openapi.py`, `0-diff`).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`)
- `packages/ui/src/primitives/UserProfileOverviewPage.tsx` (Direction C, 0 hardcoded `#hex`, `i18n` via props):
  - Centered header: Initials avatar (`64px`), Full name, `@handle · email`, sober BU / Teams / Roles badges, `Modifier` button opening Settings modal (`Compte & Sécurité`).
  - 4-KPI card grid: `Total des tokens` · `Pic de tokens` · `Série la plus longue` · `Série en cours`.
  - `Agents, Processus & Outils populaires` section (clickable cards to `/agents` or `/processes`, or sober empty state `0` fake data).
  - No Heatmap or `Statistiques avancées` table (deferred to `ACTION_ITEM-20.1`).
- `apps/web/src/routes/profile.tsx` + `router.tsx` + `SidebarAccountPopover` (`Profil` and identity header navigating to `/profile`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (`pytest` >= 90%) & Layer 1b (`Vitest`)**: unit tests of `compute_activity_streaks` (date gaps, active streak today vs yesterday, 0 activity Day 0), streaming/non-streaming `usage` extraction and `estimated` fallback; Vitest on `/profile` (4 KPIs, memberships, popular items, `Modifier` click opening Settings modal, `F5` survival).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: insertion of `ASSISTANT_TURN_COMPLETED` + workflow runs for two users A and B → `GET /api/v1/users/me/profile-summary` as A strictly counts only A's tokens, streaks, and popular items (0 leakage of B's data).
- **Layer 3 (`OpenAPI 0-diff`, `lint-imports`, `mypy --strict`, `ruff`) & Security Layer**: strict isolation `GET /users/me/profile-summary` (`401` without session).
- **Layer 5 (`Playwright E2E`)**: `/profile` smoke in `11-screens-smoke-without-server-errors.spec.ts`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Size (`wc -l`) | Summary Description |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/audit_finops/user_profile_service.py` | Created | `165` L | Pure domain models `UserProfileSummary`, `PopularUsageItem`, pure calculation `compute_activity_streaks`, `derive_user_handle`, `rank_popular_usage_items`, `empty_user_profile_summary` (0 framework imports `AD-19`). |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_user_profile_stats.py` | Created | `244` L | PostgreSQL 18 aggregations strictly confined to logged-in user (`fetch_user_profile_summary_sql`: tokens, daily peak, UTC active dates, Top 5 `popular_items`). |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/_sql_user_profile_orgs.py` | Created | `139` L | PostgreSQL 18 reads of IAM roles and BU/Team memberships (`led_business_units`, `ontology_business_units`, `led_teams`, `member_teams`). |
| `packages/orcia-core/src/orcia_core/audit_finops/__init__.py` | Modified | `118` L | Public export of `user_profile_service` and `fetch_user_profile_summary_sql` symbols. |
| `apps/api/src/orcia_api/schemas/user_profile.py` | Created | `41` L | OpenAPI 3.1 schemas `PopularUsageItemResponse` and `UserProfileSummaryResponse`. |
| `apps/api/src/orcia_api/routers/user_profile.py` | Created | `90` L | `GET /api/v1/users/me/profile-summary` endpoint (anti-IDOR without `user_id` param, `401` without valid session). |
| `apps/api/src/orcia_api/routers/_assistant_usage_telemetry.py` | Created | `152` L | Extraction of `usage`/`usageMetadata`/`prompt_eval_count`, deterministic fallback `max(1, len // 4)` (`usage_source="estimated"`), and idempotent `ASSISTANT_TURN_COMPLETED` persistence in `SqlAuditLedgerService`. |
| `apps/api/src/orcia_api/routers/_assistant_workspace_context.py` | Created | `144` L | Thread/folder context extraction, `to_active_turn_response`, and `record_non_stream_turn_telemetry` to keep `assistant_workspace.py <= 355` L. |
| `apps/api/src/orcia_api/routers/assistant_llm_providers.py` | Modified | `352` L | Added `"stream_options": {"include_usage": True}` on OpenAI-compatible streaming requests and non-streaming/streaming token extraction. |
| `apps/api/src/orcia_api/routers/assistant_llm_gemini_adapter.py` | Modified | `193` L | Extracted `build_anthropic_native_request_body` to slim down `assistant_llm_providers.py`. |
| `apps/api/src/orcia_api/routers/assistant_background_turns.py` | Modified | `347` L | `ASSISTANT_TURN_COMPLETED` persistence via `_finalize` at completion of SSE streaming turns (live and fallback). |
| `apps/api/src/orcia_api/routers/assistant_llm_bridge.py` | Modified | `349` L | Propagation of `input_tokens`, `output_tokens`, `usage_source`, `user_email`, `user_display_name`, and `audit_ledger_sink`. |
| `apps/api/src/orcia_api/routers/assistant_workspace.py` | Modified | `331` L | Wired `audit_ledger` telemetry on `/three-speed/turn` and `/three-speed/stream`. |
| `apps/api/src/orcia_api/main.py` | Modified | `176` L | Mounted `user_profile_router`. |
| `scripts/export_openapi.py` & `packages/api-client/` | Modified / Regenerated | — | Added `"user_profile"` to `SCHEMA_DOMAIN_MODULES`, regenerated `openapi.json`, `generated/user_profile.ts`, `getUserProfileSummary` wrapper in `authAndShell.ts`. |
| `packages/ui/src/primitives/UserProfileOverviewTypes.ts` | Created | `58` L | Typed contracts `UiUserProfileSummaryView`, `UiProfilePopularUsageItem`, `UserProfileOverviewLabels`. |
| `packages/ui/src/primitives/UserProfileOverviewPage.tsx` | Created | `194` L | ChatGPT-style Profile view (`64px` avatar, `@handle · email`, role/BU/team badges, `Modifier` button, 4 KPIs, Top 5 popular or Day-0 empty state, 0 `#hex`, 0 hardcoded text). |
| `packages/ui/src/index.ts` | Modified | `743` L | Public export of `UserProfileOverviewPage` and its types. |
| `apps/web/src/i18n/locales/profile_overview_labels.ts`, `fr.ts`, `en.ts`, `types.ts` | Created / Modified | `65` L | Bilingual FR/EN `profileOverview` dictionaries. |
| `apps/web/src/routes/profile.tsx` | Modified | `130` L | Replaced stub with `UserProfileRouteView` wired to `GET /api/v1/users/me/profile-summary`, opens `ACCOUNT_SECURITY` modal on `Modifier`, `F5` survival. |
| `apps/web/src/__tests__/story-20-4-profile-overview-and-f5.test.tsx`, `vitestUserSettingsMockHandlers.ts`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts` | Created / Modified | — | Vitest tests (`/profile`, 4 KPIs, `Modifier`, `F5` survival), dead-button audit, and `/profile` E2E smoke. |
| `tests/unit/test_story_20_4_profile_streaks_and_assistant_usage.py`, `tests/security/test_story_20_4_profile_isolation.py`, `tests/integration/api/test_story_20_4_profile_summary_postgres18.py` | Created | — | Unit tests (`100%` cov.), security (`401` / anti-IDOR), and `testcontainers` PostgreSQL 18 integration. |
| `docs/product/capabilities.yaml`, `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | — | Added `CAP-069` (`live`, `runtime`) and indexed Tech Lead Report. |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**:
  - `packages/orcia-core/src/orcia_core/audit_finops/user_profile_service.py`: **`100%`** (`61` statements, `16` branches, `0` miss).
  - `apps/api/src/orcia_api/routers/_assistant_usage_telemetry.py`: **`100%`** (`58` statements, `26` branches, `0` miss).
  - Targeted Story 20.4 total (`pytest --cov ... --cov-fail-under=90`): **`100.00%`** (`7 passed`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check .` & `.venv/bin/ruff format --check .`: **`0` errors / `All checks passed!`**
  - `.venv/bin/mypy --strict packages/orcia-core/src apps/api/src apps/worker/src`: **`Success: no issues found in 477 source files`**
  - `.venv/bin/lint-imports`: **`5 contracts kept, 0 broken`** (`AD-19` & `AD-20`)
  - `.venv/bin/python scripts/export_openapi.py --check`: **`0-diff` (`exit 0`)**
  - `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py`: **`ok: true, 0 findings`**
  - `.venv/bin/python scripts/check_implementation_docs.py`: **`162` compliant reports**
  - `npx gitnexus analyze` + `gitnexus_detect_changes()`: **`34,144` nodes, `59,623` edges, `1,471` flows** indexed without regressions.

### 3.3 Validation & Testing Procedure Across the Pyramid (`AD-17` + 5 Vertical Wiring Guardrails)
- **Layer 1a & Security (`pytest`)**: `.venv/bin/pytest -q tests/unit tests/security` → **`709` tests passed (`0` failures)**, including streak/extraction unit tests (`test_story_20_4_profile_streaks_and_assistant_usage.py`) and `401` / anti-IDOR isolation (`test_story_20_4_profile_isolation.py`).
- **Layer 1b (`pnpm turbo run lint typecheck test --force`)**: **`9/9` tasks succeeded** (`@orcia/api-client`, `@orcia/ui` `103/103`, `@orcia/web` `153/153` including `story-20-4-profile-overview-and-f5.test.tsx` with `F5` survival `unmount()`/`render()` and `zero-dead-buttons-and-silent-catches-audit.test.tsx`).
- **Layer 2 (`HTTP FastAPI ➔ PostgreSQL 18 SELECT` via `testcontainers`)**: `tests/integration/api/test_story_20_4_profile_summary_postgres18.py` → **`1 passed`** against `pgvector/pgvector:pg18` (strict User A vs User B isolation on tokens, peak, streaks, BU/Teams, `popular_items`, and `ASSISTANT_TURN_COMPLETED` insertion from `POST /api/v1/assistant/three-speed/turn` verified via PG18 `SELECT`).
- **Layer 3 & Documentation (`CAP-069`)**: `pnpm site:sync && pnpm site:check` → **`65/65` live capabilities verified (`0` untested), `28` routes, `133` UI primitives synchronized**.

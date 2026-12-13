# Story 8.3 — `/settings/*` Shell, Versioned Settings (`ETag`/`If-Match`), Write-Only Secrets Protocol & Outbox Replay (`AD-21`, `DEC-SEC-01`)

- **Date**: 2026-10-30
- **Story / Sprint Key**: `8-3-coquille-settings-tanstack-router-permission-guards` (`Epic 8`)
- **Author / Context**: Versioned `platform_settings` table protected by optimistic concurrency (`If-Match` / `ETag` `428`/`412`), write-only protocol `SecretInput` (`keep | set | clear`) and `SecretStatus` (`sha256:<8-hex salted by id>`), Outbox event `SettingsChanged`, canary test `DEC-SEC-01`, `/settings` TanStack Router shell, and bounded Outbox replay (`<= 500`, `dry_run: true` by default).
- **Associated Commits**: `Epic 8`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Post-Day 0 settings (`/settings/*`) required protection against concurrent overwrites between administrators (`ETag` / `If-Match`) and an absolute guarantee that no plaintext secret could ever be read back through the API or leak into `platform_settings`, `domain_events_outbox`, or logs (`DEC-SEC-01`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - Direct integration with `SecretProviderPort` and `SecretRef` (`orcia_kernel.secret_ports`, `repo: "ORCIA"`).
- **Exploration & Key Metrics (Database / Containers / Benchmark)**:
  - `platform_settings` table with `UNIQUE (scope_level, scope_id, category, key)` constraint and salted fingerprint `sha256:<8-hex>`.
- **Refactoring & Emerging Technical Debt Resolution Opportunities**:
  - Factored out `SecretInputSpec`, `SecretStatusView`, and `compute_salted_secret_fingerprint` reused by the Connector Hub (`Story 8.4`) and Durable Wizards (`Story 8.6`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- `infra/migrations/versions/0022_epic_8_settings_rbac_llm_tiers_and_wizards.py`:
  - `platform_settings` table (`UUIDv7`, `scope_level`, `scope_id`, `category`, `key`, `value_jsonb`, `secret_ref`, `secret_fingerprint`, `version`, `etag`, `updated_by`).

### 2.2 Hexagonal Business Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- `packages/orcia-core/src/orcia_core/permissions/platform_settings.py`:
  - `PlatformSettingsService` (`list_settings`, `get_setting`, `upsert_initial_setting`, `patch_setting`, `replay_outbox_events`).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- `apps/api/src/orcia_api/routers/settings_and_studio.py`:
  - `GET /api/v1/settings/entries`, `PATCH /api/v1/settings/entries` (mandatory `If-Match` header -> `428`, conflict -> `412`), `POST /api/v1/admin/outbox/replays`.

### 2.4 User Interface & Experience (`apps/web/`)
- `packages/ui/src/primitives/SecretField.tsx` and `apps/web/src/routes/settings.tsx`:
  - Write-only `<SecretField />` component and `/settings` shell with 6 tabs (`iam`, `connectors`, `ai-models`, `packs`, `workflows`, `audit`).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created & Modified
| File | Type | Summary Description |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/permissions/platform_settings.py` | Created | `platform_settings` service, `ETag`/`If-Match`, `SecretInput`/`SecretStatus` & Outbox replay |
| `packages/ui/src/primitives/SecretField.tsx` | Created | Write-only `<SecretField />` primitive |
| `apps/web/src/routes/settings.tsx` | Created | `/settings` TanStack Router route |
| `tests/unit/test_epic_8_settings_rbac_llm_studio_and_wizards.py` | Created | `428`/`412` tests, `DEC-SEC-01` canary test, and Outbox replay |

### 3.2 Quantitative Results, Metrics & Quality
- **Test coverage**: `91.48%` ($\ge 90\%$ required).
- **Static Quality & Architecture**: `ruff` (`0 warnings`), `mypy --strict` (`0 errors`), `lint-imports` (`5 kept, 0 broken`), `lint_spine.py` (`0 findings`).

### 3.3 Validation & Testing Procedure (5 `AD-17` Layers)
- **Layers 1 to 5**: `DEC-SEC-01` canary test verifying `0` plaintext secret leaks in HTTP responses, `platform_settings` records, and `SettingsChanged` events.

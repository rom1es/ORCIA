# Story 21.4 — PostgreSQL 18 Truth Playwright Harness (`query_db.py` + `dbAssertions.ts`), Systematic PNG Capture Fixture (`e2eCaptureFixture.ts`) & Upgrade of the 16 Existing Specs

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-4-harnais-playwright-verite-pg18-capture-png-finale-et-maj-16-specs-existantes` (`Epic 21`)
- **Capability(ies)**: `none (E2E test tooling AD-17)` — classification: `hygiene` (`GEMINI.md` §5)
- **Author / Context**: Tech Lead (`Amelia` / `Winston`) — Story 21.4 (`AD-17`, `GEMINI.md` §3, Epic 21 non-cosmetic rule). Provide a Playwright harness querying PostgreSQL 18 (`orcia_e2e`) in strict read-only mode without adding any npm package (`infra/scripts/e2e/query_db.py` + `apps/web/e2e/support/dbAssertions.ts`), a fixture systematically capturing the final PNG screenshot of every test (`apps/web/e2e/support/e2eCaptureFixture.ts`), then upgrade the 16 existing specs (`00..13` + `shell.spec.ts` — outside `21.4-impl` scope, handled by `21.4-test`).
- **Associated Commits**: Branch `feat/epic-21-user-journeys-e2e-db-audit` (`21.4-impl` + `21.4-test`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem Statement**:
  1. Playwright E2E specs (`apps/web/e2e/*.spec.ts`) verify UI and HTTP responses, but do not directly check actual persistence in PostgreSQL 18 (`orcia_e2e`), leaving a false-positive risk in case state is only held in Python memory (`AD-17`, `GEMINI.md` §3).
  2. Playwright runs neither produce a systematic final PNG capture (on pass as well as failure/timeout), nor a structured manifest (`manifest.jsonl`) usable by the Sally × Winston cross-audit (`Story 21.8`) and the `Story 21.3` CI gate.
- **Expected vs Current Behavior**:
  - `infra/scripts/e2e/query_db.py` (`< 180` lines, 0 new dependencies) must read `.orcia-run/e2e-stack-state.json` via `e2e_stack_config.read_state()`, strictly reject any database failing `is_isolated_e2e_database_url()`, validate the query as strict read-only (`validate_readonly_sql`), execute inside `SET TRANSACTION READ ONLY` via `sqlalchemy.ext.asyncio` + `asyncpg` with bound parameters `--params`, and serialize `{ "rows": [...], "row_count": N }` to `stdout`.
  - `apps/web/e2e/support/dbAssertions.ts` (`< 160` lines, 0 npm packages added) must invoke `.venv/bin/python infra/scripts/e2e/query_db.py` via `execFileSync` (matching the `day0.ts` pattern) and export `queryDbRows`, `expectDbRowExists`, and `expectDbRowCount`.
  - `apps/web/e2e/support/e2eCaptureFixture.ts` (`< 180` lines) must extend `test` from `@playwright/test` with an automatic fixture `{ auto: true }` capturing `<projectName>--<test-slug>--<status>.png` in `docs/implementation-artifacts/e2e-campaign-epic-21/screenshots/<spec-slug>/`, navigating to `/cockpit` (fallback `/`) if the page remained on `about:blank`, deleting prior-status captures for the same test, and recording metadata (`@uj`, `@cap`, `status`, `url`, `duration_ms`, `error`, etc.) in `docs/implementation-artifacts/e2e-campaign-epic-21/manifest.jsonl`.
- **`.gitignore` & Tooling Constraints**:
  - Verified `git check-ignore -v docs/implementation-artifacts/e2e-campaign-epic-21/`: target directory is not ignored by `.gitignore`.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `repo: "/home/romain/Documents/Projects/ORCIA"`)**:
  - Targeted exploration of existing E2E building blocks:
    - `infra/scripts/e2e/e2e_stack_config.py` (`read_state`, `is_isolated_e2e_database_url`, `STATE_FILE`) consumed by `infra/scripts/e2e/e2e_stack.py`, `infra/scripts/e2e/reset_day0.py`, and covered by `tests/unit/test_e2e_stack_config.py`.
    - `apps/web/e2e/support/day0.ts` (`resetDay0`) calling `.venv/bin/python infra/scripts/e2e/reset_day0.py` via `execFileSync`.
    - `infra/scripts/uj_e2e_coverage.py` (`parse_e2e_spec_headers`) which extracts `@uj` (`UJ-[1-9]\d?`) and `@cap` (`CAP-\d+`) from the first 40 lines of each `apps/web/e2e/*.spec.ts`.
  - No regression or change needed on `e2e_stack.py`, `e2e_stack_config.py`, `reset_day0.py`, or `day0.ts` (direct reuse by composition).
- **Refactoring Opportunities & Line-Count Control**:
  - Direct reuse of `read_state` and `is_isolated_e2e_database_url` from `e2e_stack_config.py` without duplicating isolation logic (`orcia_e2e`, non-dev ports).
  - Exact alignment of the `@uj`/`@cap` header parser in `e2eCaptureFixture.ts` on the regex in `infra/scripts/uj_e2e_coverage.py` (`@tag\s+([^|\n*]+)` on the first 40 lines).
  - Each new file stays strictly compact (`query_db.py` `< 180` lines, `dbAssertions.ts` `< 160` lines, `e2eCaptureFixture.ts` `< 180` lines).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- Not applicable: no tables or Alembic migrations modified for this test tooling.

### 2.2 Read-Only Python E2E Tooling (`infra/scripts/e2e/query_db.py`, `< 180` lines)
- Insert `Path(__file__).resolve().parent` into `sys.path` (same pattern as `reset_day0.py`) and import `read_state` and `is_isolated_e2e_database_url` from `e2e_stack_config`.
- Pure function `validate_readonly_sql(sql: str) -> str`:
  - Lexical scan accounting for single-quoted literals (`'...'` and `E'...'`), double-quoted identifiers (`"..."`), dollar-quoted strings (`$tag$...$tag$`), line comments (`--`), and nested block comments (`/* ... */`).
  - Reject any empty query or query reduced to comments/whitespace.
  - Strip leading comments/whitespace and check that the first keyword is strictly `SELECT` or `WITH` (case-insensitive).
  - Forbid multiple statements (`;` followed by any non-comment/non-whitespace token, or multiple `;`), allowing a single optional trailing `;` stripped before execution.
  - Forbid any DDL/DML keyword (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `GRANT`, `REVOKE`, `COPY`, `VACUUM`, `CALL`, `DO`, `LOCK`) outside string literals and double-quoted identifiers.
- Async function `execute_readonly_query(database_url: str, sql: str, params: dict[str, Any]) -> list[dict[str, Any]]`:
  - Immediate guard via `is_isolated_e2e_database_url(database_url)`.
  - Execution via `create_async_engine` (`sqlalchemy.ext.asyncio` + `asyncpg`) inside a `SET TRANSACTION READ ONLY` transaction with named parameters `text(cleaned_sql)` + `params`.
  - Safe JSON serialization (`UUID`, `datetime`/`date`/`time`, `Decimal`) returning `{"rows": [...], "row_count": N}` to `stdout`.

### 2.3 TypeScript E2E Helpers & PNG Capture Fixture (`apps/web/e2e/support/`)
- `apps/web/e2e/support/dbAssertions.ts` (`< 160` lines, 0 npm dependencies):
  - Synchronous call to `.venv/bin/python infra/scripts/e2e/query_db.py --sql ... --params ...` via `execFileSync` (`day0.ts` pattern).
  - Export `queryDbRows<T extends Record<string, unknown>>(sql, params?)`, `expectDbRowExists(sql, params?, contextMessage?)`, and `expectDbRowCount(sql, params, minCount, contextMessage?)` with explicit `@playwright/test` assertion messages when `0` rows are persisted in PG18.
- `apps/web/e2e/support/e2eCaptureFixture.ts` (`< 180` lines):
  - Extend `test` from `@playwright/test` via automatic fixture `{ auto: true }` executed during teardown of each test (regardless of `testInfo.status`).
  - Create `docs/implementation-artifacts/e2e-campaign-epic-21/screenshots/<spec-slug>/`, delete any prior `<projectName>--<test-slug>--*.png` captures for the same test, fallback `page.goto('/cockpit')` / `'/'` if page stayed on `about:blank`, `page.screenshot({ path, fullPage: true, timeout: 8000 })` in `try/catch` without masking the business test error, attach via `testInfo.attach`, read `@uj`/`@cap` tags in the first 40 lines of `testInfo.file`, and append a JSONL line to `docs/implementation-artifacts/e2e-campaign-epic-21/manifest.jsonl`.
  - Re-export `{ test, expect }`.

### 2.4 Upgrade of the 16 Existing Specs (`apps/web/e2e/*.spec.ts` — `21.4-test` Scope)
- Dedicated handling by subagent `21.4-test`: add `/** @uj ... | @cap ... */` headers, switch to `e2eCaptureFixture`, add `F5` checks, and add PostgreSQL 18 `SELECT` assertions via `dbAssertions.ts`.

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_e2e_query_db_readonly.py` (handled by `21.4-test`) covering `validate_readonly_sql`, non-`orcia_e2e` rejection, bound parameters, and serialization.
- **Static Quality (`21.4-impl`)**: `.venv/bin/ruff check infra/scripts/e2e/query_db.py`, `MYPYPATH=infra/scripts/e2e .venv/bin/mypy --strict infra/scripts/e2e/query_db.py`, `pnpm --filter @orcia/web typecheck`, and `.gitignore` verification.
- **Layer 5 (Playwright E2E `apps/web/e2e/`)**: upgrade and validation of the 16 specs by `21.4-test`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified) | Concise Description |
| :--- | :--- | :--- |
| `infra/scripts/e2e/query_db.py` | Created (`21.4-impl`) | Strict read-only SQL executor (`validate_readonly_sql`, `SET TRANSACTION READ ONLY`, `is_isolated_e2e_database_url` guard, JSON serialization for `UUID`/`datetime`/`Decimal`, `177` lines `< 180`). |
| `apps/web/e2e/support/dbAssertions.ts` | Created (`21.4-impl`) | Playwright → `.venv/bin/python infra/scripts/e2e/query_db.py` bridge exporting `queryDbRows`, `expectDbRowExists`, `expectDbRowCount` (`98` lines `< 160`, `0` npm packages added). |
| `apps/web/e2e/support/e2eCaptureFixture.ts` | Created (`21.4-impl`) | Automatic fixture `{ auto: true }` capturing the final PNG screenshot (`screenshots/<spec-slug>/<project>--<test>--<status>.png`) + `@uj`/`@cap` metadata in `manifest.jsonl` (`135` lines `< 180`). |
| `tests/unit/test_e2e_query_db_readonly.py` | Created (`21.4-test`) | Unit suite (`208` lines `< 220`, `41` cases): `validate_readonly_sql` (`SELECT`/`WITH`/comments/literals vs `INSERT`..`LOCK`/multi-statements), `orcia_e2e` guard (`5432`/`5433`/remote), JSON serialization, `SET TRANSACTION READ ONLY` & CLI. |
| `apps/web/e2e/00-stack-smoke.spec.ts` .. `13-epic-7-autonomous-governance-and-supervision.spec.ts` + `shell.spec.ts` (`16` files) | Modified (`21.4-test`) | Switched `test`/`expect` to `./support/e2eCaptureFixture`, added `/** @uj ... \| @cap ... */` headers, `F5` checks (`page.reload()`), and `expectDbRowExists` / `expectDbRowCount` / `queryDbRows` assertions against real PG18 tables (`users`, `org_units`, `workspaces`, `assistant_folders`, `human_anchor_signatures`, `task_notifications`, `gate_evaluations`, `chunk_approvals`, `catalog_items`, `workflow_definitions_v2`, `reflexive_execution_sessions`, `finops_scope_budgets`, `autonomy_contracts`, `workflow_triggers`, `workflow_runs`, `autonomous_post_hoc_audits`, `audit_ledger`), and removed `test.fixme` in `02-assistant-streaming-and-folders.spec.ts`. |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Regenerated (`21.4-test`) | `pnpm site:sync && pnpm site:check` synchronization (`167` reports, `28` routes, `133` UI primitives, `65` capabilities, `20/20` UJs, `26/62` functional E2E). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` & `docs/implementation-artifacts/sprint-status.yaml` | Closure (`21.4-test`) | Indexed report `21-4` and moved story `21-4` to `done`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Component sizes (`< 180` / `< 220` lines)**: `query_db.py` (`177` L), `dbAssertions.ts` (`98` L), `e2eCaptureFixture.ts` (`135` L), `test_e2e_query_db_readonly.py` (`208` L).
- **Python Unit Tests (`pytest`)**: `.venv/bin/pytest tests/unit/test_e2e_query_db_readonly.py tests/unit/test_e2e_stack_config.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py -q` → `73 passed` (`41` in `test_e2e_query_db_readonly.py`).
- **Static Quality & Typing**:
  - `.venv/bin/ruff check infra/scripts tests/unit/test_e2e_query_db_readonly.py`: `All checks passed!`
  - `.venv/bin/ruff format --check infra/scripts/e2e/query_db.py tests/unit/test_e2e_query_db_readonly.py`: `2 files already formatted`
  - `MYPYPATH=infra/scripts/e2e .venv/bin/mypy --strict infra/scripts/e2e/query_db.py`: `Success: no issues found in 1 source file`
  - `tsc --noEmit` on `apps/web/e2e/*.spec.ts` and `apps/web/e2e/support/*.ts`: `0` errors.
  - `pnpm turbo run lint typecheck test`: `9 successful, 9 total` (`@orcia/web`: `38 passed`, `153 tests`).
  - `pnpm site:sync && pnpm site:check`: `[capabilities] 65/65 capacités live référencent au moins un test (0 sans test) · E2E fonctionnels: 26/62 · UJ: 20/20.` / `[site:check OK]`.
  - `gitnexus:detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`, `scope: "all"`): `changed_count: 2`, `affected_count: 0`, `changed_files: 17`, `risk_level: "low"`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17` + Registry Governance)
- **Layer 1a — Python Unit Tests (`pytest`)**: Full validation of `validate_readonly_sql`, the `orcia_e2e` safeguard, JSON serialization, `SET TRANSACTION READ ONLY`, and CLI state resolution (`73 passed`).
- **Layer 1b — Frontend TS (`Vitest` & `tsc --noEmit`)**: Full validation of `pnpm turbo run lint typecheck test` (`9/9` tasks) and strict TypeScript checking of all `16` E2E specs and their `7` support modules.
- **Cross-Cutting Layer — Registry Governance (`pnpm site:check`)**: All `16` specs are tagged `/** @uj ... | @cap ... */` and recognized by `uj_e2e_coverage.py`.
- **Layer 5 (Full Playwright Run against Ephemeral PG18/Redis Containers)**: All `16` specs are ready and equipped with SQL assertions and PNG captures for the full execution campaign (`Story 21.8`).

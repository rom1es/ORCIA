# Story 21.3 — Modular Refactoring of `sync_site_catalog.py` (`< 350` Lines) & Blocking CI Gate `CAP ↔ UJ ↔ E2E Spec` (`pnpm site:check`)

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-3-refactoring-sync-site-catalog-et-verrou-ci-cap-uj-spec-e2e-site-check` (`Epic 21`)
- **Capability(ies)**: `none (CI hygiene/tooling)` — classification: `hygiene` (`GEMINI.md` §5)
- **Author / Context**: Tech Lead (`Amelia`) & Platform Engineer (`Karim`) — Story 21.3 (`FR-1`..`FR-36`, `AD-17`, `NFR-TEST-1`, `GEMINI.md` § Policy & §5). Split `infra/scripts/sync_site_catalog.py` (`883` lines) below `< 350` lines per file, implement the blocking CI gate `CAP ↔ UJ ↔ E2E Spec` in `infra/scripts/uj_e2e_coverage.py` integrated into `infra/scripts/capabilities_registry.py` (`run_registry_check` / `pnpm site:check`), and clean up `docs/product/capabilities.yaml` (`e2e_backlog_story` + switch to `verification: docs` for `feature` capabilities lacking a functional E2E spec outside `11-*`).
- **Associated Commits**: Branch `feat/epic-21-user-journeys-e2e-db-audit` (`21.3-impl` + `21.3-test`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem Statement**:
  1. `infra/scripts/sync_site_catalog.py` reached `883` lines (well beyond the `300–400` line threshold in `GEMINI.md`), mixing repository introspection, TypeScript manifest generation, and HTML/CSS/JS rendering of the standalone showcase site (`docs/site-catalog/index.html`).
  2. `infra/scripts/capabilities_registry.py` (`178` lines) validates the `kind`, `uj`, `db_tables` schema (Story 21.1), but does not yet block in CI (`pnpm site:check`):
     - `UJ-xx` missing from the PRD (`docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`) or `UJ-1`..`UJ-20` without any `kind: feature` capability;
     - `live` `kind: feature` capabilities referencing only a `11-*` smoke test (`11-screens-smoke-without-server-errors.spec.ts`) or no functional E2E test (`apps/web/e2e/*.spec.ts`), without an explicit transitional exemption (`e2e_backlog_story` or `e2e_remediation_ref`);
     - `verification: runtime` declarations without an active functional E2E spec, with a backlog/remediation exemption, or with a failure in `playwright-results.json`.
  3. Several `kind: feature` capabilities in `docs/product/capabilities.yaml` currently carry `verification: runtime` based exclusively on unit/integration tests or the `11-*` smoke test, without a dedicated functional E2E spec.
- **Expected vs Current Behavior**:
  - `infra/scripts/sync_site_catalog.py` and its extracted submodules (`_site_repo_parsers.py`, `_site_html_renderer.py`, `_site_html_template.py`) must each stay `< 350` lines while preserving re-exports used by tests (`parse_active_routes`, `build_manifest_data`, etc.) and `0-diff` compliance of `orciaSiteManifest.ts` and `docs/site-catalog/index.html`.
  - `run_registry_check()` must integrate `infra/scripts/uj_e2e_coverage.py` (`< 250` lines) and block any `CAP ↔ UJ ↔ E2E Spec` drift.
  - If UJ/E2E counters (`userJourneysCount`, `coveredUserJourneysCount`, `e2eCoveredCapabilitiesCount`) are added to `manifest["stats"]`, `OrciaShowcaseManifestStats` (`packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`) must expose these optional fields to keep `pnpm typecheck` at `0` errors.

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact` on `/home/romain/Documents/Projects/ORCIA`)**:
  - `gitnexus_context` / `gitnexus_impact` executed on `infra/scripts/capabilities_registry.py` (`impactedCount: 4`, `risk: LOW`, `direct: 2`), `infra/scripts/sync_site_catalog.py` (`impactedCount: 0`, dynamic loading via `importlib.util`), `ORCIA_SITE_MANIFEST`, and `OrciaShowcaseManifestData` (`packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`).
  - Direct callers (`upstream`) verified in the repository:
    - `package.json` (`site:sync`, `site:check` $\rightarrow$ `infra/scripts/sync_site_catalog.py`);
    - `infra/scripts/capabilities_registry.py` (dynamic loading of `sync_site_catalog.py` for `parse_active_routes`);
    - `tests/unit/test_site_catalog_sync.py` (dynamic loading of `sync_site_catalog.py`: `main(["--check"])`, `build_manifest_data()`);
    - `tests/unit/test_capabilities_registry.py` (dynamic loading of `capabilities_registry.py`: `assert stats == {"live": 2, "with_tests": 1, "without_tests": ["CAP-002"]}` on line 117);
    - `apps/web/src/routes/showcase.tsx` & `apps/web/src/__tests__/orcia-showcase-site.test.tsx` (consuming `ORCIA_SITE_MANIFEST` typed by `OrciaShowcaseManifestData`).
  - Critical watchpoint identified: calls to `importlib.util.spec_from_file_location` in `capabilities_registry.py`, `test_capabilities_registry.py`, and `test_site_catalog_sync.py` do not automatically add `infra/scripts/` to `sys.path`; `sync_site_catalog.py` and `capabilities_registry.py` must insert `Path(__file__).resolve().parent` into `sys.path` before importing sibling modules. Additionally, `capability_test_stats(data)` must preserve its default 3-key contract (`live`, `with_tests`, `without_tests`) so as not to break `test_capabilities_registry.py`, while exposing enriched `@uj`/`@cap` statistics via an optional parameter (`include_uj_e2e=True`).
- **Exploration & Inventory of `docs/product/capabilities.yaml` (`65` capabilities)**:
  - `3` foundations (`CAP-006`, `CAP-100`, `CAP-202`) exempt from E2E (`kind: foundation`).
  - `62` `kind: feature` capabilities:
    - `26` already have at least one functional E2E spec in `apps/web/e2e/` (outside `11-*`);
    - `36` lack a dedicated functional E2E spec (including `CAP-001`, `CAP-002`, `CAP-010`, which only reference `11-screens-smoke-without-server-errors.spec.ts`) and must receive their target `e2e_backlog_story` (`"21-5"`, `"21-6"`, or `"21-7"` per `epics.md`) as well as `verification: docs` when they carried `verification: runtime`.
- **Refactoring Opportunities & Line-Count Control**:
  - Strict split below `< 350` lines per file: `_site_repo_parsers.py` (Spine/routes/UI/packs/migrations/reports parsing + hex sanitization), `_site_html_template.py` (static CSS/HTML & standalone JS script), `_site_html_renderer.py` (dynamic assembly of report cards and HTML tables), `sync_site_catalog.py` (orchestration, re-exports, JSON/TS/HTML generation and `--check` CLI), `uj_e2e_coverage.py` (`< 250` lines, `CAP ↔ UJ ↔ E2E Spec` validation and parsing of `/** @uj ... | @cap ... */` headers).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- Not applicable: no PostgreSQL tables or columns modified in Story 21.3.

### 2.2 Hexagonal Domain Core, CI Tooling & Governance (`infra/scripts/`)
- `infra/scripts/_site_repo_parsers.py` (`< 350` L):
  - Extract `HEX_COLOR_RE`, `sanitize_no_hex_for_ts`, `clean_markdown_inline`, `parse_architecture_spine`, `parse_active_routes`, `parse_ui_primitives`, `parse_business_packs`, `parse_migrations`, `parse_tech_lead_reports`.
- `infra/scripts/_site_html_template.py` (`< 350` L) & `infra/scripts/_site_html_renderer.py` (`< 350` L):
  - Separate static CSS/HTML/JS constants (with strict editorial isolation across Pillars 1, 2, and 3) from dynamic assembly `_format_report_card_html` and `render_standalone_html(manifest)`.
- `infra/scripts/sync_site_catalog.py` (`< 350` L):
  - Re-export extracted parsers and renderers to preserve compatibility with existing imports (`parse_active_routes`, `build_manifest_data`, `render_typescript_manifest`, `render_standalone_html`, `main`).
  - Populate `manifest["stats"]` with `userJourneysCount`, `coveredUserJourneysCount`, `e2eCoveredCapabilitiesCount` via `capability_test_stats(..., include_uj_e2e=True)`.
- `infra/scripts/uj_e2e_coverage.py` (`< 250` L):
  - `extract_prd_user_journeys(prd_path)`: extract `#### UJ-N.` headings from `prd.md`.
  - `is_functional_e2e_spec(test_path)`: recognize `apps/web/e2e/*.spec.ts` while explicitly excluding purely smoke specs `11-*` (`11-screens-smoke-without-server-errors.spec.ts`, etc.) and `support/`.
  - `parse_e2e_spec_headers(e2e_dir)`: parse `/** @uj ... | @cap ... */` headers (single-line or multi-line) from `apps/web/e2e/*.spec.ts` specs.
  - `load_failed_e2e_specs(results_path)`: read `playwright-results.json` if present and list failing `.spec.ts` files (`ok: false` or `failed` / `timedOut` / `interrupted` / `unexpected` status).
  - `summarize_uj_e2e_coverage(data, prd_path, e2e_dir)`: compute UJ counters and E2E coverage for `capability_test_stats()` and the manifest.
  - `check_uj_e2e_coverage(data, prd_path, e2e_dir, playwright_results_path, repo_root)`: implement the 4 blocking gates of Story 21.3.
- `infra/scripts/capabilities_registry.py` (`< 300` L):
  - Accept `VERIFICATIONS = {"docs", "runtime", "failed_e2e"}` and validate `e2e_backlog_story` (`{"21-5", "21-6", "21-7"}`) / `e2e_remediation_ref` in `validate_registry()`.
  - Integrate `check_uj_e2e_coverage()` into `run_registry_check()`.
  - Populate `capability_test_stats()` via `parse_e2e_spec_headers()` and `summarize_uj_e2e_coverage()` when `include_uj_e2e=True` (or `e2e_dir` is provided), without breaking the default 3-key contract.

### 2.3 Capability Registry (`docs/product/capabilities.yaml`) & Contracts
- Update the `36` `kind: feature` capabilities without a functional E2E spec (outside `11-*`) in `docs/product/capabilities.yaml`:
  - `"21-5"` (`12` capabilities): `CAP-001`, `CAP-003`, `CAP-041`, `CAP-043`, `CAP-051`, `CAP-052`, `CAP-053`, `CAP-054`, `CAP-058`, `CAP-063`, `CAP-069`, `CAP-190`, `CAP-203` (`13` capabilities counting `CAP-041`/`CAP-043` + Auth/Org/AI Hub/Broker/Profile).
  - `"21-6"` (`11` capabilities): `CAP-002`, `CAP-010`, `CAP-011`, `CAP-055`, `CAP-056`, `CAP-057`, `CAP-081`, `CAP-082`, `CAP-084`, `CAP-150`, `CAP-180`.
  - `"21-7"` (`12` capabilities): `CAP-020`, `CAP-021`, `CAP-022`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-066`, `CAP-068`, `CAP-072`, `CAP-076`, `CAP-092`, `CAP-140`.
  - Switch to `verification: docs` those that were marked `verification: runtime` without a functional E2E spec (while keeping their `tests:` entries intact).

### 2.4 User Interface & Experience (`packages/ui/`, `apps/web/`, `docs/site-catalog/`)
- `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx`: add optional properties `userJourneysCount?: number`, `coveredUserJourneysCount?: number`, `e2eCoveredCapabilitiesCount?: number` to `OrciaShowcaseManifestStats`.
- Synchronize `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, and `dist/orcia-site/index.html` via `.venv/bin/python infra/scripts/sync_site_catalog.py`.

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Handled by `21.3-test`)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_uj_e2e_coverage_gate.py` (to be created by `21.3-test`), `tests/unit/test_capabilities_registry.py`, `tests/unit/test_site_catalog_sync.py`, `tests/unit/test_uj_prd_experience_consistency.py`.
- **Layer 1b / TS Typecheck**: `pnpm typecheck` (`OrciaShowcaseManifestData`) and `apps/web/src/__tests__/orcia-showcase-site.test.tsx`.
- **Layer 3 (Static Quality & CI)**: `.venv/bin/ruff check infra/scripts`, `.venv/bin/ruff format --check infra/scripts`, `.venv/bin/mypy --strict infra/scripts`, `pnpm site:check`, `wc -l infra/scripts/*.py`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified / Refactored) | Concise Description |
| :--- | :--- | :--- |
| `infra/scripts/_site_repo_parsers.py` | Created (Extraction) | Parsers for Spine, SPA routes, UI primitives, packs, Alembic migrations, Tech Lead reports, and hex sanitization (`199` lines `< 350`). |
| `infra/scripts/_site_html_styles.py` | Created (Extraction) | Standalone CSS stylesheet for the static catalog (`177` lines `< 350`). |
| `infra/scripts/_site_html_template.py` | Created (Extraction) | Static HTML template and standalone JS script for the 4 pillars (`182` lines `< 350`). |
| `infra/scripts/_site_html_renderer.py` | Created (Extraction) | Dynamic HTML rendering of report cards and standalone site statistics (`170` lines `< 350`). |
| `infra/scripts/sync_site_catalog.py` | Refactored | `--check` / sync CLI orchestrator (`883` → `220` lines `< 350`), compatibility re-exports, and `UJ` / E2E counters in `manifest["stats"]`. |
| `infra/scripts/uj_e2e_coverage.py` | Created | `CAP ↔ UJ ↔ E2E Spec` CI gate (`244` lines `< 350`): `prd.md` parsing, `/** @uj ... \| @cap ... */` headers, `11-*` smoke exclusion, `playwright-results.json` inspection. |
| `infra/scripts/capabilities_registry.py` | Modified | Integrated `check_uj_e2e_coverage` into `run_registry_check()`, validated `e2e_backlog_story` / `e2e_remediation_ref` / `failed_e2e`, and added enriched counters `capability_test_stats(..., include_uj_e2e=True)` (`233` lines `< 350`). |
| `docs/product/capabilities.yaml` | Modified | Added `e2e_backlog_story` (`21-5` / `21-6` / `21-7`) and switched the `36` `feature` capabilities without a functional E2E spec outside `11-*` to `verification: docs`. |
| `packages/ui/src/primitives/OrciaProductShowcaseSiteView.tsx` | Modified | Optional fields `userJourneysCount`, `coveredUserJourneysCount`, `e2eCoveredCapabilitiesCount` on `OrciaShowcaseManifestStats`. |
| `apps/web/src/generated/orciaSiteManifest.ts` & `docs/site-catalog/index.html` | Regenerated | `pnpm site:sync` synchronization (`166` reports, `28` routes, `133` UI primitives, `65` capabilities, `20/20` UJs, `26/62` functional E2E). |
| `tests/unit/test_uj_e2e_coverage_gate.py` | Created | Dedicated suite (`277` lines `< 280`): 4 CI blocking cases, `@uj`/`@cap` parsing, nominal & blocked `run_registry_check()`, `< 350` L size check for the 7 scripts. |
| `tests/unit/test_capabilities_registry.py` & `tests/unit/test_site_catalog_sync.py` | Modified | Validation of `e2e_backlog_story` / `e2e_remediation_ref` / `failed_e2e` and verification of `userJourneysCount` / `coveredUserJourneysCount` / `e2eCoveredCapabilitiesCount` counters. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` & `docs/implementation-artifacts/sprint-status.yaml` | Closure | Indexed report `21-3` and moved story `21-3` to `done`. |

### 3.2 Quantitative Results, Metrics & Quality
- **Script sizes (`infra/scripts/*.py`)**: `sync_site_catalog.py` (`220` L), `_site_repo_parsers.py` (`199` L), `_site_html_renderer.py` (`170` L), `_site_html_styles.py` (`177` L), `_site_html_template.py` (`182` L), `uj_e2e_coverage.py` (`244` L), `capabilities_registry.py` (`233` L) — all `< 350` lines.
- **Coverage & targeted suites**: `tests/unit/test_uj_e2e_coverage_gate.py`, `tests/unit/test_capabilities_registry.py`, `tests/unit/test_uj_prd_experience_consistency.py`, `tests/unit/test_site_catalog_sync.py` → `29 passed`.
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check infra/scripts tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_capabilities_registry.py tests/unit/test_site_catalog_sync.py`: `All checks passed!`
  - `.venv/bin/ruff format --check infra/scripts tests/unit/test_uj_e2e_coverage_gate.py`: `23 files already formatted`
  - `MYPYPATH=infra/scripts .venv/bin/mypy --strict infra/scripts/*.py`: `Success: no issues found in 7 source files`
  - `pnpm turbo run lint typecheck test`: `9 successful, 9 total` (`@orcia/api-client`: `13 passed`, `@orcia/ui`: `108 passed`, `@orcia/web`: `153 passed`, including `orcia-showcase-site.test.tsx`)
  - `pnpm site:sync && pnpm site:check`: `[capabilities] 65/65 capacités live référencent au moins un test (0 sans test) · E2E fonctionnels: 26/62 · UJ: 20/20.` / `[site:check OK] Manifest (166 reports, 28 routes, 133 UI primitives) is in sync.`
  - `gitnexus:detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`): `changed_count: 17`, `affected_count: 0`, `changed_files: 10`, `risk_level: "low"`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17` + Registry Governance)
- **Layer 1a — Python Unit Tests (`pytest`)**: Verified the 4 blocking gates (`UJ` missing from PRD, `UJ` without `feature` capability, `live` `feature` under `11-*` smoke without `e2e_backlog_story`/`e2e_remediation_ref`, `verification: runtime` without functional spec or failing in `playwright-results.json`), `/** @uj ... | @cap ... */` parsing, `run_registry_check() == []` on the real repository, and `< 350` lines bound.
- **Layer 1b — Frontend TS (`Vitest`) & Typing (`tsc --noEmit`)**: `pnpm turbo run lint typecheck test` passed (`9/9` tasks, `0` type errors on `OrciaShowcaseManifestData`).
- **Cross-Cutting Layer — Registry Governance (`pnpm site:check`)**: Executed and green after final sync (`0` `CAP ↔ UJ ↔ E2E Spec` drift).
- **Layers 2, 3, 4 & 5 (`PG18`, `OpenAPI`, `Evals`, `Playwright`)**: Not directly impacted by this CI tooling story; the E2E gate prepares execution of the Stories `21.4` through `21.8` campaigns.

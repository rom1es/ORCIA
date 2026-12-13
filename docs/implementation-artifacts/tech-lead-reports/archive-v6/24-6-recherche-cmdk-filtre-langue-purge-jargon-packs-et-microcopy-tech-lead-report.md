# Tech Lead Report — Story 24.6: Locale-Filtered `Cmd+K` Search, Jargon Purge, Pack Counters & Microcopy

- **Story:** `24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy` (Epic 24 — Wave 1 `P1–P3`)
- **Date:** 2026-11-20
- **Status:** Done (`done`)
- **Master Plan:** [`sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md`](../../planning-artifacts/sprint-change-proposal-2026-11-20-epic-24-remediation-plan.md)
- **Remediated References:** `REM24-09`, `REM24-10`, **`USER24-BUG-3`** | Findings `UX23-05` (`P1`), `UX23-08` (`P1`), `UX23-10` (`P1`), `UX23-11` (`P2`), `UX23-12` (`P2`), `UX23-16` (`P3`) | Diagnostics `ARCH24-10`, `ARCH24-11`
- **Capability(ies) (`capabilities.yaml`):** `CAP-056`, `CAP-057` (`2` Desktop `failed_e2e` capabilities)
- **Classification:** `ux` (SQL multilingual filtering, zero i18n jargon, accessibility & `1440×900` truncation fixes)

---

## 1. Needs Analysis & Tech Lead Impact Study

### 1.1 Context & Acceptance Criteria
The critical pass over `58` screenshots revealed several language, raw technical jargon, and `1440×900` presentation defects:
1. **Unfiltered multilingual `Cmd+K` federated search & emoji icon (`UX23-05`, `ARCH24-10`):** `load_federated_search_candidates_pg18` (`sql_federated_search.py:51-329`) returns `HELP_ARTICLE` items across all languages without filtering `ci.lang = locale`, polluting the French palette with English results and vice versa. In addition, `TopHeaderSearchCommand.tsx` (`338` L) uses a red emoji `❓` instead of a consistent white vector `OrciaIcon`.
2. **Raw technical jargon leakage & unrendered Markdown (`UX23-08`, `UX23-11`, `UX23-12`):**
   - Raw technical values leak directly onto the screen: `PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`, `COMPLETED`, `PASS`, `HTTP 403`, `(AD-24.7)`, `PostgreSQL 18`, `< 15 s`, `0.5 ms`, `depth=0/1`, as well as a bare `0` in `CatalogExplorerPanel.tsx:149`.
   - `PermissionBrokerCard` renders raw Markdown and encoded URIs without decoding or using `FormattedMarkdownContent`.
   - `docs/help/fr/` articles contain stray `` `@` `` artifacts and internal `L4 → L1` notations instead of clear business terms.
   - **Raw Markdown displayed in `/help` and Zone 4 (`USER24-BUG-3`):** `packages/ui/src/primitives/ContextualHelpSharedBlocks.tsx:145,160-162,182-184,197-199` (`À quoi sert cet écran`, `En N gestes`, `Un exemple réel`, `Ce qui coince souvent`) and `ContextualHelpSectionsAndFooter.tsx:45,54,111` (`Comment procéder pas à pas`, `Repères & notions utiles`, `Questions fréquentes`, targeted sections) display raw Markdown strings (`**gras**`, `` `ⓘ` ``) without calling `renderInlineMarkdownNodes` / `FormattedMarkdownContent`.
3. **`/settings/packs` counters, plurals, `1440×900` truncations & microcopy (`UX23-10`, `UX23-12`, `UX23-16`):**
   - On `/settings/packs`, the `5`-counter grid displays inconsistent values (e.g., misaligned `4 Compétences`), and pluralization applies the plural form to `n = 0` or `n = 1` (`n <= 1` must remain singular in French).
   - Connector/agent labels remain raw; `StudioCopilotSidebar` (`291` L), `/spaces`, and `IamSecopsExceptionForm.tsx` (`403` L) suffer truncation on a `1440×900` viewport.
   - `UX23-16` microcopy polish: `/ontology` deduplication, `/showcase` structured into `4` tabs without leaking internal file paths, `/wizards`, removal of double space in `Mes  Espaces`, spelling `paliers`, consistent casing `Cassette`, FinOps precision `0.002 €`.

**Acceptance Criteria:** `ci.lang = locale` filter enforced in PG18 SQL, `OrciaIcon` in `Cmd+K`, clean HTML rendering (zero visible raw `**` or backticks) across all blocks in `/help` and Zone 4 (`USER24-BUG-3`), `0` raw technical enums or URIs exposed without `fr`/`en` i18n translation, accurate `/settings/packs` `5`-counter grid with `n <= 1` singularization, `0` truncations at `1440×900` on targeted views.

### 1.2 GitNexus Impact Analysis (`repo: "/home/romain/Documents/Projects/ORCIA"`)
- `CatalogExplorerPanel` (`packages/ui/src/shell/CatalogExplorerPanel.tsx:49`, `310` L): `impactedCount: 261`, `risk: "CRITICAL"`, `epistemic: "exact"` (`direct: 242`, `d=2: 19`, `processes_affected: 32`, `modules_affected: 20`).
- `load_federated_search_candidates_pg18` (`packages/orcia-core/src/orcia_core/rag/_internal/sql_federated_search.py:51-329`): resolved in the index (`impactedCount: 0` direct call, invoked by `apps/api/src/orcia_api/routers/portal_and_help.py:106`).
- API Impact (`gitnexus api_impact`): `apps/api/src/orcia_api/routers/portal_and_help.py` (`209` L, `4` HTTP routes).
- Direct inspection of large files: `PacksRegistryPage.tsx` (`381` L), `IamSecopsExceptionForm.tsx` (`403` L), `TopHeaderSearchCommand.tsx` (`338` L), `TopHeaderSearchResultsPane.tsx` (`172` L), `StudioCopilotSidebar.tsx` (`291` L).

### 1.3 Refactoring Opportunities & Size Control (`< 350` L)
- **Mandatory split of `IamSecopsExceptionForm.tsx` (`403` L > `400` L threshold):** split the SecOps/waiver form sections into two cohesive subcomponents `< 250` L and shorten wide labels causing `1440×900` truncation.
- **Finalization of `PacksRegistryPage.tsx` (`381` L) split:** isolate the `5`-counter grid and pack detail panel into `< 250` L subcomponents.
- **Centralized UI enum mapper dictionary:** consolidate step and status translations (`PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`, `COMPLETED`, `PASS`) in `apps/web/src/i18n/locales/{fr,en}.ts` (injected as props into `@orcia/ui`) and reuse `FormattedMarkdownContent` in `PermissionBrokerCard`.

---

## 2. Implementation Plan

### 2.1 Data Layer & Alembic / PostgreSQL 18 Migrations
- No PG18 structural change required; verify `lang` indexing on `catalog_items` (`ci.lang` column) and ensure the help-article seeder consistently populates `lang = 'fr' | 'en'`.

### 2.2 Hexagonal Core (`orcia-kernel` / `orcia-core`) & Workers
1. Update `load_federated_search_candidates_pg18` (`sql_federated_search.py:51-329`) to filter `HELP_ARTICLE` on `ci.lang = :locale` (with `fr-FR` $\rightarrow$ `fr` normalization, safe fallback, and exact priority on the active locale).
2. Clean up Markdown articles `docs/help/fr/*.md` to remove `` `@` `` artifacts and internal `L4 → L1` notation.

### 2.3 FastAPI Backend (`apps/api`) & OpenAPI Contract (`packages/api-client`)
1. Explicitly propagate `locale` (resolved from `Accept-Language` / query parameter / user profile) in `apps/api/src/orcia_api/routers/portal_and_help.py:106` to the federated search service.
2. Verify that counters returned for `/settings/packs` properly distinguish packs, skills (`4 Compétences` when 4 skills are active), connectors, and agents.

### 2.4 Vite + TanStack Router SPA & Design System (`@orcia/ui` / `apps/web`)
1. **`Cmd+K` (`TopHeaderSearchCommand.tsx` `338` L & `TopHeaderSearchResultsPane.tsx` `172` L):** replace the red emoji `❓` with a white vector `OrciaIcon`; pass the active locale to the API client.
2. **Zero jargon & Markdown (`apps/web/src/i18n/locales/{fr,en}.ts`, `@orcia/ui`):**
   - Fully translate `PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`, `COMPLETED`, `PASS`, `HTTP 403`, `(AD-24.7)`, `PostgreSQL 18`, `< 15 s`, `0.5 ms`, `depth=0/1` via i18n dictionaries (while preserving technical `data-status` attributes needed by assertions).
   - Render `PermissionBrokerCard` tips with `FormattedMarkdownContent` and safely decode URIs (`decodeURIComponent`).
   - In `ContextualHelpSharedBlocks.tsx` (`summaryWhatFor`, `stepByStepItems`, `realExampleText`, `pitfalls` / `Ce qui coince souvent`) and `ContextualHelpSectionsAndFooter.tsx` (`HelpAccordionSection` for `Comment procéder pas à pas`, `Repères & notions utiles`, `Questions fréquentes`, and `HelpTargetedSectionsList`), apply `renderInlineMarkdownNodes` / `FormattedMarkdownContent` to format `**bold**`, `*italic*`, and `` `code` `` into HTML (`USER24-BUG-3`).
   - Replace the bare `0` in `CatalogExplorerPanel.tsx:149` with a readable badge/label (`Aucun …`).
3. **Packs, `1440×900` truncations & microcopy:**
   - Fix the `/settings/packs` `5`-counter grid (`PacksRegistryPage.tsx` split `< 280` L), apply French pluralization rule (`n <= 1` $\rightarrow$ singular), and humanize connector/agent names.
   - Split `IamSecopsExceptionForm.tsx` (`403` L $\rightarrow$ `< 250` L) and fix responsive widths in `StudioCopilotSidebar` (`291` L) and `/spaces` at `1440×900`.
   - Apply `UX23-16` polish: `/ontology` deduplication, `/showcase` structured into `4` tabs without exposed file paths, `/wizards`, removal of double space in `Mes  Espaces`, `paliers`, `Cassette` casing, FinOps `0.002 €` formatting.

### 2.5 Verification Strategy & 5 Test Layers (`AD-17`)
- **Layer 1 (Unit >= 90%):** SQL/domain tests verifying strict exclusion of other-language `HELP_ARTICLE` entries in `sql_federated_search.py` and validation of `n <= 1` singular rule + complete `fr`/`en` i18n mappers.
- **Layer 2 (Real PG18 `testcontainers` Integration):** `Cmd+K` federated search `GET` request with `locale=fr` vs `locale=en` on real PG18 articles (`0` language leaks) and `portal_and_help.py` check.
- **Layer 3 (React Components / Vitest):** tests on `ContextualHelpSharedBlocks` & `ContextualHelpSectionsAndFooter` verifying HTML Markdown rendering (`<strong>`, `<code>`, zero visible raw `**` or backticks in `Ce qui coince souvent` and `Questions fréquentes`, `USER24-BUG-3`), `TopHeaderSearchCommand` (`OrciaIcon` without `❓` emoji), `PermissionBrokerCard` (Markdown rendering + decoded URI), `CatalogExplorerPanel` (no bare `0`), `PacksRegistryPage` (accurate `5` counters, `0`/`1` singular), `IamSecopsExceptionForm`, and residual raw jargon detection.
- **Layer 4 (Targeted Playwright E2E):** `/help` + Zone 4 verification (expanded `Ce qui coince souvent` and `Questions fréquentes` accordions without raw `**` `USER24-BUG-3`) and `1440×900` on `/settings/packs`, `/catalog`, `/ontology`, `/showcase`, `/wizards`, `/spaces`, `/finops` (`18-catalog-packs-wizards-and-mcp-bench.spec.ts` excluding `18#1` resolved in `24-7`).
- **Layer 5 (Static & Security):** `ruff`, `mypy --strict`, `lint-imports`, `pnpm turbo run lint typecheck test`, `pnpm site:check`.

---

## 3. Summary of Changes & Results

> **Status:** Done (`done`) — Complete `AD-17` 5-layer validation, `97%` combined Python coverage, `pnpm turbo run lint typecheck test` `9/9`, Playwright E2E `14 passed, 1 skipped (mobile), 0 failed`, GitNexus re-indexing, and `pnpm site:sync && pnpm site:check` validated.

### 3.1 Summary Table of Modified and Created Files

| File / Component | Action Performed | Status |
|---|---|---|
| `packages/orcia-core/src/orcia_core/rag/_internal/sql_federated_search.py` & `two_speed_search.py` | Added `normalize_search_locale` (`fr-FR` $\rightarrow$ `fr`, `en-US` $\rightarrow$ `en`), `:locale` SQL filter on `HELP_ARTICLE` isolated from `CATALOG_RESOURCE`, and per-locale Speed-2 Redis key | `Done` |
| `apps/api/src/orcia_api/routers/portal_and_help.py`, `packages/api-client/` & `ShellFederatedSearchModal.tsx` | Propagated `locale` (`query` / `Accept-Language` / SPA locale) in `GET /api/v1/search` and `0-diff` OpenAPI regeneration | `Done` |
| `packages/orcia-core/src/orcia_core/orchestration/{assistant_three_speed_router.py,notifications_and_claims.py}` | Capitalization `"Synthèse conforme pour ..."` and humanization `_format_step_claim_title("inbox-review-step")` | `Done` |
| `packages/ui/src/primitives/{ContextualHelpSharedBlocks.tsx,ContextualHelpSectionsAndFooter.tsx}` & `docs/help/{fr,en}/*.md` | **`USER24-BUG-3`**: HTML rendering (`renderInlineMarkdownNodes`) on all `/help` and Zone 4 blocks/accordions (`0` raw `**` / backticks); purged `` `@` `` & `L4 → L1` | `Done` |
| `packages/ui/src/primitives/{TopHeaderSearchResultsPane.tsx,ArbitrationTieBreakCard.tsx,PresenceClaimPill.tsx,UpstreamChallenge*.tsx,OrciaProductShowcaseSiteView.tsx,finops/*}` | `OrciaIcon` (`help`) without `❓` in `Cmd+K`, translations for `tieBreakPolicy` / options / `temps réel`, `/showcase` in `4` spaces without internal paths, micro-amounts `0,002 €` | `Done` |
| `packages/ui/src/shell/{CatalogExplorerPanel.tsx,PermissionBrokerCard.tsx,WorkflowStudioSection.tsx,types.ts}` | Replaced bare `0` & `0.4ms` / `NEXT_SCOPE`, `Niveau principal / 1 / 2`, `<FormattedMarkdownContent />` + `safeDecodeUri` (`catch (err: unknown)`), removed raw `HTTP 403` / `Step` | `Done` |
| `apps/web/src/features/admin/iam/{IamSecopsExceptionForm.tsx,IamSecopsScopeAndTargetFields.tsx,IamSecopsVerbsCheckboxes.tsx}` | Split `IamSecopsExceptionForm.tsx` (`403` $\rightarrow$ `203` L) via `IamSecopsScopeAndTargetFields.tsx` (`228` L) & `IamSecopsVerbsCheckboxes.tsx` (`85` L), `Plateforme entière (Global)` (`minWidth: 240px`) | `Done` |
| `apps/web/src/features/settings/packs/{PackCardItem.tsx,packDisplayFormatters.ts}` & `workspaces/WorkspaceStudioCardsAndDetailView.tsx` | `5`-counter pack grid (`105px` auto-fit), `n <= 1` FR (`n === 1` EN) singularization, connector/agent humanization, anti-truncation `1440×900` (`StudioCopilotSidebar.tsx`, `/spaces`) | `Done` |
| `apps/web/src/features/{cockpit/*,gates/*,admin/ai-models/AiModelReindexPanel.tsx,inbox/*,ontology/index.tsx}`, `ModuleWorkspaceView.tsx`, `lib/formatters.ts`, `i18n/locales/*` | Complete purge of `PENDING`/`RUNNING`/`OPT_A_*`/`COMPLETED`/`PASS`/`< 15 s`/`PostgreSQL 18`, `Organisation (Global)` deduplication, `paliers`, `Mes Espaces` spacing, `0,002 €` precision | `Done` |
| 5-layer QA suites (`tests/unit/test_story_24_6_cmdk_locale_and_microcopy.py`, `tests/integration/test_story_24_6_cmdk_locale_postgres18.py`, `packages/ui/src/__tests__/story-24-6-help-markdown-and-zero-jargon.test.tsx`, `apps/web/src/__tests__/story-24-6-packs-counters-microcopy-and-finops.test.tsx`, `apps/web/e2e/21-*.spec.ts` + 4 adapted tests + `anti-jargon-and-secrets-ui-audit.test.ts`) | `AD-17` 5-layer verification: PG18 `:locale` SQL filter + Speed-2 Redis, `/help` & Zone 4 Markdown rendering (`USER24-BUG-3`), `0` raw jargon, `5` counters & `n <= 1` singular, `0,002 €` | `Done` |

### 3.2 Metrics, Coverage & `AD-17` 5-Layer Validation

- **Layers 1a & 2 (Python unit + PG18/Redis `testcontainers` integration on `create_app()` without `dependency_overrides`):**
  - `.venv/bin/pytest tests/unit/test_story_24_6_cmdk_locale_and_microcopy.py tests/integration/test_story_24_6_cmdk_locale_postgres18.py -v` $\rightarrow$ **`7 passed` (`6` unit + `1` PG18/Redis)**.
  - Combined coverage (`.venv/bin/coverage run` on `test_story_24_6_*`, `test_story_23_5_search_coverage.py`, `test_epic_9_*`, `test_contextual_help_route_resolution.py`, `test_epic_10_story_10_2_*`, `test_story_5_*`, `test_story_22_3_*` unit + PG18): **`97%`** (`519` stmts, `--fail-under=90` **PASS**) — `sql_federated_search.py` `100%`, `two_speed_search.py` `99%`, `portal_and_help.py` `98%`, `assistant_three_speed_router.py` `98%`, `notifications_and_claims.py` `95%`.
- **Python Static, Architecture & Security:**
  - `.venv/bin/ruff check .`: **PASS** (`All checks passed!`); `.venv/bin/ruff format --check .`: **PASS** (`1315 files already formatted`).
  - `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: **PASS** (`Success: no issues found in 574 source files`).
  - `.venv/bin/lint-imports`: **PASS** (`Contracts: 5 kept, 0 broken`, `617 files`).
  - `.venv/bin/python scripts/export_openapi.py --check`: **PASS** (`0-diff`).
  - `.venv/bin/pre-commit run detect-secrets --files ...` (all modified and created Story 24.6 files): **Passed**.
- **Layer 1b (Vitest & Monorepo TypeScript):**
  - `pnpm turbo run lint typecheck test`: **PASS (`9 successful, 9 total`)** — `@orcia/api-client`: `3 files / 20 tests`; `@orcia/ui`: `34 files / 135 tests`; `@orcia/web`: `61 files / 242 tests` (`0` typecheck/lint/test errors).
- **Layer 5 (Real Playwright E2E `--project=desktop-cockpit --retries=0`, `ORCIA_E2E_CAMPAIGN_DIR=/tmp/orcia-e2e-story-24-6`):**
  - `e2e/03-human-led-anchor-and-arbitration.spec.ts e2e/04-multi-actor-claim-sse.spec.ts e2e/06-gates-review-and-anti-rubber-stamping.spec.ts e2e/09-pack-builder-and-contextual-help.spec.ts e2e/10-command-palette-search.spec.ts e2e/12-finops-and-audit-provenance.spec.ts e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts` $\rightarrow$ **`10 passed, 1 skipped (mobile), 0 failed` (`2.5m`)** — includes **`USER24-BUG-3`** check (`0` raw `**` / backticks, presence of `<strong>`/`<code>` on expanded `/help` accordions and Zone 4).
  - `e2e/18-catalog-packs-wizards-and-mcp-bench.spec.ts --grep-invert "Explorateur du catalogue fédéré"` $\rightarrow$ **`4 passed, 0 failed` (`1.1m`)**.
- **GitNexus & Documentation / Governance:**
  - `npx gitnexus analyze`: `41,330 nodes | 198,174 edges | 714 clusters | 1492 flows`.
  - `gitnexus_detect_changes(repo: "/home/romain/Documents/Projects/ORCIA", scope: "all")`: `changed_count: 31`, `affected_count: 1485`, `changed_files: 56`, `risk_level: "critical"`.
  - `scripts/check_implementation_docs.py`, `lint_spine.py`, `pnpm site:sync && pnpm site:check`, and `tests/unit/test_epic23_to_epic24_traceability.py` validated.

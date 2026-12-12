---
date: 2026-12-12
story: "8"
domain: "AI Models Hub — Gemini Discovery Pagination & Combobox Truncation"
summary: "Harden Gemini native discovery pagination (pageSize=1000, hoisted DNS pinning, 5-page cap, cycle detection, deduplication, shared monotonic deadline) and raise OrciaModelCombobox default limit to 200 with bilingual pinned truncation footer."
status: done
route: standard
baseline_commit: "178f2a62d3b2bbcf81f73cd4cc4ffe831c5c043e"  # pragma: allowlist secret
review_loop_iteration: 0
telemetry_exempt: true
---

# Story 8 — Harden Gemini Native Model Discovery Pagination and Remove Silent Truncation in OrciaModelCombobox

- **Date**: 2026-12-12
- **Story / Sprint Key**: `8` (`docs/implementation-artifacts/bmad/backlog/story-gemini-discovery-pagination-and-combobox-truncation.md`)
- **Capability(ies)**: `CAP-076`, `CAP-190` (`AC-01`..`AC-08`)
- **Author / Context**: Harden `discover_gemini_native()` pagination (`pageSize=1000`, hoisted `prepare_pinned_http_request()`, `MAX_GEMINI_DISCOVERY_PAGES=5`, `nextPageToken` cycle detection, model ID deduplication, `MAX_PAGINATED_MODELS=1000`, shared `time.monotonic()` deadline) and raise `OrciaModelCombobox` default `maxDisplayedItems` from `15` to `200` with a pinned bilingual truncation footer (`${testId}-truncated-hint`). | Risk: `medium`
- **Associated Commits**: `HEAD` on `fix/gemini-v1-endpoint-discovery-and-embeddings` (base `178f2a62`)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: `medium` (`AD-19`, `AD-21`, `AD-24`, `R-CORE-10`, `R-CORE-11`, `R-CORE-12`; zero Tier-1 modules in `TIER1_DOMAIN_SPECS`, zero DB schema/OpenAPI/spine changes).
- **Traces**: `CAP-076`, `CAP-190`, `AD-19`, `AD-21`, `AD-24`, `R-CORE-10`, `R-CORE-11`, `R-CORE-12`.
- **Problem**: Platform administrators configuring Google Gemini in the AI Models Hub cannot see newly released chat models (`gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-*`) or reliably discover all paginated models (`gemini-embedding-2`, etc.) because:
  1. `OrciaModelCombobox` defaults to `maxDisplayedItems = 15` and silently slices `matchingModels.slice(0, maxDisplayedItems)` with no truncation footer, hiding alphabetically sorted newer Gemini models past index 14 unless the user manually types a filter.
  2. `discover_gemini_native()` omits `pageSize=1000`, invokes `prepare_pinned_http_request()` inside the pagination loop on every page, lacks a `max_pages` cap, lacks `nextPageToken` cycle detection and cross-page model ID deduplication, resets the HTTP timeout budget per page instead of sharing a monotonic deadline, and truncates at `MAX_PAGINATED_MODELS = 250`.
- **Approach**:
  1. Raise `MAX_PAGINATED_MODELS = 1000` and introduce `GEMINI_DISCOVERY_PAGE_SIZE = 1000` and `MAX_GEMINI_DISCOVERY_PAGES = 5` in `_ai_models_discovery_common.py`, then harden `discover_gemini_native()` in `ai_models_discovery_dialects.py`.
  2. Raise `OrciaModelCombobox` default `maxDisplayedItems` to `200`, add optional `truncatedHintTemplate` / `truncatedHint` labels, render a pinned `${testId}-truncated-hint` footer in `OrciaModelComboboxDropdown.tsx` aligned with `OrciaSearchableSelect.tsx`, and wire bilingual FR/EN labels (`modelDiscoveryTruncatedHint`) in `ai_models_hub_labels*.ts` and `AiModelAuthAndEndpointFields.tsx`.
- **Explicit Non-Goals**: Preserve Story 7's `build_gemini_native_models_url(base_url)` (`/v1` vs `/v1beta`), `HttpxGeminiNativeEmbeddingAdapter`, `AiModelFormFields.tsx`, and `build_gemini_native_request_body()` untouched; preserve `discover_gemini_native()` deterministic sorting `(rank, item[1].id.lower())`; do not modify OpenAI-compatible, Anthropic Messages, or Ollama discovery dialects, DB schemas, or generated OpenAPI / `@orcia/api-client` artifacts.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
- **Plan Reference**: `docs/implementation-artifacts/bmad/backlog/story-gemini-discovery-pagination-and-combobox-truncation-plan.md`
- **Existing Test Estate & Reuse Inventory**:
  - **Extend (Python `L1a`)**: `tests/unit/test_story_19_2_ai_models_discovery.py`, `tests/unit/test_gemini_interactions_and_fallback_model.py` (zero new test files).
  - **Extend (TS `L1b`)**: `packages/ui/src/__tests__/model-combobox.test.tsx`, `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` (plus verification via existing `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts`).
  - **Reuse Topology & Helpers**: Pure `httpx.MockTransport` unit harnesses and Vitest/RTL component suites (`0` live network/LLM calls, `0` standalone containers).
  - **Standalone container exception**: `None`.

### 1.3 Acceptance Criteria
- `AC-01`: Every Gemini native `/models` discovery GET request sends `pageSize=1000` (plus `pageToken` on Page 2+).
- `AC-02`: `prepare_pinned_http_request()` runs once before the pagination loop and reuses `(p_url, p_headers, ext)` across pages, while SSRF-blocked hosts fail closed with `UnsafeLlmEndpointUrlError` (422).
- `AC-03`: Upstream returning >5 distinct `nextPageToken` pages stops after `5` GET requests (`MAX_GEMINI_DISCOVERY_PAGES`), logs a structured warning, and returns collected models.
- `AC-04`: Repeated `nextPageToken` (1-step or multi-step cycle) breaks immediately via `seen_tokens`, logs a structured warning, and returns collected models.
- `AC-05`: Shared `time.monotonic()` deadline expires cleanly on Page 2+ (`remaining <= 0` or `httpx.TimeoutException` on Page 2+ returns collected Page 1+ models without raising); Page 1 timeout raises `ModelDiscoveryNetworkError`.
- `AC-06`: `MAX_PAGINATED_MODELS = 1000` allows >250 (up to 1,000) deduplicated models across pages, including Gemini 3.5/3.8/4 chat models and `gemini-embedding-2`.
- `AC-07`: `OrciaModelCombobox` default `maxDisplayedItems = 200` renders >15 alphabetically sorted Gemini models past index 14 as directly visible and selectable without typing.
- `AC-08`: When `matchingModels.length > displayedModels.length`, `${testId}-truncated-hint` renders as a pinned footer with localized FR/EN count (`truncatedHintTemplate(hiddenCount)` or fallback `truncatedHint || +hiddenCount`) and disappears when filtered `<= maxDisplayedItems`.

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| Gemini native `/models` request on 1+ pages (`AC-01`) | `pageSize=1000` on every GET; `pageToken` on Page 2+ | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| Multi-page discovery vs private IP host (`AC-02`) | `prepare_pinned_http_request` called once before loop; SSRF host raises `UnsafeLlmEndpointUrlError` | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| 6+ distinct `nextPageToken` pages (`AC-03`) | Stops after 5 GET requests, logs warning, returns collected models | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| 1-step / 2-step `nextPageToken` cycle (`AC-04`) | `seen_tokens` breaks loop immediately, logs warning, returns collected models | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| Shared `time.monotonic()` deadline expired (`AC-05`) | Page 2+ expiry/timeout returns Page 1+ models; Page 1 timeout raises `ModelDiscoveryNetworkError` | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`) |
| >250 models + duplicate IDs + Gemini 3.5/3.8/4/embedding-2 (`AC-06`) | Deduplicated up to 1,000 models, classified (`chat`/`embedding`) & sorted | `L1a` — `Extend` (`test_story_19_2_ai_models_discovery.py`, `test_gemini_interactions_and_fallback_model.py`) |
| 30+ sorted Gemini models with default `maxDisplayedItems` (`AC-07`) | Models past index 14 visible & selectable without typing; no truncation footer | `L1b` — `Extend` (`model-combobox.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`) |
| `matchingModels.length > displayedModels.length`, then filtered (`AC-08`) | Pinned `${testId}-truncated-hint` renders localized count (or `+N` fallback); disappears on filter | `L1b` — `Extend` (`model-combobox.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `i18n-dictionary-parity-and-jargon-audit.test.ts`) |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Raise `MAX_PAGINATED_MODELS = 1000` and add `GEMINI_DISCOVERY_PAGE_SIZE = 1000`, `MAX_GEMINI_DISCOVERY_PAGES = 5` in `packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py`.
- [x] Harden `discover_gemini_native()` in `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` with `pageSize=1000`, hoisted `prepare_pinned_http_request()`, shared `time.monotonic()` deadline, `MAX_GEMINI_DISCOVERY_PAGES` cap, `seen_tokens` cycle guard, and `seen_model_ids` deduplication while preserving `build_gemini_native_models_url(base_url)` and deterministic sorting.

### 2.3 Backend API, Security & Contracts
- _None (OpenAPI 0-diff preserved; `prepare_pinned_http_request` SSRF pinning hoisted safely before loop per `AD-21`)._

### 2.4 User Interface & Experience
- [x] Add `truncatedHintTemplate` and `truncatedHint` optional fields to `OrciaModelComboboxLabels` in `packages/ui/src/primitives/OrciaModelComboboxTypes.ts`.
- [x] Raise default `maxDisplayedItems` from `15` to `200` and pass `hiddenCount` in `packages/ui/src/primitives/OrciaModelCombobox.tsx`.
- [x] Refactor `packages/ui/src/primitives/OrciaModelComboboxDropdown.tsx` to flex-column with inner scrollable list + pinned `${testId}-truncated-hint` footer when `hiddenCount > 0`.
- [x] Add `modelDiscoveryTruncatedHint` with FR/EN parity in `apps/web/src/i18n/locales/ai_models_hub_labels.ts` and `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts`, and wire `truncatedHintTemplate` in `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| AD-17 Layer | Status | Target File(s) / Matrix | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend` | `tests/unit/test_story_19_2_ai_models_discovery.py`, `tests/unit/test_gemini_interactions_and_fallback_model.py` | `AC-01`..`AC-06` pagination, DNS hoisting, cap, cycles, deadline, dedup, sorting | `<= 1.0 s`/test, `httpx.MockTransport` (`$0`), socket/DB-hermetic |
| **L1b — TS / Vitest** | `Extend` | `packages/ui/src/__tests__/model-combobox.test.tsx`, `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `apps/web/src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts` | `AC-07`, `AC-08` default `200` limit, pinned footer, FR/EN parity | `DEBUG_PRINT_LIMIT=1000`, FR/EN parity |
| **L2 — PG18 / Redis / S3** | `N/A` | — | Pure HTTP pagination & UI combobox rendering; no SQL/storage/worker change | `N/A` |
| **L3 — Contract & Conformance** | `N/A` | — | No API route, Pydantic schema, or OpenAPI contract change | OpenAPI 0-diff |
| **L4a / L4b — Cognitive Evals** | `N/A` | — | No prompt/LLM output quality eval change | `N/A` |
| **Security / Red-Team** | `N/A` | — | `prepare_pinned_http_request` hoisted intact (`AC-02` in `L1a`) | `AD-21` preserved |
| **L5 — Playwright E2E** | `N/A` | — | No full-stack route or layout navigation change; combobox covered in `L1b` | `N/A` |
| **Perf — Latency** | `N/A` | — | No hot-path SQL or latency SLO change | `N/A` |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Summary |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py` | Modified | Raised `MAX_PAGINATED_MODELS = 1000`, added & exported `GEMINI_DISCOVERY_PAGE_SIZE = 1000` and `MAX_GEMINI_DISCOVERY_PAGES = 5` (`79` L) |
| `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` | Modified | Hardened `discover_gemini_native()` with `pageSize=1000`, hoisted `prepare_pinned_http_request()`, shared `time.monotonic()` deadline, 5-page cap, `seen_tokens` cycle guard, and `seen_model_ids` dedup (`356` L) |
| `packages/ui/src/primitives/OrciaModelComboboxTypes.ts` | Modified | Added optional `truncatedHintTemplate` and `truncatedHint` fields to `OrciaModelComboboxLabels` (`39` L) |
| `packages/ui/src/primitives/OrciaModelCombobox.tsx` | Modified | Raised default `maxDisplayedItems` from `15` to `200` and passed `hiddenCount` to `OrciaModelComboboxDropdown` (`294` L) |
| `packages/ui/src/primitives/OrciaModelComboboxDropdown.tsx` | Modified | Switched listbox shell to flex-column with inner scroll container and pinned `${testId}-truncated-hint` footer (`158` L) |
| `apps/web/src/i18n/locales/ai_models_hub_labels.ts` | Modified | Added `modelDiscoveryTruncatedHint` to `AiModelsHubDictionary` and `AI_MODELS_HUB_FR` (`269` L) |
| `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts` | Modified | Added `modelDiscoveryTruncatedHint` to `AI_MODELS_HUB_EN` (`136` L) |
| `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx` | Modified | Wired `truncatedHintTemplate` into `discoveryLabels` (`183` L) |
| `tests/unit/test_story_19_2_ai_models_discovery.py` | Modified | Added `pageSize=1000` assertion and `AC-01`..`AC-06` regression tests (hoisted pinning, 5-page cap, 1-step/2-step token cycles, shared monotonic deadline & Page 1 vs Page 2+ timeouts, 1,000-model dedup) |
| `tests/unit/test_gemini_interactions_and_fallback_model.py` | Modified | Asserted `pageSize=1000` and added classification/sorting coverage for Gemini 3.5/3.8/4, Gemma 4, and `gemini-embedding-2` |
| `packages/ui/src/__tests__/model-combobox.test.tsx` | Modified | Added `AC-07`/`AC-08` tests for default `200` display limit, `truncatedHintTemplate`, `+N` fallback, and filter-clear behavior (`196` L) |
| `apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx` | Modified | Added `AiModelConfigModal` regression tests for 25+ Gemini 3.5/3.8/4/embedding-2 models and >200 FR truncation footer (`298` L) |
| `docs/implementation-artifacts/tech-lead-reports/2026-12-12-story-8-gemini-discovery-pagination-combobox-tech-lead-report.md` | Created | Pre-edit §1–§2 and post-implementation §3 Tech Lead Report |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Regenerated | Synced TLR index via `scripts/generate_tlr_index.py` |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Regenerated | Synced site catalog via `pnpm site:sync` for the new TLR entry |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Python Unit Tests (`L1a`)**: `PASS` (`46 passed in 2.18s` across `tests/unit/test_story_19_2_ai_models_discovery.py` and `tests/unit/test_gemini_interactions_and_fallback_model.py`).
- **Executable `diff-cover`**: `100%` (`39/39` lines covered, `0` missing across `_ai_models_discovery_common.py` and `ai_models_discovery_dialects.py` vs `178f2a62d3b2bbcf81f73cd4cc4ffe831c5c043e`).
- **Python Static & Architecture**:
  - `.venv/bin/ruff check` & `ruff format --check`: `PASS` (`All checks passed!`, `4 files already formatted`).
  - `.venv/bin/mypy --strict` (via `post-worker` and `pre-merge` across `apps/api`, `apps/worker`, `packages/orcia-connectors`, `packages/orcia-core`, and both modified test files): `PASS` (`exit 0`).
  - `.venv/bin/lint-imports`: `PASS` (`5 kept, 0 broken`; `1013` files, `7469` dependencies).
  - `.venv/bin/detect-secrets-hook --baseline .secrets.baseline`: `PASS` (`exit 0` across all Story 8 modified/created files).
- **Frontend Tests, Typecheck & Boundary Lint (`L1b`)**:
  - `pnpm --filter @orcia/ui exec vitest run src/__tests__/model-combobox.test.tsx`: `PASS` (`7 passed`, `1.50s`).
  - `pnpm --filter @orcia/ui typecheck`: `PASS` (`tsc --noEmit` exit `0`).
  - `pnpm --filter @orcia/web exec vitest run src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts`: `PASS` (`2 files, 8 passed`, `10.34s`).
  - `pnpm --filter @orcia/web typecheck`: `PASS` (`tsc --noEmit` exit `0`).
  - `pnpm --filter @orcia/web lint`: `PASS` (`check-feature-boundaries.mjs` exit `0`).
- **Site Catalog & Governance Gates**:
  - `pnpm site:sync` & `pnpm site:check`: `PASS` (`333 reports, 25 routes, 142 UI primitives` in sync).
  - `agent_check.py gate --profile post-worker`: `PASS` (`6/6` checks: `ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`).
  - `agent_check.py gate --profile pre-merge --coverage-xml coverage.xml --base-rev 178f2a62d3b2bbcf81f73cd4cc4ffe831c5c043e`: `16/17` checks pass (`ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`, `site-check`, `lint-imports`, `lint-spine`, `rules-lint`, `governance-lint`, `fixture-index`, `implementation-docs`, `vitest-openapi-mocks`, `coverage-gate`, `diff-cover`); only `openapi-check` fails (`exit 1`, also hit by `agent_check.py static`/`impact` early-exit) due to a pre-existing shared `.venv` Pydantic version mismatch (`pydantic 2.12.5` vs `2.14.4` in `f013f909`), with zero Story 8 API/schema/OpenAPI changes.
- **Acceptance Criteria Status**: `AC-01`..`AC-08` all verified passing.

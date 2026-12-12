---
id: 8
type: story
title: "Harden Gemini native model discovery pagination and remove silent truncation in OrciaModelCombobox"
parent: backlog
covers: [CAP-076, CAP-190]
invariants: [AD-19, AD-21, AD-24, R-CORE-10]
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md
  - docs/implementation-artifacts/bmad/backlog/story-gemini-v1-endpoint-discovery-and-embeddings.md
after: [7]
refined: true
hitl: false
risk: medium
---

# Harden Gemini native model discovery pagination and remove silent truncation in OrciaModelCombobox

## User Value & Problem Statement

As a platform administrator configuring Google Gemini models in the AI Models Hub, I want all valid chat models (`gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-*`) and embedding models (`gemini-embedding-2`, etc.) to be reliably discovered and visibly selectable in the model dropdown without silent truncation.

### Diagnosed Root Causes

1. **Frontend silent truncation (Primary Cause):**
   - `packages/ui/src/primitives/OrciaModelCombobox.tsx` (`L33`, `L70-L73`) defaults to `maxDisplayedItems = 15` and silently slices `matchingModels.slice(0, maxDisplayedItems)` without rendering a truncation footer.
   - Because `discover_gemini_native()` sorts standard chat models in ascending alphabetical order (`gemini-2.0-*` → `gemini-2.5-*` → `gemini-3-*` → `gemini-3.5-*` → `gemini-4-*`), newer models fall past index 14 and are invisible in the dropdown unless the administrator manually types a filter.
2. **Backend Gemini discovery pagination hardening:**
   - `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` (`L33-L131`) loops over `nextPageToken` without sending `pageSize=1000` (forcing unnecessary 50-item round-trips).
   - `prepare_pinned_http_request()` is called inside the `while` loop (`L52-L54`), re-running DNS resolution and SSRF pinning on every page.
   - There is no `max_pages` cap, no repeated-token (`seen_tokens`) cycle guard, no cross-page model ID deduplication, and no shared monotonic timeout deadline across pages (each page receives a fresh `timeout_seconds` budget).
   - `MAX_PAGINATED_MODELS = 250` in `packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py` (`L10`) truncates discovery below Gemini's single-page `pageSize=1000`.

## Scope & Explicit Non-Goals

### In Scope

- Raise `MAX_PAGINATED_MODELS = 1000` and introduce `GEMINI_DISCOVERY_PAGE_SIZE = 1000` and `MAX_GEMINI_DISCOVERY_PAGES = 5` in `packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py` (re-exported via `ai_models_discovery_dialects.py`).
- Harden `discover_gemini_native()` in `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py`:
  - Send `pageSize=1000` on every page request.
  - Hoist `prepare_pinned_http_request()` outside the pagination loop.
  - Enforce `MAX_GEMINI_DISCOVERY_PAGES = 5` cap, `seen_tokens` cycle detection, and `seen_model_ids` deduplication.
  - Enforce a shared `time.monotonic()` deadline across pages, returning collected Page 1+ models on Page 2+ budget expiry instead of failing the entire discovery call.
- Raise `OrciaModelCombobox` default `maxDisplayedItems` from `15` to `200`, add optional `truncatedHintTemplate` and `truncatedHint` fields to `OrciaModelComboboxLabels` (`packages/ui/src/primitives/OrciaModelComboboxTypes.ts`), and render a pinned truncation footer (`data-testid="${testId}-truncated-hint"`) in `OrciaModelComboboxDropdown.tsx` aligned with `OrciaSearchableSelect.tsx` whenever `matchingModels.length > displayedModels.length`.
- Wire bilingual FR/EN truncation labels (`modelDiscoveryTruncatedHint`) in `apps/web/src/i18n/locales/ai_models_hub_labels.ts`, `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts`, and `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx`.
- Extend canonical `$0` Python (`httpx.MockTransport`) and Vitest unit/component test suites.

### Explicit Non-Goals (Scope Boundary vs Story 7)

- **Gemini `/v1` URL normalization, embeddings `/v1` adapter fix, `/v1` connection probes, and Mode B `aria-pressed` state** are tracked separately in **Story 7** (`docs/implementation-artifacts/bmad/backlog/story-gemini-v1-endpoint-discovery-and-embeddings.md` and `docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md`). Story 8 follows Story 7 (`after: [7]`) and **must preserve** `build_gemini_native_models_url(base_url)` (`ai_models_discovery_dialects.py:42`) untouched so pagination hardening applies uniformly across bare host, `/v1beta`, and `/v1`.
- Do **not** alter `discover_gemini_native()` deterministic sorting `(rank, item[1].id.lower())` (preserves existing contracts in `tests/unit/test_gemini_interactions_and_fallback_model.py`).
- Do **not** modify OpenAI-compatible, Anthropic Messages, or Ollama discovery dialects, DB schemas, OpenAPI contracts, or add external packages.

## Acceptance Criteria (Given / When / Then)

- **AC-01 (`pageSize=1000`):**
  - **Given** a Gemini native discovery request,
  - **When** `discover_gemini_native()` queries the `/models` endpoint,
  - **Then** every page request includes query parameter `pageSize=1000` (and `pageToken` on Page 2+).
- **AC-02 (Hoisted DNS pinning):**
  - **Given** a multi-page Gemini response (≥2 pages),
  - **When** `discover_gemini_native()` iterates pages,
  - **Then** `prepare_pinned_http_request()` is invoked once before the loop and its pinned `(p_url, p_headers, ext)` are reused across all pages, while SSRF-blocked URLs still fail closed with `UnsafeLlmEndpointUrlError` (HTTP 422).
- **AC-03 (`MAX_GEMINI_DISCOVERY_PAGES = 5`):**
  - **Given** an upstream returning >5 consecutive distinct `nextPageToken` pages,
  - **When** `discover_gemini_native()` runs,
  - **Then** it executes at most `5` GET requests, logs a structured warning, and returns the collected models.
- **AC-04 (`nextPageToken` cycle detection):**
  - **Given** an upstream returning a repeated `nextPageToken` (1-step or multi-step cycle),
  - **When** `discover_gemini_native()` runs,
  - **Then** `seen_tokens` detects the cycle immediately, logs a structured warning, exits cleanly without looping, and returns the collected models.
- **AC-05 (Shared monotonic deadline):**
  - **Given** a shared `timeout_seconds` budget across pages,
  - **When** Page 1 succeeds and the budget expires before or during Page 2+ (`remaining <= 0` or `httpx.TimeoutException` on Page 2+),
  - **Then** `discover_gemini_native()` logs a warning and returns the collected Page 1+ models without raising;
  - **When** Page 1 itself times out or budget is exhausted before Page 1 completes,
  - **Then** it raises `ModelDiscoveryNetworkError`.
- **AC-06 (`MAX_PAGINATED_MODELS = 1000` & deduplication):**
  - **Given** up to 1,000 valid Gemini models across 1 or more pages (including >250 models and any duplicate IDs across pages),
  - **When** `discover_gemini_native()` completes,
  - **Then** up to 1,000 deduplicated models (including `gemini-3.8-flash`, `gemini-4-carbon`, `gemini-4-neon`, `gemini-embedding-2`) are returned.
- **AC-07 (Combobox default `maxDisplayedItems = 200`):**
  - **Given** `OrciaModelCombobox` with default props and >15 (e.g., 30–200) discovered Gemini models sorted alphabetically,
  - **When** the user opens the dropdown without typing a filter,
  - **Then** up to 200 matching models render so `gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-*` (chat) and `gemini-embedding-2` (embedding) are directly visible and selectable.
- **AC-08 (Pinned truncation footer & bilingual i18n):**
  - **Given** `matchingModels.length > displayedModels.length` (e.g., >200 matching models or an explicit smaller `maxDisplayedItems`),
  - **When** `OrciaModelComboboxDropdown` is open,
  - **Then** a pinned footer (`data-testid="${testId}-truncated-hint"`) renders at the bottom of the popover with the localized hidden count via `labels.truncatedHintTemplate(hiddenCount)` (with FR/EN parity in `ai_models_hub_labels*.ts` / `AiModelAuthAndEndpointFields.tsx`, falling back to `labels.truncatedHint || "+${hiddenCount}"`);
  - **When** the user types a filter such that `matchingModels.length <= displayedModels.length`,
  - **Then** the truncation footer disappears.

## Invariants & Boundaries

- Binding invariants: `AD-19` (hexagonal DAG, zero SDKs in domain/ports), `AD-21` (DNS-pinned SSRF guard), `AD-24` (0-token model discovery), `R-CORE-10` (100% FR/EN typed i18n parity, Direction C tokens), `R-CORE-11` (`<= 400 L` file ceiling, §1–§2 TLR pre-edit).
- Must not change: `build_gemini_native_models_url()` `/v1` vs `/v1beta` URL normalization from Story 7, OpenAI/Anthropic/Ollama discovery dialects, deterministic `(rank, id.lower())` sorting order, or generated OpenAPI / `@orcia/api-client` artifacts.

## Verification Matrix

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| AC-01 | Gemini native discovery on 1+ pages | `pageSize=1000` in every request query string; `pageToken` on Page 2+ | Python `L1a` (`httpx.MockTransport` — `test_story_19_2_ai_models_discovery.py`) |
| AC-02 | Multi-page Gemini response | `prepare_pinned_http_request` called once before loop; SSRF IP still raises `UnsafeLlmEndpointUrlError` | Python `L1a` (`monkeypatch` spy — `test_story_19_2_ai_models_discovery.py`) |
| AC-03 | Upstream returns 6+ pages | Loop stops after 5 GET calls; collected models returned | Python `L1a` (`test_story_19_2_ai_models_discovery.py`) |
| AC-04 | Upstream returns 1-step or 2-step `nextPageToken` cycle | Loop breaks on repeated token; collected models returned | Python `L1a` (`test_story_19_2_ai_models_discovery.py`) |
| AC-05 | Shared `time.monotonic()` deadline expired on Page 2+ vs Page 1 | Page 2+ expiry/timeout returns Page 1+ models; Page 1 timeout raises `ModelDiscoveryNetworkError` | Python `L1a` (`test_story_19_2_ai_models_discovery.py`) |
| AC-06 | >250 (up to 1,000) models + duplicate IDs + Gemini 3.5/3.8/4/embedding-2 | Up to 1,000 deduplicated models classified and ranked (`chat` / `embedding`) | Python `L1a` (`test_story_19_2_ai_models_discovery.py`, `test_gemini_interactions_and_fallback_model.py`) |
| AC-07 | 30+ alphabetically sorted Gemini models in `OrciaModelCombobox` | Models past index 14 (`gemini-3.8-flash`, `gemini-4-carbon`, `gemini-4-neon`, `gemini-embedding-2`) visible & selectable without typing | Frontend `L1b` (`model-combobox.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`) |
| AC-08 | `matchingModels.length > displayedModels.length`, then filtered | `${testId}-truncated-hint` visible with localized FR/EN count; hidden when filtered `<= maxDisplayedItems` | Frontend `L1b` (`model-combobox.test.tsx`, `story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`, `i18n-dictionary-parity-and-jargon-audit.test.ts`) |

## References

- spine — `docs/architecture/ARCHITECTURE-SPINE.md` (`AD-19`, `AD-21`, `AD-24`)
- capabilities — `docs/product/capabilities-index.md` (`CAP-076`, `CAP-190`)
- story-7 — `docs/implementation-artifacts/bmad/backlog/story-gemini-v1-endpoint-discovery-and-embeddings.md`
- analysis — `docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md`
- plan — `docs/implementation-artifacts/bmad/backlog/story-gemini-discovery-pagination-and-combobox-truncation-plan.md`

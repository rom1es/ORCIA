---
title: 'Story 8: Harden Gemini native model discovery pagination and remove silent truncation in OrciaModelCombobox'
type: feature
ticket: '8'
created: '2026-12-12'
status: ready
baseline_revision: '05666c340b43493e564d83bddea25cd5771c5e49' # pragma: allowlist secret
route: standard
risk: medium
review: standard
context:
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/product/capabilities-index.md
  - docs/implementation-artifacts/bmad/backlog/story-gemini-discovery-pagination-and-combobox-truncation.md
  - docs/implementation-artifacts/bmad/backlog/analysis-gemini-v1-endpoint-discovery-and-embeddings.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `CAP-076`, `CAP-190`, `AD-19`, `AD-21`, `AD-24`, `R-CORE-10`, `R-CORE-11`, `R-CORE-12`

**Problem:** Platform administrators configuring Google Gemini in the AI Models Hub cannot see newly released chat models (`gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-*`) or reliably discover all paginated models (`gemini-embedding-2`, etc.) because `OrciaModelCombobox` silently slices at `maxDisplayedItems = 15` with no truncation footer, and `discover_gemini_native()` omits `pageSize=1000`, re-runs DNS pinning per page, lacks page-cap/cycle/shared-deadline guards, and hits `MAX_PAGINATED_MODELS = 250`.

**Approach:**
1. Raise `MAX_PAGINATED_MODELS = 1000` and introduce `GEMINI_DISCOVERY_PAGE_SIZE = 1000` and `MAX_GEMINI_DISCOVERY_PAGES = 5` in `_ai_models_discovery_common.py`, then harden `discover_gemini_native()` in `ai_models_discovery_dialects.py` with `pageSize=1000`, hoisted `prepare_pinned_http_request()`, page-count/cycle/dedup guards, and a shared `time.monotonic()` deadline.
2. Raise `OrciaModelCombobox` default `maxDisplayedItems = 200`, add a pinned truncation footer (`data-testid="${testId}-truncated-hint"`) in `OrciaModelComboboxDropdown.tsx` aligned with `OrciaSearchableSelect.tsx`, and wire bilingual FR/EN labels in `ai_models_hub_labels*.ts` and `AiModelAuthAndEndpointFields.tsx`.
3. Extend canonical `$0` Python (`httpx.MockTransport`) and Vitest suites and verify with `ruff`, `mypy --strict`, `lint-imports`, `pytest`, `vitest`, `tsc --noEmit`, and `agent_check.py`.

**Pre-Edit Governance (`R-CORE-11`):** Before modifying any source or test file in the implementation conversation, create the §1–§2 Tech Lead Report at `docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-8-gemini-discovery-pagination-combobox-tech-lead-report.md`, and complete §3 + `README.md` index at closure.

## Boundaries & Constraints

**Always:**
- Preserve Story 7's `build_gemini_native_models_url(base_url)` (`ai_models_discovery_dialects.py:42`) untouched so pagination hardening works identically across bare host, `/v1beta`, and `/v1`.
- Preserve `AD-19` modular DAG (`lint-imports` = `0`), `AD-21` DNS-pinned SSRF guard (`UnsafeLlmEndpointUrlError` on blocked hosts), `AD-24` `$0` discovery, `R-CORE-10` 100% FR/EN typed i18n parity, `R-CORE-11` `<= 400 L` file ceiling, and `AD-17` (`diff-cover >= 80%`, zero padding/mock-only tests).
- Use `.venv/bin/*` for all Python tooling (`R-CORE-01`) and `scripts/agent_check.py` (`R-CORE-12`).

**Never:**
- Never alter `/v1` endpoint URL normalization, `HttpxGeminiNativeEmbeddingAdapter`, `AiModelFormFields.tsx`, or `build_gemini_native_request_body()` (owned by Story 7).
- Never alter `discover_gemini_native()` deterministic sorting `(rank, item[1].id.lower())`, OpenAI/Anthropic/Ollama discovery dialects, DB schemas, or `packages/api-client/src/generated/`.
- Never add `*_cov.py` files or weaken existing assertions.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|---------------|----------------------------|----------------|
| AC-01 | Gemini native request params | 1+ pages on `/models` | Every GET sends `pageSize=1000`; Page 2+ includes `pageToken` | Standard `401/403/404/>=400` mapping |
| AC-02 | Hoisted SSRF/DNS pinning | Multi-page Gemini discovery; private IP host | `prepare_pinned_http_request()` runs once before loop; blocked host fails before any GET | `UnsafeLlmEndpointUrlError` (422) |
| AC-03 | Upstream >5 pages | 6+ pages with distinct `nextPageToken` | Stops after `5` GET requests, logs warning, returns collected models | Partial safe return (no exception) |
| AC-04 | `nextPageToken` cycle | 1-step (`A -> A`) or 2-step (`A -> B -> A`) token loop | `seen_tokens` breaks immediately, logs warning, returns collected models | Partial safe return (no exception) |
| AC-05 | Shared monotonic deadline | `remaining <= 0` or Page 2+ `TimeoutException` vs Page 1 timeout | Page 2+ expiry logs warning and returns Page 1+ models; Page 1 timeout raises | `ModelDiscoveryNetworkError` on Page 1 |
| AC-06 | >250 models & duplicate IDs | 300–1,000 models across pages, duplicate IDs, Gemini 3.5/3.8/4/embedding-2 | Deduplicated up to `1000` models, classified (`chat` / `embedding`) and sorted | Extra items past 1,000 stopped cleanly |
| AC-07 | Combobox default limit | 30+ sorted Gemini models, default `maxDisplayedItems` (`200`) | Models past index 14 visible & selectable without typing | No truncation footer when `<= 200` |
| AC-08 | Combobox truncation footer | `matchingModels.length > displayedModels.length`, then filtered `<= maxDisplayedItems` | Pinned `${testId}-truncated-hint` shows localized count (`+N ...` or fallback `+N`); disappears when filtered | Falls back cleanly if template omitted |

</frozen-after-approval>

## Code Map

- `packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py` — `L10`, `L69-L75`: raise `MAX_PAGINATED_MODELS = 1000`, add `GEMINI_DISCOVERY_PAGE_SIZE = 1000`, `MAX_GEMINI_DISCOVERY_PAGES = 5`, export in `__all__`.
- `packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py` — `L1-L132`, `L290-L298`: import `time` & constants; harden `discover_gemini_native()` with `pageSize=1000`, hoisted `prepare_pinned_http_request()`, shared monotonic deadline, `MAX_GEMINI_DISCOVERY_PAGES`, `seen_tokens`, and `seen_model_ids`.
- `packages/ui/src/primitives/OrciaModelComboboxTypes.ts` — `L11-L19`: add optional `truncatedHintTemplate?: (hiddenCount: number) => string` and `truncatedHint?: string` to `OrciaModelComboboxLabels`.
- `packages/ui/src/primitives/OrciaModelCombobox.tsx` — `L33`, `L70-L73`, `L277-L289`: raise default `maxDisplayedItems = 200`, compute `hiddenCount`, pass `hiddenCount` to `OrciaModelComboboxDropdown`.
- `packages/ui/src/primitives/OrciaModelComboboxDropdown.tsx` — `L4-L136`: accept `hiddenCount`, switch listbox to flex-column with inner scrollable list + pinned `${testId}-truncated-hint` footer when `hiddenCount > 0` (aligned with `OrciaSearchableSelect.tsx:267-281`).
- `apps/web/src/i18n/locales/ai_models_hub_labels.ts` — `L81`, `L215`: add `modelDiscoveryTruncatedHint` to `AiModelsHubDictionary` & `AI_MODELS_HUB_FR`.
- `apps/web/src/i18n/locales/ai_models_hub_labels_en.ts` — `L85`: add `modelDiscoveryTruncatedHint` to `AI_MODELS_HUB_EN`.
- `apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx` — `L61-L69`: wire `truncatedHintTemplate` in `discoveryLabels`.

## Sequential Implementation Steps

### Step 1 — Backend Constants & Pagination Hardening

1. **`packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py`** (`L10`, `L69-L75`):
   - Update `MAX_PAGINATED_MODELS = 1000`.
   - Add `GEMINI_DISCOVERY_PAGE_SIZE = 1000` and `MAX_GEMINI_DISCOVERY_PAGES = 5`.
   - Export `GEMINI_DISCOVERY_PAGE_SIZE` and `MAX_GEMINI_DISCOVERY_PAGES` in `__all__`.

2. **`packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py`** (`L1-L132`, `L290-L298`):
   - Add `import time`.
   - Import and re-export `GEMINI_DISCOVERY_PAGE_SIZE`, `MAX_GEMINI_DISCOVERY_PAGES`, `MAX_PAGINATED_MODELS` from `orcia_core.orchestration._ai_models_discovery_common`.
   - In `discover_gemini_native()`:
     - Keep `models_url = build_gemini_native_models_url(base_url)` (`L42`) and `headers` (`L43-L45`) unchanged.
     - Hoist `p_url, p_headers, ext = await prepare_pinned_http_request(http_client, models_url, headers, instance=instance)` **before** the `while True:` loop.
     - Initialize `deadline = time.monotonic() + timeout_seconds`, `pages_fetched = 0`, `seen_tokens: set[str] = set()`, `seen_model_ids: set[str] = set()`.
     - Inside `while True:`:
       - Compute `remaining = deadline - time.monotonic()`. If `remaining <= 0`:
         - If `pages_fetched > 0`, log `logger.warning("model_discovery_gemini_pagination_deadline_exceeded", endpoint=urlparse(base_url).netloc, pages_fetched=pages_fetched, collected_models=len(ranked_models))` and `break`.
         - Else raise `ModelDiscoveryNetworkError(detail_override="Timeout while discovering Google Gemini models.", instance=instance)`.
       - Build `params: dict[str, str] = {"pageSize": str(GEMINI_DISCOVERY_PAGE_SIZE)}`; if `page_token`: `params["pageToken"] = page_token`.
       - Execute `res = await http_client.get(p_url, headers=p_headers, params=params, timeout=remaining, extensions=ext)`.
       - In `except httpx.TimeoutException as exc:`:
         - If `pages_fetched > 0`, log `logger.warning("model_discovery_gemini_pagination_timeout_partial", endpoint=urlparse(base_url).netloc, pages_fetched=pages_fetched, collected_models=len(ranked_models), error=str(exc))` and `break`.
         - Else log existing `model_discovery_gemini_timeout` warning and raise `ModelDiscoveryNetworkError`.
       - Preserve `httpx.RequestError` and HTTP `401`/`403`/`404`/`>=400` handling.
       - Increment `pages_fetched += 1`.
       - Inside the `for m in data.get("models", []):` loop:
         - After computing `model_id`, skip duplicates: `if model_id in seen_model_ids: continue`; `seen_model_ids.add(model_id)`.
         - Stop appending if `len(ranked_models) >= MAX_PAGINATED_MODELS`.
       - After processing the page's models:
         - `raw_next = data.get("nextPageToken")`
         - `next_token = raw_next if isinstance(raw_next, str) and raw_next else None`
         - If `not next_token or len(ranked_models) >= MAX_PAGINATED_MODELS`: `break`.
         - If `pages_fetched >= MAX_GEMINI_DISCOVERY_PAGES`: log `logger.warning("model_discovery_gemini_max_pages_reached", endpoint=urlparse(base_url).netloc, max_pages=MAX_GEMINI_DISCOVERY_PAGES, collected_models=len(ranked_models))` and `break`.
         - If `next_token in seen_tokens`: log `logger.warning("model_discovery_gemini_pagination_cycle", endpoint=urlparse(base_url).netloc, pages_fetched=pages_fetched)` and `break`.
         - `seen_tokens.add(next_token)` and `page_token = next_token`.
     - Preserve final deterministic sort: `return [m for _, m in sorted(ranked_models, key=lambda item: (item[0], item[1].id.lower()))]`.

### Step 2 — Frontend Combobox, Truncation Footer & Bilingual i18n

1. **`packages/ui/src/primitives/OrciaModelComboboxTypes.ts`** (`L11-L19`):
   - Add optional fields to `OrciaModelComboboxLabels`:
     - `readonly truncatedHintTemplate?: (hiddenCount: number) => string;`
     - `readonly truncatedHint?: string;`

2. **`packages/ui/src/primitives/OrciaModelCombobox.tsx`** (`L33`, `L70-L73`, `L277-L289`):
   - Change default `maxDisplayedItems = 15` (`L33`) to `maxDisplayedItems = 200`.
   - Compute `const hiddenCount = Math.max(0, matchingModels.length - displayedModels.length);` right after `displayedModels`.
   - Pass `hiddenCount={hiddenCount}` to `<OrciaModelComboboxDropdown />` (`L278-L288`).

3. **`packages/ui/src/primitives/OrciaModelComboboxDropdown.tsx`** (`L4-L136`):
   - Add `readonly hiddenCount?: number;` (default `0`) to the component props.
   - Refactor the `role="listbox"` container (`L26-L44`) to a flex-column shell (`display: "flex"`, `flexDirection: "column"`, `maxHeight: "240px"`, `overflow: "hidden"`, dropping top/bottom outer padding) wrapping:
     - An inner scrollable list container (`style={{ overflowY: "auto", flex: 1, padding: "4px 0" }}`) containing the `displayedModels.length === 0` no-match block and `displayedModels.map(...)` options.
     - A pinned footer rendered when `hiddenCount > 0` (`data-testid={`${testId}-truncated-hint`}`, styled identically to `OrciaSearchableSelect.tsx:267-281`: `padding: "6px 12px"`, `fontSize: "11px"`, `color: "var(--color-muted-foreground)"`, `backgroundColor: "var(--color-surface-secondary)"`, `borderTop: "1px solid var(--color-border)"`, `textAlign: "center"`), rendering `labels.truncatedHintTemplate ? labels.truncatedHintTemplate(hiddenCount) : labels.truncatedHint || \`+${hiddenCount}\``.

4. **`apps/web/src/i18n/locales/ai_models_hub_labels.ts`** (`L81`, `L215`):
   - Add `readonly modelDiscoveryTruncatedHint: string;` to `AiModelsHubDictionary`.
   - Add `modelDiscoveryTruncatedHint: "modèles non affichés. Saisissez des lettres pour affiner.",` to `AI_MODELS_HUB_FR`.

5. **`apps/web/src/i18n/locales/ai_models_hub_labels_en.ts`** (`L85`):
   - Add `modelDiscoveryTruncatedHint: "more models not shown. Type to filter.",` to `AI_MODELS_HUB_EN`.

6. **`apps/web/src/features/admin/ai-models/AiModelAuthAndEndpointFields.tsx`** (`L61-L69`):
   - Add `truncatedHintTemplate: (hiddenCount: number) => \`+${hiddenCount} ${labels.modelDiscoveryTruncatedHint}\`,` to `discoveryLabels`.

### Step 3 — Unit & Regression Tests (`$0` CI / `httpx.MockTransport` & Vitest)

1. **`tests/unit/test_story_19_2_ai_models_discovery.py`**:
   - Assert `request.url.params.get("pageSize") == "1000"` in Gemini pagination tests.
   - Add test asserting `prepare_pinned_http_request` is called once across a multi-page Gemini discovery (via `monkeypatch` spy on `orcia_core.orchestration.ai_models_discovery_dialects.prepare_pinned_http_request`).
   - Add test verifying `MAX_GEMINI_DISCOVERY_PAGES = 5` caps pagination at 5 GET requests when upstream offers 6+ distinct `nextPageToken` pages.
   - Add parametrized test verifying `seen_tokens` breaks 1-step (`tok-a -> tok-a`) and 2-step (`tok-a -> tok-b -> tok-a`) `nextPageToken` cycles immediately and returns collected models.
   - Add tests verifying shared `time.monotonic()` deadline: (a) Page 1 succeeds, budget expires before Page 2 (`remaining <= 0`) or Page 2 raises `httpx.TimeoutException` -> returns Page 1 models cleanly; (b) Page 1 timeout still raises `ModelDiscoveryNetworkError`.
   - Add test verifying `MAX_PAGINATED_MODELS = 1000` allows >250 models (e.g., 300 single-page or 1,000+ capped across pages) and deduplicates repeated model IDs across pages.

2. **`tests/unit/test_gemini_interactions_and_fallback_model.py`** (`L233-L276`):
   - Extend discovery sorting/classification coverage to assert `pageSize=1000` and verify newer Gemini chat models (`gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-27b-it`) and embedding model (`gemini-embedding-2`) are properly classified (`chat` vs `embedding`) and sorted.

3. **`packages/ui/src/__tests__/model-combobox.test.tsx`**:
   - Extend `TestHarness` to accept optional `maxDisplayedItems` and `labels` overrides.
   - Add test with >15 (e.g., 30) alphabetically sorted Gemini models confirming default `maxDisplayedItems = 200` renders models past index 14 (`gemini-3.8-flash`, `gemini-4-carbon`, `gemini-4-neon`) as directly visible & selectable with no truncation footer.
   - Add test confirming truncation footer `data-testid="test-model-combobox-truncated-hint"` renders when `matchingModels.length > displayedModels.length` (both with `truncatedHintTemplate` and fallback `+N`, e.g., 205 models under default 200 or `maxDisplayedItems={5}` with 12 models), and disappears once typing filters matches `<= maxDisplayedItems`.

4. **`apps/web/src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx`**:
   - Add regression test simulating a realistic 25+ model Gemini discovery list (legacy `gemini-2.0-*`/`gemini-2.5-*` + `gemini-3.5-flash`, `gemini-3.8-flash`, `gemini-4-argon`, `gemini-4-carbon`, `gemini-4-hydrogen`, `gemini-4-neon`, `gemma-4-27b-it`, `gemini-embedding-2`), verifying both chat and embedding models are visible & selectable in `AiModelConfigModal` without silent truncation, plus a >200 model scenario verifying the FR truncation footer (`ai-model-primary-model-input-truncated-hint`) renders and clears on filter.

### Step 4 — Verification Commands

Run sequentially (no `&&` chains per `R-CORE-12`):

1. Python unit tests:
   - `.venv/bin/pytest tests/unit/test_story_19_2_ai_models_discovery.py tests/unit/test_gemini_interactions_and_fallback_model.py -v`
2. Python static & architecture checks:
   - `.venv/bin/ruff check packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py tests/unit/test_story_19_2_ai_models_discovery.py tests/unit/test_gemini_interactions_and_fallback_model.py`
   - `.venv/bin/mypy --strict packages/orcia-core/src/orcia_core/orchestration/_ai_models_discovery_common.py packages/orcia-core/src/orcia_core/orchestration/ai_models_discovery_dialects.py`
   - `.venv/bin/lint-imports`
3. Frontend Vitest, TypeScript, and boundary lint checks:
   - `pnpm --filter @orcia/ui test -- src/__tests__/model-combobox.test.tsx`
   - `pnpm --filter @orcia/ui typecheck`
   - `pnpm --filter @orcia/web test -- src/__tests__/story-19-2-ai-models-combobox-discovery-and-freeform.test.tsx src/__tests__/i18n-dictionary-parity-and-jargon-audit.test.ts`
   - `pnpm --filter @orcia/web typecheck`
   - `pnpm --filter @orcia/web lint`
4. ORCIA consolidated governance & diff-cover gates:
   - `.venv/bin/python scripts/agent_check.py static`
   - `.venv/bin/python scripts/agent_check.py impact`

## Pitfalls & Notes

- `ai_models_discovery_dialects.py` is currently 298 L and `OrciaModelCombobox.tsx` is 292 L — keep additions concise so both stay well below the 400 L `R-CORE-11` ceiling.
- Check `git status` before starting implementation: Story 7 has changes on `fix/gemini-v1-endpoint-discovery-and-embeddings`; ensure Story 7 is committed/merged cleanly or branch intentionally so `diff-cover` and TLR §3 scope stay clean for Story 8.
- `i18n-dictionary-parity-and-jargon-audit.test.ts` enforces 100% FR/EN key parity and jargon checks — both `AI_MODELS_HUB_FR` and `AI_MODELS_HUB_EN` must define `modelDiscoveryTruncatedHint`.

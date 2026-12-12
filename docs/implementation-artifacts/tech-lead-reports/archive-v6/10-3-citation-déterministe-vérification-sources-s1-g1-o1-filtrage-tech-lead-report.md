# Tech Lead Report — Story 10.3: Deterministic Citation & Source Verification (`[S1]`, `[G1]`, `[O1]`), Dynamic Per-Reader Filtering & Lock V5 (`AD-15`)

- **Story Key**: `10-3-citation-déterministe-vérification-sources-s1-g1-o1-filtrage`
- **Epic**: `Epic 10 — Mon Assistant All-in-One (Governed Companion, 3 Speeds, Citations & Folders)`
- **Date**: `2026-10-31`
- **Status**: `done`
- **Author**: Tech Lead / Senior Dev Agent (`AD-15`, `AD-19`, `AD-21`)

---

## 1. Needs Analysis & Tech Lead Impact Assessment

### 1.1 Context & Problem Statement
In `Mon Assistant`, every claim must be linked to verifiable evidence without ever exposing the contents of a restricted source to an unauthorized co-reader in a shared thread, and without allowing Process Gates to be bypassed to directly modify the IS (`git://`, `confluence://`, `jira://`) or officialize a `@v1` artifact. **Story 10.3** implements:
1. **Numbered Evidence Table (`EvidenceTable`)** built by Node 3 (`parallel_context_fan_out`) and injected into Node 4 (`prompt_layer_assembly`):
   - `[S1..Sn]`: Document sources sorted with absolute priority of **`REFERENCE`** sources over **`ACTIVE`** sources, accompanied by their freshness status (`FRESH` or `STALE_WARNING`).
   - `[G1..Gn]`: Glossary terms and Ontology `N1–N3` Axioms.
   - `[O1..On]`: MCP / Connector tool outputs.
2. **SSE `citation_map` event (`t = 80 ms`) & Dynamic Per-Reader RBAC Filtering (`READ_SOURCE`)**:
   - If a reader in a shared thread lacks `READ_SOURCE` on `[S1]`, the backend purges `snippet = None` server-side and returns the degraded pill **`[S1 · 🔒 Source restreinte — Demander l'accès]`**.
3. **Post-stream deterministic verifier (`< 5 ms`) against phantom citations**:
   - Any out-of-bounds tag hallucinated by the LLM (`[S99]`, `[G42]`, `[O9]`) is replaced by **`[Citation non vérifiée]`** and logged in `audit_ledger` (`PHANTOM_CITATION_STRIPPED`).
4. **Structured Artifact Card & Lock V5 (`AD-15`)**:
   - Allowed actions: `📋 Copier`, `⬇ Exporter (.md / .json)`, `💾 Enregistrer en brouillon (@draft)`, **`☍ Continuer dans un Processus →`**.
   - **Lock V5**: Any attempt to write directly to the IS (`git://`, `confluence://`, `jira://`) or to officialize `@v1` from `Mon Assistant` raises **`HTTP 422 ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE`** (`DirectSiWriteRequiresProcessGateError`).

### 1.2 GitNexus Impact Analysis (`repo: "ORCIA"`)
- `gitnexus_impact({target: "DirectSiWriteRequiresProcessGateError", direction: "upstream", repo: "ORCIA"})`: domain error created in `Story 10.1` in `packages/orcia-core/src/orcia_core/orchestration/errors.py`.
- Creation of a dedicated module `packages/orcia-core/src/orcia_core/orchestration/assistant_citations_and_v5_guard.py` (`< 380` lines, `0` framework imports).

---

## 2. Implementation Plan

### 2.1 Database (`audit_ledger`)
- Phantom citations replaced by `[Citation non vérifiée]` are persisted in strictly append-only mode in `audit_ledger` (`action = 'PHANTOM_CITATION_STRIPPED'`).

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/assistant_citations_and_v5_guard.py`)
- `EvidenceSourceCitation` (`tag: [S1]`, `authority_tier: REFERENCE | ACTIVE`, `freshness: FRESH | STALE_WARNING`, `snippet`, `restricted_access`).
- `EvidenceGlossaryCitation` (`tag: [G1]`), `EvidenceToolCitation` (`tag: [O1]`).
- `AssistantCitationAndV5GuardService`:
  - `build_evidence_table(...)` (`REFERENCE` > `ACTIVE` sorting and numbering `[S1..Sn]`, `[G1..Gn]`, `[O1..On]`).
  - `filter_citation_map_for_reader(user, evidence_table, allowed_source_uris)` (purges `snippet = None` and sets label `[S1 · 🔒 Source restreinte — Demander l'accès]`).
  - `verify_and_sanitize_citations(response_text, evidence_table)` (`< 5 ms`, replaces `[S99]` with `[Citation non vérifiée]` + audit entry).
  - `execute_artifact_card_action(...)` (allows `SAVE_DRAFT` `@draft` and `CONTINUE_IN_PROCESS`, blocks `DIRECT_SI_WRITE` / `PUBLISH_V1_VAULT` with `DirectSiWriteRequiresProcessGateError` `422 ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE`).

### 2.3 FastAPI Backend (`apps/api/src/orcia_api/routers/epic10_assistant.py`)
- `POST /api/v1/assistant/citations/verify-turn`
- `POST /api/v1/assistant/citations/filter-for-reader`
- `POST /api/v1/assistant/artifacts/action` (enforcement of Lock V5 `AD-15`)

### 2.4 SPA Interface (`packages/ui/src/primitives/AssistantCitationPillsAndArtifactCard.tsx`)
- Interactive `[S1]`, `[G1]`, `[O1]` pills with hover preview card, `[S1 · 🔒 Source restreinte — Demander l'accès]` pill, collapsed footer `📚 X sources consultées ([S1]..[SX]) · Y termes du Glossaire ([G1]..[GY]) ▾`, and Structured Artifact Card with Lock V5.

---

## 3. Summary of Changes & Results

| File | Action | Role |
| :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/assistant_citations_and_v5_guard.py` | Created | Evidence Table `[S1]/[G1]/[O1]`, `READ_SOURCE` filtering, `< 5 ms` phantom-citation stripping & Lock V5 (`AD-15`) |
| `apps/api/src/orcia_api/schemas/assistant.py` | Modified | `CitationMapResponse`, `VerifyCitationsRequest/Response`, `ArtifactCardActionRequest/Response` schemas |
| `apps/api/src/orcia_api/routers/epic10_assistant.py` | Modified | `/citations/verify-turn`, `/citations/filter-for-reader`, `/artifacts/action` endpoints |
| `packages/ui/src/primitives/AssistantCitationPillsAndArtifactCard.tsx` | Created | `@orcia/ui` Direction C UI primitive for `[S1]/[G1]/[O1]` pills and the V5 Artifact Card |
| `tests/unit/test_epic_10_story_10_3_citations_and_v5_guard.py` | Created | Unit & API tests for `REFERENCE > ACTIVE` sorting, `READ_SOURCE` filtering, `[Citation non vérifiée]`, and `422 ERR_DIRECT_SI_WRITE_REQUIRES_PROCESS_GATE` |
| `tests/integration/test_story_10_3_phantom_citation_audit_postgres18.py` | Created | Real PostgreSQL 18 integration test (`testcontainers`) for append-only logging in `audit_ledger` |
| `packages/ui/src/__tests__/epic10-assistant.test.tsx` | Modified | Vitest test for `AssistantCitationPillsAndArtifactCard` |

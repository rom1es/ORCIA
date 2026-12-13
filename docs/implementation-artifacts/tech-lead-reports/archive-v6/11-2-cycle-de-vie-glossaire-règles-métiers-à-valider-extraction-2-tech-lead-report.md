# Tech Lead Report — Story 11.2: DNA Causal Chain (`DIRECTIVE ➔ NORM ➔ MECHANISM`), Tier 1b `Text-to-Starlark` Compiler (`< 2 ms`), Glossary Lifecycle (`✨ À valider <= 15 FIFO`) & *In-Flow* Promotion (`Lock V4`)

## 1. Needs Analysis & Tech Lead Impact Assessment

### 1.1 Context & Problem Statement
**Story 11.2** materializes the targeted architectural borrowings from Poesis (`sie-operator` and `gsm-ontology`) without introducing JVM or Neo4j debt, along with **Lock V4** on the Glossary lifecycle:
1. **DNA Causal Chain (`🛡️ DIRECTIVE ➔ 📏 NORM ➔ ⚙️ MECHANISM`, `AD-7`)**: Enrich `ontology_concepts`, `ontology_axioms`, and `ontology_relations` with `dna_stereotype` (`CONCEPT | DIRECTIVE | NORM | MECHANISM`), `mechanism_payload_jsonb`, and the `OPERATIONALIZES_DIRECTIVE` / `IMPLEMENTS_NORM` predicates, displaying the full causal breadcrumb on 1 line in `CognitiveReviewBriefing`.
2. **Design-Time `Text-to-Starlark` Compiler & Tier 1b `StarlarkMechanismSandbox` (`AD-9`)**: Allow compiling a Norm expressed in French into a self-tested deterministic `Starlark` Gate mechanism (`PASS` on `passing_test_payload`, `FAIL` on `failing_test_payload` in `< 5 ms` at Design-Time with prior JSON Schema validation and 1 *Self-Correction* loop), then executing in **`< 2 ms` and `0` LLM tokens** at Run-Time (with anti-ReDoS linear-time $O(n)$ regex and `orcia_sys.emit_effect` confined to Staged Actions).
3. **2-Pass Extraction & *In-Flow* Promotion (`Lock V4`, `AD-8`, `AD-11`)**:
   - **Deterministic Pass 1 (`$0` LLM)**: the only pass allowed on a plain `git push`, deduplicating against `ontology_concepts` and filtering rejected fingerprints (`REJECTED_CANDIDATE`);
   - **Bounded LLM Consolidation Pass 2 (`Top-15`)**: triggered only on MR/PR, manual sync, or Gate passage, capping the `✨ À valider (N)` queue at a **maximum of `15` active candidates per Workspace** (FIFO + 30d TTL purge) and surfacing the **`Top-3` L4 terms ($\ge 0.85$)** as pre-checked boxes in the 4-block Briefing (`Lock V4`), with *What-If* impact simulation and immediate invalidation of the `Mon Assistant` prompt Redis cache.

### 1.2 GitNexus Impact Analysis
- `gitnexus_impact({target: "OntologyGovernanceService", direction: "upstream", repo: "ORCIA"})`: `risk: LOW`, `impactedCount: 6`.
- Strict adherence to `AD-19`: `StarlarkMechanismSandbox` is isolated in `packages/orcia-core/src/orcia_core/gates/_internal/starlark_sandbox.py`, and the extraction/DNA/compilation service is exposed with zero `lint-imports` violations.

---

## 2. Implementation Plan

### 2.1 Alembic Migrations (`0027_story_11_2_dna_chain_and_glossary_lifecycle.py`)
- Addition of columns `dna_stereotype VARCHAR(32) NOT NULL DEFAULT 'CONCEPT'` and `mechanism_payload_jsonb JSONB NOT NULL DEFAULT '{}'::jsonb` on `ontology_concepts` and `ontology_axioms` (`Expand -> Backfill -> Contract`), as well as the `ontology_rejected_candidates` table to persist `REJECTED_CANDIDATE` fingerprints.

### 2.2 Hexagonal Core (`packages/orcia-core`)
- `packages/orcia-core/src/orcia_core/gates/_internal/starlark_sandbox.py`: deterministic `StarlarkMechanismSandbox` (`max_steps = 100_000`, anti-ReDoS linear-time $O(n)$ regex, `orcia_sys.emit_effect` confined to Staged Actions, `< 2 ms` execution).
- `packages/orcia-core/src/orcia_core/orchestration/dna_starlark_and_glossary_lifecycle.py`: `DnaStarlarkAndGlossaryLifecycleService` unifying the DNA causal chain (`DIRECTIVE ➔ NORM ➔ MECHANISM`), `TextToStarlarkCompilerService` (with JSON Schema validation of test payloads, `< 5 ms` self-test, and 1 *Self-Correction* retry), and the 2-pass extractor + `<= 15` FIFO queue + `Top-3` *In-Flow* promotion (`Lock V4`).

### 2.3 FastAPI Backend & OpenAPI SDK (`apps/api`)
- Schemas in `apps/api/src/orcia_api/schemas/epic11_governance.py` and endpoints in `apps/api/src/orcia_api/routers/epic11_workspace_governance.py` (`/dna-mechanisms/compile`, `/dna-mechanisms/evaluate`, `/glossary/extract`, `/glossary/promote-in-flow`).

### 2.4 Direction C SPA Interface (`packages/ui`)
- `@orcia/ui` primitive `DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` displaying the `🛡️ DIRECTIVE ➔ 📏 NORM ➔ ⚙️ MECHANISM` causal breadcrumb, the `✓ Vérifié sur cas de test (PASS/FAIL en < 5 ms)` badge, the `✨ À valider (N <= 15)` queue, and the `Top-3` pre-checked boxes of the 4-block Briefing (`Lock V4`).

---

## 3. Summary of Changes & Results

| File | Action | Role |
|---|---|---|
| `infra/migrations/versions/0027_story_11_2_dna_chain_and_glossary_lifecycle.py` | Created | PG18 migration `dna_stereotype`, `mechanism_payload_jsonb` & `ontology_rejected_candidates` |
| `packages/orcia-core/src/orcia_core/gates/_internal/starlark_sandbox.py` | Created | Tier 1b `StarlarkMechanismSandbox` (`< 2 ms`, anti-ReDoS $O(n)$, Staged effects) |
| `packages/orcia-core/src/orcia_core/orchestration/dna_starlark_and_glossary_lifecycle.py` | Created | DNA chain, `Text-to-Starlark` Compiler & 2-pass Glossary Lifecycle (`Lock V4`) |
| `packages/ui/src/primitives/DnaStarlarkCompilerAndGlossaryLifecycleView.tsx` | Created | `@orcia/ui` Direction C primitive for Story 11.2 |
| `tests/unit/test_epic_11_story_11_2_dna_starlark_and_glossary.py` | Created | Unit & FastAPI API contract tests |
| `tests/integration/test_story_11_2_dna_and_glossary_postgres18_redis.py` | Created | Real PG18 + Redis 7.4 `testcontainers` integration tests |

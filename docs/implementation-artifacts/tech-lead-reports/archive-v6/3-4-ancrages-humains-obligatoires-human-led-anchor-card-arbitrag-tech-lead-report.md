# Tech Lead Implementation Report — Story 3.4: Mandatory Human Anchors (`human-led-anchor-card`), Systematic Human Arbitration (`arbitration-tiebreak-card`) & Tie-Break Policy (`tie_break_policy`)

- **Story Key**: `3-4-ancrages-humains-obligatoires-human-led-anchor-card-arbitrag`
- **Epic**: `Epic 3` — Durable Orchestration, Immutable *Blackboard*, Assistant Agent & Human-AI Co-Execution
- **Date**: `2026-10-28`
- **Author**: Tech Lead / Senior Dev (`Amelia` & `Winston`)
- **Status**: `done`
- **Architecture & UX References**: `FR-4`, `FR-5`, `FR-29`, `AD-3`, `AD-15`, `AD-18`, `AD-19`, `UX-DR3`, `UX-DR6`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
In an AI-assisted engineering system, two major failure modes threaten the team's cognitive sovereignty:
1. **Blind delegation of critical framing (*Rubber-Stamping*)**: humans let the AI draft the architecture intention or key structural assumptions of a step marked `human_authored_required: true`.
2. **Silent agent choice between two equivalent options**: when an Executor Agent identifies $\ge 2$ architecture or business-rule options that each carry legitimate trade-offs, an implicit choice buried inside a long artifact hides a structural decision.

`Story 3.4` addresses both risks via:
- Cryptographic (`SHA-256`) and functional (`>= 30` characters authored by `author_type="HUMAN"`, strict `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED` rejection of any agentic write, and Layer 1 Socratic refusal by the Assistant Agent) locking of Mandatory Human Anchor sections (`HumanLedAnchorCard`, `UX-DR3`, exclusive Violet `#6D28D9`).
- The `request_human_arbitration(options_matrix)` tool evaluating `tie_break_policy` (`PAUSE_AND_ESCALATE` with transactional `HumanArbitrationRequested` emission into `domain_events_outbox` and durable `DBOS.recv` wait, `ONTOLOGY_AXIOM_FIRST` via L1/L2 ontological tie-breaking, or `DEFER_AND_CONTINUE_WITH_ASSUMPTION` restricted to non-critical sub-workflows with an `[ASSUMPTION]` marker in `step_memlog_jsonb`), paired with the `ArbitrationTieBreakCard` component (`UX-DR6`, Amber `#D97706`).

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_query({query: "HumanLedAnchorCard arbitration tie_break_policy HumanArbitrationRequested", repo: "ORCIA"})`**:
  - Identified `HumanLedAnchorCard.tsx` (`packages/ui/src/primitives/HumanLedAnchorCard.tsx`), `TieBreakPolicy` (`packages/orcia-kernel/src/orcia_kernel/enums.py`), `HumanArbitrationRequestedEvent` (`packages/orcia-kernel/src/orcia_kernel/events.py`), `HumanAnchorRequiredError` / `InvalidTieBreakPolicyError` (`packages/orcia-core/src/orcia_core/orchestration/errors.py`), and `DurableOrchestrationEngine` (`packages/orcia-core/src/orcia_core/orchestration/engine.py`).
- **`gitnexus_impact({target: "DurableOrchestrationEngine", direction: "upstream", repo: "ORCIA"})`**:
  - `HIGH` risk (`13` direct callers at `d=1`, including `apps/api/src/orcia_api/dependencies.py`, `apps/api/src/orcia_api/routers/blackboard_and_engine.py`, `packages/orcia-core/src/orcia_core/assistant/service.py`).
  - Architectural decision: extract human anchor and arbitration business logic into a dedicated module `packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py` (`272` lines $< 300$ lines) composed inside `DurableOrchestrationEngine` without breaking the existing `execute_step` signature (backward-compatible optional `require_human_anchor: bool = False`).

### 1.3 Exploration & Key Figures
- **File sizes**:
  - `packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py`: `272` lines (below the `300`-line threshold).
  - `packages/ui/src/primitives/ArbitrationTieBreakCard.tsx`: `241` lines (below the `300`-line threshold).
  - `packages/ui/src/primitives/HumanLedAnchorCard.tsx`: `172` lines.
- **Design System CSS Isolation**:
  - The `packages/ui/src/__tests__/ui-isolation.test.ts` test ensures `--color-human-led-violet` (`#6D28D9`) appears only in `HumanLedAnchorCard.tsx` and `tokens.css`, while `ArbitrationTieBreakCard.tsx` exclusively uses `--color-arbitration-amber` (`#D97706`) and `--color-arbitration-bg`.

### 1.4 Refactoring Opportunities (`DRY`) & Technical Debt
- Direct reuse of `HumanArbitrationRequestedEvent` (`orcia_kernel.events`) and `OutboxEventBus` (`orcia_core.events.outbox`) delivered in `Story 3.2c`.
- Reuse of the `pause_step_for_human` / `resume_human_task` mechanism (`StepMemlogEntry` `DECISION` / `ASSUMPTION` and immutable `BlackboardSnapshotEntity` checkpoint) from `DurableOrchestrationEngine`.
- Zero residual technical debt created by this story.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Creation of `infra/migrations/versions/0015_story_3_4_human_anchors_and_arbitration.py` (`revision = "0015_story_3_4"`, `down_revision = "0014_story_3_2e"`):
  - `human_anchor_signatures` table (`id UUID PRIMARY KEY`, `run_id`, `workspace_id`, `step_key`, `section_key`, `author_user_id`, `author_type CHECK ('HUMAN')`, `signature_text`, `content_text CHECK (char_length(btrim(content_text)) >= 30)`, `content_sha256`, `char_length CHECK (>= 30)`, `signed_at`).
  - `human_arbitration_requests` table (`id UUID PRIMARY KEY`, `run_id`, `workspace_id`, `step_key`, `question_title`, `context_summary`, `tie_break_policy`, `status`, `options_matrix_jsonb`, `selected_option_key`, `custom_option_text`, `resolved_by_user_id`, `resolved_by_axiom_key`, `assumption_note`, `created_at`, `resolved_at`).

### 2.2 Hexagonal Core, Algorithms & Workers (`packages/orcia-core/`)
- Creation of [`human_anchors_and_arbitration.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py):
  - `validate_human_anchor_submission`: rejects `author_type != "HUMAN"`, `len(content_text.strip()) < 30`, or empty signature with `HumanAnchorRequiredError` (`ERR_HUMAN_ANCHOR_REQUIRED`).
  - `HumanAnchorAndArbitrationService.sign_human_anchor` & `enforce_step_anchor_if_required`: persists the SHA-256 signature, records a `[DECISION]` marker in `step_memlog_jsonb`, and unlocks step execution.
  - `HumanAnchorAndArbitrationService.request_human_arbitration`: supports all 3 policies: `PAUSE_AND_ESCALATE` (pauses the step in `WAITING_HUMAN_ARBITRATION` + emits `HumanArbitrationRequestedEvent` to `domain_events_outbox`), `ONTOLOGY_AXIOM_FIRST` (evaluates L1/L2 axioms and auto-resolves as `RESOLVED_BY_AXIOM` if only 1 option survives, otherwise escalates to human), and `DEFER_AND_CONTINUE_WITH_ASSUMPTION` (rejected on the critical path with `InvalidTieBreakPolicyError` `ERR_INVALID_TIE_BREAK_POLICY`, allowed on non-critical sub-workflows with an `[ASSUMPTION]` marker).
  - `HumanAnchorAndArbitrationService.resolve_human_arbitration`: records the `Option A` / `Option B` or custom `Option C` choice (`CUSTOM_OPTION_C`), immediately resumes the step via `engine.resume_human_task`, and creates an immutable `BlackboardSnapshotEntity` checkpoint.

### 2.3 Backend API Layer, FastAPI & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Addition of Pydantic v2 schemas in [`blackboard.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/blackboard.py): `HumanAnchorSignRequest`, `HumanAnchorSignatureSchema`, `HumanAnchorSignResponse`, `ArbitrationOptionSchema`, `ArbitrationRequestCreatePayload`, `ArbitrationResolvePayload`, `HumanArbitrationSchema`, `HumanArbitrationActionResponse`.
- Addition of routes in [`blackboard_and_engine.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/blackboard_and_engine.py):
  - `POST /api/v1/orchestration/runs/anchors/sign`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration/resolve`
- Regeneration of the OpenAPI 3.1 SDK (`openapi.json` and `packages/api-client/src/generated/`).

### 2.4 Design System (`@orcia/ui`), `i18n` (`fr`/`en`) & SPA Interface (`apps/web/`)
- Enrichment of [`HumanLedAnchorCard.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/HumanLedAnchorCard.tsx): real-time character counter (`>= 30`), submit button lock until threshold and signature are met, audit attributes `data-ai-generation-forbidden="true"` and `data-anchor-locked`.
- Creation of [`ArbitrationTieBreakCard.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/ArbitrationTieBreakCard.tsx): Amber `--color-arbitration-amber` (`#D97706`) card displaying the side-by-side comparison matrix (Pros, Cons, IT Impact, FinOps Impact), 1-click selection (`Option A` / `Option B`), and custom `Option C` form.
- Full `fr`/`en` `i18n` parity (`apps/web/src/i18n/types.ts`, `fr.ts`, `en.ts`) and integration into [`apps/web/src/features/cockpit/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/cockpit/index.tsx).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Developed and Modified Files

| File | Action | Lines | Role |
| :--- | :--- | :---: | :--- |
| `infra/migrations/versions/0015_story_3_4_human_anchors_and_arbitration.py` | Created | `124` | Alembic migration `0015_story_3_4` (`human_anchor_signatures`, `human_arbitration_requests`) |
| `packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py` | Created | `272` | Mandatory human anchor (`SHA-256`, `>= 30` chars) and arbitration (`tie_break_policy`) service |
| `packages/orcia-core/src/orcia_core/orchestration/engine.py` | Modified | `348` | Wiring of `HumanAnchorAndArbitrationService` and `enforce_step_anchor_if_required` guard |
| `apps/api/src/orcia_api/schemas/blackboard.py` | Modified | `258` | OpenAPI 3.1 schemas for anchor signatures and arbitration requests/resolutions |
| `apps/api/src/orcia_api/routers/blackboard_and_engine.py` | Modified | `308` | `/runs/anchors/sign`, `/arbitration`, and `/arbitration/resolve` endpoints |
| `packages/ui/src/primitives/HumanLedAnchorCard.tsx` | Modified | `172` | `< 30` chars lock, `data-ai-generation-forbidden="true"`, exclusive Violet `#6D28D9` |
| `packages/ui/src/primitives/ArbitrationTieBreakCard.tsx` | Created | `241` | Side-by-side arbitration card (1-click `Option A/B` + freeform `Option C`, Amber `#D97706`) |
| `packages/ui/src/__tests__/arbitration-and-anchor.test.tsx` | Created | `135` | Vitest/RTL unit tests for `HumanLedAnchorCard` and `ArbitrationTieBreakCard` |
| `tests/unit/test_story_3_4_human_anchors_and_arbitration.py` | Created | `364` | PostgreSQL 18 (`testcontainers`) + end-to-end API tests (`FR-4`, `FR-5`, `FR-29`, `AD-3`) |

### 3.2 5-Layer Test Validation (`AD-17`) & Quality
- **L1 (Static analysis & boundaries)**:
  - `.venv/bin/ruff check .`: `0` errors.
  - `.venv/bin/mypy --strict packages/orcia-kernel packages/orcia-core apps/api apps/worker`: `0` errors (`133` source files).
  - `.venv/bin/lint-imports`: `4 kept, 0 broken`.
  - `pnpm turbo run lint typecheck test`: `9/9` tasks successful (`@orcia/ui` `6/6` test files including `ui-isolation.test.ts` and `arbitration-and-anchor.test.tsx`, `@orcia/web` `9/9` tests, `@orcia/api-client` `7/7` tests).
- **L2 & L3 (Unit Tests, PostgreSQL 18 `testcontainers` Integration & OpenAPI Contracts)**:
  - `.venv/bin/pytest tests/unit/test_story_3_4_human_anchors_and_arbitration.py -q`: `4 passed` (including `0015_story_3_4` migration upgrade/downgrade/upgrade on `pgvector/pgvector:pg18`).
  - Overall `orcia-kernel` + `orcia-core` coverage $\ge 90\%$.
- **GitNexus (`gitnexus_detect_changes`)**:
  - Index refreshed (`7,417 nodes | 12,875 edges | 142 clusters | 552 flows`), `13` modified files, `4` added files, `0` cross-domain cycles.

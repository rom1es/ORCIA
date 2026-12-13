# Tech Lead Implementation Report — Story 4.3: Adaptive Human Gates, 4-Block Review Briefing (`review-briefing-grid`), Chunk-Based Validation (`chunk-validation-card`) & Anti-Rubber-Stamping Guard (`< 15 s`)

- **Story Key**: `4-3-gates-humaines-adaptatives-briefing-de-revue-4-blocs-review`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunk-Based Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **Date**: `2026-10-30`
- **Author**: Tech Lead / Senior Dev (`Amelia`, `Sally` & `Sophie`)
- **Status**: `done`
- **Architecture & UX References**: `FR-6`, `FR-19`, `AD-11`, `AD-19`, `UX-DR4`, `UX-DR5`, `UX-DR10`, `SM-C1`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business & Technical Context and Problem Statement
After executing the Deterministic Gate (`Stories 4.1 / 4.1a`) and the 5-lens Agentic Gate (`Story 4.2`), the artifact reaches the **Adaptive Human Gate (`AD-11`, `FR-6`, `FR-19`)**. Two opposite pitfalls threaten human governance of AI-assisted workflows:
1. **Approval fatigue from excessive prompting**: systematically submitting every trivial, compliant step to full human validation slows down the flow and trivializes the act of reviewing.
2. **Rubber-Stamping (`SM-C1`)**: faced with a long artifact ($> 1,000$ or $> 1,500$ words), a rushed reviewer clicks "Approve" within seconds without reading the AI's retained hypotheses or inspecting each critical section.

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_impact({target: "DeterministicGateService", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`4` direct importers: `bootstrap/engine.py`, `gates/__init__.py`, `orchestration/step_executors.py`, `apps/api/src/orcia_api/routers/gates.py`).
- **`gitnexus_impact({target: "AgenticGateService", direction: "upstream", repo: "ORCIA"})`**:
  - Risk `LOW` (`2` direct importers: `gates/__init__.py`, `gates/deterministic.py`).

### 1.3 Exploration & Key Figures
- **Database**: the `gate_evaluations` table (`0017_story_4_1`) already includes the `briefing_4blocks_jsonb`, `review_duration_ms`, and `fast_approval_warning` columns. Alembic revision `0018_story_4_3_chunk_approvals.py` adds the `chunk_approvals` table (`UUIDv7` PK) linked to `gate_evaluations(id) ON DELETE CASCADE` and `human_anchor_signatures(id) ON DELETE SET NULL`.
- **Volume Control (`< 300-400` lines)**:
  - Creation of `apps/api/src/orcia_api/routers/human_gates.py` (`199` lines) and `apps/api/src/orcia_api/schemas/human_gates.py` (`121` lines) so as not to bloat `routers/gates.py` (`391` lines).
  - On the `@orcia/ui` side (`packages/ui/src/primitives/`), creation of `CognitiveReviewBriefingGrid.tsx` (`226` lines, `UX-DR4`) and `ChunkValidationCard.tsx` (`365` lines, `UX-DR5` + `UX-DR10`).

### 1.4 Factorization Opportunities (`DRY`) & Technical Debt
- Reuse of `GateEvaluated.create(...)` (`orcia_kernel.events`) and `OutboxRelayPort` to publish the `GateEvaluated` event (`gate_type="HUMAN"`) to `domain_events_outbox`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migration (`infra/migrations/versions/0018_story_4_3_chunk_approvals.py`)
- Creation of the `chunk_approvals` table in raw SQL (`op.execute(sa.text(...))`) with `id UUID PRIMARY KEY`, `gate_evaluation_id UUID NOT NULL REFERENCES gate_evaluations(id) ON DELETE CASCADE`, `workspace_id UUID NOT NULL`, `run_id UUID NOT NULL`, `step_execution_id UUID NOT NULL`, `chunk_key VARCHAR(128) NOT NULL`, `section_title VARCHAR(255) NOT NULL`, `section_index INTEGER NOT NULL`, `content_markdown TEXT NOT NULL`, `word_count INTEGER NOT NULL`, `human_authored_required BOOLEAN NOT NULL DEFAULT FALSE`, `status VARCHAR(32) NOT NULL CHECK (status IN ('PENDING', 'APPROVED', 'CO_EDITED', 'CHALLENGED'))`, `reviewer_user_id VARCHAR(128) NULL`, `human_anchor_signature_id UUID NULL REFERENCES human_anchor_signatures(id) ON DELETE SET NULL`, `challenge_reason TEXT NULL`, `reviewed_at TIMESTAMPTZ NULL`, and constraint `UNIQUE (gate_evaluation_id, chunk_key)`.

### 2.2 Hexagonal Core: `AdaptiveHumanGateService` (`packages/orcia-core/src/orcia_core/gates/human.py`)
- Evaluation of the 3 policies (`mandatory_full`, `risk_or_exception_based`, deterministic `20%` `sampling` via SHA-256 hash).
- Automatic or structured splitting of the artifact into `ChunkApprovalRecord`s and handling of the 3 per-section actions (`APPROVE`, `CO_EDIT` with `SHA-256` signature, `CHALLENGE`).
- Final approval verification:
  - Blocking (`UnapprovedChunksRemainingError` -> `HTTP 422 ERR_UNAPPROVED_CHUNKS_REMAINING`) as long as any required section is `PENDING` or `CHALLENGED` or Block 4 (`hypotheses_retained`) of the briefing has not been inspected.
  - Anti-Rubber-Stamping Guard (`RubberStampingGuardTriggeredError` -> `HTTP 422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED`) if `total_word_count > 1000` and `review_duration_ms < 15000` without `explicit_hypotheses_confirmation=True`, setting `fast_approval_warning = True` upon confirmation.

### 2.3 FastAPI Backend Layer & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Endpoints in `apps/api/src/orcia_api/routers/human_gates.py`:
  - `POST /api/v1/gates/human/evaluate`: initializes or auto-validates a Human Gate according to its policy (`mandatory_full`, `risk_or_exception_based`, `sampling`).
  - `POST /api/v1/gates/human/{gate_evaluation_id}/inspect-hypotheses`: marks Block 4 (*Retained Hypotheses*) as inspected.
  - `POST /api/v1/gates/human/{gate_evaluation_id}/chunks/{chunk_key}/decide`: validates (`APPROVE`), co-edits (`CO_EDIT`), or challenges (`CHALLENGE`) a section.
  - `POST /api/v1/gates/human/{gate_evaluation_id}/finalize`: submits final Human Gate approval with chunk verification, Block 4 inspection, and `< 15 s` guard.

### 2.4 `@orcia/ui` Design System, `i18n` (`fr`/`en`) & `features/gates` Module (`packages/ui/`, `apps/web/`)
- Creation of `packages/ui/src/primitives/CognitiveReviewBriefingGrid.tsx` (`UX-DR4`: $2 \times 2$ grid with amber `--color-arbitration-amber` border on Block 4 *Retained Hypotheses* until inspected).
- Creation of `packages/ui/src/primitives/ChunkValidationCard.tsx` (`UX-DR5` + `UX-DR10`: chunk validation cards navigable via `Alt + ↑ / ↓`, 3 actions per section, no 1-click "Approve All" button while sections remain `PENDING`, and `AntiRubberStampingGuardModal` if `< 15 s` on $> 1,000$ words).
- Enrichment of `apps/web/src/i18n/locales/{fr,en}.ts` and integration into `apps/web/src/features/gates/index.tsx`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Lines | Role |
| :--- | :--- | :---: | :--- |
| `infra/migrations/versions/0018_story_4_3_chunk_approvals.py` | Created | `77` | Alembic migration (`chunk_approvals` UUIDv7 PK, indexes & `UNIQUE (gate_evaluation_id, chunk_key)`). |
| `packages/orcia-core/src/orcia_core/gates/human.py` | Created | `428` | `AdaptiveHumanGateService` (3 policies, chunking, `APPROVE`/`CO_EDIT`/`CHALLENGE`, `< 15 s` guard). |
| `packages/orcia-core/src/orcia_core/gates/errors.py` | Modified | `116` | `UnapprovedChunksRemainingError`, `RubberStampingGuardTriggeredError`, `HumanGateNotFoundError` errors. |
| `apps/api/src/orcia_api/schemas/human_gates.py` | Created | `121` | Pydantic v2 HTTP schemas for Human Gates. |
| `apps/api/src/orcia_api/routers/human_gates.py` | Created | `199` | REST endpoints `/api/v1/gates/human/*` + `READ_ONLY_OBSERVER` guard. |
| `packages/ui/src/primitives/CognitiveReviewBriefingGrid.tsx` | Created | `226` | $2 \times 2$ `review-briefing-grid` (`UX-DR4`) with amber border on Block 4. |
| `packages/ui/src/primitives/ChunkValidationCard.tsx` | Created | `365` | `chunk-validation-card` cards (`UX-DR5`), `Alt + ↑/↓` navigation, and `< 15 s` modal (`UX-DR10`). |
| `packages/ui/src/__tests__/human-gates.test.tsx` | Created | `141` | Vitest tests for Block 4 amber border, keyboard navigation, and `< 15 s` modal. |
| `tests/unit/test_story_4_3_adaptive_human_gates.py` | Created | `257` | Unit tests, API contract, and verification of Alembic revision `0018`. |

### 3.2 Metrics & Test Coverage (`AD-17`)
- **Python unit tests (`pytest`)**: `100 passed` in `38.27 s`, global coverage **`91.37%`** (`>= 90%` required).
- **Static quality & boundaries (`AD-19`)**:
  - `ruff check .` & `ruff format --check .`: `0` errors.
  - `mypy --strict`: `0` errors (`154` files).
  - `lint-imports`: **`5 contracts kept, 0 broken`**.
- **TypeScript tests & OpenAPI 3.1 SDK (`0-diff`)**: `pnpm turbo run lint typecheck test` (`9/9` tasks green, `18` `@orcia/ui` tests + `9` `@orcia/web` tests).

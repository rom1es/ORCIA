# Implementation Specification — Story 3.4: Mandatory Human Anchors (`human-led-anchor-card`), Systematic Human Arbitration (`arbitration-tiebreak-card`) & Tie-Break Policy (`tie_break_policy`)

- **Story Key**: `3-4-ancrages-humains-obligatoires-human-led-anchor-card-arbitrag`
- **Epic**: `Epic 3` — Durable Orchestration, Immutable *Blackboard*, Assistant Agent & Human-AI Co-Execution
- **Status**: `done`
- **References**: `FR-4`, `FR-5`, `FR-29`, `AD-3`, `AD-15`, `AD-18`, `AD-19`, `UX-DR3`, `UX-DR6`

---

## 1. Objective & Scope

Structurally and visually enforce:
1. **Mandatory Human Anchors (`human-led-anchor-card`, `FR-4`, `UX-DR3`)**:
   - Any section or step marked `human_authored_required: true` blocks progression (`ERR_HUMAN_ANCHOR_REQUIRED`, HTTP `422`) until an authenticated human operator (`author_type="HUMAN"`) has authored and signed at least `30` characters (`content_sha256`).
   - Any write attempt by an agentic identity (`author_type="AGENT"`) is rejected with `HTTP 422 ERR_HUMAN_ANCHOR_REQUIRED`.
   - The `@orcia/ui` `HumanLedAnchorCard` component renders the exclusive Violet border `--color-human-led-violet` (`#6D28D9`), no AI pre-fill button (`data-ai-generation-forbidden="true"`), and locks the save button below `30` characters.
   - Any "Fill it in for me" request sent to the Assistant Agent triggers Layer 1 constitutional refusal (`HUMAN_ANCHOR_WRITE_REFUSAL`) accompanied by 3 Socratic questions tailored to the Human Profile.
2. **Systematic Human Arbitration & Tie-Break Policy (`arbitration-tiebreak-card`, `FR-5`, `FR-29`, `AD-3`, `AD-18`, `UX-DR6`)**:
   - `request_human_arbitration(options_matrix)` tool evaluating `tie_break_policy`:
     - `PAUSE_AND_ESCALATE`: pauses the step (`WAITING_HUMAN_ARBITRATION`, `DBOS.recv`) and publishes `HumanArbitrationRequested` to `domain_events_outbox`.
     - `ONTOLOGY_AXIOM_FIRST`: automatically resolves if a `1_ENTERPRISE` or `2_BU` ontology axiom eliminates all options except one (`RESOLVED_BY_AXIOM`), otherwise falls back to `PAUSE_AND_ESCALATE`.
     - `DEFER_AND_CONTINUE_WITH_ASSUMPTION`: only allowed on non-critical sub-workflows (`is_critical_path=False`, otherwise `HTTP 422 ERR_INVALID_TIE_BREAK_POLICY`), selects the recommended option, logs `[ASSUMPTION]` in `step_memlog_jsonb`, and continues execution.
   - `@orcia/ui` `ArbitrationTieBreakCard` component (`--color-arbitration-amber` `#D97706`) enabling 1-click selection (`Option A` / `Option B`) or entry of a custom `Option C` and immediately unblocking the engine (`DBOS.send` / `resume_human_task`).

---

## 2. Architecture & Delivered Components

- **Alembic Migration `0015_story_3_4`** (`infra/migrations/versions/0015_story_3_4_human_anchors_and_arbitration.py`): `human_anchor_signatures` (`CHECK (char_length(btrim(content_text)) >= 30)`) and `human_arbitration_requests` tables.
- **Domain `packages/orcia-core/src/orcia_core/orchestration/human_anchors_and_arbitration.py`**: `HumanAnchorAndArbitrationService`, `validate_human_anchor_submission`, `HumanAnchorSignatureEntity`, `HumanArbitrationRequestEntity`, `ArbitrationOptionItem`.
- **REST API `apps/api/src/orcia_api/routers/blackboard_and_engine.py`**:
  - `POST /api/v1/orchestration/runs/anchors/sign`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/arbitration/resolve`
- **Design System `@orcia/ui` & Cockpit `apps/web`**: `HumanLedAnchorCard.tsx`, `ArbitrationTieBreakCard.tsx`, `fr.ts`/`en.ts` dictionaries, integration in `apps/web/src/features/cockpit/index.tsx`.

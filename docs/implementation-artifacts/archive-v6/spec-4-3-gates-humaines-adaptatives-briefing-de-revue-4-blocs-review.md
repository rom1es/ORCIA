# Implementation Specification — Story 4.3: Adaptive Human Gates, 4-Block Review Briefing (`review-briefing-grid`), Chunked Validation (`chunk-validation-card`) & Anti-Rubber-Stamping Guard (`< 15 s`)

- **Story Key**: `4-3-gates-humaines-adaptatives-briefing-de-revue-4-blocs-review`
- **Status**: `done`
- **Epic**: `Epic 4` — Tri-Modal Gate Pipeline, Chunked Cognitive Validation & Execution Ecosystem (Jira Actions, Sandbox & IDE MCP)
- **References**: `FR-6`, `FR-19`, `AD-11`, `AD-19`, `UX-DR4`, `UX-DR5`, `UX-DR10`, `SM-C1`

## 1. Objectives & Scope
1. **Alembic Migration `0018_story_4_3_chunk_approvals.py` (`AD-11`, `FR-6`)**:
   - Create the `chunk_approvals` table (`UUIDv7` PK) storing per-artifact section (`chunk_key`, `section_title`, `word_count`, `human_authored_required`, `status` in `PENDING | APPROVED | CO_EDITED | CHALLENGED`, `reviewer_user_id`, `human_anchor_signature_id`, `challenge_id`, `notes`, `reviewed_at`) with constraint `UNIQUE (gate_evaluation_id, chunk_key)`.
2. **Adaptive Human Gate Policies (`FR-19`, `AD-11`)**:
   - Support the 3 policies:
     - `mandatory_full`: systematically requires full chunked human review.
     - `risk_or_exception_based`: auto-passes (`PASS`, `auto_passed=True`) **if and only if** `deterministic_status == "PASS"` **AND** `agentic_score >= 0.85` **AND** `ontology_conflicts == 0` **AND** `stale_warnings == 0` **AND** no section carries `human_authored_required: true`. Otherwise transitions to `PENDING_HUMAN_REVIEW`.
     - `sampling`: requires human intervention in `20%` of cases (deterministic sampling via SHA-256 hash of `run_id:step_execution_id`, or forced review if `risk_or_exception_based` thresholds are not met).
3. **Chunked Validation (`chunk-validation-card`, `UX-DR5`, `FR-6`)**:
   - Split any artifact submitted to a Human Gate (or $> 1,500$ words / $> 3$ sections) into atomic sections (`chunks`).
   - Support 3 actions per section:
     - `APPROVE` (*Approve section*),
     - `CO_EDIT` (*Co-edit* recording a signature in `human_anchor_signatures`),
     - `CHALLENGE` (*Challenge / Upstream rewind* suspending the Gate and triggering an upstream challenge).
   - Forbid any global approval (`HTTP 422 ERR_UNAPPROVED_CHUNKS_REMAINING`) until all mandatory sections are in `APPROVED` or `CO_EDITED` status (no "Approve All in 1 Click" button).
4. **4-Block Review Briefing (`review-briefing-grid`, `UX-DR4`) & Anti-Rubber-Stamping Guard (`< 15 s`, `UX-DR10`, `AD-11`)**:
   - Display at the top the $2 \times 2$ grid (`1. Executive Summary`, `2. Key Elements & Transverse Check`, `3. Decisions Made`, `4. Adopted Assumptions` framed in amber `--color-arbitration-amber` until inspected).
   - If the reviewer submits a final approval on an artifact $> 1,000$ words with `review_duration_ms < 15000`:
     - Reject direct approval with `HTTP 422 ERR_RUBBER_STAMPING_GUARD_TRIGGERED` until `confirm_hypotheses_explicitly` is provided,
     - Record `fast_approval_warning: true` in `gate_evaluations` when the user explicitly confirms assumptions via the `AntiRubberStampingGuardModal` (`UX-DR10`).

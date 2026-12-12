# Tech Lead Implementation Report — Story 3.5: Inter-Step Upstream Challenge with Impact Simulation (*What-If*) & Targeted Replay from Step $N$ (Including Intra-Sub-Workflow Replay)

- **Story Key**: `3-5-challenge-amont-inter-steps-avec-simulation-d-impact-what-if`
- **Epic**: `Epic 3` — Durable Orchestration, Immutable *Blackboard*, Assistant Agent & Human-AI Co-Execution
- **Date**: `2026-10-28`
- **Author**: Tech Lead / Senior Dev (`Amelia` & `Winston`)
- **Status**: `done`
- **Architecture & UX References**: `FR-7`, `FR-16`, `FR-30`, `AD-2`, `AD-7`, `AD-18`, `AD-19`, `UX-DR7`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business / Technical Context & Problem Statement
When an Architect (`Antoine` at Step 2) or Tech Lead (`Yanis` at Step 3) detects an inconsistency in a validated upstream artifact (e.g., a `PRD` business rule at Step 1 incompatible with the partner API or carrying a `[STALE_WARNING]` alert), two pitfalls must be avoided:
1. Locally modifying the downstream artifact and creating a silent divergence from the upstream `PRD`.
2. Re-running the entire Workflow Run from step 1, wasting tokens and human validations on unaffected upstream steps.

`Story 3.5` solves both problems:
- **Upstream Challenge with *What-If* Impact Simulation (`FR-7`, `AD-7`, `UX-DR7`)**: traverses the `input_uris` (`orcia://runs/{run_id}/steps/{step_key}/artifacts/main` / `steps.{step_key}.output.*`) and `ontology_relations` dependency graph to enumerate the exact invalidated downstream *Steps*, artifact sections, and ontology axioms, translates the technical challenge into the upstream profile's vocabulary (`PM_BUSINESS` via `ProfileSemanticTranslator`), and publishes a transactional notification to `domain_events_outbox`.
- **Targeted Replay from Step $N$ & Intra-Sub-Workflow Replay (`FR-16`, `FR-30`, `AD-2`, `AD-18`)**: forks the immutable `blackboard_snapshots` tree from the validated snapshot of step $N-1$ (`0` re-executions and `0` tokens consumed across $1..N-1$), marks old snapshots $\ge N$ as `SUPERSEDED`, creates a new `ACTIVE` branch while preserving `run-lock.json` (`SHA-256`), and supports targeted Replay of a step $k$ inside a child sub-workflow (`SUB_WORKFLOW`) without recomputing parent upstream steps or child steps $1..k-1$.

### 1.2 GitNexus Impact Analysis (Pre-Coding)
- **`gitnexus_context({name: "ImpactSimulatorService", repo: "ORCIA"})` & `gitnexus_impact({target: "ImpactSimulatorService", direction: "upstream", repo: "ORCIA"})`**:
  - `LOW` risk (`1` direct import in `ontology/__init__.py`, `6` transitive dependents).
- **`gitnexus_context({name: "ProfileSemanticTranslator", repo: "ORCIA"})`**:
  - Used in `ontology/resolver.py` and `ontology/impact_and_promotion.py` to translate a technical concept according to the 6 Human Profile archetypes.
- **Size control & Step 0 (Pre-Story Refactoring)**:
  - Creation of a dedicated module `packages/orcia-core/src/orcia_core/orchestration/challenge_and_replay.py` (`289` lines) and a dedicated router `apps/api/src/orcia_api/routers/challenge_and_replay.py` (`144` lines) to strictly stay below the `< 400` lines per file limit.

### 1.3 Exploration & Key Figures
- **Append-Only Invariants (`AD-2`, `NFR-SEC-3`)**:
  - No existing row in `blackboard_snapshots` can be updated or deleted (enforced by the PostgreSQL trigger `trg_blackboard_snapshots_append_only` and verified by `hypothesis` + `testcontainers` PG18 tests).

### 1.4 Refactoring Opportunities (`DRY`) & Technical Debt
- Reuse of `ProfileSemanticTranslator` (`orcia_core.ontology`) for cross-profile translation (`PM_BUSINESS`, `ARCHITECT`, `TECH_LEAD`, `DEVELOPER`, `SECOPS`, `EXECUTIVE`).
- Reuse of `HumanArbitrationRequestedEvent` (`orcia_kernel.events`) for asynchronous Outbox notification of the upstream artifact owner.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/`)
- Creation of [`0016_story_3_5_upstream_challenges.py`](file:///home/romain/Documents/Projects/ORCIA/infra/migrations/versions/0016_story_3_5_upstream_challenges.py) (`revision = "0016_story_3_5"`, `down_revision = "0015_story_3_4"`) creating the `upstream_challenges` table with `CHECK` constraints and index `ix_upstream_challenges_run_target`.

### 2.2 Hexagonal Core, Algorithms & Workers (`packages/orcia-core/`)
- Creation of [`challenge_and_replay.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/challenge_and_replay.py):
  - `UpstreamChallengeImpactPreview`, `UpstreamChallengeEntity`, `StepReplayResult`.
  - `UpstreamChallengeAndReplayService.preview_upstream_challenge`: DAG traversal of `input_uris` and ontological relations, computation of invalidated steps/sections/axioms and preserved upstream steps, and semantic translation for the upstream profile (`PM_BUSINESS`, `ARCHITECT`, `TECH_LEAD`, `DEVELOPER`, `SECOPS`, `EXECUTIVE`).
  - `UpstreamChallengeAndReplayService.submit_upstream_challenge`: records the challenge, optionally updates the upstream draft (`v1.1`), and publishes the notification event to `domain_events_outbox`.
  - `UpstreamChallengeAndReplayService.replay_from_step`: supports Replay from Step $N$ as well as intra-sub-workflow Replay (`sub_workflow_step_key`), marks snapshots $\ge N$ as `SUPERSEDED` (append-only), reuses snapshots $1..N-1$ (`0` re-executions, `0` tokens consumed), and verifies `run-lock.json` `SHA-256` integrity.

### 2.3 Backend API Layer, FastAPI & OpenAPI Contracts (`apps/api/`, `packages/api-client/`)
- Addition of schemas in [`apps/api/src/orcia_api/schemas/challenge_and_replay.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/schemas/challenge_and_replay.py) and routes in [`apps/api/src/orcia_api/routers/challenge_and_replay.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/challenge_and_replay.py):
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/challenge/preview`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/challenge`
  - `POST /api/v1/orchestration/runs/{run_id}/steps/{step_key}/replay` (and alias `/api/v1/runs/{run_id}/steps/{step_key}/replay`).
- Zero-diff regeneration of the OpenAPI 3.1 SDK.

### 2.4 Design System (`@orcia/ui`), `i18n` (`fr`/`en`) & SPA Interface (`apps/web/`)
- Creation of [`UpstreamChallengeRewindModal.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx) (`UX-DR7`): modal with *What-If* impact preview (invalidated steps, artifact sections, ontology axioms, upstream steps preserved at `0` tokens), translation for the upstream profile, challenge submission, and *Step N Replay* trigger.
- `fr`/`en` `i18n` parity and integration into [`apps/web/src/features/cockpit/index.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/features/cockpit/index.tsx).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Summary Table of Created / Modified Files

| File | Action | Lines | Role |
| :--- | :--- | :---: | :--- |
| `infra/migrations/versions/0016_story_3_5_upstream_challenges.py` | Created | `88` | Alembic migration `0016_story_3_5` (`upstream_challenges` + index). |
| `packages/orcia-core/src/orcia_core/orchestration/challenge_and_replay.py` | Created | `289` | `UpstreamChallengeAndReplayService` (What-If preview, upstream challenge, Step $N$ & intra-sub-workflow Replay). |
| `packages/orcia-core/src/orcia_core/blackboard/store.py` | Modified | `164` | Support for effective `SUPERSEDED` status (append-only without mutating existing snapshots) and branch re-execution on Replay. |
| `apps/api/src/orcia_api/schemas/challenge_and_replay.py` | Created | `95` | OpenAPI 3.1 HTTP schemas for upstream challenge and targeted replay. |
| `apps/api/src/orcia_api/routers/challenge_and_replay.py` | Created | `144` | REST endpoints `/challenge/preview`, `/challenge`, and `/replay` with `RunAccessGuard`. |
| `packages/ui/src/primitives/UpstreamChallengeRewindModal.tsx` | Created | `222` | `@orcia/ui` Design System component `UX-DR7` (`role="dialog"`, `aria-modal="true"`, `Escape` close). |
| `packages/ui/src/__tests__/upstream-challenge-modal.test.tsx` | Created | `61` | Vitest / Testing Library tests for `UpstreamChallengeRewindModal`. |
| `tests/unit/test_story_3_5_challenge_and_replay.py` | Created | `289` | Story 3.5 test suite (PG18 migration `0016`, What-If, Step $N$ & intra-sub-workflow Replay, `hypothesis` append-only). |

### 3.2 Metrics, Coverage & 5-Layer Validation (`AD-17`)
- **Python unit coverage (`packages/orcia-kernel` + `packages/orcia-core`)**: **`91.91 %`** (`>= 90 %` required).
- **Layer 1 (Static & Contracts)**:
  - `ruff check .` & `ruff format --check .`: `0` errors.
  - `mypy --strict`: `Success: no issues found in 136 source files`.
  - `lint-imports`: `4 kept, 0 broken`.
  - `pnpm turbo run lint typecheck test`: `9/9 successful`.
  - `lint_spine.py`: `0 findings`.
- **Layer 2 (Unit & Property-Based `hypothesis`)**: `5 passed` in `test_story_3_5_challenge_and_replay.py` (including the `hypothesis` proof of immutability for `1..N-1` snapshots and `0` upstream tokens consumed).
- **Layer 3 (Real Container Integration)**: Alembic migration `0001 -> 0016 -> 0015 -> 0016` validated on real `pgvector/pgvector:pg18` container.
- **Layer 4 (`@orcia/ui` & `apps/web` Components)**: `7/7` Vitest files green in `@orcia/ui` and `9/9` in `@orcia/web`.
- **Post-implementation GitNexus analysis**: index refreshed and `gitnexus_detect_changes()` executed before commit.

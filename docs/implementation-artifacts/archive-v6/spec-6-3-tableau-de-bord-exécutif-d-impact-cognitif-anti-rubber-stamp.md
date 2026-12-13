---
story_key: "6-3-tableau-de-bord-exécutif-d-impact-cognitif-anti-rubber-stamp" # <!-- markdown-english-ignore -->
status: "ready-for-dev"
epic: "epic-6"
title: "Story 6.3: Executive Dashboard for Cognitive Impact, Anti-Rubber-Stamping & Human Reversibility Index"
date: "2026-11-16"
authors:
  - "Winston (bmad-agent-architect 🏗️)"
  - "Sally (bmad-agent-ux-designer 🎨)"
capabilities:
  - "CAP-200"
---

# Implementation Specification — Story 6.3: Executive Dashboard for Cognitive Impact, Anti-Rubber-Stamping & Human Reversibility Index

- **Story Key**: `6-3-tableau-de-bord-exécutif-d-impact-cognitif-anti-rubber-stamp`
- **Epic**: Epic 6 — Executive Governance, Immutable Auditable Provenance, Consolidated FinOps & Human Reversibility
- **Linked Capability**: `CAP-200` (FinOps & cognitive mastery governance dashboard)
- **Architectural References**: `FR-27`, `AD-17`, `AD-19`, `AD-20`, `SM-C1`, `SM-C2`, `SM-C3`, `UX-DR2`, `UX-DR5`

---

## 1. Intent & Boundaries

### 1.1 Problem & Approach
Massive adoption of generative capabilities and autonomous orchestration risks degrading experts' intellectual posture by relegating them to passive approvers signing off deliverables without deep critical reading (*Rubber-Stamping*), while fostering insidious architectural drift (*Pattern Drift*).
This story implements:
1. Direct pure-SQL aggregation (in `orcia_core/audit_finops/_internal/sql_cognitive_impact.py`) of the 3 cognitive impact and human mastery counter-metrics (`FR-27`):
   - **Active Expert Framing Ratio (*Human-Led Think*, `SM-C2`)**: target $\ge 40\%$.
   - **Expedited Approval / Rubber-Stamping Rate (`SM-C1`)**: tolerated threshold $< 5\%$.
   - **Architecture Drift & Reversibility Index (`SM-C3`)**: absolute target $0\%$.
2. An actionable adjustment recommendation engine detecting workflows with $> 98\%$ fast approvals without modification/comment over 30 days, proposing either relaxing the Gate to a `sampling` (20%) or `risk_based` policy, or strengthening upstream human anchors.
3. The `@orcia/ui` `FinopsHumanMasteryTab.tsx` tab integrated into `/finops` with **strictly jargon-free** copy in translation files (`fr.ts`, `en.ts`) and JSX labels (validated by `i18n-and-shell.test.tsx`).
4. Strict compliance with the `AD-19` boundary: **zero imports of `orcia_core.gates`** in `orcia_core.audit_finops` (`gate_evaluations`, `human_anchor_signatures`, and `human_arbitration_requests` tables are queried directly via SQL).

### 1.2 Boundaries & Constraints
- **Always (`Always`)**:
  - Respect `AD-19` modular isolation: `audit_finops` (Layer 2) must **never** import peer module `orcia_core.gates` (Layer 2); all cross-queries are executed via async SQL queries.
  - Compute metrics over configurable rolling time windows (`7D`, `30D`, `90D`) supporting hierarchical filters (`GLOBAL`, `BU`, `TEAM`, `WORKSPACE`).
  - Use clear, accessible terminology in the UI: "Human Mastery & Quality", "Active Intention Framing", "Expedited Approval", "Review Time Too Short", "Architectural Compliance Deviation".
  - Protect applying recommendations via `enforce_scope_mutation_guard` (`HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`).
  - Cover calculations and alerts with `$0` deterministic evaluations (`tests/evals/test_story_6_3_cognitive_governance_evals.py`).
- **Never (`Never`)**:
  - Never introduce raw English jargon or internal terms in user-facing copy (strict prohibition of `Rubber-Stamping`, `Pattern Drift`, `< 15 s` in `fr.ts`/`en.ts`/JSX per `i18n-and-shell.test.tsx`).
  - Never automatically modify a workflow's validation policy without explicit signed consent from an owner (`Marc UJ-5` or `Claire UJ-8`).
  - Never inject circular dependency logic between domains in the FastAPI backend.

### 1.3 I/O & Edge-Case Matrix

| Context / Indicator | Observed Measure | Business Outcome | UI Status / Alert |
| :--- | :--- | :--- | :--- |
| Active intention framing | Ratio $\ge 40\%$ | Healthy balance between upstream framing and review | Green badge "Balanced" |
| Drift toward passive review | Ratio $< 40\%$ | Too much time spent fixing instead of framing | Amber alert "Intention Imbalance" |
| Heavy artifact approval | Review $< 15$ s on $> 1000$ words | `fast_approval_warning` flag activated | Counted in expedited approval rate |
| Expedited approval rate | Rate $\ge 5\%$ across scope | High risk of blind approvals | Red alert for the team lead |
| Deviation from spine standards | Deviation not covered by waiver | Architectural non-compliance detected | Red alert "Architectural Deviation" |
| Ultra-stable workflow | $> 98\%$ fast approval, 0 edits over 30d | Recommendation: switch to 20% `sampling` | Action card with "Apply" button |
| Observer mode | Click on "Apply Recommendation" | Formal rejection with RFC 9457 envelope | `403 Forbidden` (`ERR_OBSERVER_MODE_READ_ONLY`) |

---

## 2. Acceptance Criteria (Given / When / Then)

### Criterion 1: Calculation of the 3 Human Mastery Counter-Metrics (`FR-27`)
- **Given** data recorded in `human_anchor_signatures`, `human_arbitration_requests`, `gate_evaluations`, and `audit_ledger`,
- **When** the user views the Human Mastery & Quality tab on the `/finops` screen,
- **Then** the system computes and displays over the selected window:
  1. The **Active Intention Framing Ratio** ($\frac{\text{Anchor time} + \text{arbitrations} + \text{challenges}}{\text{Total human time}}$), with an amber alert whenever it drops below $40\%$;
  2. The **Expedited Approval Rate** (share of approvals with `fast_approval_warning: true` or without viewing the review briefing), with a red alert whenever it reaches or exceeds $5\%$;
  3. The **Architecture Drift & Compliance Index** (deviations observed against Architecture Spine rules excluding formal waivers), with a $0\%$ target.

### Criterion 2: Actionable Gate Adjustment Recommendation Engine
- **Given** a workflow showing $> 98\%$ Gate pass rate over 30 days, with median time below the minimum threshold and `0` edits or comments,
- **When** the cognitive impact engine evaluates this workflow,
- **Then** it emits an actionable recommendation proposing:
  - either relaxing the Gate to a `sampling` (20%) or `risk_based` policy to prevent reviewer fatigue (*Gate Fatigue*),
  - or strengthening mandatory upstream human anchors.

### Criterion 3: Strict `import-linter` Hexagonal Isolation (`AD-19`)
- **Given** the `packages/orcia-core/src/orcia_core/audit_finops/` package,
- **When** `.venv/bin/lint-imports` is executed,
- **Then** no direct import of `orcia_core.gates` is detected in `audit_finops`,
- **And** Layer 2 orthogonality `Contract 2` passes with `0` violations.

### Criterion 4: `@orcia/ui` User Interface & Jargon-Free Vocabulary
- **Given** the `FinopsHumanMasteryTab.tsx` component mounted in the `/finops` screen,
- **When** the interface is rendered in French or English,
- **Then** all labels use polished French and English, free of internal jargon or raw anglicisms,
- **And** the automated test `apps/web/src/__tests__/i18n-and-shell.test.tsx` validates total absence of prohibited terms in the DOM.

### Criterion 5: Secure Recommendation Application & Test Pyramid
- **Given** an adjustment recommendation displayed in the UI,
- **When** a contributor or owner clicks "Apply Adjustment",
- **Then** endpoint `POST /api/v1/finops/gates/policy-recommendation/{id}/apply` updates the workflow's Gate policy under `enforce_scope_mutation_guard`,
- **And** an auditor in `READ_ONLY_OBSERVER` mode receives `HTTP 403 ERR_OBSERVER_MODE_READ_ONLY`.

---

## 3. Code Map

```
ORCIA/
├── packages/
│   ├── orcia-core/src/orcia_core/
│   │   └── audit_finops/
│   │       ├── cognitive_impact_service.py              [CREATE - 3 metrics & recommendations calculation engine]
│   │       └── _internal/
│   │           └── sql_cognitive_impact.py              [CREATE - Async SQL aggregation without importing gates]
│   └── ui/src/
│       ├── index.ts                                     [MODIFY - Export FinopsHumanMasteryTab]
│       └── primitives/finops/
│           ├── FinopsHumanMasteryTab.tsx                [CREATE - Human Mastery & Quality tab]
│           └── CognitiveMetricCard.tsx                  [CREATE - Metric card with visual gauge]
├── apps/
│   ├── api/src/orcia_api/
│   │   ├── schemas/
│   │   │   └── finops.py                                [MODIFY - Cognitive impact RFC 9457 schemas]
│   │   └── routers/
│   │       └── finops.py                                [MODIFY - /api/v1/finops/cognitive-impact endpoints]
│   └── web/src/
│       ├── features/finops/
│       │   └── index.tsx                                [MODIFY - Human Mastery tab integration]
│       ├── i18n/locales/
│       │   ├── fr.ts                                    [MODIFY - Polished jargon-free copy]
│       │   └── en.ts                                    [MODIFY - Polished English copy]
│       └── e2e/
│           └── 12-finops-and-audit-provenance.spec.ts   [CREATE - Governance Playwright E2E scenario]
└── tests/
    ├── unit/
    │   └── test_story_6_3_cognitive_impact_service.py   [CREATE - Calculations and alert rules unit tests]
    ├── integration/
    │   └── test_story_6_3_cognitive_impact_postgres18.py[CREATE - Testcontainers PG18 aggregation queries]
    └── evals/
        └── test_story_6_3_cognitive_governance_evals.py [CREATE - $0 deterministic evaluations]
```

---

## 4. Ordered Tasks (Dependencies First)

### Task 1: Pure SQL Aggregation Queries (Without Importing `gates`)
- Create `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_impact.py`.
- Write async SQL queries reading `gate_evaluations`, `human_anchor_signatures`, `human_arbitration_requests`, and `audit_ledger` to aggregate active durations, `fast_approval_warning` warnings, and drifts.
- Verify total absence of `orcia_core.gates` imports.

### Task 2: Business Service & Recommendation Engine
- Create `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_service.py`.
- Implement calculation of the 3 ratios: Active Framing Ratio, Expedited Approval Rate, Architecture Compliance Index.
- Implement detection of reviewer fatigue situations (rate $> 98\%$, fast review, 0 edits) and recommendation generation.

### Task 3: FastAPI Backend Endpoints & OpenAPI SDK
- Extend `apps/api/src/orcia_api/schemas/finops.py` with cognitive impact and recommendation schemas.
- Add to `apps/api/src/orcia_api/routers/finops.py`:
  - `GET /api/v1/finops/cognitive-impact`
  - `POST /api/v1/finops/gates/policy-recommendation/{recommendation_id}/apply` (protected by `enforce_scope_mutation_guard`).
- Regenerate the OpenAPI client SDK via `scripts/export_openapi.py` (`0-diff`).

### Task 4: `@orcia/ui` Components & Jargon-Free i18n Copy
- Develop `packages/ui/src/primitives/finops/FinopsHumanMasteryTab.tsx` and `CognitiveMetricCard.tsx`.
- Update `apps/web/src/i18n/locales/{fr,en}.ts` with accessible terminology ("Human Mastery & Quality", "Active Intention Framing", "Expedited Approval").
- Validate mounting in `apps/web/src/features/finops/index.tsx` under the dedicated tab.
- Verify compliance with the `i18n-and-shell.test.tsx` test.

### Task 5: `AD-17` Test Pyramid, Evals & E2E
- Layer 1a: Python unit tests for ratio formulas and alert thresholds.
- Layer 1b: Vitest component tests and `F5` refresh survival.
- Layer 2: `testcontainers` PostgreSQL 18 integration test verifying exact rendering of computed indicators on real data.
- Layer 4: $0 deterministic evaluation in `tests/evals/test_story_6_3_cognitive_governance_evals.py`.
- Layer 5: Playwright E2E scenario `apps/web/e2e/12-finops-and-audit-provenance.spec.ts`.

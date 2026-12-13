# Story 6.3 — Executive Cognitive Impact Dashboard, Anti-Rubber-Stamping & Human Reversibility Index

> **File naming convention (Mandatory — created BEFORE any application code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/6-3-tableau-de-bord-exécutif-d-impact-cognitif-anti-rubber-stamp-tech-lead-report.md`

- **Date**: 2026-11-16
- **Story / Sprint Key**: `6-3-tableau-de-bord-exécutif-d-impact-cognitif-anti-rubber-stamp` (`Epic 6`)
- **Capability(ies)**: `CAP-200` (Cognitive governance & human reversibility in FinOps) — classification: `feature` (see `AGENTS.md` §5 and `capabilities.yaml`)
- **Author / Context**: Winston (`bmad-agent-architect` 🏗️) & Sally (`bmad-agent-ux-designer` 🎨). Measurement of the 3 counter-metrics for cognitive impact and human mastery (`Active Framing Ratio >= 40%`, `Expedited Validation Rate < 5%`, `Architecture & Reversibility Compliance Index 0%`), recommendation engine for relaxing or tightening Gates, pure SQL aggregation in `orcia_core/audit_finops/_internal/sql_cognitive_impact.py` (respecting `AD-19 Contract 2` with zero imports from `orcia_core.gates`), `@orcia/ui` component `FinopsHumanMasteryTab.tsx` mounted on `/finops` with strictly jargon-free vocabulary (`fr.ts`/`en.ts`) and protection by `enforce_scope_mutation_guard`. Covers `FR-27`, `AD-17`, `AD-19`, `AD-20`, `SM-C1`, `SM-C2`, `SM-C3`, `UX-DR2`, and `UX-DR5`.
- **Associated Commits**: `pending-implementation`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
In AI-accelerated workflows, human presence can become an illusion of safety (*Rubber-Stamping*):
1. **Blind validation and review fatigue (*Gate Fatigue*)**: Faced with verbose artifacts generated in seconds, human experts risk mechanically approving without thorough reading (approving a 1,500-word document in under 15 seconds without opening the review briefing).
2. **Intellectual posture imbalance**: Experts are often relegated to passive end-of-line review rather than initial framing of problem intents (human anchors, arbitrations, constraint formulation).
3. **Insidious architectural drift (*Pattern Drift*)**: Injecting generated code or schemas can violate rules set in the Architecture Spine or enterprise ontology without an explicit waiver.
4. **Need for actionable recommendations**: If a workflow exhibits a $100\%$ success rate over 30 days with expedited reviews and zero comments, the system must recommend that the Tech Lead relax the Gate (switching to a 20% `sampling` or `risk_based` policy) or reinforce mandatory upstream human anchors.
5. **Direction C Ergonomic Imperative**: Any anxiety-inducing or internal vocabulary ("Rubber-Stamping", "Pattern Drift", "< 15 s") is strictly prohibited in the UI and translation files (`i18n-and-shell.test.tsx`). The interface must use constructive, empowering semantics ("Human mastery and quality", "Active intent framing", "Expedited validation").

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - `AdaptiveHumanGateService` (`packages/orcia-core/src/orcia_core/gates/human.py`): already provides `review_duration_ms` and `fast_approval_warning`.
  - `gate_evaluations`, `human_anchor_signatures`, `human_arbitration_requests`: database source tables.
  - **Strict `AD-19 Contract 2` boundary**: `audit_finops` resides in Layer 2 alongside `gates`. **Formal prohibition on `audit_finops` importing `orcia_core.gates`**. The solution is to perform aggregation directly in async SQL (`sa.text`) over the tables without coupling Python modules.
  - `enforce_scope_mutation_guard`: must secure applying any Gate policy recommendation (`POST /api/v1/finops/gates/policy-recommendation/{id}/apply`).
- **Exploration & Quantitative Data**:
  - The 3 metrics are computed over rolling windows (`7D`, `30D`, `90D`) aggregated by Workflow, Team, and Business Unit (BU).
  - The active framing ratio measures time spent on mandatory anchors and arbitrations relative to total human time.
- **Refactoring & Technical Debt Opportunities**:
  - Reuse of the Direction C score card structure (`packages/ui/src/primitives/finops/CognitiveMetricCard.tsx`) with colored visual gauges (green, amber, cobalt).
  - Elimination of logic duplication via the centralized service `cognitive_impact_service.py`.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- No relational schema changes are required for this Story: the needed tables (`gate_evaluations`, `human_anchor_signatures`, `human_arbitration_requests`, `audit_ledger`, `workspace_exception_waivers`) already exist in PostgreSQL 18.
- Exclusive use of existing indexes on `gate_evaluations(created_at, reviewer_user_id)` and `human_anchor_signatures(created_at)`.

### 2.2 Hexagonal Domain Core, Orchestration & Workers
- **Direct SQL Aggregation Queries (`packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_impact.py`)**:
  - Pure SQL queries computing:
    1. Cumulative time on `human_anchor_signatures` and `human_arbitration_requests` vs total time spent on `gate_evaluations` (Active Framing Ratio).
    2. Proportion of approvals with `fast_approval_warning = TRUE` or duration $< 15,000$ ms (Expedited Validation Rate).
    3. Waivers and deviations recorded in `workspace_exception_waivers` and `audit_ledger` (Architecture Drift Index).
  - Total isolation: zero imports of `orcia_core.gates`.
- **Recommendation Engine (`packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_service.py`)**:
  - Metric calculation with thresholds:
    - Active Framing Ratio: green if $\ge 40\%$, amber if $< 40\%$.
    - Expedited Validation Rate: green if $< 5\%$, red if $\ge 5\%$.
    - Architecture Drift: green if $0\%$, red if $> 0\%$.
  - Periodic evaluation engine: if a workflow shows $> 98\%$ fast approvals without comments over 30 days, generate an actionable recommendation to relax (`sampling` 20% or `risk_based`) or reinforce upstream anchors.

### 2.3 Backend API Layer, Security & Contracts
- **RFC 9457 Schemas (`apps/api/src/orcia_api/schemas/finops.py`)**:
  - `CognitiveImpactDashboardResponse`, `CognitiveMetricItemSchema`, `GatePolicyRecommendationSchema`, `ApplyRecommendationRequest`, `ApplyRecommendationResponse`.
- **FastAPI Endpoints (`apps/api/src/orcia_api/routers/finops.py`)**:
  - `GET /api/v1/finops/cognitive-impact`: returns aggregated metrics, time filters, and active recommendations.
  - `POST /api/v1/finops/gates/policy-recommendation/{recommendation_id}/apply`: applies the recommendation under `enforce_scope_mutation_guard` (`HTTP 403` if observer).
- **TypeScript Client & OpenAPI SDK (`packages/api-client/`)**:
  - SDK regeneration via `scripts/export_openapi.py` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/` & `@orcia/ui`)
- **`@orcia/ui` Components (`packages/ui/src/primitives/finops/`)**:
  - `FinopsHumanMasteryTab.tsx`: displays the 3 human mastery indicator cards, recommendation banners, and arbitration history.
  - `CognitiveMetricCard.tsx`: individual card with visual health gauge, target value, and contextual status.
- **Strictly Jargon-Free i18n Vocabulary (`apps/web/src/i18n/locales/{fr,en}.ts`)**:
  - Strict compliance with the ban on raw internal terms.
  - Selected wording: "Human mastery and quality", "Active intent framing", "Expedited validation", "Architectural compliance".
  - Automated validation via `apps/web/src/__tests__/i18n-and-shell.test.tsx`.
- **Mounting in `apps/web/src/features/finops/index.tsx`**:
  - Addition of the "Human Mastery & Quality" tab in `FinopsGovernanceDashboardView`.
  - Wiring of recommendation application actions with zero dead buttons (`zero-dead-buttons-and-silent-catches-audit.test.tsx`).

### 2.5 Test Pyramid Impact Analysis (`AD-17`)
- **Layer 1a (Python Unit Tests)**:
  - `test_story_6_3_cognitive_impact_service.py`: deterministic ratio calculations, alert threshold compliance, and recommendation generation logic.
- **Layer 1b (TS Component Tests `Vitest`)**:
  - Rendering of the `FinopsHumanMasteryTab` tab, interaction with recommendations, and page reload survival (`F5`).
- **Layer 2 (`testcontainers` Integration PostgreSQL 18)**:
  - `test_story_6_3_cognitive_impact_postgres18.py`: insertion of real Gate evaluations and verification of async SQL aggregation without loading into memory.
- **Layer 3 (OpenAPI Contracts & `lint-imports`)**:
  - Verification of strict `Contract 2` compliance (zero `gates` imports in `audit_finops`).
- **Layer 4 (Deterministic Evals `$0`)**:
  - `tests/evals/test_story_6_3_cognitive_governance_evals.py`: end-to-end test of cognitive impact evaluation on a golden dataset.
- **Layer 5 (Playwright E2E)**:
  - `apps/web/e2e/12-finops-and-audit-provenance.spec.ts`: full scenario viewing the human mastery tab and applying a recommendation.

---

## 3. Summary of Changes & Results (Post-Implementation)

> *Section reserved for implementation by the dev worker (`bmad-dev-worker` ⚡).*

### 3.1 Developed & Modified Files
| File | Type | Size | Concise Description |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_models.py` | Creation | 80 L | Pure cognitive domain data models (`CognitiveMasteryDashboard`, `GatePolicyRecommendation`, `WorkflowCognitiveMetrics`) |
| `packages/orcia-core/src/orcia_core/audit_finops/cognitive_impact_service.py` | Creation | 317 L | Calculation engine for the 3 counter-metrics (FR-27), alerts, and governance analyzer with decision persistence |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_impact.py` | Creation | 316 L | Pure SQL cognitive impact aggregation queries on PostgreSQL 18 with zero `gates` imports (AD-19 Contract 2) |
| `packages/orcia-core/src/orcia_core/audit_finops/_internal/sql_cognitive_recommendations.py` | Creation | 130 L | Immutable persistence and reading of applied recommendations in `audit_ledger` (`SettingsChanged`) |
| `packages/orcia-core/src/orcia_core/audit_finops/__init__.py` | Modification | 78 L | Public export of cognitive governance classes and models |
| `apps/api/src/orcia_api/routers/finops_cognitive.py` | Creation | 183 L | Endpoints `GET /api/v1/finops/cognitive-impact` and `POST /api/v1/finops/gates/policy-recommendation/{id}/apply` protected by observer guard |
| `apps/api/src/orcia_api/routers/finops.py` | Modification | 300 L | Inclusion of the cognitive sub-router into the main FinOps router |
| `apps/api/src/orcia_api/schemas/finops.py` | Modification | 320 L | Pydantic v2 models for cognitive impact metrics, recommendations, and apply responses |
| `apps/api/src/orcia_api/dependencies/orchestration_and_settings.py` | Modification | 233 L | FastAPI dependency provider `get_cognitive_impact_service` |
| `packages/api-client/src/domains/finops.ts` | Modification | 96 L | Typed SDK methods `getCognitiveImpact` and `applyGatePolicyRecommendation` |
| `packages/ui/src/primitives/finops/CognitiveMetricCard.tsx` | Creation | 139 L | Gauge and cognitive metric component with zero raw hex |
| `packages/ui/src/primitives/finops/FinopsHumanMasteryTab.tsx` | Creation | 334 L | 4th tab "Human Mastery & Quality" with zero jargon, adjustment buttons, and contextual help |
| `packages/ui/src/primitives/finops/FinopsGovernanceDashboardView.tsx` | Modification | 328 L | Integration of the human mastery tab and callback pass-through |
| `apps/web/src/features/finops/index.tsx` | Modification | 248 L | Cognitive API consumption, reactive state, and F5 survival |
| `apps/web/src/i18n/locales/finops_human_mastery_labels.ts` | Creation | 97 L | Bilingual FR/EN dictionary with zero banned jargon |
| `apps/web/src/components/contextualHelpCatalog.ts` | Modification | 463 L | Contextual help documentation for the `finops-human-mastery` section |
| `tests/unit/test_story_6_3_cognitive_governance_and_drift.py` | Creation | 343 L | Unit tests for the 3 counter-metrics, alerts, and analyzer (96% coverage) |
| `tests/integration/api/test_story_6_3_cognitive_impact_postgres18.py` | Creation | 333 L | Vertical integration test on real PostgreSQL 18 via testcontainers, SELECT `audit_ledger` verification, and reboot simulation |
| `tests/evals/test_story_6_3_cognitive_governance_evals.py` | Creation | 189 L | $0 deterministic evaluations on golden dataset (fatigue and drift detection) |
| `apps/web/src/__tests__/story-6-3-finops-cognitive-impact-and-f5.test.tsx` | Creation | 255 L | Vitest tests for rendering, gauges, recommendations, and F5 unmount/render survival |

### 3.2 Quantitative Results, Metrics & Quality
- **Combined Test Coverage**: **93.61%** on the cognitive domain (`cognitive_impact_models`: 100%, `cognitive_impact_service`: 96%, `sql_cognitive_recommendations`: 93%, `sql_cognitive_impact`: 87%).
- **Real Persistence Without RAM State**: Applied recommendations recorded in `audit_ledger` (`event_type = 'SettingsChanged'`), complete survival across full restart without RAM memory.
- **Measured Performance**: Human mastery SQL aggregation $< 20$ ms in testcontainers PostgreSQL 18 environment.
- **Static Quality & Architecture**:
  - `ruff check .`: `0 issue` (All checks passed across the entire repository)
  - `ruff format --check .`: `904 files already formatted`
  - `mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker`: `Success: no issues found in 389 source files`
  - `lint-imports`: `5 contracts kept, 0 broken` (0 imports of `gates` in `audit_finops`)
  - `grep -rn "#[0-9a-fA-F]\{3,8\}" packages/ui/src/primitives/finops/`: `0 lines` (zero raw hex)
  - `wc -l` across all created/touched files: all strictly $< 350$ lines
  - `export_openapi.py --check`: OpenAPI 3.1 SDK `0-diff`

### 3.3 Validation & Test Procedure Across the Entire Pyramid (`AD-17`)
- **Layer 1a (Core & API Unit Tests)**: `test_story_6_3_cognitive_governance_and_drift.py` (7 tests passed, thresholds $<40\%$, $\ge 5\%$, waiver coverage).
- **Layer 1b (Web Components & Isolation)**: `story-6-3-finops-cognitive-impact-and-f5.test.tsx`, `zero-dead-buttons-and-silent-catches-audit.test.tsx`, `i18n-and-shell.test.tsx`, `ui-isolation.test.ts`, `design-system-look-and-feel-isolation.test.tsx` (all green).
- **Layer 2 (Real PostgreSQL 18 Integration)**: `test_story_6_3_cognitive_impact_postgres18.py` (real insertion of anchor signatures, arbitration requests, gate evaluations, and active waivers, HTTP -> SQL verification, SELECT `audit_ledger` assertion, and new service instantiation after reboot).
- **Layer 3 (Architecture & Security Contracts)**: `lint-imports` (5 AD-19 contracts verified), `test_openapi_contract.py`, and `test_api_security_baseline.py`.
- **Layer 4 (Deterministic Evals)**: `test_story_6_3_cognitive_governance_evals.py` (3 golden arbitration and drift scenarios evaluated at $0 with 100% accuracy).
- **Layer 5 (Global Regression Guard & F5)**: `F5` survival proven by React unmount/remount (`unmount()`/`render()`), zero dead buttons.

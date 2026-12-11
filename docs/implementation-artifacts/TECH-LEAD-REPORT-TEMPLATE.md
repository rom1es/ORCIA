---
date: YYYY-MM-DD
story: "{story-key}"
domain: "[Domain / Modules] (feature|hygiene|ux|doc)"
summary: "[One-line summary <= 200 chars for the auto-generated README index]"
status: draft # draft | ready-for-dev | in-progress | in-review | done
route: dispatch # oneshot | dispatch
baseline_commit: ""
review_loop_iteration: 0
---

# [Story N.M or YYYY-MM-DD — Implementation / Adjustment / Feature Name]

> **Mandatory File Naming Convention (Must be created BEFORE any code modification)**:
> - Sprint User Story: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-story-{id}-{slug}-tech-lead-report.md`
> - Ad-hoc adjustment, bugfix, or evolution outside a Story: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-slug}-tech-lead-report.md`
> - **Language Policy**: Author all new Tech Lead reports in **English** (historical reports remain immutable).
> - **Index**: Never read or edit `tech-lead-reports/README.md` manually; `pnpm site:sync` regenerates it.

| BMAD Build Section                                                           | Target TLR Section                                                                             |
| :--------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------- |
| Frontmatter `status` / `route` / `baseline_commit` / `review_loop_iteration` | YAML Frontmatter above                                                                         |
| `<frozen-after-approval>` block                                              | `<!-- frozen-after-approval:start -->` .. `<!-- frozen-after-approval:end -->` wrapping `## 1` |
| `## Intent` / `## Boundaries & Constraints`                                  | `### 1.1` & `### 1.2`                                                                          |
| `## I/O & Edge-Case Matrix` / Acceptance Criteria                            | `### 1.3` & `### 1.4`                                                                          |
| `## Code Map` & `## Tasks & Acceptance`                                      | `## 2. Implementation Plan` (`- [ ]` checkboxes)                                               |
| `## Spec Change Log` & `## Review Triage Log`                                | `### 3.5`                                                                                      |

- **Date**: YYYY-MM-DD
- **Story / Sprint Key**: `{story-key}` or `{YYYY-MM-DD}-{short-slug}` (`Epic N` / `Cross-Cutting Adjustment`)
- **Capability(ies)**: `CAP-xxx` (existing to update / new to create in `docs/product/capabilities.yaml`) or `none (hygiene/NFR/UX)` — classification: `feature | hygiene | ux | doc` (see `AGENTS.md`)
- **Author / Context**: [Business context, primary goal, problem solved, `FR-*`, `NFR-*`, `AD-*`, `UX-DR*` requirements covered]
- **Associated Commits**: `hash1`, `hash2`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- [Description of the business/technical problem or opportunity]
- [Expected behavior vs current behavior]
- [Collateral impacts, risk tier (`Standard` vs `Tier-1`: Auth/IAM, LLM safety, destructive ops, pack closure), or specific constraints from `ARCHITECTURE-SPINE.md`]

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query`, `gitnexus_context`, `gitnexus_impact`)**:
  - [Touched existing exported/shared symbols, direct upstream callers, impacted processes, risk level]
- **Existing Test Estate & Reuse Inventory (populated via `bmad-scout`)**:
  - **Canonical domain test files / parametrized matrices to extend**: [`path/to/test_domain.py::test_matrix`, ...]
  - **Overlapping or redundant tests identified for consolidation/deletion**: [None, or exact node IDs + canonical owner]
  - **Standalone container exception** *(only for crash/kill/restart tests)*: `None` (default: reuse `tests/integration/_shared_topology_fixture.py`)
- **Exploration & Key Metrics (Database / Containers / Benchmarks)**:
  - [SQL queries / CTEs or exploratory scripts executed]
  - [Observed volumes, identified edge cases, measured signals]
- **Refactoring Opportunities & Emerging Technical Debt Mitigation**:
  - [Shared primitives extracted or reused (`packages/orcia-core`, `packages/api-client`, `@orcia/ui` components)]
  - [File line-count control (`<= 300–400` lines; split test suites by coherent subdomain, never by story; split monolithic UI test files `> 1,000` L if touched)]
  - [Technical debt / refactoring tickets created (`docs/implementation-artifacts/bmad/backlog/tickets.toml` or `deferred-work.md`)]

### 1.3 Acceptance Criteria *(optional for trivial changes)*
| #    | Given / When / Then Criterion |
| :--- | :---------------------------- |
| AC1  | [Measurable criterion]        |

### 1.4 I/O, Edge Cases & Single Canonical Layer Matrix *(optional for trivial changes)*
> Every invariant, boundary, or failure mode MUST map to **one** canonical exhaustive matrix at a given assertion layer (plus at most one thin entry-point wiring check). Never mirror identical matrices across `tests/unit/` and `tests/security/`. Distinct cross-boundary verification (e.g., domain logic in `L1a`, SQL/lock semantics in `L2`, policy in `Security`) is permitted when each layer locks a different boundary defect.

| Input / Condition       | Expected Output / Guard          | Canonical Layer & Action (`L1a \| L1b \| Security \| L2 \| L3 \| L4a \| L4b \| L5` + `Extend <file>` / `Create`) |
| :---------------------- | :------------------------------- | :---------------------------------------------------------------------------------------------------------------- |
| [Edge case / invariant] | [Expected behavior / error code] | [`L1a` / `Security` / `L2` — `Extend <canonical_file>`]                                                           |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- [ ] `infra/migrations/versions/XXXX_migration_name.py`: tables, `UUIDv7` PKs, triggers, indexes, reversibility (`upgrade`/`downgrade` verified with SQL catalog assertions).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- [ ] `packages/orcia-core/<domain>/...`: domain invariants (zero framework imports), McCabe <= 10, `AD-1..AD-25` isolation rules.
- [ ] `apps/worker/...`: Dramatiq actors, retry idempotency, error handling.

### 2.3 Backend API, Security & Contracts (`apps/api/`, `packages/api-client/`)
- [ ] `apps/api/repositories/...` & `services/...`: recursive CTEs / zero `N+1`, multi-level scope filters, `UnitOfWork`.
- [ ] `apps/api/routers/...` & `dependencies/...`: endpoints, RBAC/ABAC (`RunAccessGuard`, `403 READ_ONLY_OBSERVER`), RFC 9457 bilingual errors, OpenTelemetry `trace_id`.
- [ ] `packages/api-client/`: regenerate SDK via `openapi-typescript` (`0-diff`).

### 2.4 User Interface & Experience (`apps/web/`, `packages/ui/`)
- [ ] TanStack Router routes & React 19 / `@orcia/ui` components, Direction C tokens, bilingual `fr`/`en` dictionaries, vertical wiring via `@orcia/api-client` (`F5` survival).

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped — Mandatory)
> Scope tests strictly to impacted layers and mark unimpacted layers explicitly as `N/A (<justification>)`. Extend canonical domain matrices before creating files; enforce one canonical exhaustive matrix per invariant; never add coverage-padding (`*_cov.py`, no-assertion, mock-only, no-throw, or declarative-code tests).

| AD-17 Layer                     | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix            | Locked Invariant / `N/A` Justification                                   | Hard Constraints Applied                                                                                                                            |
| :------------------------------ | :------------------------------------------------------- | :--------------------------------- | :----------------------------------------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------------------------------- |
| **L1a — Python Unit**           | `[Extend / Create / Consolidate / N/A]`                  | `tests/unit/...`                   | [Business invariant or `N/A: ...`]                                       | `< 100 ms` target (`<= 1.0 s` budget), `<= 5` mocks (`> 10` forbidden), zero per-test `create_app()`, `@pytest.mark.story("<id>")`                  |
| **L1b — TS / Vitest**           | `[Extend / Create / Consolidate / N/A]`                  | `apps/web/...` / `packages/ui/...` | [Component / `F5` invariant or `N/A: ...`]                               | Zero `isJsdom` short-circuits, fail-closed OpenAPI mocks                                                                                            |
| **L2 — PG18 / Redis / S3**      | `[Extend / Create / Consolidate / N/A]`                  | `tests/integration/...`            | [SQL / persistence invariant or `N/A: no SQL/persistence change`]        | Mandatory `SharedIntegrationTopology` (`_shared_topology_fixture.py`), real `SELECT` / Alembic catalog assertions, `--no-cov` with `testcontainers` |
| **L3 — Contract & Conformance** | `[Extend / Create / N/A]`                                | `tests/contract/...`               | [OpenAPI 0-diff / RFC 9457 or `N/A: no schema/port change`]              | Session-scoped read-only `create_app()`, `contract_fuzz` excluded from fast runs                                                                    |
| **L4a / L4b — Cognitive Evals** | `[Extend / Create / N/A]`                                | `tests/evals/...`                  | [Citation / prompt / ontology invariant or `N/A: no prompt/eval change`] | `L4a`: `DeterministicCassetteLLM` (`$0` PR CI); `L4b`: budget-capped Nightly live evals (`eval_live`, never PR CI)                                 |
| **Security / Red-Team**         | `[Extend / Create / Consolidate / N/A]`                  | `tests/security/...`               | [Single canonical security matrix or `N/A: no security boundary change`] | Zero `unit/` vs `security/` mirror duplication                                                                                                      |
| **L5 — Playwright E2E**         | `[Extend / Create / Consolidate / N/A]`                  | `apps/web/e2e/...`                 | [Explicit AC or Technical/Business/Critical-Journey risk trigger, or `N/A`] | Zero `waitForTimeout`, zero untracked `.skip`/`.only`, `@mobile` explicit, no repeated Day-0 boot smoke                                           |

- [ ] Implement only the scoped `Extend` / `Create` test tasks listed in the table above (no unrequested layers or coverage padding).
- [ ] *(If Tier-1 / Security / semantics-changing `Consolidate/Delete` is listed above)* Obtain Architect (`pro`) approval and prove zero safety regression with `mutmut` (`0` new surviving mutants) before removing or merging assertions (non-critical parametrization preserving 100% of assertions is Tech Lead delegated per `docs/testing-strategy.md` §5.1).
- [ ] *(If capabilities, routes, or E2E mappings changed)* Update `docs/product/capabilities.yaml` `tests:` and run `pnpm site:sync && pnpm site:check`.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File  | Action (Created / Modified / Refactored / Deleted) | Concise Summary |
| :---- | :------------------------------------------------- | :-------------- |
| `...` | Created / Modified                                 | ...             |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Executable Diff Coverage**: `diff-cover` on executable lines (`>= 80%` required, excluding declarative omits): `[XX.X%]`
- **Tier-1 Branch & Mutation Coverage** *(required for Tier-1 modules or Tier-1 / Security / semantics-changing `Consolidate/Delete`)*:
  - Branch coverage on touched Tier-1 modules (`>= 80%` target): `[XX.X% or N/A]`
  - `mutmut` mutation score (`>= 75%` Tier-1 target / `0` new surviving mutants on consolidation): `[XX.X% / 0 new survivors or N/A]`
- **Test Hygiene & Runtime Budget**:
  - `scripts/lint_tests.py`: `0` violations (anti-padding, mock cap, story-filename, unguarded routes)
  - `scripts/agent_check.py budget`: `PASS` (no new slow unit test `> 1.0 s`)
  - `scripts/generate_test_fixture_index.py --check`: `PASS`
- **Static Quality & Architecture**:
  - `ruff check` & `ruff format --check`: `0` warnings
  - `mypy --strict` & `pnpm typecheck`: `0` errors
  - `lint-imports`: `5 contracts kept, 0 broken`
  - `lint_spine.py`: `ok: true, 0 findings`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test Delta**: `+X` extended cases/matrices | `+Y` newly created tests (`+F` new files) | `-Z` consolidated/removed redundant tests
- **Runtime & Container Impact**: Added `L1a` duration `[Xs]` (max single test `[Xms]`) | New standalone Docker containers: `0` *(or approved exception ref)*
- **Executed Commands & Observed Results**:
  - `static` / `impact` / `full` / `budget`: [Exact commands run and pass/skip outcomes]
  - Impacted `L2` PG18 / `L5` Playwright / `capabilities.yaml`: [Exact commands run, or `N/A` per `§2.5`]

### 3.4 Token, Test-Efficiency KPIs & Flake Log (`T-D9` / Epic 32 Instrumentation)
- **Token, Rules & Test-Efficiency KPIs** *(via `.venv/bin/python scripts/agent_token_report.py --conv <id> --format markdown` + `scripts/agent_check.py` timings)*:

| KPI                                                        | Baseline                                  | Target                                                            | Measured (This Story) |
| :--------------------------------------------------------- | :---------------------------------------- | :---------------------------------------------------------------- | :-------------------- |
| Billed input tokens / story                                | median 66.6 M                             | `<= 40 M` (-40%)                                                  | —                     |
| Test-related tokens / story                                | median 27.4 M                             | `<= 14 M` (-50%)                                                  | —                     |
| Always-on rules bytes / truncation                         | `36,416 B` (`12,464 B` trunc.)            | `AGENTS.md <= 4,096 B` (`4.0 KiB`), cumulative `<= 20,480 B`, `0` truncated | —                     |
| Test reuse ratio (extended vs new files)                   | Story-per-file sprawl                     | Prefer extending canonical matrices (`0` duplicate mirrors)       | —                     |
| Added suite runtime (`L1a` / `L2`) & standalone containers | Fast `24m`, PG18 `>40m`, `57+` standalone | `L1a < 100ms`/test (`<= 1.0s` cap), `0` new standalone containers | —                     |

- **Flake Log**:

| Date | Test / Check ID   | Stage | Symptom | Root Cause / Resolution | Status |
| :--- | :---------------- | :---- | :------ | :---------------------- | :----- |
| —    | *(none observed)* | —     | —       | —                       | —      |

### 3.5 Spec Change Log & Review Triage *(optional)*
- **Spec changes**: [Approved amendments to frozen §1]
- **Review findings**: [Pre/Post Architect verdicts + triaged blocker/major/minor dispositions]

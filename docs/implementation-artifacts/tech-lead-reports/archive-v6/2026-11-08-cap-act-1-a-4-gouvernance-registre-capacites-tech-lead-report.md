# 2026-11-08 — CAP-ACT-1..4: Registry CI Check, PRD v2, Epic 6 Reconciliation, Epic 13

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-cap-act-1-a-4-gouvernance-registre-capacites` (`Cross-Cutting Adjustment`)
- **Capabilities**: `none (hygiene/doc)` — governance tooling; classification `doc`
- **Author / Context**: follow-up to report `2026-11-08-registre-capacites-fonctionnelles`. Instruction added to `AGENTS.md` §5 (`GEMINI.md`). Execution of CAP-ACT-1 (route/router coverage check), CAP-ACT-2 (PRD v2, FR-31..36), CAP-ACT-3 (Epic 6 vs activity log), CAP-ACT-4 (Epic 13 + `capability` field).
- **Associated Commits**: to be filled in.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- Without automated verification, the registry will drift into staleness again. CI must fail if a SPA route or FastAPI router has no registered capability.
- `infra/scripts/sync_site_catalog.py` is already **836 lines** long → forbidden to add logic there: new module `infra/scripts/capabilities_registry.py`, single call from `main()`.
- The PRD (30 FRs) does not cover Epics 8–12; `epics.md` has an `FR Coverage Map` that needs extending.
- Epic 6: verify in the codebase what actually exists (`audit_ledger`, `/activity`, `/finops`) before rebasing stories.

### 1.2 Exploration, GitNexus Impact, Refactoring & Debt
- **GitNexus**: `infra/` scripts are outside the application graph; no `orcia_core`/`orcia_api`/`apps/web` symbols modified → zero application impact.
- **Refactoring**: reuse of `parse_active_routes` (via import from the sync module); the new module does not duplicate route parsing.
- **File size**: new module < 200 lines; tests in `tests/unit/test_capabilities_registry.py`.
- **Debt**: the `/showcase` manifest does not yet expose capabilities (the `OrciaShowcaseManifestData` type lives in `@orcia/ui`) → ticket `CAP-ACT-5`.

---

## 2. Implementation Plan

### 2.1 Alembic — not applicable.
### 2.2 Hexagonal core & workers — not applicable.
### 2.3 Tooling / contracts
- `infra/scripts/capabilities_registry.py`: `load_registry`, `validate_registry` (unique IDs, required fields, statuses, declared proposed FRs), `discover_surfaces` (SPA routes, router files containing `APIRouter(`), `check_coverage` (surface referenced by a capability or listed in `coverage_exemptions` with reason).
- Called in `sync_site_catalog.py --check` (failure = exit 1); TDD: failing tests first.
- `docs/product/capabilities.yaml`: addition of `coverage_exemptions` block.
- Documentation: PRD v2 (§4.10 FR-31..36 + glossary), `epics.md` (FR Coverage Map, Epic 13, rebased Epic 6), `sprint-status.yaml` (epic-13, `CAP-ACT-*` statuses), report template (`Capacité(s)`).
### 2.4 SPA Interface — not applicable.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files
| File | Nature | Description |
| :--- | :--- | :--- |
| `AGENTS.md` (= `GEMINI.md`) | Modified | §5 `"Registre des Capacités"` (consult before, update after, `pnpm site:check`), PRD v2.0 / 36 FRs, "Where things are" entry |
| `CLAUDE.md` | Modified | Pointer to the registry |
| `infra/scripts/capabilities_registry.py` | Created | Schema validation + SPA routes / FastAPI routers coverage + FR ≤ PRD max |
| `infra/scripts/sync_site_catalog.py` | Modified | `--check` invokes `run_registry_check()` (+5 lines, no growth of the 836-line file) |
| `tests/unit/test_capabilities_registry.py` | Created | 6 tests (TDD red → green), including valid and covering real registry |
| `docs/product/capabilities.yaml` | Modified | `coverage_exemptions`, FR-31..36 merged into `fr`, completed surfaces, Epic 6 notes |
| `docs/planning-artifacts/prds/.../prd.md` | Modified | v2.0: §4.10 FR-31..FR-36 |
| `docs/planning-artifacts/epics.md` | Modified | FR Coverage Map FR-31..36, Epic 6 reconciliation note, Epic 13 (Stories 13.1, 13.x template) |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | `epic-13`, 13.1 in `review`, CAP-ACT-2/3/4 `done`, CAP-ACT-1 `in-progress`, CAP-ACT-5 |
| `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` | Modified | `Capacité(s)` field |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` | Regenerated | `pnpm site:sync` (stale manifest: 66 → 81 UI primitives) |

### 3.2 Results
- **CAP-ACT-3 (codebase finding)**: no `audit_ledger` migration; `audit_finops/` = `errors.py`; `/finops` = shell stub; `/activity` reads `auditEvents` from the onboarding snapshot. Epic 6 remains 100 % `backlog`; Story 6.1 replaces the data source of `/activity`.
- The check detected 9 gaps in the initial registry (unreferenced routers/routes), fixed → `pnpm site:check` OK, `pytest` registry + site 9/9, `ruff` and `mypy --strict` green on the new module.
- **Out of scope / not done**: runtime walkthrough of the 57 capabilities and exposure to the `/showcase` manifest (→ `CAP-ACT-5`); `gitnexus_detect_changes` not run (no application symbols touched); `--cov-fail-under=90` coverage not applicable (`infra/` scripts).

---
title: 'BMAD v6 Cold Archiving, Closed v7 Epics, and Companion Normalization'
type: chore
ticket: '3'
created: '2026-12-10'
status: done
baseline_revision: 'aca3c1db73e89c95d3afb6d58bf4c9cfd2a0ec9d'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - docs/implementation-artifacts/sprint-status.yaml
  - tests/unit/tooling/test_generate_capabilities_index.py
  - docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/implementation-artifacts/bmad/backlog/tickets.toml
  - AGENTS.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - scripts/agent_check_lib/token_parser.py
  - tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-07, REQ-08, REQ-09, REQ-10, REQ-11, OKR-1, OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** Closed BMAD v6 planning/implementation artifacts, legacy `sprint-status*.yaml` files, closed v7 epics, and closed research files still sit alongside active v7.2 artifacts; `epic-agent-orchestration-optimization.md` omits `ORC-03` (`REQ-09..REQ-13`); UX companions remain `status: draft` with pre-archive `sources:` links; and active tests/configs still depend on `sprint-status.yaml`.

**Approach:** Execute in three bounded lots: Lot 1 cold-archives v6 artifacts via `git mv` into `docs/implementation-artifacts/archive-v6/`, removes `e2e-campaign-epic-24/playwright-results.json`, and promotes `docs/strategy/strategie-agentique-hybride.md`; Lot 2 fixes `epic-agent-orchestration-optimization.md` (`ORC-01 to ORC-03`, `REQ-09..REQ-13`), removes empty `epic-test-estate-optimization/deferred-work.md`, moves both closed v7 epics into `docs/implementation-artifacts/bmad/archive/`, and normalizes `DESIGN.md`, `EXPERIENCE.md`, and `ARCHITECTURE-SPINE.md`; Lot 3 retires active `sprint-status.yaml` dependencies across `AGENTS.md`, templates, `capabilities.yaml`, `bmad/backlog/`, `token_parser.py`, and tooling tests.

## Boundaries & Constraints

**Always:** `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); keep `AGENTS.md <= 4,096 B`; keep `capabilities.yaml` reads/edits bounded (`R-READ-02`); keep `bmad/backlog/` items `#1`–`#5` planned and `#6` done; keep `diff-cover >= 80%`.

**Never:** Modify `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/`, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/` folder path, immutable historical archived files or `tech-lead-reports/` (Story 4 scope), or `scripts/tlr_index_legacy.json`; migrate the 30 retired `action_items` or `epic-13` into `bmad/backlog/tickets.toml`; touch the 4 pre-existing staged UX deletions; push to remote.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-07 | v6 cold archiving & debris removal | `git mv` v6 specs, retros, campaigns, `migration-v7/`, `epics*`, proposals, `sprint-status*.yaml`; `git rm` `playwright-results.json` | All moved into `archive-v6/`, empty `archive/` removed, `playwright-results.json` deleted; active dirs hold only living folders | Residual v6 path in active dirs fails check |
| REQ-08 | `sprint-status.yaml` dependency retirement | `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, `capabilities.yaml`, `bmad/backlog/*`, `token_parser.py`, tooling tests | `0` active `sprint-status` hits via `agent_search.py`; `AGENTS.md <= 4096 B`; `R_READ_02_PATH_RE` still catches `archive-v6/` reads | Non-zero search hit or failing test blocks gate |
| REQ-09 | Closed v7 epics consolidation & archive | `epic-agent-orchestration-optimization.md` (`ORC-01..03`, `REQ-09..13`), remove `deferred-work.md`, `git mv` to `bmad/archive/` | Both epics in `bmad/archive/`; `tickets.py status archive/<epic>` & `tickets.py trace archive/epic-agent-orchestration-optimization` clean | `dangling_covers` or unresolved archive path fails |
| REQ-10 | Companion normalization & strategy promotion | `DESIGN.md`, `EXPERIENCE.md`, `research/*`, `product-brief.md` | Both UX docs `status: active`; `docs/strategy/strategie-agentique-hybride.md` exists; closed `research/*` & `product-brief.md` in `archive-v6/` | Governance lint error fails check |
| REQ-11 | Companion source link repair | `ARCHITECTURE-SPINE.md` & `EXPERIENCE.md` `sources:` + `EXPERIENCE.md` L79 link | Relative/repo links point to `archive-v6/product-brief.md` & `archive-v6/research/rework-from-exemple-2026-10-30.md`; `lint_spine.py` 0 findings | Broken link or spine finding fails gate |

</frozen-after-approval>

## Code Map

- `docs/implementation-artifacts/archive-v6/` (Lot 1) -- receives `3-2s-dbos-spike-report.md`, `sprint-status.yaml`, `sprint-status-epics-01-32-archive.yaml`, 38 `spec-*.md`, 11 `epic-*.md`, `e2e-campaign-epic-21..24/`, `test-optimization-2026-11-27/`, `migration-v7/`, `epics.md`, `epics/`, 11 `sprint-change-proposal-*.md`, `product-brief.md`, and closed `research/*`; `e2e-campaign-epic-24/playwright-results.json` removed via `git rm`.
- `docs/strategy/strategie-agentique-hybride.md` (Lot 1) -- promoted via `git mv` from `docs/planning-artifacts/research/Document-de-référence-consolidé_Stratégie-agentique-hybride.md`.
- `docs/implementation-artifacts/bmad/archive/` (Lot 2) -- receives `epic-test-estate-optimization/` (after `git rm deferred-work.md`) and `epic-agent-orchestration-optimization/` (updated to `ORC-01 to ORC-03`, `3-story epic`, `OKR-1..5` `Owning Stories: 1, 2, 3`, `REQ-09..13`, `S3` coverage row).
- `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/{DESIGN.md,EXPERIENCE.md}` & `docs/architecture/ARCHITECTURE-SPINE.md` (Lot 2) -- set `status: active`, update `updated:` to `2026-12-10`, and repair `product-brief.md` and `rework-from-exemple-2026-10-30.md` links.
- `AGENTS.md`, `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, `docs/product/capabilities.yaml`, `docs/implementation-artifacts/bmad/backlog/{tickets.toml,story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur.md}` (Lot 3) -- remove live `sprint-status.yaml` references.
- `scripts/agent_check_lib/token_parser.py` (L36), `tests/unit/tooling/test_agent_token_report.py` (L286-297), `tests/unit/tooling/test_generate_capabilities_index.py` (L1, L17-24, L153-183), `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py` (Lot 3) -- retire `sprint-status-epics-01-32-archive\.yaml$` token & v6 sprint-status test, lock `archive-v6/sprint-status*.yaml` `R_READ_02` coverage, and point campaign hygiene checks at `archive-v6/`.

## Tasks & Acceptance

**Lot 1 (BMAD v6 Cold Archiving, Debris Removal & Strategy Promotion):**
- [x] `docs/implementation-artifacts/e2e-campaign-epic-24/playwright-results.json` -- `git rm` tracked debris -- REQ-07, INV-2.
- [x] `docs/implementation-artifacts/archive-v6/` -- `git mv` closed v6 implementation & planning artifacts (`sprint-status*.yaml`, `epics*`, `spec-*`, `epic-*`, `e2e-campaign-*`, `test-optimization-2026-11-27/`, `migration-v7/`, `sprint-change-proposal-*`, `product-brief.md`, closed `research/*`) and remove empty `archive/` -- REQ-07, REQ-10, INV-2.
- [x] `docs/strategy/strategie-agentique-hybride.md` -- `git mv` consolidated strategy document -- REQ-10, INV-2.

**Lot 2 (Closed v7 Epics Archiving & Companion Normalization):**
- [x] `docs/implementation-artifacts/bmad/epic-agent-orchestration-optimization/epic-agent-orchestration-optimization.md` -- update title/H1/prose/OKRs/Requirements/Coverage/Done-when to `ORC-01 to ORC-03` (`REQ-09..REQ-13`) -- REQ-09.
- [x] `docs/implementation-artifacts/bmad/archive/` -- `git rm` empty `epic-test-estate-optimization/deferred-work.md` and `git mv` both closed v7 epics into `bmad/archive/` -- REQ-09, INV-2.
- [x] `DESIGN.md`, `EXPERIENCE.md`, `ARCHITECTURE-SPINE.md` -- set `status: active`, update `updated:`, and repair `sources:` & research links -- REQ-10, REQ-11, INV-3.

**Lot 3 (Retire Active `sprint-status.yaml` Refs & Update Tooling Tests):**
- [x] `AGENTS.md`, `TECH-LEAD-REPORT-TEMPLATE.md`, `docs/product/capabilities.yaml`, `bmad/backlog/{tickets.toml,story-purge-...md}` -- retire `sprint-status.yaml` references while keeping `AGENTS.md <= 4096 B` and backlog `#1..#6` states intact -- REQ-08, INV-1, INV-3.
- [x] `scripts/agent_check_lib/token_parser.py`, `tests/unit/tooling/{test_agent_token_report.py,test_generate_capabilities_index.py,test_e2e_campaign_artifacts_hygiene.py}` -- drop retired `sprint-status` regex token/test, lock `archive-v6/sprint-status*.yaml` & `bmad/archive/` `R_READ_02` coverage, and align campaign hygiene test with `archive-v6/` -- REQ-08, INV-1, AD-17.

## Implementation Notes

- Executed in 3 bounded lots (`Lot 1` v6 cold archiving + `playwright-results.json` removal + `docs/strategy/strategie-agentique-hybride.md` promotion; `Lot 2` `bmad-dev-worker` [`flash`] updating `epic-agent-orchestration-optimization.md` to `ORC-01 to ORC-03` + `REQ-09..REQ-13`, removing empty `epic-test-estate-optimization/deferred-work.md`, archiving both closed v7 epics to `bmad/archive/`, normalizing `DESIGN.md`/`EXPERIENCE.md` to `status: active`, and repairing `ARCHITECTURE-SPINE.md` & `EXPERIENCE.md` links; `Lot 3` `bmad-dev-worker` [`flash`] retiring live `sprint-status.yaml` dependencies across 9 active config/template/backlog/script/test files).
- Stateless `bmad-fixer-worker` Pass 1 resolved initial `post-worker` gate failures (`5/7` -> `7/7` on `gate --profile post-fixer`): added `# type: ignore[import-untyped]` to `test_generate_capabilities_index.py:11` and added `test_v6_and_closed_v7_archive_isolation_hygiene()` + `archive-v6/` campaign assertions in `test_e2e_campaign_artifacts_hygiene.py` so `scripts/lint_tests.py` passes with `scripts/lint_tests_ratchet.json` untouched.
- Stateless `bmad-fixer-worker` Pass 2 resolved Step 4 thorough review `patch` findings (`gate --profile post-fixer` `7/7`), followed by updating local gitignored `.secrets.baseline` for 2 audited historical false positives (`archive-v6/research/architecture-decoupling-audit-2026-10-28.md:139`, `archive-v6/sprint-change-proposal-2026-10-27.md:472`).
- Verified `agent_check.py static` (`13` gates), `103` targeted unit tests, `agent_search.py "sprint-status"` (`0` active hits outside the 2 `test_agent_token_report.py` `archive-v6/` assertions), `tickets.py status` (`archive/epic-test-estate-optimization` `8/8 done`, `archive/epic-agent-orchestration-optimization` `3/3 done`, `backlog` `5 planned, 1 done`), `tickets.py trace archive/epic-agent-orchestration-optimization` (`0` `dangling_covers`), `lint_spine.py --workspace docs/architecture` (`0` findings), `lint_agent_governance.py` (`AGENTS.md=3736 B`, `0` drift), `check_agent_rules.py`, and `diff-cover` (`No lines with coverage information in this diff`, exit `0`).

## Plan Change Log

- **2026-12-10:** Added `# type: ignore[import-untyped]` and `test_v6_and_closed_v7_archive_isolation_hygiene()` in `tests/unit/tooling/test_generate_capabilities_index.py` plus 2 archive assertions in `test_e2e_campaign_artifacts_hygiene.py` to satisfy `mypy --strict` and `lint_tests.py` without modifying `scripts/lint_tests_ratchet.json`.
- **2026-12-10:** Updated local gitignored `.secrets.baseline` for 2 audited historical `Secret Keyword` mentions inside immutable moved v6 docs (`archive-v6/research/architecture-decoupling-audit-2026-10-28.md:139` and `archive-v6/sprint-change-proposal-2026-10-27.md:472`) so `detect-secrets` passes without altering archived files.

## Review Triage Log

- **Pass 1 (`thorough`: `arch-orcia` [pro], `edge-case-hunter` [flash], `verification-gap` [flash])**:
  - `medium` (`patch`, all 3 lenses): `scripts/agent_check_lib/token_parser.py:32-38` & `tests/unit/tooling/test_agent_token_report.py:293-298` — `R_READ_02_PATH_RE` omitted `bmad/archive/` (newly added to `AGENTS.md` `[R-READ-02]`) and retained retired `epics\.md$|`. **Fixed** (`bmad/archive/` added, `epics\.md$|` removed, positive `bmad/archive/` + negative `bmad/backlog/` cases added in `test_agent_token_report.py`).
  - `high`/`low` (`patch`, all 3 lenses): `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md:14,79` — hardcoded workstation `file://` URIs remained on `DESIGN.md` (`:14`), deleted `draft-ux-principes-et-architecture-2026-10-30.md` (`:79`), and `mockups/visual-explorations-2.html` (`:79`). **Fixed** (relative links for `DESIGN.md` and `mockups/visual-explorations-2.html`; dropped broken link to deleted draft).
  - `medium` (`patch`, `edge-case-hunter` + `verification-gap`): `tests/unit/tooling/test_generate_capabilities_index.py` — `test_v6_and_closed_v7_archive_isolation_hygiene()` omitted explicit assertions for archived `*-status*.yaml`, `epics*`, `migration-v7`, `test-optimization-2026-11-27`, `3-2s-dbos-spike-report.md`, `ORC-01 to ORC-03`, archived `tickets/tickets.toml`, `rework-from-exemple-2026-10-30.md`, and zero `file://` links. **Fixed** (13 assertions added).
  - `low` (`defer`, `arch-orcia`): `infra/scripts/uj_e2e_coverage.py:14-20` — `PLAYWRIGHT_RESULTS_PATH` default points to removed `e2e-campaign-epic-24/playwright-results.json` (safe no-op today since `load_failed_e2e_specs()` returns `set()` when absent; defer rewiring default constant).
  - `low` (`defer`, `verification-gap`): `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py:33-45` — optional `live_artifacts_root.glob("e2e-campaign-*")` check deferred (`e2e-campaign-ci` may exist during CI runs).

## Design Notes

- Keep `infra/scripts/uj_e2e_coverage.py` untouched unless `test_uj_e2e_coverage_gate.py` fails, since `load_failed_e2e_specs()` already returns `set()` when the fallback `playwright-results.json` is absent.
- `R_READ_02_PATH_RE` in `token_parser.py` still matches archived `sprint-status*.yaml` via `archive-v6/` after removing the standalone `sprint-status-epics-01-32-archive\.yaml$|` alternative.

## Verification

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_site_catalog_sync.py --no-cov -q` -- expected: exit `0`, all pass.
- `.venv/bin/python scripts/agent_search.py "sprint-status" --path .github .pre-commit-config.yaml AGENTS.md README.md _bmad apps/api apps/worker packages infra scripts/agent_check.py scripts/agent_check_lib scripts/check_agent_rules.py scripts/lint_agent_governance.py scripts/generate_capabilities_index.py tests docs/architecture docs/agent-playbooks docs/product docs/help docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md docs/implementation-artifacts/bmad/backlog docs/planning-artifacts/prds docs/planning-artifacts/ux-designs` -- expected: `0` hits.
- `.venv/bin/python _bmad/method/scripts/tickets.py status archive/epic-test-estate-optimization` -- expected: exit `0`, `8/8 done`.
- `.venv/bin/python _bmad/method/scripts/tickets.py status archive/epic-agent-orchestration-optimization` -- expected: exit `0`, `3/3 done`.
- `.venv/bin/python _bmad/method/scripts/tickets.py status backlog` -- expected: exit `0`, `5 planned, 1 done`.
- `.venv/bin/python _bmad/method/scripts/tickets.py trace archive/epic-agent-orchestration-optimization` -- expected: exit `0`, `dangling_covers: []`.
- `.venv/bin/python _bmad/method/scripts/tickets.py trace` -- expected: exit `0`, `backlog.clean: true`.
- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` -- expected: exit `0`, `"ok": true`, `"total_findings": 0`.
- `.venv/bin/python scripts/lint_agent_governance.py` -- expected: exit `0`, `AGENTS.md <= 4096 B`, `0` drift.
- `.venv/bin/python scripts/check_agent_rules.py` -- expected: exit `0`.
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0`.
- `pnpm site:sync && pnpm site:check` -- expected: exit `0`.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend / Consolidate | `tests/unit/tooling/test_agent_token_report.py`, `tests/unit/tooling/test_generate_capabilities_index.py`, `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py` | Retires obsolete live-`sprint-status` test, updates E2E campaign hygiene root to `archive-v6/`, locks `R_READ_02` coverage on `archive-v6/sprint-status*.yaml`, and maintains `diff-cover >= 80%`. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI code changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling and documentation checks only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI routes or component behavior changed. |

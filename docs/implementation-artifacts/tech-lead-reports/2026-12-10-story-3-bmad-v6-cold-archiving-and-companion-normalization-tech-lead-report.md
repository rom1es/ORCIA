---
date: 2026-12-10
story: "3"
domain: "BMAD v6 Cold Archiving, Closed v7 Epics & Companion Normalization (chore)"
summary: "Archive closed BMAD v6 artifacts and sprint-status files into archive-v6/, promote docs/strategy/strategie-agentique-hybride.md, archive closed v7 epics into bmad/archive/, and normalize living UX/Spine companions."
status: done
route: dispatch
baseline_commit: "aca3c1db73e89c95d3afb6d58bf4c9cfd2a0ec9d" # pragma: allowlist secret
review_loop_iteration: 0
---

# 3 — BMAD v6 Cold Archiving, Closed v7 Epics, and Companion Normalization

- **Date**: 2026-12-10
- **Story / Sprint Key**: `3` (`epic-bmad-v6-to-v7-artifacts-cleanup`)
- **Capability(ies)**: `REQ-07`, `REQ-08`, `REQ-09`, `REQ-10`, `REQ-11`
- **Author / Context**: Isolate closed BMAD v6 artifacts and legacy `sprint-status*.yaml` trackers into `docs/implementation-artifacts/archive-v6/`, remove tracked `playwright-results.json`, promote `docs/strategy/strategie-agentique-hybride.md`, fix `epic-agent-orchestration-optimization.md` (`ORC-01 to ORC-03`, `REQ-09..REQ-13`) and archive both closed v7 epics into `bmad/archive/`, normalize living UX/Spine companions, and retire active `sprint-status.yaml` dependencies. | Risk: Standard (`medium`)
- **Associated Commits**: `fb9df28d`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
- **Traces**: `REQ-07`, `REQ-08`, `REQ-09`, `REQ-10`, `REQ-11`, `OKR-1`, `OKR-2`, `OKR-3`, `INV-1`, `INV-2`, `INV-3`, `INV-4`

**Problem:** Closed BMAD v6 planning/implementation artifacts, legacy `sprint-status*.yaml` files, closed v7 epics, and closed research files still sit alongside active v7.2 artifacts; `epic-agent-orchestration-optimization.md` omits `ORC-03` (`REQ-09..REQ-13`); UX companions remain `status: draft` with pre-archive `sources:` links; and active tests/configs still depend on `sprint-status.yaml`.

**Approach:** Execute in three bounded lots:
1. **Lot 1**: Cold-archive v6 artifacts via `git mv` into `docs/implementation-artifacts/archive-v6/`, remove `e2e-campaign-epic-24/playwright-results.json`, and promote `docs/strategy/strategie-agentique-hybride.md`.
2. **Lot 2**: Fix `epic-agent-orchestration-optimization.md` (`ORC-01 to ORC-03`, `REQ-09..REQ-13`), remove empty `epic-test-estate-optimization/deferred-work.md`, move both closed v7 epics into `docs/implementation-artifacts/bmad/archive/`, and normalize `DESIGN.md`, `EXPERIENCE.md`, and `ARCHITECTURE-SPINE.md`.
3. **Lot 3**: Retire active `sprint-status.yaml` dependencies across `AGENTS.md`, templates, `capabilities.yaml`, `bmad/backlog/`, `token_parser.py`, and tooling tests.

### 1.2 Exploration, Test Reuse Inventory & Technical Debt
- **Deterministic Scout Pack**: Generated `.agent_check/tmp/scout_pack-story-bmad-v6-cold-archiving-closed-v7-epics-and-companion-normali.md` (`4,709 B`, `7` targets).
- **Boundaries (`Always`)**: `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); `AGENTS.md <= 4,096 B`; bounded reads on `capabilities.yaml` (`R-READ-02`); `bmad/backlog/` `#1`–`#5` planned and `#6` done preserved.
- **Boundaries (`Never`)**: Do not modify `prd-ORCIA-2026-10-24/`, `ux-ORCIA-2026-10-24/` folder path, historical archived content, `tech-lead-reports/` (Story 4 scope), `scripts/tlr_index_legacy.json`, or the 4 pre-existing staged UX deletions; never push to remote.

### 1.3 Acceptance Criteria
- **REQ-07**: Closed v6 specs, retros, campaigns (`e2e-campaign-epic-21..24/`), `test-optimization-2026-11-27/`, `migration-v7/`, `3-2s-dbos-spike-report.md`, `epics*`, `sprint-change-proposal-*`, and `sprint-status*.yaml` moved via `git mv` into `archive-v6/`, empty `archive/` removed, and `playwright-results.json` removed via `git rm`.
- **REQ-08**: Retired v6 `sprint-status` test removed, `agent_search.py "sprint-status"` yields `0` active hits outside `archive-v6/` test fixtures, `AGENTS.md <= 4,096 B`, and `R_READ_02_PATH_RE` covers both `archive-v6/` and `bmad/archive/`.
- **REQ-09**: `epic-agent-orchestration-optimization.md` updated to `ORC-01 to ORC-03` (`REQ-09..REQ-13`), empty `deferred-work.md` removed, both closed v7 epics moved to `bmad/archive/`, and `tickets.py status` / `tickets.py trace archive/epic-agent-orchestration-optimization` succeed (`0` `dangling_covers`).
- **REQ-10 & REQ-11**: `DESIGN.md` and `EXPERIENCE.md` set to `status: active`, `docs/strategy/strategie-agentique-hybride.md` promoted, closed `research/*` and `product-brief.md` archived, `ARCHITECTURE-SPINE.md` and `EXPERIENCE.md` links repaired, and `lint_spine.py --workspace docs/architecture` reports `0` findings.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Expected Behavior |
|---|---|---|
| REQ-07 | v6 cold archiving & debris removal | All closed v6 artifacts moved via `git mv` to `archive-v6/`; `playwright-results.json` removed; empty `archive/` removed |
| REQ-08 | `sprint-status.yaml` retirement | Active configs, templates, backlog, `token_parser.py`, and tests drop live `sprint-status.yaml` deps; `R_READ_02_PATH_RE` covers `archive-v6/` & `bmad/archive/` |
| REQ-09 | Closed v7 epics archive | `ORC-01 to ORC-03` + `REQ-09..REQ-13` documented; `deferred-work.md` removed; `tickets.py status archive/<epic>` passes |
| REQ-10, REQ-11 | Companions & strategy promotion | `DESIGN.md` & `EXPERIENCE.md` `status: active`; strategy at `docs/strategy/strategie-agentique-hybride.md`; zero `file://` links in `EXPERIENCE.md` or `ARCHITECTURE-SPINE.md` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- `scripts/agent_check_lib/token_parser.py`: Remove retired `sprint-status-epics-01-32-archive\.yaml$|` and `epics\.md$|` alternatives from `R_READ_02_PATH_RE`, and add `bmad/archive/` alongside `archive-v6/`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/{DESIGN.md,EXPERIENCE.md}`: Set `status: active`, update `updated:` to `2026-12-10`, repair `sources:` and line 79 research/mockup relative links, and drop the broken link to deleted `draft-ux-principes-et-architecture-2026-10-30.md`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend / Consolidate | `tests/unit/tooling/test_agent_token_report.py`, `tests/unit/tooling/test_generate_capabilities_index.py`, `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py` | Retires obsolete live-`sprint-status` test, verifies v6/v7 archive isolation & `status: active` companions, updates E2E campaign hygiene root to `archive-v6/`, and tests `R_READ_02_PATH_RE` on `archive-v6/` and `bmad/archive/`. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI logic modified. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector schema changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling and documentation checks only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF surface changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI routes or component behavior changed. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
Commit `fb9df28d` touched `195` files (`+260 / -2,926`, predominantly `100%` `git mv` renames into `docs/implementation-artifacts/archive-v6/`, `docs/implementation-artifacts/bmad/archive/`, and `docs/strategy/strategie-agentique-hybride.md`, plus `git rm` of `e2e-campaign-epic-24/playwright-results.json` and `epic-test-estate-optimization/deferred-work.md`):

| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `AGENTS.md` | Modified | `+3 / -3` |
| `docs/architecture/ARCHITECTURE-SPINE.md` | Modified | `+2 / -2` |
| `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/archive/epic-agent-orchestration-optimization/epic-agent-orchestration-optimization.md` | Relocated + Modified | `+126` lines (`80%` rename) |
| `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur.md` | Modified | `+0 / -1` |
| `docs/implementation-artifacts/bmad/backlog/tickets.toml` | Modified | `+6 / -6` |
| `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-bmad-v6-cold-archiving-closed-v7-epics-and-companion-normali-plan.md` | Created | Story 3 plan (`status: done`) |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/DESIGN.md` | Modified | `+2 / -2` |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` | Modified | `+5 / -5` |
| `docs/product/capabilities.yaml` | Modified | `+1 / -1` |
| `scripts/agent_check_lib/token_parser.py` | Modified | `+3 / -3` |
| `tests/unit/tooling/test_agent_token_report.py` | Modified | `+8 / -0` |
| `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py` | Modified | `+10 / -11` |
| `tests/unit/tooling/test_generate_capabilities_index.py` | Modified | `+68 / -39` |

Also updated local gitignored `.secrets.baseline` for 2 audited historical false positives inside moved immutable v6 docs (`archive-v6/research/architecture-decoupling-audit-2026-10-28.md:139`, `archive-v6/sprint-change-proposal-2026-10-27.md:472`).

### 3.2 Quantitative Metrics & Static Quality
- **Gate Profile (`post-fixer`)**: `PASS` (`7/7` checks: `ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`, `site-check`)
- **Static Suite (`agent_check.py static`)**: `PASS` (`13` gates in `121.83s`)
- **Executable `diff-cover` (`scripts/agent_check_lib`)**: `PASS` (exit `0`; `No lines with coverage information in this diff` because changes are inside multi-line regex string literal `R_READ_02_PATH_RE`)
- **Governance & Spine**:
  - `lint_spine.py --workspace docs/architecture`: `PASS` (`"ok": true`, `"total_findings": 0`)
  - `lint_agent_governance.py`: `PASS` (`AGENTS.md=3736 B (<= 4096 B), 0 drift`)
  - `check_agent_rules.py`: `PASS` (`AGENTS.md=3736 B`, `always-on=3747 B (<= 20480 B)`)
  - `tickets.py status archive/epic-test-estate-optimization`: `8/8 done`
  - `tickets.py status archive/epic-agent-orchestration-optimization`: `3/3 done` (`tickets.py trace`: `0` `dangling_covers`)
  - `tickets.py status backlog`: `5 planned, 1 done` (`backlog.clean: true`)

### 3.3 Scoped AD-17 Verification & Test Delta
- `.venv/bin/pytest tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py tests/unit/tooling/test_agent_token_report.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_lint_tests_ratchet.py tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_site_catalog_sync.py --no-cov -q` -> **103 passed** (exit `0`).
- `.venv/bin/python scripts/agent_search.py "sprint-status" --path ...`: `0` active hits across configs, CI, docs, templates, backlog, and scripts (`2` test assertions in `tests/unit/tooling/test_agent_token_report.py` covering `archive-v6/`).

### 3.4 Review Triage Summary
- **Lenses Ran (`thorough`)**: `arch-orcia` (`pro`), `edge-case-hunter` (`flash`), `verification-gap` (`flash`)
- **Patched (`Pass 1`, re-verified via stateless `bmad-fixer-worker` + `gate --profile post-fixer` `7/7`)**:
  1. `scripts/agent_check_lib/token_parser.py:32-38` & `tests/unit/tooling/test_agent_token_report.py`: Added `bmad/archive/` to `R_READ_02_PATH_RE`, removed retired `epics\.md$|`, and added positive `bmad/archive/` + negative `bmad/backlog/` test cases.
  2. `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md:14,79`: Replaced remaining machine-specific `file://` URIs on `DESIGN.md` and `mockups/visual-explorations-2.html` with relative links, and dropped the dangling link to deleted `draft-ux-principes-et-architecture-2026-10-30.md`.
  3. `tests/unit/tooling/test_generate_capabilities_index.py`: Strengthened `test_v6_and_closed_v7_archive_isolation_hygiene()` with 13 explicit assertions covering archived `*-status*.yaml`, `epics*`, `migration-v7`, `test-optimization-2026-11-27`, `3-2s-dbos-spike-report.md`, `ORC-01 to ORC-03`, archived `tickets/tickets.toml`, `rework-from-exemple-2026-10-30.md`, and zero `file://` links.
- **Deferred (`low`)**:
  1. `infra/scripts/uj_e2e_coverage.py:14-20`: `PLAYWRIGHT_RESULTS_PATH` default points to removed `e2e-campaign-epic-24/playwright-results.json` (safe no-op today since `load_failed_e2e_specs()` returns `set()` when absent; defer rewiring default constant).
  2. `tests/unit/tooling/test_e2e_campaign_artifacts_hygiene.py:33-45`: Optional `live_artifacts_root.glob("e2e-campaign-*")` assertion deferred (`e2e-campaign-ci` may exist during CI runs).

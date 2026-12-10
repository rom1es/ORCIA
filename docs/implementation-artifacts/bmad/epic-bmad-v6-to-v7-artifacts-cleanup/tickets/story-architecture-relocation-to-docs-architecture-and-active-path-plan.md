---
title: 'Architecture Relocation to docs/architecture and Active Path Rewrite'
type: chore
ticket: '2'
created: '2026-12-10'
status: built
baseline_revision: 'de8f2eed762ab8d1df82e9cdcf396930c5e4598c'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [arch-orcia, edge-case-hunter, verification-gap]
review_loop_iteration: 0
context:
  - docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md
  - .github/workflows/ci.yml
  - .pre-commit-config.yaml
  - scripts/agent_check_lib/gate_contracts.py
  - infra/scripts/sync_site_catalog.py
  - packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py
  - tests/unit/tooling/test_deterministic_gate_runner.py
  - AGENTS.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** Living architecture SSOT files still reside under `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/`, forcing CI, pre-commit, guardrails, site-catalog sync, `orcia-core` Process 6 FAQ lookup, BMAD rules, and active backlog tickets to hardcode a dated planning path.

**Approach:** Split execution into two bounded lots (`<= 12` edited files/lot): Lot 1 moves living architecture assets via `git mv` to `docs/architecture/` and `validation-report-2026-10-27.md` to `archive-v6/reviews/`, re-levels internal links, and updates active backlog spine refs; Lot 2 rewrites active CI/pre-commit/BMAD/code/test references, adds Process 6 FAQ resolution tests, and syncs `/showcase`.

## Boundaries & Constraints

**Always:** `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); preserve `scripts/lint_spine.py` untouched (dynamic `--workspace`); keep `architecture.md` reads bounded (`R-READ-02`); keep all edited Python files `<= 400` L and `diff-cover >= 80%`.

**Never:** Touch immutable `tech-lead-reports/`, v6 artifacts (`epics.md`, `epics/`, `sprint-change-proposal-*`, `research/`, Story 3–4 scope), `prd-ORCIA-2026-10-24/`, `ux-ORCIA-2026-10-24/`, or `validation-report-2026-10-27.md` content; push to remote.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-04 | Living architecture & review relocation | `git mv` from `architecture-ORCIA-2026-10-24/` | `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md,adr/}` & `archive-v6/reviews/validation-report-2026-10-27.md` exist; `docs/planning-artifacts/architecture/` removed | Non-empty legacy dir fails cleanup |
| REQ-05 | Active path rewrite & zero residual refs | `agent_search.py` on active code, CI, configs, BMAD, backlog, tests | Zero `architecture-ORCIA-2026-10-24` hits in active paths; `SPINE_WORKSPACE_REL == "docs/architecture"` | Residual active hit fails verification |
| REQ-05 (`orcia-core`) | Process 6 FAQ lookup | `repo_root` with `docs/architecture/faq-architecture-modele-metier.md` vs legacy-only path | Resolves `docs/architecture/faq-architecture-modele-metier.md` (`present`); legacy-only path reports `missing` without fallback file | Falls back to `spaces-sources.md` only when FAQ absent |
| REQ-06 | Re-leveled links & spine/site parity | `lint_spine.py --workspace docs/architecture` & `pnpm site:check` | `ok: true`, `total_findings: 0`; `pnpm site:sync && pnpm site:check` exits `0`; relative links `../testing-strategy.md` & `../../infra/...` resolve | Non-zero finding or catalog drift fails gate |

</frozen-after-approval>

## Code Map

- `docs/architecture/` (Lot 1 target) -- receives `ARCHITECTURE-SPINE.md` (L18 `companions`), `architecture.md` (L7 `spine_ref`, L464 `../testing-strategy.md`), `faq-architecture-modele-metier.md` (L7 `architecture_ref`, L30 `../../infra/migrations/versions/0002_story_1_2_auth_org_workspaces_permissions.py`), and `adr/` (26 files).
- `docs/implementation-artifacts/archive-v6/reviews/validation-report-2026-10-27.md` (Lot 1) -- moved read-only via `git mv`.
- `docs/implementation-artifacts/bmad/backlog/{tickets.toml,story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur.md,story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md}` (Lot 1) -- rewrite active spine ref to `docs/architecture/ARCHITECTURE-SPINE.md`.
- `.github/workflows/ci.yml` (L56), `.pre-commit-config.yaml` (L38), `AGENTS.md` (L27), `_bmad/custom/bmad-code-review.toml` (L33), `_bmad/custom/rules.toml` (L103) (Lot 2) -- point spine workspace/path to `docs/architecture`.
- `scripts/agent_check_lib/gate_contracts.py` (L11) -- `SPINE_WORKSPACE_REL = "docs/architecture"` (imported by `gate_runner.py`, `static_gates.py`, `test_agent_check_runner_exec_and_gates.py`).
- `infra/scripts/sync_site_catalog.py` (L45-L52) -- `SPINE_PATH = REPO_ROOT / "docs" / "architecture" / "ARCHITECTURE-SPINE.md"`.
- `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` (L64-L68) -- `faq_file = root / "docs/architecture/faq-architecture-modele-metier.md"`.
- `tests/unit/tooling/test_deterministic_gate_runner.py` (L87) & `tests/unit/test_help_orcia_docs_workflow_count.py` (41 L) -- update parametrized spine path and add Process 6 FAQ lookup test.

## Tasks & Acceptance

**Lot 1 (Mechanical Move & Internal/Backlog Links):**
- [x] `docs/architecture/` & `docs/implementation-artifacts/archive-v6/reviews/` -- `git mv` living assets & validation report; `rmdir` empty `docs/planning-artifacts/architecture/` -- REQ-04, INV-2.
- [x] `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md}` -- update frontmatter refs & re-level `../testing-strategy.md` + `../../infra/migrations/...` via bounded edits -- REQ-06.
- [x] `docs/implementation-artifacts/bmad/backlog/{tickets.toml,story-purge-...md,story-purge-...-plan.md}` -- rewrite spine refs to `docs/architecture/ARCHITECTURE-SPINE.md` -- REQ-05.

**Lot 2 (Active Paths, Core Runtime, Tests & Showcase Sync):**
- [x] `.github/workflows/ci.yml`, `.pre-commit-config.yaml`, `AGENTS.md`, `_bmad/custom/{bmad-code-review.toml,rules.toml}` -- rewrite spine workspace/path refs to `docs/architecture` -- REQ-05.
- [x] `scripts/agent_check_lib/gate_contracts.py`, `infra/scripts/sync_site_catalog.py`, `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` -- update `SPINE_WORKSPACE_REL`, `SPINE_PATH`, and `faq_file` to `docs/architecture/` -- REQ-05.
- [x] `tests/unit/tooling/test_deterministic_gate_runner.py`, `tests/unit/test_help_orcia_docs_workflow_count.py` -- update spine path fixture & add Process 6 FAQ resolution test (new path, legacy-only missing, real repo) -- REQ-05, AD-17.
- [x] `pnpm site:sync` (`apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`) -- regenerate and verify `--check` -- REQ-06.

**Acceptance Criteria:**
- REQ-04: WHEN relocation completes, `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md,adr/}` and `archive-v6/reviews/validation-report-2026-10-27.md` shall exist and `docs/planning-artifacts/architecture/` shall be removed.
- REQ-05: WHEN `agent_search.py` scans active code, CI, configs, BMAD custom rules, tests, and backlog, `architecture-ORCIA-2026-10-24` shall yield `0` hits and Process 6 FAQ lookup shall load `docs/architecture/faq-architecture-modele-metier.md`.
- REQ-06: WHEN `lint_spine.py --workspace docs/architecture`, `pnpm site:check`, and `agent_check.py static` run, each shall exit `0` with zero findings.

## Implementation Notes

- Executed via 2 sequential `bmad-dev-worker` (`flash`) lots: Lot 1 relocated `ARCHITECTURE-SPINE.md`, `architecture.md`, `faq-architecture-modele-metier.md`, and `adr/` (26 files) to `docs/architecture/`, moved `validation-report-2026-10-27.md` to `docs/implementation-artifacts/archive-v6/reviews/`, removed empty `docs/planning-artifacts/architecture/`, re-leveled internal links, and updated 3 active backlog files; Lot 2 rewrote active CI, pre-commit, `AGENTS.md`, `_bmad/custom/*`, `gate_contracts.py`, `sync_site_catalog.py`, `_help_orcia_docs_workflow.py`, and 2 test files.
- `gate --profile post-worker` (`7/7`), `thorough` review (`arch-orcia`, `edge-case-hunter`, `verification-gap`), stateless `bmad-fixer-worker` (2 `verification-gap` patches), and `gate --profile post-fixer` (`7/7`) all passed.
- Verified `lint_spine.py --workspace docs/architecture` (`0` findings), `mypy --strict` (`966` files), `lint-imports` (`5 kept, 0 broken`), `diff-cover` (`100%` on `_help_orcia_docs_workflow.py`), `agent_check.py static` (`13` gates), `agent_search.py` (`0` active `architecture-ORCIA-2026-10-24` hits), and `pnpm site:sync && pnpm site:check` (`317` reports).

## Plan Change Log

## Review Triage Log

- **Pass 1 (`thorough`: `arch-orcia` [pro], `edge-case-hunter` [flash], `verification-gap` [flash])**: `0` high / `2` medium / `0` low / `0` false / `0` maybe-false:
  - `arch-orcia` (`pro`): `0` defects (`PASS` across hexagonal DAG, tenant/RBAC, SSRF/LLM, SQL, and Consolidate/Delete safety).
  - `edge-case-hunter` (`flash`): `0` defects (`[]`).
  - `medium` (`patch`, `verification-gap`): `scripts/agent_check_lib/gate_contracts.py:11` — `SPINE_WORKSPACE_REL` is only imported dynamically by `tests/unit/tooling/test_deterministic_gate_runner.py` and `test_agent_check_runner_exec_and_gates.py`, so a wrong value would silently skip `lint-spine` in `static_gates.py`/`gate_runner.py`. Fix: assert `SPINE_WORKSPACE_REL == "docs/architecture"` and `(Path(__file__).resolve().parents[3] / SPINE_WORKSPACE_REL / "ARCHITECTURE-SPINE.md").is_file()` in `tests/unit/tooling/test_deterministic_gate_runner.py`.
  - `medium` (`patch`, `verification-gap`): `tests/unit/test_help_orcia_docs_workflow_count.py:44-95` — `real_repo` case could pass via the `docs/help/fr/spaces-sources.md` fallback even if `docs/architecture/faq-architecture-modele-metier.md` were missing. Fix: in `mode == "real_repo"` assert `(Path(__file__).resolve().parents[2] / "docs" / "architecture" / "faq-architecture-modele-metier.md").is_file()` and add `"fallback_only"` case covering `docs/help/fr/spaces-sources.md` fallback explicitly.

## Design Notes

- Keep `ARCHITECTURE-SPINE.md` `sources:` (`product-brief.md`) untouched until Story 3 (`REQ-11`), keeping Story 2 strictly scoped to `REQ-04..06`.
- `scripts/lint_spine.py` accepts `--workspace` dynamically and needs zero edits.

## Verification

**Commands:**
- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` -- expected: exit `0`, `"ok": true`, `"total_findings": 0`.
- `.venv/bin/mypy --strict packages/orcia-core packages/orcia-connectors apps/api apps/worker` -- expected: exit `0`.
- `.venv/bin/lint-imports` -- expected: exit `0`.
- `.venv/bin/pytest tests/unit/test_help_orcia_docs_workflow_count.py tests/unit/test_epic_11_story_11_5_help_generator_and_validator.py tests/unit/test_site_catalog_sync.py tests/unit/tooling/test_deterministic_gate_runner.py tests/unit/tooling/test_agent_check_runner_exec_and_gates.py tests/unit/tooling/test_lint_spine.py --no-cov -q` -- expected: exit `0`, all pass.
- `.venv/bin/python scripts/agent_search.py "architecture-ORCIA-2026-10-24" --path .github .pre-commit-config.yaml AGENTS.md README.md _bmad .agents apps packages infra scripts tests docs/architecture docs/agent-playbooks docs/product docs/help docs/site-catalog docs/implementation-artifacts/bmad/backlog` -- expected: `0` hits.
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0`.
- `pnpm site:sync && pnpm site:check` -- expected: exit `0`.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_help_orcia_docs_workflow_count.py`, `tests/unit/tooling/test_deterministic_gate_runner.py` | Proves Process 6 FAQ resolution under `docs/architecture/` and `should_trigger_site_check` spine path; `diff-cover >= 80%`. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI logic changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic path resolution verified in L1a unit suite. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF surface changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI routes or component behavior changed. |

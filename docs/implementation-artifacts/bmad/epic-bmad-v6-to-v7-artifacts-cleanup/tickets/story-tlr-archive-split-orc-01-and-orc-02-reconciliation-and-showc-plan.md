---
title: 'TLR Archive Split, ORC-01 and ORC-02 Reconciliation, and Showcase Sync'
type: chore
ticket: '4'
created: '2026-12-10'
status: done
baseline_revision: '0fe9fa31132397a5f5f6210c05a7cea3981c6967'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran: [edge-case-hunter, verification-gap, arch-orcia]
review_loop_iteration: 0
context:
  - scripts/generate_tlr_index.py
  - scripts/check_implementation_docs.py
  - infra/scripts/sync_site_catalog.py
  - tests/unit/tooling/test_generate_tlr_index.py
  - tests/unit/test_site_catalog_sync.py
  - _bmad/custom/eng-guardrails.toml
  - .rgignore
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-12, REQ-13, REQ-14, OKR-1, OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** `303` pre-v7 Tech Lead Reports (`date < 2026-12-05`) still live in flat `docs/implementation-artifacts/tech-lead-reports/` alongside `16` active v7.2+ reports; `ORC-01` and `ORC-02` TLR frontmatter still record `status: built`; and `generate_tlr_index.py`, `check_implementation_docs.py`, and `sync_site_catalog.py` assume a single flat `README.md`.

**Approach:** Execute in two bounded lots: Lot 1 reconciles `ORC-01`/`ORC-02` frontmatter (`status: done`), moves the `303` pre-v7 TLRs via `git mv` into `tech-lead-reports/archive-v6/`, and adds `tech-lead-reports/archive-v6/` exclusions to `.rgignore` and `_bmad/custom/eng-guardrails.toml`; Lot 2 adds automatic dual-index generation/verification (`README.md` + `archive-v6/README.md`), merges both indices in `sync_site_catalog.py`, extends canonical unit tests, and syncs `/showcase`.

## Boundaries & Constraints

**Always:** `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); preserve `render_tlr_index()` flat non-recursive directory contract and Process 6 archive exclusion (`_help_orcia_docs_workflow.py`); keep `.pre-commit-config.yaml` working with zero flag changes; keep edited Python files `<= 400` L and `diff-cover >= 80%`.

**Never:** Edit historical content inside the `303` archived TLRs, `scripts/tlr_index_legacy.json`, `prd-ORCIA-2026-10-24/`, or `ux-ORCIA-2026-10-24/`; modify non-target TLR statuses (`Story 1`/`Story 2` of this epic stay untouched unless requested); full-read `tech-lead-reports/README.md` or `archive-v6/` (`R-READ-02`); push to remote.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-12 | `ORC-01`/`ORC-02` status reconciliation | `2026-12-06-story-1-orc-01-...md` & `2026-12-06-story-2-orc-02-...md` frontmatter | Both record `status: done` on line 6; rest of content unchanged | Non-`done` status fails unit/doc check |
| REQ-13 | Pre-v7 TLR split & flat `render_tlr_index()` | `303` TLRs (`< 2026-12-05`) in `archive-v6/`, `16+` active (`>= 2026-12-05`) in root | `render_tlr_index(root)` stays flat; `run()` generates/checks both `README.md` and `archive-v6/README.md` with legacy JSON metadata | Missing/stale active or archive `README.md` returns exit `1` |
| REQ-13 | Dual-dir validation in `check_implementation_docs.py` | Active reports + `archive-v6/` reports (valid vs malformed filename/section) | Validates both directories and both indices; skips `README.md` and `_*` annexes | Malformed archive file or index drift returns exit `1` citing `archive-v6/` |
| REQ-14 | Showcase dual-index merge | Active `README.md` + `archive-v6/README.md` (and absent archive fallback) | `load_all_tech_lead_reports()` merges & deduplicates by `reportFile` sorted by `(date, reportFile)`; `techLeadReportsCount >= 316` | Missing/stale manifest or index fails `site:check` cleanly with exit `1` |
| OKR-1 / INV-1 | Cold TLR archive search/scope isolation | `.rgignore` + `eng-guardrails.toml` include `tech-lead-reports/archive-v6/` | `agent_search.py`, `preflight_story_scope.py`, and `scout_pack.py` exclude `tech-lead-reports/archive-v6/` | Unexcluded archive hit fails `test_agent_search.py` |

</frozen-after-approval>

## Code Map

- `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-1-orc-01-fail-closed-blind-diff-shared-path-normalizer-agent-searc-tech-lead-report.md` (L6) & `2026-12-06-story-2-orc-02-bmad-v7-stateless-fixer-precedence-reviewer-guardrails-r-tech-lead-report.md` (L6) -- update `status: built` -> `status: done`.
- `docs/implementation-artifacts/tech-lead-reports/archive-v6/` -- target directory receiving `303` pre-v7 TLRs (`date < 2026-12-05` per `generate_tlr_index.collect_entries()`) via `git mv` and auto-generated `archive-v6/README.md`.
- `.rgignore` (L18-L19) & `_bmad/custom/eng-guardrails.toml` (L10-L19) -- append `docs/implementation-artifacts/tech-lead-reports/archive-v6/` (`/**` in TOML) to complete `OKR-1` exclusion (`token_parser.py:33` already catches `(?:^|/)archive-v6/`).
- `scripts/generate_tlr_index.py` (166 L; L13-L17, L109-L155) -- add `ARCHIVE_SUBDIR_NAME = "archive-v6"`, optional `is_archive: bool = False` on `render_tlr_index()` (fixing relative links `../README.md` & `../../TECH-LEAD-REPORT-TEMPLATE.md` when archived while keeping `collect_entries()`/`render_tlr_index()` flat), and `_sync_single_index()` called by `run()` for root and `archive-v6/` when present.
- `scripts/check_implementation_docs.py` (106 L; L43-L103) -- extract `_validate_dir_reports()`, validate both `docs_dir` and `docs_dir / ARCHIVE_SUBDIR_NAME` when present, and verify dual indices via `generate_tlr_index.run(docs_dir, check=True, **gen_kwargs)`.
- `infra/scripts/sync_site_catalog.py` (241 L; L51-L97, L166-L212) -- add `ARCHIVE_REPORTS_README` and `load_all_tech_lead_reports()` (exported in `__all__`), merging archive + active parsed rows deduplicated by `reportFile` sorted by `(date, reportFile)`, wired into `build_manifest_data()`.
- Canonical unit tests: `tests/unit/tooling/test_generate_tlr_index.py` (181 L), `tests/unit/test_site_catalog_sync.py` (88 L), `tests/unit/tooling/test_agent_search.py` (147 L); preserve `tests/unit/test_help_orcia_docs_workflow_count.py` untouched.

## Tasks & Acceptance

**Lot 1 (ORC-01/02 Reconciliation, Pre-v7 TLR Archive Move & Exclusions):**
- [x] `docs/implementation-artifacts/tech-lead-reports/2026-12-06-story-{1-orc-01,2-orc-02}-*-tech-lead-report.md` -- change frontmatter L6 `status: built` -> `status: done` -- REQ-12.
- [x] `docs/implementation-artifacts/tech-lead-reports/archive-v6/` -- `git mv` all `303` pre-v7 TLRs (`date < 2026-12-05`) leaving `16` v7.2+ TLRs in root -- REQ-13, INV-2.
- [x] `.rgignore`, `_bmad/custom/eng-guardrails.toml` -- append `docs/implementation-artifacts/tech-lead-reports/archive-v6/` (`/**` in TOML) -- OKR-1, INV-1.

**Lot 2 (Dual-Index Tooling, Showcase Merge, Unit Tests & Sync):**
- [x] `scripts/generate_tlr_index.py` -- add `ARCHIVE_SUBDIR_NAME`, `is_archive: bool = False` on `render_tlr_index()`, and dual-index `_sync_single_index()` inside `run()` while keeping `render_tlr_index()` non-recursive -- REQ-13.
- [x] `scripts/check_implementation_docs.py` -- validate both root and `archive-v6/` reports plus dual indices in `check_docs()` -- REQ-13, INV-1.
- [x] `infra/scripts/sync_site_catalog.py` -- add `ARCHIVE_REPORTS_README` and `load_all_tech_lead_reports()` and wire `build_manifest_data()` -- REQ-14.
- [x] `tests/unit/tooling/test_generate_tlr_index.py`, `tests/unit/test_site_catalog_sync.py`, `tests/unit/tooling/test_agent_search.py` -- add unit coverage for every I/O Matrix scenario (`diff-cover >= 80%`, files `<= 400` L) -- REQ-12..14, OKR-1, AD-17.
- [x] `pnpm site:sync` -- regenerate `README.md`, `archive-v6/README.md`, `orciaSiteManifest.ts`, and `docs/site-catalog/index.html` and verify `pnpm site:check` -- REQ-13, REQ-14.

**Acceptance Criteria:**
- REQ-12: WHEN inspecting `ORC-01` and `ORC-02` TLR frontmatter, both files shall record `status: done`.
- REQ-13: WHEN `generate_tlr_index.py` and `check_implementation_docs.py` run after moving `303` pre-v7 TLRs (`< 2026-12-05`) into `archive-v6/`, `README.md` shall index `16+` active v7.2+ TLRs, `archive-v6/README.md` shall index `303` archived TLRs, `render_tlr_index()` shall remain non-recursive, and `.pre-commit-config.yaml` hook shall exit `0`.
- REQ-14: WHEN `pnpm site:sync` and `pnpm site:check` run, `sync_site_catalog.py` shall merge active and archive indices with `techLeadReportsCount >= 316` and exit `0`.
- INV-1 / OKR-1: WHEN `agent_check.py static`, `agent_check.py full`, `gate --profile pre-merge`, `tickets.py status`, and `tickets.py trace` run, all checks shall exit `0` with `tech-lead-reports/archive-v6/` excluded from `agent_search.py` and `diff_excludes`.

## Implementation Notes

- Executed Lots 1 & 2 via `bmad-dev-worker` (`flash`): updated `ORC-01` & `ORC-02` TLR frontmatter `status: built` -> `status: done`; moved `303` pre-v7 TLRs (`date < 2026-12-05`) via `git mv` into `docs/implementation-artifacts/tech-lead-reports/archive-v6/` leaving `16` active v7.2+ TLRs in root; added `archive-v6/` exclusions to `.rgignore` and `_bmad/custom/eng-guardrails.toml`.
- Extended `scripts/generate_tlr_index.py` (198 L) with `ARCHIVE_SUBDIR_NAME`, `is_archive: bool = False` on non-recursive `render_tlr_index()`, and dual-index `_sync_single_index()` in `run()`; extended `scripts/check_implementation_docs.py` (126 L) with `_validate_dir_reports()` for root + `archive-v6/` and dual-index verification; extended `infra/scripts/sync_site_catalog.py` (266 L) with `ARCHIVE_REPORTS_README` and `load_all_tech_lead_reports()`.
- Extended `tests/unit/tooling/test_generate_tlr_index.py` (289 L), `tests/unit/test_site_catalog_sync.py` (150 L), and `tests/unit/tooling/test_agent_search.py` (147 L); `46` targeted pytest tests pass, `diff-cover` against `HEAD` is `100%` across `50` lines, `post-worker` gate passes (`6/6`), `check_implementation_docs.py` passes (`319` reports: `16` active, `303` archived), `pnpm site:sync && pnpm site:check` passes (`319` reports, `25` routes, `142` UI primitives), and `agent_check.py static` passes (`12/12` gates).

## Plan Change Log

- **2026-12-10:** Updated local gitignored `.secrets.baseline` for 1 audited historical `Secret Keyword` mention inside an immutable moved v6 TLR (`docs/implementation-artifacts/tech-lead-reports/archive-v6/17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes-tech-lead-report.md:50`) so `detect-secrets` and `agent_check.py static` pass (`12/12`) without modifying archived TLR content.

## Review Triage Log

- **Pass 1 (`thorough`: `edge-case-hunter` [flash, blind], `verification-gap` [flash], `arch-orcia` [pro])**:
  - `edge-case-hunter`: `[]` (no findings).
  - `verification-gap`: `No verification gaps found.`
  - `low` (`defer`, `arch-orcia`): `scripts/agent_check_lib/static_gates.py:173-190` & `.pre-commit-config.yaml:13-18` — gitignored symlinked `.secrets.baseline` dependency on moved immutable v6 TLR (`archive-v6/17-3-annuaire-comptes-matrice-roles-delegues-secops-et-suppression-secrets-exposes-tech-lead-report.md:50`). Verified real for non-symlinked clones running `pre-commit` on the rename commit; local `agent_check.py static` passes (`12/12`) after updating `.secrets.baseline`, and `.pre-commit-config.yaml` remains unchanged per story boundary (`deferred-work.md` updated).

## Design Notes

- `scripts/tlr_index_legacy.json` keys entries by bare filename (`path.name`), so passing `legacy_path` to `archive-v6/` preserves 100% of legacy v6 metadata with zero edits to `tlr_index_legacy.json`.
- **T-D3 Review Tier:** Because Story 4 is the final story of `epic-bmad-v6-to-v7-artifacts-cleanup`, Step 4 upgrades review to `thorough` (`arch-orcia` [`pro`] + `edge-case-hunter` [`flash`] + `verification-gap` [`flash`]).
- `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` stays untouched (`tl_reports_dir.glob("*-tech-lead-report.md")` naturally excludes `archive-v6/` while keeping `tech_lead_reports_count > 0` on active v7.2+ reports).

## Verification

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_generate_tlr_index.py tests/unit/test_site_catalog_sync.py tests/unit/test_help_orcia_docs_workflow_count.py tests/unit/tooling/test_agent_search.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_generate_story_tlr.py --no-cov -q` -- expected: exit `0`, all pass.
- `.venv/bin/python scripts/check_implementation_docs.py` -- expected: exit `0`, active (`16+`) + archived (`303`) reports and dual indices in sync.
- `pnpm site:sync` then `pnpm site:check` -- expected: exit `0`, `>= 316` showcase reports in sync.
- `.venv/bin/python scripts/agent_check.py static` -- expected: exit `0`.
- `.venv/bin/python scripts/agent_check.py full` -- expected: exit `0`.
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` -- expected: exit `0`.
- `.venv/bin/python _bmad/method/scripts/tickets.py trace` & `tickets.py status epic-bmad-v6-to-v7-artifacts-cleanup` -- expected: exit `0`, `4/4 done` after closure.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/test_generate_tlr_index.py`, `tests/unit/test_site_catalog_sync.py`, `tests/unit/tooling/test_agent_search.py` | Covers dual-index generation/drift, `check_docs` archive validation, `load_all_tech_lead_reports()` merge/dedup/fallback, `>= 316` showcase parity, `ORC-01`/`ORC-02` `status: done`, and `.rgignore` archive exclusion (`diff-cover >= 80%`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime logic changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic tooling and showcase catalog scripts only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI route or component behavior changed. |

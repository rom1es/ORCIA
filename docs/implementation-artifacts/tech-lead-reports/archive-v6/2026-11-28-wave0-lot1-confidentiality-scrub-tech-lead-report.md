---
date: 2026-11-28
story: "WAVE0-LOT1-D10"
domain: "confidentiality-scrub-hygiene (hygiene)"
summary: "Repository-wide confidentiality scrub (zero-grep contract for legacy tokens), pack/VSM/TLR renames, derived manifest regeneration, and deterministic tooling hygiene test."
status: done
route: direct
baseline_commit: "4efc008"
---

# WAVE0-LOT1-D10 — Repository-Wide Confidentiality Scrub (`D10` / `WIP-UX-10`)

- **Date**: 2026-11-28
- **Story / Sprint Key**: `WAVE0-LOT1-D10` (Wave 0 Lot 0.1 — `WIP-UX-10`)
- **Capability(ies)**: Cross-cutting repository hygiene (`D10`) — classification: `hygiene`
- **Author / Context**: Execute a repository-wide confidentiality scrub across all tracked filenames and text files on `confidentiality_scrub_wave_zero` (`4efc008`) before Wave 0 Lot 0.2 and Epic 33, enforcing a zero-`grep` contract for legacy client/project tokens while preserving the generic French UI profile label `"Mon Compte"` (*My Account*).
- **Associated Commits**: `4efc008` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem**: Legacy internal codenames and client identifiers remain present in tracked filenames, SDLC pack assets, connector defaults, UI/i18n labels, unit/integration/E2E tests, specs, and historical Tech Lead Reports / E2E campaign summaries.
- **Forbidden Legacy Tokens (Redacted)**:
  - `[b]gpn` (case-insensitive)
  - `[m]oncompte` (single-word PascalCase/lowercase, case-insensitive)
  - `[d]s3c` (case-insensitive)
  - `[m]on-compte` (hyphenated project / SDLC pack / connector codename)
  - `[m]on_compte` (underscored variant)
- **Baseline Audit (`git ls-files` & `git grep -in` at `4efc008`)**:

| Redacted Token | Tracked Filename Hits | Tracked Line Hits | Affected Files | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `[b]gpn` | `0` | `12` | `7` | Includes 3 auto-generated catalog/manifest files |
| `[m]oncompte` | `0` | `29` | `7` | Unit/UI tests, WIP analysis, 3 historical TLRs |
| `[d]s3c` | `0` | `36` | `12` | Tests, FR placeholder i18n, 3 historical TLRs, WIP analysis |
| `[m]on-compte` | `3` | `115` | `54` | Pack VSM YAML + 2 TLR filenames, connectors, i18n, tests, specs, docs, 3 auto-generated, 2 archive keys |
| `[m]on_compte` | `0` | `0` | `0` | Already clean |
| `infra/migrations/versions/` | `0` | `0` | `0` | Confirmed untouched (`0` hits) |

- **Explicitly Preserved Scope**:
  - Generic French UI profile/account label `"Mon Compte"` (*My Account*, two words with space) and related account tests/docstrings (`14-auth-*`, `story-17-1-*`, `story-17-4-*`), plus VSM runtime sanitizer guards (`ProcessesValueStreamOverviewCard.tsx`, `mapApiVsmToUiSpec.ts`).
  - Zero edits to `infra/migrations/versions/` (`0` hits confirmed).
  - Zero UI redesign (`D1`–`D9`) or functional bugfixes in this lot.

### 1.2 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | `git ls-files` and `git grep -iE` return `0` matches for all 5 redacted legacy tokens (`[b]gpn`, `[m]oncompte`, `[d]s3c`, `[m]on-compte`, `[m]on_compte`), including inside this report and the WIP UX analysis. |
| AC2 | Generic French UI `"Mon Compte"` (*My Account*) strings remain intact and `infra/migrations/versions/` remains unmodified. |
| AC3 | Derived artifacts are regenerated cleanly (`pnpm site:sync && pnpm site:check`) and `tests/unit/tooling/test_confidentiality_scrub_hygiene.py` (`<= 80` lines, split literals) enforces the invariant going forward. |
| AC4 | All targeted Python unit/PG18 integration tests, `@orcia/ui` & `@orcia/web` checks, `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py` (strict), `agent_check.py static`, and `agent_check.py impact` pass sequentially with `added_assert_lines >= removed_assert_lines` on every modified test file. |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

- [x] Rename the 3 tracked files containing `[m]on-compte` (`vsm-portal-core-idea-to-prod.yaml`, `17-4-...-compte-utilisateur-...`, `20-3-...-compte-utilisateur-...`) via `git mv`.
- [x] Replace/redact all occurrences of the 5 forbidden tokens across packs, connectors, frontend runtime/i18n, tests, `scripts/tlr_index_legacy.json`, `docs/product/capabilities.yaml`, archive keys, specs, WIP analysis, E2E campaign reports, and historical TLRs.
- [x] Regenerate derived site/catalog/manifest/index artifacts via `pnpm site:sync && pnpm site:check` (and OpenAPI/Vitest mocks if any API schema changed).
- [x] Add `tests/unit/tooling/test_confidentiality_scrub_hygiene.py` (`<= 80` lines) using split string literals.
- [x] Run zero-`grep` verification and sequential test/lint/docs/static/impact suites, complete §3 with telemetry, and create a single clean commit.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 File Renames & Key Changes
- **Renamed via `git mv` (`3` files)**:
  - `packs/sdlc/workflows/vsm-[m]on-compte-idea-to-prod.yaml` → `packs/sdlc/workflows/vsm-portal-core-idea-to-prod.yaml`
  - `docs/implementation-artifacts/tech-lead-reports/17-4-connecteurs-sso-socle-[m]on-compte-passthrough-et-repli-referent-rag-tech-lead-report.md` → `docs/implementation-artifacts/tech-lead-reports/17-4-connecteurs-sso-socle-compte-utilisateur-passthrough-et-repli-referent-rag-tech-lead-report.md`
  - `docs/implementation-artifacts/tech-lead-reports/20-3-suppression-login-top-right-popup-[m]on-compte-bas-gauche-et-modale-parametres-pg18-tech-lead-report.md` → `docs/implementation-artifacts/tech-lead-reports/20-3-suppression-login-top-right-popup-compte-utilisateur-bas-gauche-et-modale-parametres-pg18-tech-lead-report.md`
- **Runtime, Packs, Connectors & i18n**: Replaced legacy project/org identifiers (`[m]on-compte` / `[d]s3c`) with `portal-core` / `Portal Core` / `CoreEng` / `corp.internal` across `packs/sdlc/*`, `packages/orcia-connectors/*`, `apps/web/src/features/processes/processStudioV2StructuralWorkflows.ts`, and `apps/web/src/i18n/locales/*`. Preserved generic French `"Mon Compte"` (*My Account*) UI strings (`shell_and_search_labels_fr.ts`) and VSM sanitizer guards.
- **Tests, Specs, Metadata & Historical Docs**: Scrubbed unit/integration/E2E/UI tests (maintaining `added_assert_lines >= removed_assert_lines`), `scripts/tlr_index_legacy.json`, `docs/product/capabilities.yaml`, archive keys in `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`, `specs/*`, `docs/planning-artifacts/*`, historical TLRs, and `docs/implementation-artifacts/e2e-campaign-epic-2*/*.md`; regenerated `README.md`, `orciaSiteManifest.ts`, `docs/site-catalog/index.html`, and `capabilities-index.md` via `pnpm site:sync`. Zero edits to `infra/migrations/versions/` or `packages/api-client/openapi.json`.
- **Regression Guard Created**: `tests/unit/tooling/test_confidentiality_scrub_hygiene.py` (`49` lines `<= 80` L) enforcing `0` matches across `git ls-files -z` filenames and tracked text files via split literals while verifying `"Mon Compte"` UI label preservation.

### 3.2 Zero-`grep` Contract (Before vs. After)
| Redacted Token | Before (Filenames / Line Hits) | After (Filenames / Line Hits) |
| :--- | :---: | :---: |
| `[b]gpn` | `0` / `12` | `0` / `0` |
| `[m]oncompte` | `0` / `29` | `0` / `0` |
| `[d]s3c` | `0` / `36` | `0` / `0` |
| `[m]on-compte` | `3` / `115` | `0` / `0` |
| `[m]on_compte` | `0` / `0` | `0` / `0` |

### 3.3 Sequential Verification Matrix
| Check / Suite | Result | Notes |
| :--- | :--- | :--- |
| `git ls-files` & `git grep -inE` (5 redacted patterns) | `PASS` (`0` / `0`) | `"Mon Compte"` UI preserved; `0` diff in `infra/migrations/versions/` |
| Tooling pytest (`test_confidentiality_scrub_hygiene.py` + 3 tooling suites) | `PASS` (`12 passed`) | `--no-cov`, `49` L guard test |
| Targeted Python unit suites (`12` files) | `PASS` (`76 passed`) | `--no-cov` |
| Targeted PG18 integration suites (`5` files) | `PASS` (`10 passed`) | Testcontainers PG18 + Redis + SeaweedFS, `--no-cov` |
| `pnpm --filter @orcia/ui test` | `PASS` (`41` files, `159` tests) | Sequential run |
| `pnpm --filter @orcia/web typecheck` & `pnpm --filter @orcia/web test` | `PASS` (`105` files, `380` tests) | Sequential run |
| `pnpm site:sync && pnpm site:check` | `PASS` | `266` reports, `29` routes, `134` primitives, `66/66` live caps |
| `scripts/check_implementation_docs.py` & `scripts/check_agent_rules.py` | `PASS` | `266` TLRs compliant; `AGENTS.md` = `3927 B` |
| `scripts/lint_tests.py` (strict) | `PASS` | `0` strict violations (`test_loc=164727`, `ratio=0.59`) |
| `scripts/agent_check.py static` | `PASS` | `15` gates in `103.53s` |
| `scripts/agent_check.py impact` | `PASS` | `205` py + `2` vitest pkg(s) in `215.62s` |

### 3.4 Token Telemetry (`scripts/agent_token_report.py`)
- Conversations: `1`, Turns (pre-closure snapshot): `31` (`< 55` target)
- Billed Input: `3,856,410` (fresh `430,803`, cached `3,425,607`, avg/turn `124,400`), Output: `49,297`
- Duplicate `read_file`: `0.0%` (`0/19`), `generated/`: `0`

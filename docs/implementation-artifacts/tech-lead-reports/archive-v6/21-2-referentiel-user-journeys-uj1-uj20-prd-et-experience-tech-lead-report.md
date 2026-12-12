# Story 21.2 — Complete User Journeys Reference (`UJ-1` to `UJ-20`) in `prd.md` & `Key Flows` in `EXPERIENCE.md`

- **Date**: 2026-11-18
- **Story / Sprint Key**: `21-2-referentiel-user-journeys-uj-1-a-uj-20-prd-experience-et-coherence-auto` (`Epic 21`)
- **Capability(ies)**: `none (product & UX reference)` — classification: `doc` (`GEMINI.md` §5)
- **Author / Context**: Product Manager (`John`) & UX Designer (`Sally`) — Story 21.2 (`FR-1`..`FR-36`, `UX-DR1`..`UX-DR17`, `AIOPS-INCIDENT-LOOP-01`). Complete the User Journeys reference (`UJ-1` to `UJ-20`) in `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` (§2.3 and §4.10) by annotating `AIOPS-INCIDENT-LOOP-01` on `UJ-12` and authoring `UJ-13` to `UJ-20`, enrich `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (§9 `Key Flows`) to cover `UJ-1` to `UJ-20` without internal technical jargon (`EXPERIENCE.md` §1.2), and prepare automated validation via `tests/unit/test_uj_prd_experience_consistency.py` (subagent `21.2-test`).
- **Associated Commits**: Branch `feat/epic-21-user-journeys-e2e-db-audit` (documentation implementation by `21.2-impl`; validation and Section 3 assigned to subagent `21.2-test`).

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem Statement**:
  - Following Story 21.1, the `62` `kind: feature` capabilities in `docs/product/capabilities.yaml` are linked to `UJ-1`..`UJ-20`. However, `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` currently stops at `UJ-12` (§2.3), and `§4.10` (`FR-31`..`FR-36`) references `Capacités :` without mentioning `Réalise UJ-...`.
  - Furthermore, `UJ-12` in `prd.md` still describes the legacy auto-remediation scenario with code writing and an application TDD Sandbox, whereas `AIOPS-INCIDENT-LOOP-01` (`docs/implementation-artifacts/sprint-status.yaml`) reframed this loop as autonomous incident qualification with no source code modification or Git writes by ORCIA.
  - Finally, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (§9 `Key Flows`) only contains Flows 1 to 3 (`UJ-1`, `UJ-2`, `UJ-3`, `UJ-4`, `UJ-7`, `UJ-9`): `UJ-5`, `UJ-6`, `UJ-8`, `UJ-10`, `UJ-11`, `UJ-12`, and `UJ-13`..`UJ-20` are not yet included.
- **Expected vs Current Behavior**:
  - Current: documentation misalignment across `capabilities.yaml` (`UJ-1`..`UJ-20`), `prd.md` (`UJ-1`..`UJ-12`, `FR-31`..`FR-36` without `Réalise UJ-...`), and `EXPERIENCE.md` (§9 limited to 6 `UJ`s).
  - Expected: `100%` alignment across `capabilities.yaml`, `prd.md` (§2.3 `UJ-1`..`UJ-20` with `AIOPS-INCIDENT-LOOP-01` on `UJ-12` and a structured format including `- **Expected PostgreSQL 18 Persistence**:` on `UJ-13`..`UJ-20`; §4.10 `FR-31`..`FR-36` with `Réalise UJ-...` aligned with `capabilities.yaml`), and `EXPERIENCE.md` (§9 `Flows 1..11` covering every `UJ-1`..`UJ-20` with entry screen, key gestures, `F5` verification, error/RBAC feedback, and zero internal jargon).
- **Architectural Constraints**:
  - Do not alter the body of existing `UJ-1`..`UJ-11` or `FR-1`..`FR-30` (all verified as already carrying `Réalise UJ-...`).
  - Comply with the 3 microcopy invariants of `EXPERIENCE.md` §1.2: no internal implementation terms visible in screen labels described in §9 (`PG18`, `PostgreSQL 18`, `DBOS`, `pgvector`, `halfvec`, `Argon2id`, `Starlark`, `Wasmtime`, `Outbox`, `Passthrough`, `Service Principal`, `Tie-Break`, `Rubber-stamping`, `What-If`, `Rebase`, `Verrou V1..V5`, `RRF`, `BM25`, `HNSW`, `AD-*`, `RFC 9457`, etc.).
  - Preserve compatibility with `infra/scripts/capabilities_registry.py` (`prd_max_fr()` reads `^#### FR-(\d+) :` in `prd.md`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis (`gitnexus_query` on `/home/romain/Documents/Projects/ORCIA`)**:
  - Query `capabilities_registry validate_registry sync_site_catalog`: `capabilities_registry.py` (`PRD_PATH`, `prd_max_fr()`, `_validate_kind_fields()`) is the CI validation entry point (`pnpm site:check`) consumed by `infra/scripts/sync_site_catalog.py` and verified by `tests/unit/test_capabilities_registry.py` and `tests/unit/test_site_catalog_sync.py`. No backend/frontend runtime dependencies (`orcia_core`, `orcia_api`, `apps/web`) are impacted by documentation edits in `prd.md` and `EXPERIENCE.md`.
- **Exploration & Key Figures (`docs/product/capabilities.yaml` & `prd.md`)**:
  - Real inventory extracted from `docs/product/capabilities.yaml` (`65` capabilities: `3` `foundation`, `62` `feature`):
    - `UJ-1`: `CAP-020`, `CAP-022`, `CAP-072`
    - `UJ-2`: `CAP-024`
    - `UJ-3`: `CAP-011`, `CAP-024`, `CAP-033`
    - `UJ-4`: `CAP-021`, `CAP-040`, `CAP-041`, `CAP-043`
    - `UJ-5`: `CAP-010`, `CAP-021`, `CAP-023`, `CAP-081`
    - `UJ-6`: `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`
    - `UJ-7`: `CAP-003`, `CAP-024`
    - `UJ-8`: `CAP-041`, `CAP-065`, `CAP-200`
    - `UJ-9`: `CAP-002`, `CAP-080`, `CAP-082`, `CAP-090`
    - `UJ-10`: `CAP-020`, `CAP-021`, `CAP-083`, `CAP-140`, `CAP-160`
    - `UJ-11`: `CAP-201`
    - `UJ-12`: `CAP-201` (reframed `AIOPS-INCIDENT-LOOP-01`)
    - `UJ-13`: `CAP-001`, `CAP-004`, `CAP-005`, `CAP-058`, `CAP-061`
    - `UJ-14`: `CAP-043`, `CAP-050`, `CAP-051`, `CAP-058`, `CAP-065`, `CAP-067`, `CAP-203`
    - `UJ-15`: `CAP-052`, `CAP-053`, `CAP-054`, `CAP-190`
    - `UJ-16`: `CAP-003`, `CAP-063`, `CAP-069`
    - `UJ-17`: `CAP-022`, `CAP-070`, `CAP-071`, `CAP-072`, `CAP-073`, `CAP-074`, `CAP-075`, `CAP-076`, `CAP-160`
    - `UJ-18`: `CAP-010`, `CAP-011`, `CAP-080`, `CAP-081`, `CAP-084`, `CAP-180`
    - `UJ-19`: `CAP-002`, `CAP-055`, `CAP-056`, `CAP-057`, `CAP-082`, `CAP-083`, `CAP-090`, `CAP-091`, `CAP-092`, `CAP-140`, `CAP-150`
    - `UJ-20`: `CAP-042`, `CAP-060`, `CAP-062`, `CAP-064`, `CAP-066`, `CAP-068`
  - Exact mapping `FR-31`..`FR-36` $\rightarrow$ `UJ-*` derived from `capabilities.yaml`:
    - `FR-31`: `UJ-13`, `UJ-14`, `UJ-15`, `UJ-19`
    - `FR-32`: `UJ-8`, `UJ-13`, `UJ-14`, `UJ-16`, `UJ-20`
    - `FR-33`: `UJ-1`, `UJ-10`, `UJ-15`, `UJ-17`
    - `FR-34`: `UJ-5`, `UJ-9`, `UJ-14`, `UJ-18`, `UJ-19`
    - `FR-35`: `UJ-9`, `UJ-10`, `UJ-18`, `UJ-19`
    - `FR-36`: `UJ-9`, `UJ-10`, `UJ-17`, `UJ-19`
  - Audit of `FR-1`..`FR-30` in `prd.md`: all `30` sections already carry `Réalise UJ-...` in their text.
- **Refactoring Opportunities & Emerging Technical Debt Mitigation**:
  - Single consolidation of `CAP ↔ UJ ↔ FR` traceability across `capabilities.yaml`, `prd.md`, and `EXPERIENCE.md`, preparing the `pnpm site:check` CI gate in Story 21.3. No technical debt created.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`)
- Not applicable: no PostgreSQL tables or migrations modified in Story 21.2.

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Not applicable: no Python application code modified in Story 21.2.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`) & PRD Reference (`prd.md`)
- Update `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`:
  - Update global header mentions (`§2.3 Key User Journeys (UJ-1 to UJ-20)`, `§4`, `§6.1`) while leaving the bodies of `UJ-1`..`UJ-11` and `FR-1`..`FR-30` intact.
  - Annotate `#### UJ-12.` with the `AIOPS-INCIDENT-LOOP-01` framing: autonomous incident qualification from `LogSinkQueryPort`, `error_fingerprint_sha256` deduplication, Jira incident ticket creation/qualification and MCP context bundle, and closed-loop post-resolution verification (`POST_ACTION_VERIFICATION`), with no source code modification or Git writes by ORCIA.
  - Add `#### UJ-13.` to `#### UJ-20.` in full structured format (`- **Persona + context**:`, `- **Entry state**:`, `- **Path**:`, `- **Climax**:`, `- **Resolution**:`, `- **Edge case**:`, `- **Expected PostgreSQL 18 Persistence**:`) covering the exact capabilities assigned in `capabilities.yaml` (and their `db_tables` / `read_only_surface`).
  - Complete `§4.10` (`FR-31` to `FR-36`) with the explicit `Réalise UJ-...` mention aligned with `capabilities.yaml`.

### 2.4 User Interface & Experience (`EXPERIENCE.md`)
- Update `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` (`## 9. Key Flows`):
  - Update the section heading to `## 9. Key Flows (Anchored on User Journeys UJ-1 to UJ-20)`.
  - Keep Flows 1 to 3 and add **Flows 4 to 11** so that every identifier `UJ-1` to `UJ-20` appears explicitly in §9 (`UJ-5`, `UJ-6`, `UJ-8`, `UJ-10`, `UJ-11`, `UJ-12`, and `UJ-13`..`UJ-20`).
  - Each Flow documents: entry screen, key gestures, post-reload (`F5`) verification, error/RBAC feedback, using strictly business vocabulary and **zero internal technical jargon** (`EXPERIENCE.md` §1.2).

### 2.5 Test Pyramid Impact Analysis (`AD-17` — Layers 1 to 5 + Security, Mandatory)
- **Layer 1a (Python Unit Tests `tests/unit/`)**: `tests/unit/test_uj_prd_experience_consistency.py` (authored and run by subagent `21.2-test`) verifying the presence and continuity of `UJ-1`..`UJ-20` in `prd.md` §2.3, the presence of `Réalise UJ-...` on `FR-1`..`FR-36`, coverage of `UJ-1`..`UJ-20` in `EXPERIENCE.md` §9 (and absence of forbidden jargon in §9), and `100%` consistency with `docs/product/capabilities.yaml`.
- **Layer 2 (Vertical Integration)**: Not applicable.
- **Layer 3 (Contracts & Registry Governance)**: `pnpm site:check` / `capabilities_registry.py`.
- **Layer 4 & Security**: Not directly applicable.
- **Layer 5 (Playwright E2E)**: Baseline reference used by Stories 21.4..21.8.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Nature (Created / Modified) | Concise Description |
| :--- | :--- | :--- |
| `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` | Modified (`769` lines) | Reframing of `UJ-12` per `AIOPS-INCIDENT-LOOP-01` (autonomous qualification from `LogSinkQueryPort`, MCP context bundle, post-resolution verification, zero code/Git writes), addition of structured journeys `UJ-13`..`UJ-20` in §2.3, update of global headers (`UJ-1`..`UJ-20`), and addition of `Réalise UJ-...` on `FR-31`..`FR-36` (§4.10) aligned with `docs/product/capabilities.yaml`. |
| `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` | Modified (`258` lines) | Updated heading `## 9. Key Flows (Anchored on User Journeys UJ-1 to UJ-20)` and added `Flows 4..11` fully covering `UJ-1`..`UJ-20` (entry screens, key gestures, `F5` verification, error/RBAC feedback) without internal technical jargon. |
| `tests/unit/test_uj_prd_experience_consistency.py` | Created (`139` lines) | Suite of `4` cross-consistency unit tests checking continuity of `#### UJ-1.`..`#### UJ-20.` in `prd.md`, `UJ-*` referencing on `FR-1`..`FR-36`, coverage of `UJ-1`..`UJ-20` in `### Flow` bodies of `EXPERIENCE.md` §9, and `100%` alignment with `docs/product/capabilities.yaml` (names compliant with `docs/testing-strategy.md` §6). |
| `docs/implementation-artifacts/tech-lead-reports/21-2-referentiel-user-journeys-uj1-uj20-prd-et-experience-tech-lead-report.md` | Created | Complete Tech Lead report (Sections 1, 2, and 3). |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Registered the `Story 21.2` entry in the Tech Lead reports index. |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | Moved `21-2-referentiel-user-journeys-uj-1-a-uj-20-prd-experience-et-coherence-auto` to `done` and updated `last_updated` (`11-18-2026 09:04`). |
| `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html` | Modified (generated) | Catalog artifacts synchronized via `pnpm site:sync` (`165` reports). |

### 3.2 Quantitative Results, Metrics & Quality
- **Documentation coverage & registry alignment**:
  - `20/20` continuous headings `#### UJ-1.`..`#### UJ-20.` present in `prd.md` §2.3 (`0` numbering gaps).
  - `36/36` requirements `FR-1`..`FR-36` in `prd.md` explicitly reference at least one valid `UJ-*` (`0` orphan requirements).
  - `20/20` journeys `UJ-1`..`UJ-20` covered in the `### Flow 1`..`### Flow 11` bodies of `EXPERIENCE.md` §9.
  - `62/62` `kind: feature` capabilities (out of `65` `live` capabilities) aligned `100%` across `capabilities.yaml`, `prd.md`, and `EXPERIENCE.md`.
- **Python unit tests (`pytest`)**:
  - `.venv/bin/pytest tests/unit/test_uj_prd_experience_consistency.py tests/unit/test_capabilities_registry.py tests/unit/test_site_catalog_sync.py`: `21 passed` (`4` tests in `test_uj_prd_experience_consistency.py`, `14` in `test_capabilities_registry.py`, `3` in `test_site_catalog_sync.py`).
- **Static Quality & Architecture**:
  - `.venv/bin/ruff check tests/unit/test_uj_prd_experience_consistency.py`: `All checks passed!`
  - `.venv/bin/ruff format --check tests/unit/test_uj_prd_experience_consistency.py`: `1 file already formatted`
  - `pnpm site:sync && pnpm site:check`: OK (`65/65` `live` capabilities, `165` reports, `28` routes, `133` UI primitives, `0` errors).
  - MCP `gitnexus:detect_changes` (`repo: "/home/romain/Documents/Projects/ORCIA"`, `scope: "all"`): `risk_level: "low"`, `changed_count: 0`, `affected_count: 0`, `changed_files: 4`.

### 3.3 Validation & Test Procedure Across the Pyramid (`AD-17`)
- **Layer 1a — Python Unit Tests (`pytest`)**: `21 passed` (`test_uj_prd_experience_consistency.py`, `test_capabilities_registry.py`, `test_site_catalog_sync.py`), guaranteeing permanent structural alignment across `prd.md`, `EXPERIENCE.md`, and `capabilities.yaml`.
- **Layer 2 — Vertical Integration `HTTP ➔ PostgreSQL 18`**: Not applicable (purely documentation and static consistency tooling change).
- **Layer 3 — Contracts, Schemas & Static Governance**: `ruff check`, `ruff format --check`, and `pnpm site:sync && pnpm site:check` passed with `0` errors.
- **Layer 4 — AI Orchestration & Golden Dataset Evals**: Not applicable.
- **Security / Red-Team Layer**: Not applicable.
- **Layer 5 — Playwright Browser E2E**: Not directly applicable in Story 21.2 (`UJ-1`..`UJ-20` and `EXPERIENCE.md` §9 serve as the reference baseline for the E2E campaigns of Stories 21.4..21.8).

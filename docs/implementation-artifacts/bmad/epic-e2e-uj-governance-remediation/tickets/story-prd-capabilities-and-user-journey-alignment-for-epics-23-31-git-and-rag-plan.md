---
title: 'PRD Capabilities and User Journey Alignment for Epics 23 31 Git and RAG'
type: feature
ticket: '2'
created: '2026-12-19'
status: done
baseline_revision: '82c9abf191c69b97951fe6b4200e08c8fd014448'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - tests/unit/test_uj_prd_experience_consistency.py
  - tests/unit/test_capabilities_registry.py
  - tests/unit/test_uj_e2e_coverage_gate.py
  - apps/web/e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts
  - apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts
  - apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-04, REQ-05, REQ-06, REQ-07, OKR-2, INV-2, INV-3, INV-4

**Problem:** Four delivered ORCIA capability areas (Bilingual FR/EN i18n + RFC 9457, Declarative APM Pack Composer/ZIP/Slots/`@`/`#`/409 Unlink, Native GitHub Connector + Ed25519 SSH Deploy Keys + Guided Git Sources UX, and Source Code RAG + Workspace URI Authorization + Governed CodeGraph Sidecar) lack dedicated `capabilities.yaml` entries, PRD `FR-*` definitions, and a dedicated Epic 31 `UJ-21` journey in `prd.md` and `EXPERIENCE.md` §9.

**Approach:** Add `UJ-21` and `FR-37`–`FR-40` (enriching `UJ-13`, `UJ-15`, `UJ-16`, `UJ-17`, `UJ-18`, `UJ-20`) in `prd.md`, add matching `Flow 12` in `EXPERIENCE.md` §9, register `CAP-230` & `CAP-310` (`verification: runtime`) and `CAP-320` & `CAP-330` (Option A: `verification: docs` + `e2e_remediation_ref`) in `docs/product/capabilities.yaml`, sync line-1 headers on E2E specs `23`, `29`, and `31`, update consistency/registry/gate unit tests, regenerate `capabilities-index.md`, and run `pnpm site:sync`, `pnpm site:check`, quick review, `agent_check.py gate --profile pre-merge`, and `close-story`.

## Boundaries & Constraints

**Always:** `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size `<= 400` L, DAG & No-Padding Discipline); preserve `UJ-1`–`UJ-20` and `FR-1`–`FR-36` numbering verbatim; line-1 metadata header edits only in E2E specs; avoid forbidden implementation terms and raw hex literals in `capabilities.yaml` titles/notes rendered in Macro/Features HTML pillars.

**Never:** Modify production application logic, weaken `uj_e2e_coverage.py` or `capabilities_registry.py`, leave `status: live` capabilities with empty `tests:`, or invent unverified file/table names.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-04 | `UJ-21` & `EXPERIENCE.md` §9 Flow 12 | Inspect `prd.md` & `EXPERIENCE.md` §9 | `#### UJ-21.` and matching `### Flow 12` present and cross-referenced | Checked by `test_uj_prd_experience_consistency.py` |
| REQ-05 | `FR-37`–`FR-40` & enriched UJs | Inspect `prd.md` §2.3 and §4.10 | `FR-1`..`FR-40` ordered with space before `:`; valid `UJ-*` refs | Checked by `test_uj_prd_experience_consistency.py` |
| REQ-06 | Register `CAP-230`/`310`/`320`/`330` | Inspect `capabilities.yaml` & `capabilities-index.md` | `CAP-230`/`310` `runtime`; `CAP-320`/`330` `docs` + `e2e_remediation_ref`; `70` total (`70` live, `68` runtime) | Checked by `capabilities_registry.py` & `uj_e2e_coverage.py` |
| REQ-07 | Spec headers, test constants & site sync | Specs `23`/`29`/`31` + unit tests + site sync | `0` parity errors, `0` consistency errors, `pnpm site:check` & `gate --profile pre-merge` exit `0` | Verified via pytest & CLI gates |

</frozen-after-approval>

## Code Map

- `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` — bump §2.3 title to `UJ-21`, enrich `UJ-13`/`15`/`16`/`17`/`18`/`20`, add `#### UJ-21.`, add `#### FR-37 :`–`#### FR-40 :`.
- `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md` — bump §9 title to `UJ-21`, add `### Flow 12` referencing `UJ-21`.
- `docs/product/capabilities.yaml` — append `CAP-230`, `CAP-310`, `CAP-320`, `CAP-330`.
- `apps/web/e2e/{23-bilingual-fr-en-i18n-and-rfc9457,29-epic-29-canonical-headers-bilingual,31-epic-31-declarative-apm-packs-roundtrip}.spec.ts` — line-1 `@uj`/`@cap` header updates only.
- `tests/unit/test_uj_prd_experience_consistency.py` — bump `EXPECTED_UJ_NUMBERS` (`1..21`) and `EXPECTED_FR_IDS` (`1..40`).
- `tests/unit/test_capabilities_registry.py` — update `prd_max_fr() >= 40` and counts (`70` total, `3` foundations, `67` features).
- `tests/unit/test_uj_e2e_coverage_gate.py` — add Option A (`verification="docs"` + `e2e_remediation_ref`) assertion.
- `docs/product/capabilities-index.md` & showcase site outputs — regenerated via `scripts/generate_capabilities_index.py` and `pnpm site:sync`.

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**:
  - `REQ-04` (`UJ-21` + `EXPERIENCE.md` §9 `Flow 12`): **PASS**.
  - `REQ-05` (`FR-37`–`FR-40` + `UJ-13`/`15`/`16`/`17`/`18`/`20` enrichments): **PASS**.
  - `REQ-06` (`CAP-230`/`310` `runtime`, `CAP-320`/`330` Option A `docs` + `e2e_remediation_ref`, zero forbidden terms/hex literals, `70`/`70`/`68` index parity): **PASS**.
  - `REQ-07` / `INV-2` / `INV-4` (line-1-only E2E headers on specs `23`/`29`/`31`, Python file sizes/line lengths): **PASS**.
  - `low` (`deferred` optional nit): `tests/unit/test_uj_prd_experience_consistency.py:108` asserts `len(flow_headings) >= 11` (still passes with 12 flows; `UJ-21` coverage is already enforced at lines 110–119).

## Verification

**Commands:**
- `.venv/bin/python scripts/generate_capabilities_index.py` — exit `0`.
- `pnpm site:sync` — exit `0` (`70` caps, `70` live, `68` runtime/verified, `21/21` UJs, `65/67` E2E functional).
- `pnpm site:check` — exit `0` (`70/70` live caps with tests, `0` parity errors, `352` reports, `25` routes, `142` UI primitives).
- `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py tests/unit/test_capabilities_registry.py tests/unit/test_site_catalog_sync.py -q` — exit `0` (`33 passed`).
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 82c9abf191c69b97951fe6b4200e08c8fd014448 --skip-coverage` — exit `0` (`15/15` checks PASS; Story 2 touches zero production runtime Python files).
- `.venv/bin/python scripts/generate_story_tlr.py --sync-index` — exit `0` (sole closure artifact per `[R-CORE-11]`).
- Note on `close-story` step 4 (`budget`): halted solely on 1 unrelated pre-existing test failure on `main` (`tests/unit/tooling/test_agent_rules_and_fixture_index.py:317`, where commit `fedfd235` reworded `_bmad/custom/rules.toml:82` without updating that assertion). Untouched as out-of-scope for Story 2.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_uj_prd_experience_consistency.py`, `tests/unit/test_capabilities_registry.py`, `tests/unit/test_uj_e2e_coverage_gate.py` | Bumps `UJ-21`/`FR-40`/`70` cap expectations and asserts Option A (`verification: docs` + `e2e_remediation_ref`). |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI code changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: governance docs, registry metadata, and unit tests only. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: governance alignment only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF runtime changes. |
| **L5 — Playwright E2E** | N/A | `apps/web/e2e/{23,29,31}-*.spec.ts` | N/A: line-1 `@uj`/`@cap` metadata header alignment only; zero test assertions or runtime behavior modified. |

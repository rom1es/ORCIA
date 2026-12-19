---
title: 'E2E Header and Capabilities Registry Parity Gate'
type: feature
ticket: '1'
created: '2026-12-19'
status: done
baseline_revision: '2ebf2f073494d36af90e956dc052b80e83cda8a3'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 1
context:
  - infra/scripts/uj_e2e_coverage.py
  - tests/unit/test_uj_e2e_coverage_gate.py
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - apps/web/e2e/00-stack-smoke.spec.ts
  - apps/web/e2e/11-screens-smoke-without-server-errors.spec.ts
  - apps/web/e2e/12-epic16-reflexive-trace-and-line-inspector.spec.ts
  - apps/web/e2e/15-organization-iam-secops-inbox-and-observer.spec.ts
  - apps/web/e2e/21-assistant-citations-v5-audit-help-showcase.spec.ts
  - apps/web/e2e/22-assistant-tool-loop-approval-and-reattach.spec.ts
  - apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts
  - apps/web/e2e/30-epic-30-ux-hardening-and-lifecycle.spec.ts
  - apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, REQ-03, OKR-1, INV-2, INV-4

**Problem:** `infra/scripts/uj_e2e_coverage.py` discards `parse_e2e_spec_headers(e2e_dir)` without checking parity, allowing 9 drifted E2E spec headers (including a missing `@uj` header on spec `22`) and unverified mismatches between `apps/web/e2e/*.spec.ts` and `docs/product/capabilities.yaml`.

**Approach:** Implement `_check_e2e_header_parity` inside `infra/scripts/uj_e2e_coverage.py` (keeping it `< 350` lines), expand unit tests in `tests/unit/test_uj_e2e_coverage_gate.py` (`<= 400` lines), reconcile line-1 metadata headers on 6 E2E specs and `tests:` entries in `docs/product/capabilities.yaml` for the remaining drifted specs (`00`, `15`, `21`, `31`), regenerate `capabilities-index.md`, and run `pnpm site:sync`, `pnpm site:check`, and `close-story`.

## Boundaries & Constraints

**Always:** `INV-2` (Bidirectional Metadata Parity & Zero Secret Leakage), `INV-4` (File Size, DAG & No-Padding Discipline); keep `infra/scripts/uj_e2e_coverage.py < 350` lines and `tests/unit/test_uj_e2e_coverage_gate.py <= 400` lines; metadata header edits only inside E2E specs (no assertion changes).

**Never:** Touch foundation capability exemptions (`CAP-006`, `CAP-100`, `CAP-202`), modify application logic, or start Story 2 artifacts (`prd.md`, `EXPERIENCE.md`, `CAP-230`–`CAP-330`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
| --- | --- | --- | --- | --- |
| REQ-01a | Missing `@uj` or `@cap` header | Spec lacks `@cap`, or lacks `@uj` while not foundation-only | Blocking error naming the spec file | Returned in error list |
| REQ-01b | Header↔YAML mismatch | `@cap` only in header, or spec only in `capabilities.yaml` `tests:` | Blocking mismatch error naming spec and cap(s) | Returned in error list |
| REQ-01c | Unknown tokens | Unknown `@uj` or `@cap` in spec header | Blocking error naming spec and token | Returned in error list |
| REQ-01d | Foundation-capability tolerance | Spec references `kind: foundation` with `uj: []` (mixed or foundation-only) | Accepted with `0` errors | No error emitted |
| REQ-02 | Full repo parity | All 29 `apps/web/e2e/*.spec.ts` vs `capabilities.yaml` | `0` errors and `0` header↔YAML mismatches (spec `22` has `@uj UJ-1, UJ-17`) | Verified via `test_uj_e2e_coverage_gate.py` & `pnpm site:check` |
| REQ-03 | Index & showcase sync | Regenerate index & sync site | `capabilities-index.md` updated; `pnpm site:sync` & `pnpm site:check` exit `0` | Verified via CLI & `close-story` |

</frozen-after-approval>

## Code Map

- `infra/scripts/uj_e2e_coverage.py` — add `_check_e2e_header_parity` and invoke it in `check_uj_e2e_coverage`.
- `tests/unit/test_uj_e2e_coverage_gate.py` — update existing temp spec headers and add parity unit tests covering missing `@uj`/`@cap`, header-only `@cap`, YAML-only `tests:`, unknown `@uj`/`@cap`, and foundation tolerance.
- `apps/web/e2e/{11,12-epic16,22,29,30,31}-*.spec.ts` — line-1 `@uj`/`@cap` header updates only.
- `docs/product/capabilities.yaml` — bounded `tests:` updates for `CAP-004`, `CAP-040`, `CAP-050`, `CAP-065`, `CAP-067`, `CAP-200`, `CAP-260`.
- `docs/product/capabilities-index.md` & showcase site outputs — regenerated via `scripts/generate_capabilities_index.py` and `pnpm site:sync`.

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**:
  - `medium` (`patch`, gate-blocking `E501`): `infra/scripts/uj_e2e_coverage.py:234` and `tests/unit/test_uj_e2e_coverage_gate.py:155,285` exceeded 100 chars (101 chars). **Fixed** by wrapping all 3 lines to `<= 100` chars.
  - `REQ-01..03`, `INV-2`, `INV-4`: PASS (`CAP-200` clean, line limits `< 350` / `<= 400`, foundation exemptions untouched, `mypy` 0 issues).

## Verification

**Commands:**
- `.venv/bin/python scripts/generate_capabilities_index.py` — exit `0`.
- `pnpm site:sync` — exit `0`.
- `pnpm site:check` — exit `0` (`66/66` live caps, `63/63` E2E functional, `20/20` UJs, `0` parity errors across 29 specs).
- `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py -q` — exit `0` (`13 passed`).

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_uj_e2e_coverage_gate.py` | Adds bidirectional E2E header↔YAML parity tests (missing `@uj`/`@cap`, header-only `@cap`, YAML-only `tests:`, unknown `@uj`/`@cap`, foundation-capability tolerance) and updates temp fixtures. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI code changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no database, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: governance tooling and metadata parity only. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF changes. |
| **L5 — Playwright E2E** | N/A | `apps/web/e2e/{11,12-epic16,22,29,30,31}-*.spec.ts` | N/A: line-1 `@uj`/`@cap` metadata header alignment only; zero test assertions or runtime behavior modified. |

---
id: 2
type: story
title: "PRD Capabilities and User Journey Alignment for Epics 23 31 Git and RAG"
parent: "epic-e2e-uj-governance-remediation"
covers: [REQ-04, REQ-05, REQ-06, REQ-07]
okrs: [OKR-2]
invariants: [INV-2, INV-3, INV-4]
context:
  - docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - tests/unit/test_uj_prd_experience_consistency.py
  - apps/web/e2e/23-bilingual-fr-en-i18n-and-rfc9457.spec.ts
  - apps/web/e2e/29-epic-29-canonical-headers-bilingual.spec.ts
  - apps/web/e2e/31-epic-31-declarative-apm-packs-roundtrip.spec.ts
after: [1]
refined: true
hitl: false
risk: medium
---

# PRD Capabilities and User Journey Alignment for Epics 23 31 Git and RAG

## Description

Aligns `prd.md`, `EXPERIENCE.md` §9, `capabilities.yaml`, `capabilities-index.md`, and `test_uj_prd_experience_consistency.py` with four major delivered feature areas: Bilingual FR/EN i18n + RFC 9457 (`CAP-230`), Declarative APM Pack Composer/ZIP/Slots/`@`/`#`/409 Unlink (`CAP-310`, new `UJ-21`), Native GitHub Connector + Ed25519 SSH Deploy Keys + Guided Git Sources UX (`CAP-320`), and Source Code RAG + Workspace URI Authorization + Governed CodeGraph Sidecar (`CAP-330`). Adds explicit `FR-37`–`FR-40` and uses **Option A** for `CAP-320` and `CAP-330` (`verification: docs` + `e2e_remediation_ref` pointing to Stories 4 and 5).

## Requirements

- **REQ-04 (OKR-2) — New PRD User Journey `UJ-21` & `EXPERIENCE.md` Flow:** `prd.md` shall define `#### UJ-21.` for the Epic 31 Declarative APM Pack lifecycle (Compose → Publish → Signed ZIP export/import → Slot Bind → `@`/`#` autocomplete → `409` Unlink guard), and `EXPERIENCE.md` §9 shall document the matching flow referencing `UJ-21`.
- **REQ-05 (OKR-2) — New Functional Requirements `FR-37`–`FR-40` & Enriched UJs:** `prd.md` shall define:
  - `FR-37`: Bilingual FR/EN i18n & localized RFC 9457 problem envelopes (`UJ-13`, `UJ-16`, `UJ-20`).
  - `FR-38`: Declarative APM Pack Composer, publish, signed `.zip` roundtrip, slot binding, `@`/`#` autocomplete & `409` unlink guard (`UJ-19`, `UJ-21`).
  - `FR-39`: Native GitHub connector, Ed25519 SSH deploy keys & guided Git sources onboarding (`UJ-15`, `UJ-18`).
  - `FR-40`: Source Code RAG indexing (doc + AST, RRF), `POLLING_24H` sweep, workspace URI authorization & governed CodeGraph sidecar (`UJ-17`, `UJ-18`).
  And enrich `UJ-13`, `UJ-15`, `UJ-16`, `UJ-17`, `UJ-18`, and `UJ-20` accordingly.
- **REQ-06 (OKR-2) — Register `CAP-230`, `CAP-310`, `CAP-320`, `CAP-330`:**
  - `CAP-230`: `kind: feature`, `status: live`, `verification: runtime`, `uj: [UJ-13, UJ-16, UJ-20]`, linked to specs `23` and `29`.
  - `CAP-310`: `kind: feature`, `status: live`, `verification: runtime`, `uj: [UJ-19, UJ-21]`, linked to spec `31`.
  - `CAP-320`: `kind: feature`, `status: live`, `verification: docs`, `e2e_remediation_ref: "epic-e2e-uj-governance-remediation/story-4"`, `uj: [UJ-15, UJ-18]`.
  - `CAP-330`: `kind: feature`, `status: live`, `verification: docs`, `e2e_remediation_ref: "epic-e2e-uj-governance-remediation/story-5"`, `uj: [UJ-17, UJ-18]`.
- **REQ-07 (OKR-2) — Consistency Test Constants & Site Sync:** Update `EXPECTED_UJ_NUMBERS = list(range(1, 22))` and `EXPECTED_FR_IDS = [f"FR-{num}" for num in range(1, 41)]` in `tests/unit/test_uj_prd_experience_consistency.py`, sync spec headers (`23`, `29`, `31`), regenerate `capabilities-index.md`, and run `pnpm site:sync` then `pnpm site:check`.

## Invariants & Boundaries

- Binding invariants: `INV-2` (Bidirectional Metadata Parity), `INV-3` (Lockstep Cross-Artifact Consistency), `INV-4` (File Size, DAG & No-Padding Discipline).
- Must not change: Existing `UJ-1`–`UJ-20` numbering or `FR-1`–`FR-36` numbering.
- Option A enforcement check: Confirm `uj_e2e_coverage.py` passes cleanly with `CAP-320` and `CAP-330` set to `verification: docs` + `e2e_remediation_ref` under `agent_check.py gate --profile pre-merge`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-04 | Inspect `prd.md` and `EXPERIENCE.md` §9 | `#### UJ-21.` and matching Key Flow present and cross-referenced | `test_uj_prd_experience_consistency.py` |
| REQ-05 | Inspect `prd.md` `FR-37`–`FR-40` | All 4 FRs reference valid `UJ-*` IDs and stay ordered `FR-1`..`FR-40` | `test_uj_prd_experience_consistency.py` |
| REQ-06 | Inspect `capabilities.yaml` & `capabilities-index.md` | `CAP-230`/`CAP-310` at `runtime`; `CAP-320`/`CAP-330` at `docs` with `e2e_remediation_ref`; total `70` caps | `test_uj_e2e_coverage_gate.py` |
| REQ-07 | Run index regen, site sync/check & pre-merge gate | `0` parity errors, `0` consistency errors, `pnpm site:check` exits `0` | CLI gate + `agent_check.py gate --profile pre-merge` |

Verify: `.venv/bin/python scripts/generate_capabilities_index.py`, `pnpm site:sync`, `pnpm site:check`, `.venv/bin/pytest tests/unit/test_uj_e2e_coverage_gate.py tests/unit/test_uj_prd_experience_consistency.py -q`, and `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` all exit `0`.

## References

- parent — `docs/implementation-artifacts/bmad/epic-e2e-uj-governance-remediation/epic-e2e-uj-governance-remediation.md`
- prd — `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`
- experience — `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`
- registry — `docs/product/capabilities.yaml` & `docs/product/capabilities-index.md`
- consistency test — `tests/unit/test_uj_prd_experience_consistency.py`

## Notes

- Update headers on `23-bilingual-fr-en-i18n-and-rfc9457.spec.ts` (`CAP-230`, `UJ-20`), `29-epic-29-canonical-headers-bilingual.spec.ts` (`CAP-230`), and `31-epic-31-declarative-apm-packs-roundtrip.spec.ts` (`CAP-310`, `UJ-21`) in lockstep with `capabilities.yaml` so Story 1's parity gate remains green.

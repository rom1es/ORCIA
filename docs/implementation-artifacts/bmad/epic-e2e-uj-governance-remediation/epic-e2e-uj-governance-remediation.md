---
type: epic
title: "E2E Coverage, User Journey Alignment & Bidirectional Governance Gate Hardening"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4]
sources:
  - infra/scripts/uj_e2e_coverage.py
  - tests/unit/test_uj_e2e_coverage_gate.py
  - tests/unit/test_uj_prd_experience_consistency.py
  - docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md
  - docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md
  - docs/product/capabilities.yaml
  - docs/product/capabilities-index.md
  - apps/web/src/routes/SpaceSecondaryRouteViews.tsx
companions: []
after: []
refined: true
risk: medium
status: done
---

# E2E Coverage, User Journey Alignment & Bidirectional Governance Gate Hardening

## Description

An audit of ORCIA's 29 Playwright E2E specs, 66 capabilities, 20 PRD User Journeys, and 25 declared frontend routes confirmed that the official `uj_e2e_coverage.py` gate passes, yet uncovered concrete governance and coverage gaps: `uj_e2e_coverage.py` discards `parse_e2e_spec_headers(e2e_dir)` without checking parity (allowing 9 drifted E2E spec headers including a missing `@uj` header on spec `22`), four major delivered areas lack dedicated capabilities/FRs/UJs (`CAP-230` Bilingual i18n + RFC 9457, `CAP-310` Declarative APM Pack Composer/ZIP/Slots/`UJ-21`, `CAP-320` GitHub Connector + Ed25519 SSH Deploy Keys, and `CAP-330` Source Code RAG + URI Auth + CodeGraph), the `/spaces/$workspaceId/deliverables` route has 0 E2E specs, GitHub/SSH and Source Code RAG lack functional E2E specs, and `CAP-001` (OIDC SSO), `CAP-075` (Assistant Stop/Abort SSE), `UJ-2`, and `UJ-15` have partial E2E depth. This standalone epic closes every gap across 7 prioritized stories (P0: S1–S2, P1: S3–S5, P2: S6–S7).

## Outcome

ORCIA enforces bidirectional `@uj`/`@cap` E2E-header ↔ `capabilities.yaml` parity in CI, maintains complete PRD/EXPERIENCE/registry traceability through `UJ-21` and `FR-37`–`FR-40`, covers every live frontend route and recent feature domain with deterministic `$0` Playwright E2E specs, and hardens partial-depth journeys (`OIDC SSO`, SSE abort, `UJ-2`, `UJ-15`).

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Bidirectional E2E Header ↔ Registry Parity | `uj_e2e_coverage.py` discards parsed headers; `9` drifted specs; spec `22` missing `@uj` | Gate blocks missing `@uj`/`@cap` headers and header↔YAML mismatches | All `29` existing specs aligned with `0` mismatches and negative unit tests pass | CI permanently prevents drift across all future E2E additions | `test_uj_e2e_coverage_gate.py`, `uj_e2e_coverage.py` | `1` |
| OKR-2 | PRD / EXPERIENCE / Registry Traceability | `UJ-1`–`UJ-20`, `FR-1`–`FR-36`, `66` caps; Epics 23, 31, GitHub/SSH & Source Code RAG lack dedicated caps/FRs | `UJ-21`, `FR-37`–`FR-40`, `CAP-230`, `CAP-310`, `CAP-320`, `CAP-330` registered and consistent | `CAP-230`/`CAP-310` at `runtime`; `CAP-320`/`CAP-330` tracked via Option A (`docs` + `e2e_remediation_ref`) then promoted to `runtime` | `capabilities-index.md` and showcase site fully synced with `0` gate errors | `test_uj_prd_experience_consistency.py`, `pnpm site:check` | `2`, `4`, `5` |
| OKR-3 | Zero Uncovered Routes & Missing Feature E2E Specs | `/spaces/$workspaceId/deliverables` has `0` E2E specs; GitHub/SSH & Source Code RAG have `0` E2E specs | Dedicated Playwright E2E specs verify `/deliverables`, GitHub/SSH + guided Git UX, and Source Code RAG URI auth + CodeGraph | All specs run deterministically at `$0` with PG18 persistence & cold F5 reload | `25/25` frontend routes visited in E2E and `CAP-320`/`CAP-330` promoted to `verification: runtime` | Playwright targeted runs, `uj_e2e_coverage.py` | `3`, `4`, `5` |
| OKR-4 | Partial-Depth E2E Hardening | No E2E for `OIDC` SSO flow or Assistant Stop/Abort SSE; `UJ-15` lacks Jira/Confluence/SMTP connector checks; `UJ-2` UI depth unconfirmed | `OIDC` loopback stub & SSE Stop/Abort E2E pass cleanly; `UJ-15` spans `16` + `32` | Lock V5 release verified after stream abort; Jira/Confluence/SMTP write-only secrets asserted | `UJ-2` UI-driven What-If & step-N replay confirmed without redundant test padding | Playwright targeted runs, story TLR | `6`, `7` |

## Invariants

- **INV-1 — Deterministic `$0` Hermetic E2E Execution:** All new and updated Playwright E2E tests shall execute against local PG18 and deterministic local stubs/cassette servers (`$0`), with zero external network calls or live SaaS credentials.
- **INV-2 — Bidirectional Metadata Parity & Zero Secret Leakage:** Every functional E2E spec shall maintain exact `@uj`/`@cap` header ↔ `capabilities.yaml` parity, and GitHub/connector tests shall assert that private SSH keys and plaintext secrets never leak in DOM, logs, or API responses.
- **INV-3 — Lockstep Cross-Artifact Consistency:** Adding `UJ-21` and `FR-37`–`FR-40` shall update `prd.md`, `EXPERIENCE.md` §9, `capabilities.yaml`, `capabilities-index.md`, showcase site sync, and `test_uj_prd_experience_consistency.py` constants together.
- **INV-4 — File Size, DAG & No-Padding Discipline:** Every modified or created file shall remain `<= 400` lines, respect ORCIA module boundaries, add zero unapproved dependencies, and extend existing matrices/specs without padding (`[R-CORE-02]`, `[R-CORE-11]`).

## Requirements

- **REQ-01 (OKR-1) — Bidirectional Header Parity Gate:** WHEN `check_uj_e2e_coverage()` runs, it shall validate `@uj` and `@cap` headers on `apps/web/e2e/*.spec.ts` and fail on missing tags, unknown UJs/CAPs, or header↔`capabilities.yaml` mismatches (tolerating foundation capabilities with `uj: []`).
- **REQ-02 (OKR-1) — Align 9 Drifted E2E Spec Headers:** All 9 drifted E2E specs (`00`, `11`, `12-epic16`, `15`, `21`, `22`, `29`, `30`, `31`), including adding `@uj UJ-1, UJ-17` to spec `22`, shall match `capabilities.yaml` with `0` discrepancies.
- **REQ-03 (OKR-1) — Parity Gate Unit Tests:** `tests/unit/test_uj_e2e_coverage_gate.py` shall cover missing `@uj`, missing `@cap`, header-only `@cap`, yaml-only `tests:`, unknown `@uj` in header, and foundation-capability tolerance.
- **REQ-04 (OKR-2) — New PRD User Journey `UJ-21` & `EXPERIENCE.md` Flow:** `prd.md` shall define `#### UJ-21.` for the Epic 31 Declarative APM Pack lifecycle, and `EXPERIENCE.md` §9 shall document the matching flow referencing `UJ-21`.
- **REQ-05 (OKR-2) — New Functional Requirements `FR-37`–`FR-40` & Enriched UJs:** `prd.md` shall define `FR-37`–`FR-40` covering Bilingual FR/EN i18n + RFC 9457, Declarative APM Pack lifecycle, GitHub/Ed25519 SSH Deploy Keys + Guided Git Sources, and Source Code RAG + URI Auth + CodeGraph, and enrich `UJ-13`, `UJ-15`, `UJ-16`, `UJ-17`, `UJ-18`, and `UJ-20`.
- **REQ-06 (OKR-2) — Register `CAP-230`, `CAP-310`, `CAP-320`, `CAP-330`:** `capabilities.yaml` shall register `CAP-230` (`runtime`) and `CAP-310` (`runtime`), and register `CAP-320` and `CAP-330` using Option A (`verification: docs` + `e2e_remediation_ref` pointing to Stories 4 and 5).
- **REQ-07 (OKR-2) — Consistency Test Constants & Site Sync:** `test_uj_prd_experience_consistency.py` shall bump `EXPECTED_UJ_NUMBERS` (`1..21`) and `EXPECTED_FR_IDS` (`1..40`), spec headers (`23`, `29`, `31`) shall sync, `capabilities-index.md` shall be regenerated, and `pnpm site:check` shall pass.
- **REQ-08 (OKR-3) — Deliverables Route E2E Coverage:** Functional Playwright E2E tests shall verify `/spaces/$workspaceId/deliverables` empty state, populated run-scoped `@v1` CAS URI item, cross-workspace isolation, cold F5 reload, and smoke check in spec `11`.
- **REQ-09 (OKR-3) — GitHub Connector & Ed25519 SSH Deploy Keys E2E:** `32-github-connector-ssh-keys-and-git-sources.spec.ts` shall verify native `GITHUB` connector creation, Ed25519 deploy key generation (public-only display, write-only private key), SSRF/probe check, guided Git repository attachment, PG18 persistence across cold F5, and promote `CAP-320` to `verification: runtime`.
- **REQ-10 (OKR-3) — Source Code RAG, URI Auth & CodeGraph E2E:** `33-source-code-rag-uri-auth-and-codegraph.spec.ts` shall verify cross-workspace URI authorization (`403`), deterministic local doc+AST indexing sync state, governed CodeGraph/RAG Assistant tool call with `$0` cassette LLM and verified `[S1]`/`[G1]` citations across cold F5, and promote `CAP-330` to `verification: runtime`.
- **REQ-11 (OKR-4) — OIDC SSO Policy & Flow E2E:** `14-auth-2fa-account-and-profile.spec.ts` shall exercise switching to `OIDC` against a deterministic local loopback OIDC stub, exclusive local-login lockout, callback session issuance, and safe switch-back to `LOCAL` across cold F5.
- **REQ-12 (OKR-4) — Assistant Stop/Abort SSE Streaming E2E:** `02-assistant-streaming-and-folders.spec.ts` and `localLlmCassetteServer.ts` shall support slow-chunk SSE mode, click Stop mid-stream, verify aborted turn persistence in PG18, confirm Lock V5 release, and verify a follow-up turn succeeds cleanly after cold F5.
- **REQ-13 (OKR-4) — Multi-Provider Connector Coverage (`UJ-15`):** `16-ai-models-reindex-connectors-and-broker.spec.ts` shall cover `JIRA`, `CONFLUENCE`, and `SMTP_MAIL` connector persistence with write-only secret masking alongside GitHub (`32`).
- **REQ-14 (OKR-4) — `UJ-2` UI Depth Audit & Hardening:** Audit `19-orchestration-whatif-replay-and-gates.spec.ts` to confirm UI-driven What-If challenge creation, Architect impact artifact persistence, and targeted step-N replay; add explicit UI assertions only where any leg is currently API-shortcutted.

## Story Coverage Matrix

| Story | Priority | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- | --- |
| **S1** | P0-1 | E2E Header and Capabilities Registry Parity Gate | `REQ-01, REQ-02, REQ-03` | `INV-2, INV-4` | `OKR-1` |
| **S2** | P0-2 | PRD Capabilities and User Journey Alignment for Epics 23 31 Git and RAG | `REQ-04, REQ-05, REQ-06, REQ-07` | `INV-2, INV-3, INV-4` | `OKR-2` |
| **S3** | P1-1 | E2E Coverage for Workspace Deliverables Route | `REQ-08` | `INV-1, INV-2, INV-4` | `OKR-3` |
| **S4** | P1-2 | E2E Coverage for GitHub Connector SSH Deploy Keys and Guided Git Sources | `REQ-09` | `INV-1, INV-2, INV-3, INV-4` | `OKR-2, OKR-3` |
| **S5** | P1-3 | E2E Coverage for Source Code RAG URI Authorization and Governed CodeGraph | `REQ-10` | `INV-1, INV-2, INV-3, INV-4` | `OKR-2, OKR-3` |
| **S6** | P2-1 | E2E Hardening for OIDC SSO Policy Flow and Assistant Stream Abort | `REQ-11, REQ-12` | `INV-1, INV-4` | `OKR-4` |
| **S7** | P2-2 | E2E Depth Hardening for Single Spec User Journeys UJ2 and UJ15 | `REQ-13, REQ-14` | `INV-1, INV-2, INV-4` | `OKR-4` |

## Done when

- `uj_e2e_coverage.py` enforces bidirectional `@uj`/`@cap` header ↔ `capabilities.yaml` parity with `0` mismatches across all E2E specs (`OKR-1`, `INV-2`).
- `prd.md`, `EXPERIENCE.md` §9, `capabilities.yaml`, `capabilities-index.md`, showcase site sync, and `test_uj_prd_experience_consistency.py` align cleanly on `UJ-1`–`UJ-21`, `FR-1`–`FR-40`, and `CAP-230`/`CAP-310`/`CAP-320`/`CAP-330` (`OKR-2`, `INV-3`).
- `/spaces/$workspaceId/deliverables`, GitHub/Ed25519 SSH + guided Git sources, and Source Code RAG + URI auth + CodeGraph each pass deterministic `$0` Playwright E2E specs, with `CAP-320` and `CAP-330` promoted to `verification: runtime` (`OKR-3`, `INV-1`).
- `OIDC` SSO loopback stub, Assistant Stop/Abort SSE + Lock V5 recovery, `UJ-15` multi-provider connector masking, and `UJ-2` UI-driven What-If/replay assertions pass cleanly (`OKR-4`, `INV-1`, `INV-4`).
- `agent_check.py gate --profile pre-merge`, `pnpm site:check`, and `test_uj_e2e_coverage_gate.py` + `test_uj_prd_experience_consistency.py` pass with `0` failures.

## Boundaries

- Non-goal: Do not modify production application logic unless a genuine bug is discovered while executing a new E2E spec (escalate before widening story scope).
- Non-goal: Do not add external SaaS or live LLM API calls to Playwright E2E tests (`[R-CORE-03]`).
- Non-goal: Do not introduce new Python or TypeScript dependencies outside `docs/architecture/ARCHITECTURE-SPINE.md`.
- Non-goal: Do not pad test suites with duplicate or no-assert specs (`[R-CORE-02]`).

## References

- gate — `infra/scripts/uj_e2e_coverage.py`, `check_uj_e2e_coverage` & `parse_e2e_spec_headers`
- tests — `tests/unit/test_uj_e2e_coverage_gate.py`, gate unit test suite
- consistency — `tests/unit/test_uj_prd_experience_consistency.py`, `EXPECTED_UJ_NUMBERS` & `EXPECTED_FR_IDS`
- prd — `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`, `UJ-*` & `FR-*`
- experience — `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/EXPERIENCE.md`, `## 9. Key Flows`
- registry — `docs/product/capabilities.yaml` & `docs/product/capabilities-index.md`
- route — `apps/web/src/routes/SpaceSecondaryRouteViews.tsx`, `SpaceDeliverablesRouteView`
- related epics — `docs/implementation-artifacts/bmad/epic-github-connector-and-git-sources-ux/`, `docs/implementation-artifacts/bmad/epic-source-code-rag-codegraph/`

## Notes

- Decision (2026-12-19, Checkpoint 1): Add new `UJ-21` in `prd.md` for the Epic 31 Declarative APM Pack lifecycle, update `EXPERIENCE.md` §9, and bump `EXPECTED_UJ_NUMBERS` in `test_uj_prd_experience_consistency.py`.
- Decision (2026-12-19, Checkpoint 2): Register `CAP-230`, `CAP-310`, `CAP-320`, and `CAP-330`. Use **Option A** in Story 2: register `CAP-320` and `CAP-330` with `verification: docs` + `e2e_remediation_ref` (`epic-e2e-uj-governance-remediation/story-4` and `story-5`), confirming `uj_e2e_coverage.py` accepts them cleanly under `--profile pre-merge`, then promote both to `verification: runtime` in Stories 4 and 5.
- Decision (2026-12-19, Checkpoint 3): Add explicit `FR-37`–`FR-40` in `prd.md` and update `EXPECTED_FR_IDS` in `test_uj_prd_experience_consistency.py` in lockstep.
- Decision (2026-12-19, Checkpoint 4): Scaffold this epic and 7 stories in dedicated branch `feat/epic-e2e-uj-governance-remediation` and worktree `/home/romain/Documents/Projects/ORCIA-e2e-uj-governance-remediation` without modifying the main working tree or implementing P0–P2 in the planning thread.

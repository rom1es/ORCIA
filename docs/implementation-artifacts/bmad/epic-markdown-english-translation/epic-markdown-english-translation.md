---
type: epic
title: "Full Repository Markdown Translation to English (Excluding i18n)"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - README.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - docs/architecture/adr/00-spine-context.md
  - docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md
  - docs/product/capabilities.yaml
  - packs/sdlc/agents/orchestrateur-produit.md
  - specs/epic-09-process-studio/00-epic-brief-and-stories.md
  - docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md
companions: []
after: []
refined: true
risk: medium
---

# Full Repository Markdown Translation to English (Excluding i18n)

## Description

An audit of all 925 git-tracked Markdown files in ORCIA identified ~400 non-i18n files containing French prose across active documentation (`README.md`, `docs/operations/`, `docs/architecture/`, `docs/planning-artifacts/`, `docs/product/capabilities-index.md`), declarative pack definitions (`packs/sdlc/`, `packs/orcia-docs/`), legacy specs (`specs/epic-{09,11,16}-*/`), active BMAD/TLR residuals, and cold v6 archives (`docs/implementation-artifacts/archive-v6/` and `docs/implementation-artifacts/tech-lead-reports/archive-v6/`). This standalone epic delivers a deterministic zero-French audit gate and translates all non-i18n Markdown prose (plus capability titles in `docs/product/capabilities.yaml`) into idiomatic technical English in-place, while strictly preserving all French i18n help files (`docs/help/fr/*.md`, `packs/sdlc/help/fr/*.md`) and existing file/slug contracts.

## Outcome

Every non-i18n Markdown document in the repository—from `README.md` and ADRs to declarative packs, legacy specs, capability index, and v6 archives—is written in clear, accurate technical English without breaking `pack://` references, generated catalog checks, tests, or French i18n user documentation.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Deterministic Audit & Active Core Docs English Coverage | 34 French core/ADR/planning files (~3,126 L) and no automated French-prose gate | `scripts/check_markdown_english.py` runs deterministically; `README.md`, operations, spine, and architecture docs translated | All 25 ADRs plus PRD (`prd.md`) and UX (`EXPERIENCE.md`, `DESIGN.md`) fully translated with links intact | `0` French hits in `README.md`, `docs/operations/`, `docs/architecture/`, and `docs/planning-artifacts/` | `scripts/check_markdown_english.py` per directory, `scripts/lint_spine.py` | `1, 2, 3` |
| OKR-2 | Capabilities Index, Declarative Packs & Legacy Specs Translation | 66 French titles in `capabilities.yaml`, 13 French pack `.md` files, 13 French `specs/` files | `capabilities.yaml` titles translated and `capabilities-index.md` regenerated; pack prose translated in-place | All 13 `specs/epic-{09,11,16}` files translated; `pnpm site:check` and pack unit tests pass | `0` French hits across `docs/product/`, `packs/` (excl. `help/fr/`), and `specs/` with `0` test regressions | `pnpm site:check`, `pytest tests/unit/packs/`, audit script | `4, 5, 6` |
| OKR-3 | Cold v6 Archives Full English Translation | 93 files (~12,800 L) in `archive-v6/` and 199 files (~23,920 L) in `tech-lead-reports/archive-v6/` in French | All 93 `archive-v6/` files and 112 story-numbered archived TLRs translated in bounded Q-08 waves | All 86 dated archived TLRs and `archive-v6/README.md` translated; `pnpm site:sync` & `site:check` pass | `0` French hits across all 292 cold archive files with intact `parse_tech_lead_reports` table & links | `scripts/check_markdown_english.py`, `pnpm site:check` | `7, 8, 9` |
| OKR-4 | Repo-Wide Zero-French Gate & 100% i18n Preservation | Residual French in active BMAD/TLR docs; no repo-wide CI/static check | Active BMAD/TLR residuals cleaned; `docs/implementation-artifacts/tech-lead-reports/README.md` untouched | `scripts/check_markdown_english.py --strict` exits `0` across all ~925 tracked `.md` files | `0` diff lines on all 20 `help/fr/*.md` files and `apps/web/src/i18n/**`; `agent_check.py static` exits `0` | `scripts/check_markdown_english.py --strict`, `git diff`, `agent_check.py static` | `10` |

## Invariants

- **INV-1 — i18n Preservation:** The epic shall never modify or delete `docs/help/fr/*.md` (19 files), `packs/sdlc/help/fr/spaces-sources.md` (1 file), `apps/web/src/i18n/**`, or intentional French UI test assertions/examples.
- **INV-2 — Filename, Slug & Contract Stability:** Translation shall occur strictly in-place with zero `.md` file renames, preserving `faq-architecture-modele-metier.md`, `AD-01..24` filenames, `pack://` URIs, `command_handle`, `skill_refs`, `connector_slots`, `CAP-xxx`, `UJ-xx`, `AD-NN`, and `REQ-xx` identifiers.
- **INV-3 — Generated Artifacts & Governance Guardrails:** Never hand-edit `docs/product/capabilities-index.md` without updating `docs/product/capabilities.yaml` and running `scripts/generate_capabilities_index.py` + `pnpm site:sync`; never modify `docs/implementation-artifacts/tech-lead-reports/README.md`; keep `parse_tech_lead_reports` table format intact in `archive-v6/README.md`; keep `pnpm site:check` and `scripts/lint_spine.py` green.
- **INV-4 — Technical & Structural Fidelity:** Fenced code blocks, CLI commands, API endpoints, SQL/Pydantic/TypeScript identifiers, Mermaid node IDs/syntax, and relative markdown links shall remain valid and semantically faithful when translating natural-language prose.
- **INV-5 — Deterministic Audit & Q-08 Wave Hygiene:** Every story shall verify its target paths with `scripts/check_markdown_english.py`, and large archive stories (`S7`–`S9`) shall execute in bounded Q-08 waves (`<= 25` files/wave).

## Requirements

- **REQ-01 (OKR-1) — Deterministic French Markdown Audit Script:** WHEN `scripts/check_markdown_english.py` runs, it shall scan git-tracked `.md` files (excluding `**/help/fr/**`), support `--path` and `--strict` flags, and fail if French prose remains outside allowlisted i18n examples.
- **REQ-02 (OKR-1) — Root README, Operations Contract & Spine Heading Translation:** WHEN translating root and operational docs, `README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, and the French heading in `docs/architecture/ARCHITECTURE-SPINE.md` shall be written in English.
- **REQ-03 (OKR-1) — Architecture Overview & Business Model FAQ Translation:** WHEN translating core architecture prose, `docs/architecture/architecture.md` and `docs/architecture/faq-architecture-modele-metier.md` shall be translated in-place preserving filenames and cross-links.
- **REQ-04 (OKR-1) — All 25 Architecture Decision Records Translation:** WHEN translating `docs/architecture/adr/`, `00-spine-context.md` and `AD-01` through `AD-24` shall be translated in-place keeping `AD-NN` IDs, filenames, and binding contracts intact.
- **REQ-05 (OKR-1) — Product Requirements & UX Design Artifacts Translation:** WHEN translating planning artifacts, `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md` and `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/{EXPERIENCE.md,DESIGN.md}` shall be translated into English preserving intentional bilingual UI label examples.
- **REQ-06 (OKR-2) — Capabilities YAML Titles Translation & Deterministic Index/Site Sync:** WHEN translating product capabilities, all 66 capability titles in `docs/product/capabilities.yaml` shall be translated to English and `docs/product/capabilities-index.md` plus site artifacts regenerated via `generate_capabilities_index.py` and `pnpm site:sync`.
- **REQ-07 (OKR-2) — Declarative Packs Agent, Skill & Gate Prose Translation:** WHEN translating declarative packs, the 13 non-i18n markdown files under `packs/sdlc/{agents,skills,gates}/` and `packs/orcia-docs/{agents,skills}/` shall be translated in-place preserving filenames, frontmatter contract keys, and `packs/sdlc/help/fr/`.
- **REQ-08 (OKR-2) — Pack Loader & Test Non-Regression Verification:** WHEN pack prose changes land, `tests/unit/packs/test_declarative_packs_loading.py` and affected unit/UI tests shall pass with zero regressions.
- **REQ-09 (OKR-2) — Legacy Epic 09, 11 & 16 Specs Translation:** WHEN translating legacy specifications, all 13 markdown files across `specs/epic-09-process-studio/`, `specs/epic-11-reflexive-agent-harness/`, and `specs/epic-16-reflexive-agent-harness/` shall be translated in-place.
- **REQ-10 (OKR-3) — BMAD v6 Cold Archive Translation:** WHEN translating `docs/implementation-artifacts/archive-v6/`, all 93 files across root, `epics/`, `research/`, `reviews/`, and `e2e-campaign-epic-21..24/` shall be translated in bounded Q-08 waves.
- **REQ-11 (OKR-3) — Archived Tech Lead Reports (Epics 01–35) Translation:** WHEN translating story-numbered archived TLRs under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, all 112 files (`1-*` through `35-*`) shall be translated in bounded Q-08 waves.
- **REQ-12 (OKR-3) — Archived Tech Lead Reports (Dated 2026-11 / 2026-12) Translation:** WHEN translating dated archived TLRs under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`, all 86 dated files (`2026-11-*` and `2026-12-*`) shall be translated in bounded Q-08 waves.
- **REQ-13 (OKR-3) — Archived TLR Index Translation & Site Catalog Sync:** WHEN translating `docs/implementation-artifacts/tech-lead-reports/archive-v6/README.md`, domain and summary prose shall be translated while keeping `reportFile` names and `parse_tech_lead_reports` structure intact, followed by `pnpm site:sync` and `pnpm site:check`.
- **REQ-14 (OKR-4) — Active BMAD & TLR Residual French Cleanup:** WHEN auditing active `docs/implementation-artifacts/bmad/` and active `docs/implementation-artifacts/tech-lead-reports/`, stray French prose shall be translated while preserving intentional FR UI quotes and leaving `tech-lead-reports/README.md` untouched.
- **REQ-15 (OKR-4) — Repo-Wide Zero-French Gate & Full Static/Site Verification:** WHEN all translation stories complete, `scripts/check_markdown_english.py --strict`, i18n zero-diff verification, `pnpm site:check`, `scripts/lint_spine.py`, and `scripts/agent_check.py static` shall all pass.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Translation Audit Guard, Root README, Operations & Spine Heading | `REQ-01, REQ-02` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-1` |
| **S2** | Core Architecture Docs, Business FAQ & 25 ADR Corpus | `REQ-03, REQ-04` | `INV-2, INV-3, INV-4, INV-5` | `OKR-1` |
| **S3** | Planning Artifacts (PRD & UX EXPERIENCE/DESIGN) | `REQ-05` | `INV-1, INV-2, INV-4, INV-5` | `OKR-1` |
| **S4** | Capabilities YAML Titles, Index Regeneration & Site Catalog Sync | `REQ-06` | `INV-2, INV-3, INV-4, INV-5` | `OKR-2` |
| **S5** | Declarative Packs (SDLC & ORCIA-Docs) Prose & Loader Verification | `REQ-07, REQ-08` | `INV-1, INV-2, INV-4, INV-5` | `OKR-2` |
| **S6** | Legacy Specifications (`specs/epic-09`, `epic-11`, `epic-16`) | `REQ-09` | `INV-2, INV-4, INV-5` | `OKR-2` |
| **S7** | BMAD v6 Cold Archive (`docs/implementation-artifacts/archive-v6/`) | `REQ-10` | `INV-2, INV-4, INV-5` | `OKR-3` |
| **S8** | Archived Tech Lead Reports (Story-Numbered Epics 01–35) | `REQ-11` | `INV-2, INV-4, INV-5` | `OKR-3` |
| **S9** | Archived Tech Lead Reports (Dated 2026-11 / 2026-12) & Index Sync | `REQ-12, REQ-13` | `INV-2, INV-3, INV-4, INV-5` | `OKR-3` |
| **S10** | Active BMAD/TLR Residual Cleanup & Final Zero-French Gate | `REQ-14, REQ-15` | `INV-1, INV-2, INV-3, INV-4, INV-5` | `OKR-4` |

## Done when

- `scripts/check_markdown_english.py --strict` exits `0` across all git-tracked `.md` files (`OKR-4`, `INV-5`).
- Zero files under `docs/help/fr/`, `packs/sdlc/help/fr/`, or `apps/web/src/i18n/` are modified, and `docs/implementation-artifacts/tech-lead-reports/README.md` is unmodified (`INV-1`, `INV-3`).
- `docs/product/capabilities-index.md` is regenerated cleanly from translated `docs/product/capabilities.yaml`, and `pnpm site:check`, `scripts/lint_spine.py`, pack unit tests, and `scripts/agent_check.py static` all pass (`OKR-2`, `OKR-3`, `INV-2`, `INV-3`).

## Boundaries

- Non-goal: Do NOT translate `docs/help/fr/*.md`, `packs/sdlc/help/fr/*.md`, or `apps/web/src/i18n/**` (French i18n assets).
- Non-goal: Do NOT rename `.md` files or change `pack://` URIs, `command_handle`, `skill_refs`, `connector_slots`, or `AD-NN` / `CAP-xxx` IDs.
- Non-goal: Do NOT hand-edit generated files (`docs/product/capabilities-index.md`, `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html`); always regenerate via `generate_capabilities_index.py` and `pnpm site:sync`.
- Non-goal: Do NOT modify `docs/implementation-artifacts/tech-lead-reports/README.md` (`[R-CORE-11]`).

## References

- root — `README.md`, repository overview
- architecture — `docs/architecture/ARCHITECTURE-SPINE.md`, `docs/architecture/architecture.md`, `docs/architecture/faq-architecture-modele-metier.md`, `docs/architecture/adr/`
- planning — `docs/planning-artifacts/prds/prd-ORCIA-2026-10-24/prd.md`, `docs/planning-artifacts/ux-designs/ux-ORCIA-2026-10-24/`
- product — `docs/product/capabilities.yaml`, `docs/product/capabilities-index.md`
- packs — `packs/sdlc/{agents,skills,gates}/`, `packs/orcia-docs/{agents,skills}/`
- specs — `specs/epic-{09-process-studio,11-reflexive-agent-harness,16-reflexive-agent-harness}/`
- archives — `docs/implementation-artifacts/archive-v6/`, `docs/implementation-artifacts/tech-lead-reports/archive-v6/`

## Notes

- Decision (2026-12-12): Include cold v6 archives (292 files, ~36.7k lines) in scope via bounded Q-08 wave stories (`S7`–`S9`).
- Decision (2026-12-12): Translate `specs/` and `packs/` prose in-place while preserving all filenames, slugs, and frontmatter contract keys so tests remain green.
- Decision (2026-12-12): Translate the 66 capability titles in `docs/product/capabilities.yaml` and regenerate `docs/product/capabilities-index.md` + `pnpm site:sync` rather than hand-editing generated outputs.
- Decision (2026-12-12): Exclude all 20 i18n `help/fr/` markdown files and `docs/implementation-artifacts/tech-lead-reports/README.md`.

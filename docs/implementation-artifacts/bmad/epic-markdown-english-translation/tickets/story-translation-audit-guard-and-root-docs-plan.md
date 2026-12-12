---
title: 'Translation Audit Guard and Root Docs'
type: chore
ticket: '1'
created: '2026-12-12'
status: done # draft | ready-for-dev | in-progress | in-review | built | done | blocked | dropped
baseline_revision: '5dbb665882c8fcf8bdd208da41408615d080e280'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - README.md
  - docs/operations/openshift-clusterlogforwarder-contract.md
  - docs/architecture/ARCHITECTURE-SPINE.md
  - scripts/lint_spine.py
  - scripts/agent_check.py
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-01, REQ-02, INV-1, INV-2, INV-3, INV-4, INV-5, OKR-1

**Problem:** ORCIA lacks an automated French-prose audit script for tracked Markdown files, and core entry-point documentation (`README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, and one heading in `docs/architecture/ARCHITECTURE-SPINE.md`) still contains French prose.

**Approach:** Implement a stdlib-only deterministic audit CLI (`scripts/check_markdown_english.py`) with `--path`, `--strict`, and `--json` flags that excludes `**/help/fr/**` and active TLR `README.md`, add hermetic L1a unit tests, and translate the three target documents in-place while preserving identifiers, code fences, Mermaid IDs, and i18n assets.

## Boundaries & Constraints

**Always:** `INV-1` (never touch `docs/help/fr/*.md`, `packs/sdlc/help/fr/spaces-sources.md`, or `apps/web/src/i18n/**`); `INV-2` (zero file renames, preserve `OPS-OPENSHIFT-LOGGING-01`, `AD-NN`, `CAP-xxx`, Mermaid node IDs); `INV-3` (never edit `docs/implementation-artifacts/tech-lead-reports/README.md`, run `pnpm site:sync` after `ARCHITECTURE-SPINE.md` edit); `INV-4` (preserve fenced code, CLI commands, URLs, links); `INV-5` (verify with `check_markdown_english.py`); keep Python files `<= 400` L (`[R-CORE-11]`) with ASCII-English comments/docstrings.

**Never:** Wire `check_markdown_english.py` into `agent_check.py static` in Story 1; modify Stories 2–10 target files; run `close-story` / `generate_tlr_index.py` on this TLR-exempt story.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|---|
| REQ-01 | Detect French prose | Markdown with accents, elisions, guillemets, or >=2 French stopwords | Reports line hit and exits `1` | Missing `--path` exits `2` |
| REQ-01 | Allow English & noise | English prose, loanwords, inline-code FR literals, FR filenames, URLs | Reports `0` hits and exits `0` | No error expected |
| INV-1 | Exclude i18n & TLR index | `docs/help/fr/**`, `packs/sdlc/help/fr/**`, `tech-lead-reports/README.md` | Skipped (`excluded_count` increments), exits `0` | No error expected |
| REQ-01 | Inline opt-outs & `--strict` | Ignore comments; French in `mermaid` quotes or `bash`/`text` `#` comments | Ignored lines skipped; fences checked only under `--strict` | Exits `1` under `--strict` |
| REQ-02 | Target docs translated | `README.md`, `openshift-clusterlogforwarder-contract.md`, `ARCHITECTURE-SPINE.md` | `--strict` reports `0` hits; `lint_spine.py` and `site:check` pass | Existing assertions preserved |

</frozen-after-approval>

## Code Map

- `scripts/check_markdown_english.py` -- New stdlib-only deterministic French-prose scanner CLI (`<= 400` L).
- `tests/unit/tooling/test_check_markdown_english.py` -- New hermetic L1a unit test suite (`<= 400` L).
- `README.md` -- Root project overview translated from French to English in-place (303 L).
- `docs/operations/openshift-clusterlogforwarder-contract.md` -- OpenShift logging contract translated in-place preserving `OPS-OPENSHIFT-LOGGING-01` clauses (56 L).
- `docs/architecture/ARCHITECTURE-SPINE.md` -- Line 325 heading `### Diagramme Entité-Relation du Noyau (Core ERD)` translated to `### Core Entity-Relationship Diagram (Core ERD)`.

## Tasks & Acceptance

**Execution:**
- [x] `scripts/check_markdown_english.py` -- create stdlib-only CLI & library (`--path`, `--strict`, `--json`, `--repo-root`) -- satisfies REQ-01 and INV-1..INV-5.
- [x] `tests/unit/tooling/test_check_markdown_english.py` -- create hermetic L1a tests covering matrix scenarios and real target paths -- verifies REQ-01 and REQ-02.
- [x] `docs/architecture/ARCHITECTURE-SPINE.md` -- translate L325 heading only and run `pnpm site:sync` -- satisfies REQ-02 and INV-3.
- [x] `docs/operations/openshift-clusterlogforwarder-contract.md` -- translate all French prose preserving contract tokens -- satisfies REQ-02 and INV-2/INV-4.
- [x] `README.md` -- translate prose, tables, Mermaid labels, and tree/bash comments preserving commands and links -- satisfies REQ-02 and INV-4.

**Acceptance Criteria:**
- REQ-01: WHEN `scripts/check_markdown_english.py` runs on `docs/help/fr`, it shall exclude French i18n paths and exit `0`; WHEN run with `--strict` on translated target docs, it shall report `0` hits and exit `0`.
- REQ-02: WHEN `README.md`, `docs/operations/openshift-clusterlogforwarder-contract.md`, and `docs/architecture/ARCHITECTURE-SPINE.md` are translated, `scripts/lint_spine.py`, `pnpm site:check`, and affected unit tests shall pass.

## Implementation Notes

- Created stdlib-only `scripts/check_markdown_english.py` (351 L) and hermetic unit tests `tests/unit/tooling/test_check_markdown_english.py` (201 L).
- Translated `docs/architecture/ARCHITECTURE-SPINE.md` L325, `docs/operations/openshift-clusterlogforwarder-contract.md`, and `README.md` in-place; ran `pnpm site:sync` cleanly with zero unintended diffs.
- Verified `check_markdown_english.py --path docs/help/fr` (`0` hits, 19 excluded), `--strict` on all 3 target docs (`0` hits), `lint_spine.py` (`0` findings), targeted pytest (`24` passed), `ruff`, `mypy --strict`, `lint_tests.py`, and `gate --profile post-worker` (`7/7` checks).

## Plan Change Log

## Review Triage Log

- **Pass 1 (`quick`, `flash`)**: `0` high / `0` medium / `0` low / `0` false / `0` maybe-false (clean pass across `.agent_check/tmp/diff-5dbb665882c8.diff`).

## Design Notes

- Strip inline code spans, link destinations, URLs, slash-paths, and known code/doc filenames before French signal detection so preserved French slugs (`faq-architecture-modele-metier.md`) and quoted FR UI examples (`` `"Niveau de modèle"` ``) do not trigger false positives.
- Keep all comments and docstrings in Python files pure ASCII English so `test_i18n_backend_catalog_and_english_dev_audit.py` passes without false positives.

## Verification

**Commands:**
- `pnpm site:sync` -- expected: exit `0`.
- `.venv/bin/python scripts/check_markdown_english.py --path docs/help/fr` -- expected: exit `0`.
- `.venv/bin/python scripts/check_markdown_english.py --strict --path README.md --path docs/operations/openshift-clusterlogforwarder-contract.md --path docs/architecture/ARCHITECTURE-SPINE.md` -- expected: `0` hits, exit `0`.
- `.venv/bin/python scripts/lint_spine.py --workspace docs/architecture` -- expected: exit `0`, `total_findings == 0`.
- `.venv/bin/pytest tests/unit/tooling/test_check_markdown_english.py tests/unit/test_story_7_0c_openshift_scc_kustomize_and_ready.py tests/unit/tooling/test_generate_capabilities_index.py --no-cov -q` -- expected: all pass.
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge --base-rev 5dbb665882c8fcf8bdd208da41408615d080e280` -- expected: exit `0`.

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Add | `tests/unit/tooling/test_check_markdown_english.py` | Covers REQ-01 audit logic, exclusions, inline opt-outs, `--strict` fences, JSON/error exits, and REQ-02 target docs; `test_story_7_0c_openshift_scc_kustomize_and_ready.py` + `test_generate_capabilities_index.py` verify existing contracts. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript or frontend code modified. |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no database, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector schema changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: no LLM prompts or cognitive evals touched. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, SSRF, or runtime security boundary changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no web UI routes or E2E flows modified. |

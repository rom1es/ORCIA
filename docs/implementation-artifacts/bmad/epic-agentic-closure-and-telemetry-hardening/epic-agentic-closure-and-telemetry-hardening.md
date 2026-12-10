---
type: epic
title: "Agentic Closure, Plan Hygiene & Telemetry Hardening"
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-3, INV-4]
sources:
  - docs/strategy/strategie-agentique-hybride.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/bmad-build-auto.toml
  - _bmad/custom/rules.toml
companions:
  - docs/strategy/strategie-agentique-hybride.md
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
after: []
refined: true
risk: medium
---

# Agentic Closure, Plan Hygiene & Telemetry Hardening

## Description

An audit of all 32 conversations (`805` turns, `26.08M` weighted cost units) from `epic-bmad-v6-to-v7-artifacts-cleanup` against [strategie-agentique-hybride.md](docs/strategy/strategie-agentique-hybride.md) exposed avoidable coordinator turn bloat (`68–170` parent turns vs `<= 45` cap), Story 1's `69`-inversion split-brain race (`~6.5–7.0M` wasted units), Story 3 bypassing `on_complete` steps 1–5 to hand-write a TLR without telemetry or a `pre-merge` verdict, doubled `story-` TLR filenames, oversized `3.1k–4.3k`-token plans, `0.0%` reported Pro Share on `xhigh` lenses, and omitted Q-08 Plan-session costs. This standalone epic consolidates closure into one fail-closed CLI command, enforces TLR and plan hygiene gates, and restores end-to-end telemetry accuracy.

## Outcome

BMAD orchestrators close stories in one deterministic command (`<= 45` coordinator turns), ship non-stuttered telemetry-verified TLRs from compact `<= 1,300`-token plans, and measure true multi-session Q-08, `pro`, and split-brain costs.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | Deterministic closure & TLR integrity | `8` sequential LLM closure turns (`on_complete` 1–8); Story 3 bypassed 1–5; doubled `story-` filenames | `agent_check.py close-story` runs steps 1–8 fail-closed; non-stuttered TLR filenames | `check_implementation_docs.py` enforces `pre-merge` verdict + `### 3.4` telemetry for `>= 2026-12-11` | `0` closure skips & `<= 45` coordinator turns on next pilot story | `agent_check.py close-story`, `check_implementation_docs.py`, unit tests | `1` |
| OKR-2 | Plan compactness & Q-08 / gate hygiene | Plans `3.1k–4.3k` tokens; Q-08 skipped on 3/4 stories; 47 KV cliffs; `detect-secrets` SHA bounces | `preflight_story_scope.py` warns `> 1,600` plan tokens; `bmad-build*.toml` updated | Plans link `.agent_check/tmp/scout_pack-<story_id>.md` (`<= 1,300` tok) & auto-allowlist `baseline_revision:` | Isolated gate turns & Q-08 `"Approve and stop"` cut fresh-token waste | `preflight_story_scope.py`, `lint_agent_governance.py`, `resolve_customization.py --check` | `1` |
| OKR-3 | Multi-session, `pro` & split-brain telemetry | `Pro Share: 0.0%` on `xhigh`; Q-08 Plan session omitted (`20%` missing); `step_index_inversions` untracked | Repeatable/comma `--conv` aggregates Plan + Exec; `xhigh` weighted as `deep`; inversions counted | `model-catalog.toml` parity kept (`0` edits to `.agents/skills/bmad*`) | JSON + Markdown reports expose `step_index_inversions` & accurate `deep` cost share | `agent_token_report.py`, `test_agent_token_report*.py` | `2` |

## Invariants

- **INV-1 — Zero Governance and Toolchain Regression:** Static, governance, BMAD schema, and tooling unit checks shall exit 0 after every change.
- **INV-2 — Historical TLR Immutability:** `check_implementation_docs.py` shall preserve immutable active TLRs dated `<= 2026-12-10` and `archive-v6/` reports without retroactive edits.
- **INV-3 — Upstream BMAD Skill Isolation:** Customizations and telemetry classifiers shall never modify installed `.agents/skills/bmad*` files or break `FALLBACK_MODEL_CATALOG` parity.
- **INV-4 — Fail-Closed Closure Guards:** IF plan status is invalid or `baseline_revision` is missing or `NO_VCS`, THEN `close-story` shall abort without side effects.

## Requirements

- **REQ-01 (OKR-1) — Unified Deterministic Closure Command:** WHEN `agent_check.py close-story` runs on a built plan, the runner shall execute `on_complete` steps 1 through 8 sequentially.
- **REQ-02 (OKR-1) — Fail-Closed Closure Preconditions:** IF plan status is not `built` or `done` or `baseline_revision` is empty or `NO_VCS`, THEN `close-story` shall exit non-zero before running steps.
- **REQ-03 (OKR-1) — v7 TLR Telemetry Enforcement:** WHEN `check_implementation_docs.py` validates non-exempt active reports dated `>= 2026-12-11`, the validator shall require a `pre-merge` gate verdict plus `### 3.4` telemetry.
- **REQ-04 (OKR-1) — Canonical Non-Stuttered TLR Filenames:** WHEN `derive_tlr_filename` builds a report filename from story key and title, the generator shall omit duplicate `story-` prefixes or repeated slug segments.
- **REQ-05 (OKR-2) — Plan Token Budget Preflight Gate:** IF a story plan exceeds `1,600` estimated tokens, THEN `preflight_story_scope.py` shall emit a plan-oversize warning citing the `1,300`-token target.
- **REQ-06 (OKR-2) — Build Workflow Hygiene and Q-08 Guards:** WHEN `_bmad/custom/bmad-build*.toml` renders workflows, the rules shall mandate `close-story`, Q-08 stop, isolated gates, path-linked scout packs, and allowlisted `baseline_revision:`.
- **REQ-07 (OKR-3) — Multi-Session Q-08 Telemetry Aggregation:** WHEN `agent_token_report.py` or `close-story` receives repeated or comma-separated `--conv` UUIDs, telemetry shall aggregate all roots with deduplicated subagents.
- **REQ-08 (OKR-3) — Effort-Tiered xhigh Model Weighting:** WHEN `classify_catalog_model` classifies an `xhigh`-suffixed tiered model, the classifier shall assign the `deep` tier without mutating `model-catalog.toml`.
- **REQ-09 (OKR-3) — Split-Brain Inversion Detection:** IF a transcript contains non-monotonic `step_index` transitions, THEN `token_parser.py` shall record `step_index_inversions` for split-brain reporting in `agent_token_report.py`.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Deterministic Closure and Plan Hygiene | `REQ-01, REQ-02, REQ-03, REQ-04, REQ-05, REQ-06` | `INV-1, INV-2, INV-3, INV-4` | `OKR-1, OKR-2` |
| **S2** | Telemetry Accuracy and Split-Brain Detection | `REQ-07, REQ-08, REQ-09` | `INV-1, INV-3` | `OKR-3` |

## Done when

- `scripts/agent_check.py close-story` passes unit tests for steps 1–8 execution and fail-closed preconditions (`OKR-1`, `INV-4`), `check_implementation_docs.py` enforces `pre-merge` + `### 3.4` on `>= 2026-12-11` TLRs without altering `<= 2026-12-10` or `archive-v6/` reports (`INV-2`), and `derive_tlr_filename` eliminates duplicated `story-` / slug prefixes (`OKR-1`).
- `scripts/preflight_story_scope.py` warns on plans `> 1,600` tokens (`OKR-2`), `_bmad/custom/bmad-build*.toml` enforces Q-08 stop, isolated gate turns, path-linked scout packs, `baseline_revision:` allowlisting, and `close-story`, and `resolve_customization.py --check` + `lint_agent_governance.py` exit `0` (`INV-1`, `INV-3`).
- `scripts/agent_token_report.py` aggregates repeated/comma-separated `--conv` UUIDs across Plan + Exec sessions, `classify_catalog_model` weights `*-xhigh` as `deep` without touching `model-catalog.toml` (`INV-3`), and `token_parser.py` exposes `step_index_inversions` (`OKR-3`).
- `scripts/agent_check.py static`, `scripts/check_implementation_docs.py`, and targeted tooling unit suites exit `0` (`INV-1`).

## Boundaries

- Non-goal: Do not modify installed upstream BMAD skills under `.agents/skills/bmad*` (including `.agents/skills/bmad/assets/model-catalog.toml`).
- Non-goal: Do not retroactively edit immutable historical TLRs dated `<= 2026-12-10` or files under `docs/implementation-artifacts/tech-lead-reports/archive-v6/`.
- Non-goal: Do not change AD-17 numeric quality thresholds (`diff-cover >= 80%`, Tier-1 `>= 80%`, `<= 1.0 s` unit budget) or run `git push` from `close-story`.
- Non-goal: Do not modify local gitignored `_bmad/custom/config.user.toml`.

## References

- strategy — `docs/strategy/strategie-agentique-hybride.md`, §3–§7
- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, §1–§5
- custom — `_bmad/custom/bmad-build.toml`, `persistent_facts` and `on_complete`
- custom — `_bmad/custom/bmad-build-auto.toml`, `persistent_facts` and `on_complete`
- rules — `_bmad/custom/rules.toml`, `orcia-build-shared-orchestration`

## Notes

- Decision (2026-12-10, D1): Enforce v7 `pre-merge` verdict + `### 3.4` telemetry checks in `check_implementation_docs.py` starting at report date `>= 2026-12-11` (with frontmatter `telemetry_exempt: true` opt-out) so immutable historical TLRs (`<= 2026-12-10` and `archive-v6/`) stay valid untouched (`INV-2`).
- Decision (2026-12-10, D2): Elevate `*-xhigh` effort-tiered models to `deep` (`3.0x`) inside `scripts/agent_check_lib/model_catalog.py` without editing `.agents/skills/bmad/assets/model-catalog.toml` or breaking `FALLBACK_MODEL_CATALOG` 1:1 parity (`INV-3`), updating `test_agent_token_report_catalog_and_output.py` accordingly.
- Decision (2026-12-10, D3): Sequence Story 2 after Story 1 (`after = [1]`) because Story 2 wires multi-`--conv` Q-08 aggregation through Story 1's `agent_check.py close-story` command.
- Decision (2026-12-10, D4): `scripts/agent_token_report.py:317` already supports repeated `--conv` (`action="append"`), so Story 2 adds comma-separated `--conv a,b` splitting, multi-root Plan+Exec aggregation tests, and `close-story` passthrough.

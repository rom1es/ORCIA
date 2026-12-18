---
type: epic
title: "FinOps Hardening Wave 3"
okrs: [OKR-1, OKR-2, OKR-3, OKR-4]
invariants: [INV-1, INV-2, INV-3, INV-4, INV-5]
sources:
  - scripts/agent_check.py
  - scripts/agent_check_lib/stage_diff.py
  - scripts/agent_check_lib/scout_story.py
  - scripts/agent_check_lib/impact.py
  - scripts/agent_check_lib/finops_helpers.py
  - scripts/agent_check_lib/token_parser.py
  - scripts/preflight_story_scope.py
  - scripts/agent_token_report.py
  - scripts/scout_pack.py
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/rules.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/strategy/strategie-agentique-hybride.md
companions: []
after: []
refined: true
risk: medium
---

# FinOps Hardening Wave 3

## Description

Forensic FinOps audits of `ORCIA-github-git-sources` and `ORCIA-source-code-rag` established an end-to-end baseline of `11.77M WtU/story` driven by `51.3%` cached-input share, `348k-504k` peak Root Exec context, `11.6%` KV-cache cliff excess cost, `14.3%` `deep` (`3.0x`) tier share, `4.0` `close-story` invocations per story, and a `-11.4%` project telemetry blind spot. This epic implements the full Wave 3 FinOps remediation roadmap (`FIN-01` through `FIN-11` plus fail-open deterministic GitNexus CodeGraph integration) to cut story cost to `<= 7.0M WtU/story` (`<= 3.5M WtU / 1k LOC`) with zero loss in test coverage or security posture.

## Outcome

Story planning, execution, review, and closure operate within bounded context windows and deterministic CLI guardrails: `stage-diff` emits AST symbol manifests, `preflight` fails closed on oversized plans or malformed schemas, `impact` enforces bimodal sandbox and connector test coverage, `fmt-fix` replaces multi-step lint retries, `agent_token_report` surfaces KV-cache cliff waste and epic-wide rollups, BMAD orchestration enforces the 2-session `Q-08` split and `T-D3` review cadence, and a `<= 500ms` fail-open GitNexus client supplies 1-hop blast-radius telemetry at zero LLM token overhead.

## OKRs

| ID | Measure | Baseline | Passable | Good | Excellent | How Measured | Owning Stories |
| --- | --- | --- | --- | --- | --- | --- | --- |
| OKR-1 | End-to-End Story Cost & Context Cap | `11.77M WtU/story`; `348k-504k` peak context; `< 60k` plan cap unforced | `<= 8.5M WtU/story`; `<= 250k` peak context; fail-closed preflight `> 1600` tokens | `<= 7.0M WtU/story` (`<= 3.5M WtU / 1k LOC`); `<= 220k` peak / `65` turns; `<= 1.5` `close-story`/story | Lean planning (`< 60k`), mandatory 2-session `Q-08` split, and `Q-08b` isolated Git threads (`<= 0.35M WtU`) | `agent_token_report.py --project-id` + preflight/BMAD contract tests (`L1a`) | `1, 2` |
| OKR-2 | KV-Cache Cliff, Cached Share & `deep` Tier Discipline | `51.3%` cached input; `11.6%` cliff excess; `14.3%` `deep 3.0x` share; `4.0` `close-story`/story | `cliff_excess_wtu` computed in `token_parser.py`; `diff-<sha>-signatures.md` emitted; `T-D3` rules codified | `< 40%` cached input; `< 3%` `cliff_excess_wtu`; `<= 7%` `deep 3.0x` share | `arch-orcia` capped (`<= 12` turns, `<= 15` reads) on `diff-<sha>` + signatures; strategy SSOT synced | Tooling unit tests (`L1a`) + post-epic `agent_token_report.py` audit | `1, 2` |
| OKR-3 | Guardrail Completeness & Telemetry Coverage | `-11.4%` TLR vs project blind spot; non-blocking token cap; manual format loops; missing sandbox/connector audit triggers | `fmt-fix` CLI added; bimodal sandbox + connector triggers wired; `--project-id` rollup active | `>= 97%` telemetry coverage including post-close Git threads; zero AD-17/frontmatter schema drift | 100% deterministic guardrail enforcement across `stage-diff`, `preflight`, `impact`, `fmt-fix`, and `token_parser` | `tests/unit/tooling/` regression suite (`L1a`) | `1` |
| OKR-4 | Zero-Token Fail-Open CodeGraph Integration | Direct LLM graph discovery or blind Phase 0 scoping without 1-hop caller/callee edges | `gitnexus_client.py` enforces `<= 500ms` timeout and AST fallback; zero LLM MCP tool exposure | `scout_pack` emits `## 1b. Transitive Blast Radius (1-hop)` and `preflight --impact-json` consumes it | `stage_diff` enriches `diff-<sha>-signatures.md` with 1-hop interface signatures while staying fail-open offline | Dead-socket timeout, AST fallback, dirty-file merge & CLI tests (`L1a`) | `3` |

## Invariants

- **INV-1 — Zero Coverage and Security Posture Regression:** Wave 3 FinOps optimizations shall preserve `diff-cover >= 80%`, Tier-1 branch coverage floors, and mandatory security/sandbox audits (`test_story_4_1a_bimodal_sandbox_and_roles.py`).
- **INV-2 — Fail-Closed Preflight and Audit Guardrails:** Plan token caps (`> 1600`), missing `plan_conv_id`, malformed `AD-17 Test Delta` tables, and `wc -l > 400` violations shall fail closed unless explicitly overridden where supported (`--allow-oversize --reason`).
- **INV-3 — Zero-Token Fail-Open CodeGraph Boundary:** GitNexus shall run strictly inside Python CLI tooling with a `<= 500ms` timeout, automatic fallback to local AST plus `git status` dirty-file merging, and zero direct LLM MCP tool exposure in execution loops.
- **INV-4 — Governance SSOT and Custom Contract Integrity:** Updates to `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and `docs/strategy/strategie-agentique-hybride.md` shall stay mutually consistent and pass BMAD drift/governance tests.
- **INV-5 — AD-17 Quality Gates and File Size Cap:** Every modified module shall stay `<= 400` lines and pass `ruff`, `mypy`, `lint-imports`, `diff-cover >= 80%`, and tooling tests.

## Requirements

- **REQ-01 (OKR-2, OKR-3) — FIN-05 Diff Signature Manifest:** `stage_filtered_diff()` in `stage_diff.py` shall emit `diff-<short_sha>-signatures.md` using `scout_story.py` AST helpers and expose `signatures_path: Path | None` on `StageDiffResult`.
- **REQ-02 (OKR-1, OKR-3) — FIN-06 Fail-Closed Preflight Plan Validation:** `preflight_story_scope.py` shall fail closed on `est_tokens > 1600` (excluding `## Review Triage Log`, overridable via `--allow-oversize --reason`), missing `plan_conv_id`, or invalid `AD-17` schemas.
- **REQ-03 (OKR-3) — FIN-07 Bimodal Sandbox and Connector Impact Triggers:** `scripts/agent_check_lib/impact.py` shall add `tests/unit/test_story_4_1a_bimodal_sandbox_and_roles.py` to `DEFAULT_ALWAYS_RUN_AUDITS` and add a dedicated connector trigger modeled on `lifespan_touched` that includes `tests/unit/connectors/test_connector_protocol_and_write_preview.py` whenever any touched file path contains `connector`.
- **REQ-04 (OKR-1, OKR-3) — FIN-08 Single-Call `fmt-fix` Subcommand:** `scripts/agent_check.py` and `scripts/agent_check_lib/finops_helpers.py` shall provide `agent_check.py fmt-fix <files>` executing `ruff check --fix`, `ruff format`, and `wc -l <= 400` verification in a single bounded subprocess flow.
- **REQ-05 (OKR-2, OKR-3) — FIN-10 KV-Cache Cliff Cost and Epic Rollup:** `token_parser.py` and `agent_token_report.py` shall expose `cliff_excess_wtu` in `aggregate_reports()` and `format_markdown()`, plus `--project-id <uuid>` for full epic and Git-thread rollups.
- **REQ-06 (OKR-1) — FIN-01 2-Session `Q-08` Split:** `bmad-build.toml` and `GOVERNANCE-SSOT.md` shall mandate a 2-session `Q-08` split or `bmad-dev-worker` capped at `220k` tokens or `65` turns.
- **REQ-07 (OKR-1, OKR-2) — FIN-02 `Q-08b` Post-Close Git Thread Isolation:** `bmad-build.toml` and `strategie-agentique-hybride.md` shall add rule `Q-08b` isolating post-close `git commit` or `merge` into fresh `<= 0.35M WtU` Git threads.
- **REQ-08 (OKR-1, OKR-2) — FIN-03 KV-Cache Cliff and Tool Hygiene Rules:** `rules.toml` and `bmad-build.toml` shall ban post-`exit_plan_mode` short-command backgrounding, serial `pytest` loops, `&&` chains, and confirmatory re-reads while mandating `impact` and `fmt-fix`.
- **REQ-09 (OKR-2) — FIN-04 Strict `T-D3` Review Cadence:** `bmad-build.toml` and `rules.toml` shall default stories to `flash`-only reviews and restrict `arch-orcia` (`<= 12` turns, `<= 15` reads) to Tier-1, schema, or epic audits.
- **REQ-10 (OKR-1) — FIN-09 Lean Planning Handshake:** `_bmad/custom/bmad-build.toml` shall enforce lean planning (`< 60k` context, `phase0` plus `scout_pack` on turn 1, and a single `exit_plan_mode` write handoff batching `story_intent.md`, `*-plan.md`, and `preflight`).
- **REQ-11 (OKR-1, OKR-2) — FIN-11 Strategy SSOT Documentation Sync:** `docs/strategy/strategie-agentique-hybride.md` shall document the 11-step `close-story`, `phase0`, `fmt-fix`, split receipts, 2-session contract, `Q-08b`, and `T-D3` matrix.
- **REQ-12 (OKR-4) — Fail-Open Deterministic GitNexus Client:** `gitnexus_client.py` shall enforce a `<= 500ms` timeout, fail-open local AST fallback, and dirty-file merging via `git status` plus AST.
- **REQ-13 (OKR-4) — Scout Pack 1-Hop Transitive Blast Radius:** `scripts/scout_pack.py` shall invoke the deterministic GitNexus client to emit `## 1b. Transitive Blast Radius (1-hop)` with source callers and callees for Phase 0 scoping and Tier-1 detection.
- **REQ-14 (OKR-4) — Phase 0 Transitive Impact Wiring:** `agent_check.py phase0` (`finops_helpers.py`) shall emit GitNexus transitive impact JSON and pass `--impact-json` to `preflight_story_scope.py`.
- **REQ-15 (OKR-4) — Diff Signature Manifest 1-Hop Enrichment:** `scripts/agent_check_lib/stage_diff.py` shall enrich `diff-<short_sha>-signatures.md` with 1-hop caller and callee interface signatures for `arch-orcia` while preserving fail-open behavior offline.

## Story Coverage Matrix

| Story | Chunky Vertical Slice | Requirements Covered | Binding Invariants | OKRs Moved |
| --- | --- | --- | --- | --- |
| **S1** | Deterministic Tooling Guardrails and FinOps Telemetry | `REQ-01, REQ-02, REQ-03, REQ-04, REQ-05` | `INV-1, INV-2, INV-5` | `OKR-1, OKR-2, OKR-3` |
| **S2** | Execution Architecture, `T-D3` Review Discipline, and Strategy Sync | `REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11` | `INV-1, INV-4, INV-5` | `OKR-1, OKR-2` |
| **S3** | Deterministic GitNexus CodeGraph API Integration | `REQ-12, REQ-13, REQ-14, REQ-15` | `INV-1, INV-3, INV-5` | `OKR-4` |

## Done when

- Story 1 tooling guardrails (`FIN-05`, `FIN-06`, `FIN-07`, `FIN-08`, `FIN-10`) pass `tests/unit/tooling/` with `diff-cover >= 80%`, `stage_filtered_diff()` emits `signatures_path`, `preflight_story_scope.py` fails closed on oversized or malformed plans, `impact.py` includes bimodal sandbox and connector audits, `agent_check.py fmt-fix` runs cleanly, and `agent_token_report.py` reports `cliff_excess_wtu` and `--project-id` rollups.
- Story 2 governance and strategy updates (`FIN-01`, `FIN-02`, `FIN-03`, `FIN-04`, `FIN-09`, `FIN-11`) align `_bmad/custom/bmad-build.toml`, `_bmad/custom/rules.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, and `docs/strategy/strategie-agentique-hybride.md`, passing all BMAD CLI drift and governance unit tests.
- Story 3 integrates `scripts/agent_check_lib/gitnexus_client.py` (`<= 500ms` timeout, fail-open AST fallback, `git status` dirty merge) into `scout_pack.py`, `preflight_story_scope.py`, and `stage_diff.py` with zero direct LLM MCP tool exposure.

## Boundaries

- Non-goal: Never expose GitNexus as a direct LLM MCP tool in Root Exec or review agent loops.
- Non-goal: Never block `scout_pack.py`, `preflight_story_scope.py`, or `stage_diff.py` when GitNexus is offline, unindexed, or exceeds `500ms`.
- Non-goal: Never weaken `diff-cover >= 80%`, Tier-1 branch coverage floors, or `DEFAULT_ALWAYS_RUN_AUDITS` security coverage.
- Non-goal: Never commit or implement code during epic inception.

## References

- governance — `docs/agent-playbooks/GOVERNANCE-SSOT.md`, Orchestration & Quality Gates
- strategy — `docs/strategy/strategie-agentique-hybride.md`, Hybrid Agentic FinOps Strategy
- preflight — `scripts/preflight_story_scope.py`, `MAX_PLAN_ESTIMATED_TOKENS` & `load_impact_json`
- stage-diff — `scripts/agent_check_lib/stage_diff.py`, `stage_filtered_diff` & `StageDiffResult`
- scout — `scripts/scout_pack.py` & `scripts/agent_check_lib/scout_story.py`, AST symbol slicing
- impact — `scripts/agent_check_lib/impact.py`, `DEFAULT_ALWAYS_RUN_AUDITS` & `lifespan_touched`
- token-report — `scripts/agent_token_report.py` & `scripts/agent_check_lib/token_parser.py`, `aggregate_reports` & `format_markdown`

## Notes

- Decision (2026-12-18): Verified on disk that the connector protocol write-preview unit suite lives at `tests/unit/connectors/test_connector_protocol_and_write_preview.py` (rather than `tests/unit/test_connector_protocol_and_write_preview.py`); `REQ-03` and Story 1 reference the verified path.
- Decision (2026-12-18): Story 2 (`FIN-01..04, FIN-09, FIN-11`) and Story 3 (`GitNexus API`) both depend on Story 1 (`after = [1]`) so `diff-<sha>-signatures.md` exists before `T-D3` rules reference it and before Story 3 enriches it.

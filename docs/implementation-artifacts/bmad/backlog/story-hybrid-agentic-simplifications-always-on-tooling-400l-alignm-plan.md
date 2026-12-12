---
title: 'Story 10: Hybrid Agentic Simplifications, Always-On Tooling & 400L Alignment'
type: chore
ticket: '10'
created: '2026-12-12'
status: built
baseline_revision: '838b7010b9dd9175f1b551e5518e5ce6d159f146' # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - AGENTS.md
  - _bmad/custom/rules.toml
  - _bmad/custom/eng-guardrails.toml
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** `REQ-01`..`REQ-06`, `R-CORE-01`, `R-CORE-11`, `R-CORE-12`, `R-CORE-13`

**Problem:** `AGENTS.md` omits `scout_pack.py` and `close-story`, `DEBUG_PRINT_LIMIT=1000` sits in BMAD prose rather than Vitest config, `test_story_26_4a` enforces `<= 300` L, and BMAD TOMLs duplicate facts/lenses without defaulting single-lot stories to Hybrid.

**Approach:** Expose `scout_pack.py` & `close-story` in `AGENTS.md`; set `DEBUG_PRINT_LIMIT=1000` in Vitest; align `test_story_26_4a` to `<= 400` L; default single-lot (`<= 12` files) to Hybrid (`1` `quick` flash lens), reserve `bmad-dev-worker` for multi-lot waves and `thorough` for Tier-1/security/epic closure, and deduplicate BMAD TOMLs.

**Pre-Edit (`R-CORE-11`):** Author §1–§2 TLR before edits; finalize §3 via `close-story`.

## Boundaries & Constraints

**Always:** Keep `AGENTS.md <= 4,096 B` if clean (else `max_agents_bytes = 5120`, `always-on <= 20,480 B`); `<= 15` files; keep non-code skill exclusions, `"Approve and stop"` strictly in `bmad-build.toml`, `on_complete` in both build TOMLs, blind `edge-case-hunter` JSON contract, and `rules.toml` tokens checked by tooling tests.

**Never:** Zero runtime edits in `apps` or `packages` (test config only); never `git push`.

## I/O & Edge-Case Matrix

| ID | Scenario | Expected | Error |
|---|---|---|---|
| REQ-01 | `AGENTS.md` cap | Exposes `scout_pack.py` & `close-story`; rule/gov lint `0` | Fail > cap |
| REQ-02 | Vitest limit | `DEBUG_PRINT_LIMIT=1000` in config/script; absent in `rules.toml` | Test fails |
| REQ-03 | 400L cap | `test_story_26_4a` allows `<= 400` L (`R-CORE-11`) | Fails > 400 L |
| REQ-04 | Hybrid routing | Single-lot Hybrid (`quick`); multi-lot `bmad-dev-worker`; Tier-1 `thorough` | Schema error |
| REQ-05 | TOML dedup | Zero duplicate facts/lenses across resolved TOMLs | Contract fails |
| REQ-06 | Scope & static | `<= 15` files, 0 runtime edits, `static` = `0` | Fail closed |

</frozen-after-approval>

## Code Map

Symbol slices: `.agent_check/tmp/scout_pack-story-10.md`

- `AGENTS.md` -- Expose `scout_pack.py` + `close-story` under `R-CORE-12` (`<= 4,096 B`).
- `apps/web/package.json` & `apps/web/vitest.config.ts` -- Enforce `DEBUG_PRINT_LIMIT=1000`.
- `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py` -- `L74` & `L106` `<= 400` L.
- `_bmad/custom/rules.toml` -- Drop `DEBUG_PRINT_LIMIT`; share `Tiered Reviewer Model Routing`, lenses, & `Q-08 Wave Partitioning`; default single-lot (`<= 12` files) to Hybrid, multi-lot to `bmad-dev-worker`, Tier-1 to `thorough`.
- `_bmad/custom/bmad-build.toml` -- Keep scalars, `"Approve and stop"`, `on_complete`.
- `_bmad/custom/bmad-build-auto.toml` -- Keep `wave-boundary stop`, `Hard fixer-guard HALT`, `on_complete`.
- `_bmad/custom/bmad-code-review.toml` -- Keep scalars + `intent-alignment` override only.
- `tests/unit/tooling/test_bmad_cli_drift.py` & `test_stage_diff_and_bmad_overrides.py` -- Assert resolved wave contracts, dedup, Hybrid default, Vitest env, and `AGENTS.md`.

## Tasks & Acceptance

**Execution:**
- [x] Write §1–§2 TLR (`R-CORE-11`).
- [x] Update `AGENTS.md` (`<= 4,096 B`; fallback `5120` only if needed).
- [x] Set `DEBUG_PRINT_LIMIT=1000` in `apps/web/package.json` & `vitest.config.ts`.
- [x] Align `test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py` to `<= 400` L.
- [x] Deduplicate & simplify `_bmad/custom/{rules,bmad-build,bmad-build-auto,bmad-code-review}.toml`.
- [x] Update `test_bmad_cli_drift.py` & `test_stage_diff_and_bmad_overrides.py`.

**Acceptance Criteria:**
- REQ-01..06: All verification commands exit `0` (`<= 15` files, 0 runtime edits).

## Implementation Notes

- Updated `AGENTS.md` (`3,838 B <= 4,096 B`) to expose `scripts/scout_pack.py --story <story>` and `agent_check.py close-story`; `eng-guardrails.toml` and `guardrails_config.py` required no fallback bump.
- Set `DEBUG_PRINT_LIMIT=1000` in `apps/web/package.json` (`scripts.test`) and `apps/web/vitest.config.ts` (`process.env.DEBUG_PRINT_LIMIT` and `test.env`), and removed `DEBUG_PRINT_LIMIT` from `_bmad/custom/rules.toml`.
- Aligned `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py` (`L74`, `L106`) to `<= 400` L (`R-CORE-11`).
- Deduplicated shared reviewer routing, `quick_lenses`, `thorough_lenses`, and `Q-08` wave/KV-cache facts into `_bmad/custom/rules.toml` while defaulting single-lot (`<= 12` files) stories to Hybrid and preserving `"Approve and stop"` strictly in `bmad-build.toml`, `wave-boundary stop` + `fixer-guard` in `bmad-build-auto.toml`, and `intent-alignment` in `bmad-code-review.toml`.
- Extended `tests/unit/tooling/test_bmad_cli_drift.py` (`328 L`) and `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (`398 L <= 400 L`).

## Plan Change Log

- Aligned companion legacy Epic 26 size audit in `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` (`L221`, `L228`, `L230`) to `<= 400 L` (`R-CORE-11`) after `close-story` (`full-unit`) caught its `> 300 L` failure on `ai_models_discovery_dialects.py` (`356 L <= 400 L`); implementation scope remains `14/15` files with zero runtime edits.

## Review Triage Log

- `quick` (`flash`) review lens on `.agent_check/tmp/diff-838b7010b9dd.diff`: **Zero findings** (all REQ-01..REQ-06, scope `<= 15` files, and zero runtime changes verified). `post-worker` gate passed `6/6` checks (`ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`).

## Verification

### AD-17 Test Delta

| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | Extend | `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py`, `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py`, `tests/unit/tooling/test_bmad_cli_drift.py`, `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Verifies `REQ-01`..`REQ-06`, `R-CORE-11` (`<= 400 L`), `AGENTS.md` byte cap, Vitest `DEBUG_PRINT_LIMIT=1000`, Hybrid default, and TOML dedup |
| L1b | N/A | None | Zero runtime changes in backend/frontend contracts or HTTP clients |
| L2 | N/A | None | Zero database, Redis, SeaweedFS, or API/worker integration runtime edits |
| L3 | N/A | None | Zero DBOS/Dramatiq workflow or queue runtime edits |
| L4 | N/A | None | Zero LLM/RAG pipeline or prompt runtime edits |
| Security | N/A | None | Zero auth, RBAC, tenant boundary, SSRF, or secret-handling runtime edits |
| L5 | N/A | None | Zero UI runtime changes (Vitest test config only; 122 Vitest files passed) |

**Commands:**
- `.venv/bin/python scripts/check_agent_rules.py`
- `.venv/bin/python scripts/lint_agent_governance.py`
- `uv run _bmad/scripts/resolve_customization.py --project-root . --no-workspace --skill .agents/skills/<skill> --check` (`bmad-build`, `bmad-build-auto`, `bmad-code-review`, `bmad-review`)
- `.venv/bin/pytest tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_read_waste_governance_rules.py tests/unit/tooling/test_agent_rules_and_fixture_index.py tests/unit/tooling/test_bmad_tickets_layout.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q`
- `.venv/bin/python scripts/agent_check.py static`

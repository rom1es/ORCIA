---
date: 2026-12-12
story: "10"
domain: "Governance & Tooling (chore)"
summary: "Expose scripts/scout_pack.py and scripts/agent_check.py close-story concisely in AGENTS.md (keeping <= 4,096 B if clean, else raising max_agents_bytes to 5120 in eng-guardrails.toml and guardrails_co…"
status: built
route: dispatch
baseline_commit: "838b7010b9dd9175f1b551e5518e5ce6d159f146" # pragma: allowlist secret
review_loop_iteration: 0
---

# 10 — Hybrid Agentic Simplifications, Always-On Tooling & 400L Alignment

- **Date**: 2026-12-12
- **Story / Sprint Key**: `10`
- **Capability(ies)**: `none`
- **Author / Context**: Expose scripts/scout_pack.py and scripts/agent_check.py close-story concisely in AGENTS.md (keeping <= 4,096 B if clean, else raising max_agents_bytes to 5120 in eng-guardrails.toml and guardrails_config.py while keeping always-on <= 20,480 B), set DEBUG_PRINT_LIMIT=1000 directly in apps/web/package.json (and vitest.config.ts) instead of BMAD prose rules, align test_story_26_4a's <= 300 L AST check with R-CORE-11 (<= 400 L), make the Hybrid profile (native Plan-Execute + scout_pack.py + gate + stage-diff + 1 quick flash review lens + close-story) the default for single-lot stories (<= 12 files) while reserving bmad-dev-worker for multi-lot waves and thorough (3 lenses) strictly for Tier-1 / security / epic closure, and deduplicate repeated persistent_facts and lens blocks across _bmad/custom/{rules,bmad-build,bmad-build-auto,bmad-code-review}.toml. | Risk: Standard (`medium`)
- **Associated Commits**: `69b8f07a`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** `REQ-01`..`REQ-06`, `R-CORE-01`, `R-CORE-11`, `R-CORE-12`, `R-CORE-13`

**Problem:** `AGENTS.md` omits `scout_pack.py` and `close-story`, `DEBUG_PRINT_LIMIT=1000` sits in BMAD prose rather than Vitest config, `test_story_26_4a` enforces `<= 300` L, and BMAD TOMLs duplicate facts/lenses without defaulting single-lot stories to Hybrid.

**Approach:** Expose `scout_pack.py` & `close-story` in `AGENTS.md`; set `DEBUG_PRINT_LIMIT=1000` in Vitest; align `test_story_26_4a` to `<= 400` L; default single-lot (`<= 12` files) to Hybrid (`1` `quick` flash lens), reserve `bmad-dev-worker` for multi-lot waves and `thorough` for Tier-1/security/epic closure, and deduplicate BMAD TOMLs.

**Pre-Edit (`R-CORE-11`):** Author §1–§2 TLR before edits; finalize §3 via `close-story`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
_No `.agent_check/scout_pack.md` artifact present._

**Always:** Keep `AGENTS.md <= 4,096 B` if clean (else `max_agents_bytes = 5120`, `always-on <= 20,480 B`); `<= 15` files; keep non-code skill exclusions, `"Approve and stop"` strictly in `bmad-build.toml`, `on_complete` in both build TOMLs, blind `edge-case-hunter` JSON contract, and `rules.toml` tokens checked by tooling tests.

**Never:** Zero runtime edits in `apps` or `packages` (test config only); never `git push`.

### 1.3 Acceptance Criteria
- REQ-01..06: All verification commands exit `0` (`<= 15` files, 0 runtime edits).

- **Ticket `verify`**: check_agent_rules.py, lint_agent_governance.py, _bmad/scripts/resolve_customization.py --check (all customized skills), targeted tooling unit tests (tests/unit/tooling/ + test_story_26_4a), and agent_check.py static all exit 0; total diff <= 15 files with zero runtime changes under apps/ or packages/.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Expected | Error |
|---|---|---|---|
| REQ-01 | `AGENTS.md` cap | Exposes `scout_pack.py` & `close-story`; rule/gov lint `0` | Fail > cap |
| REQ-02 | Vitest limit | `DEBUG_PRINT_LIMIT=1000` in config/script; absent in `rules.toml` | Test fails |
| REQ-03 | 400L cap | `test_story_26_4a` allows `<= 400` L (`R-CORE-11`) | Fails > 400 L |
| REQ-04 | Hybrid routing | Single-lot Hybrid (`quick`); multi-lot `bmad-dev-worker`; Tier-1 `thorough` | Schema error |
| REQ-05 | TOML dedup | Zero duplicate facts/lenses across resolved TOMLs | Contract fails |
| REQ-06 | Scope & static | `<= 15` files, 0 runtime edits, `static` = `0` | Fail closed |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- [x] Write §1–§2 TLR (`R-CORE-11`).
- [x] Update `AGENTS.md` (`<= 4,096 B`; fallback `5120` only if needed).
- [x] Set `DEBUG_PRINT_LIMIT=1000` in `apps/web/package.json` & `vitest.config.ts`.
- [x] Align `test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py` to `<= 400` L.
- [x] Deduplicate & simplify `_bmad/custom/{rules,bmad-build,bmad-build-auto,bmad-code-review}.toml`.
- [x] Update `test_bmad_cli_drift.py` & `test_stage_diff_and_bmad_overrides.py`.

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Action | Target Files / Scope | Rationale / Invariant |
|---|---|---|---|
| L1a | Extend | `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py`, `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py`, `tests/unit/tooling/test_bmad_cli_drift.py`, `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Verifies `REQ-01`..`REQ-06`, `R-CORE-11` (`<= 400 L`), `AGENTS.md` byte cap, Vitest `DEBUG_PRINT_LIMIT=1000`, Hybrid default, and TOML dedup |
| L1b | N/A | None | Zero runtime changes in backend/frontend contracts or HTTP clients |
| L2 | N/A | None | Zero database, Redis, SeaweedFS, or API/worker integration runtime edits |
| L3 | N/A | None | Zero DBOS/Dramatiq workflow or queue runtime edits |
| L4 | N/A | None | Zero LLM/RAG pipeline or prompt runtime edits |
| Security | N/A | None | Zero auth, RBAC, tenant boundary, SSRF, or secret-handling runtime edits |
| L5 | N/A | None | Zero UI runtime changes (Vitest test config only; 122 Vitest files passed) |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `AGENTS.md` | Modified | `+1 / -1` |
| `_bmad/custom/bmad-build-auto.toml` | Modified | `+1 / -3` |
| `_bmad/custom/bmad-build.toml` | Modified | `+1 / -4` |
| `_bmad/custom/bmad-code-review.toml` | Modified | `+1 / -49` |
| `_bmad/custom/rules.toml` | Modified | `+42 / -29` |
| `apps/web/package.json` | Modified | `+1 / -1` |
| `apps/web/vitest.config.ts` | Modified | `+5 / -0` |
| `docs/implementation-artifacts/bmad/backlog/story-hybrid-agentic-simplifications-always-on-tooling-400l-alignm-plan.md` | Created | `+114 / -0` |
| `docs/implementation-artifacts/bmad/backlog/story-hybrid-agentic-simplifications-always-on-tooling-400l-alignm.md` | Created | `+72 / -0` |
| `docs/implementation-artifacts/bmad/backlog/tickets.toml` | Modified | `+13 / -0` |
| `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` | Modified | `+3 / -3` |
| `tests/unit/test_story_26_4a_locks_outbox_cache_removal_and_ddl_audit.py` | Modified | `+2 / -2` |
| `tests/unit/tooling/test_bmad_cli_drift.py` | Modified | `+45 / -12` |
| `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` | Modified | `+31 / -33` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `N/A (not run)`
- **Tier-1 Branch Coverage (`coverage-gate`)**: `N/A (not run)`
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
...y_26_10_epic_26_closure_ast_and_routes_audit.py |  6 +-
 ..._4a_locks_outbox_cache_removal_and_ddl_audit.py |  4 +-
 tests/unit/tooling/test_bmad_cli_drift.py          | 57 +++++++++++++++----
 .../tooling/test_stage_diff_and_bmad_overrides.py  | 64 +++++++++++-----------
 4 files changed, 81 insertions(+), 50 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.05 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 1.04 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/mypy --strict apps/api apps/worker packages/orcia…` |
| `lint-tests` | `PASS` | 0 | 11.08 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 16.36 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_i18n_backend_cat…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 5.28 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python -m pytest tests/unit/test_integration_no_m…` |
| `lint-imports` | `PASS` | 0 | 0.56 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_spine.py --workspace docs/arc…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 3.27 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.23 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_test_fixture_index.py --c…` |
| `openapi-check` | `PASS` | 0 | 13.48 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-agentic-opt/.venv/bin/python scripts/generate_vitest_openapi_mocks.py -…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `18,523,418` / `4,214,423` |
| Weighted Cost / Pro Share | `4,405,524.45` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `91.3%` / `7.9%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `025fe6b4-f2ac-4036-bcdd-e37c980b283f, 8c9fca1e-13f3-484f-851d-119eb0e6cbee, c5de4812-ad12-4c95-8d92-93c4e3161d0d` |
| Always-On Rule Bytes | `AGENTS.md=3838 B`, `always-on=3849 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 93 | 14,862,649 | 92.5% | 84,296 | 2,820,810.00 | 64.0% |
| `gemini-4-hydrogen-tiered-high` | 8 | 346,271 | 82.3% | 9,892 | 129,494.70 | 2.9% |
| `gemini-4-neon-high` | 41 | 3,314,498 | 86.6% | 60,057 | 1,455,219.75 | 33.0% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 15 | 2,335,460 |
| `other_tool` | 13 | 2,142,206 |
| `read_docs` | 6 | 479,785 |
| `read_src` | 25 | 2,339,739 |
| `read_test` | 11 | 962,814 |
| `run_test_or_check` | 16 | 2,217,261 |
| `shell_explore` | 35 | 4,972,190 |
| `write_docs` | 13 | 1,899,841 |
| `write_src` | 1 | 139,774 |
| `write_test` | 7 | 1,034,348 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `quick`
- **Plan Change Log**:
- Aligned companion legacy Epic 26 size audit in `tests/unit/test_story_26_10_epic_26_closure_ast_and_routes_audit.py` (`L221`, `L228`, `L230`) to `<= 400 L` (`R-CORE-11`) after `close-story` (`full-unit`) caught its `> 300 L` failure on `ai_models_discovery_dialects.py` (`356 L <= 400 L`); implementation scope remains `14/15` files with zero runtime edits.
- **Review Triage Log**:
- `quick` (`flash`) review lens on `.agent_check/tmp/diff-838b7010b9dd.diff`: **Zero findings** (all REQ-01..REQ-06, scope `<= 15` files, and zero runtime changes verified). `post-worker` gate passed `6/6` checks (`ruff-check`, `ruff-format`, `mypy`, `lint-tests`, `english-dev-audit`, `no-manual-app-state-audit`).

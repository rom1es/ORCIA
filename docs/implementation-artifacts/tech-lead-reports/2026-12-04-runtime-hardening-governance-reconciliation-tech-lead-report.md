---
date: 2026-12-04
story: "2026-12-04-runtime-hardening-governance-reconciliation"
domain: "Tooling, Runtime Controls & Agent Governance (hygiene)"
summary: "Pre-impl audit and two-wave plan for P1 Runtime & Delta Controls and P1 Governance & Harness Reconciliation."
status: done
route: dispatch
baseline_commit: "e2493875"
review_loop_iteration: 0
---

# 2026-12-04 — P1 Runtime & Delta Controls + Governance & Harness Reconciliation

- **Date**: 2026-12-04
- **Story / Sprint Key**: `2026-12-04-runtime-hardening-governance-reconciliation` (`Cross-Cutting Adjustment`)
- **Capability(ies)**: `none (hygiene/NFR)` — classification: `hygiene`
- **Author / Context**: Pre-implementation forensic audit of Epic 33 / Epic 34 Wave 1 runtime leaks, worktree `PYTHONPATH` trap, and agent-harness governance drift on HEAD `e2493875`.
- **Associated Commits**: `Pending (pre-implementation)`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
Cross-auditing Epic 33, Epic 34 Wave 1, and `AGENTS.md` on `e2493875` surfaced two coupled sets of P1 defects (7 items). All 7 were verified directly against repository code and live worktree execution:

1. **Bug 1 — Unbounded command output & noisy stderr (CONFIRMED LIVE, partially mitigated)**:
   - `scripts/agent_check_lib/runner_exec.py:41-44` (`run_cmd`) invokes `subprocess.run(...)` with no timeout (`timeout=None`, no `timeout -k 10s` process-group termination), no unconditional log offloading, and no line/column cap. `scripts/agent_check_lib/gate_runner.py:186-205` has a separate `_run_subprocess_with_timeout` (2s grace, 800-char excerpt) not shared with `runner_exec.py`.
   - `scripts/agent_check_lib/output.py:118-129` (`format_failure_digest`) does not cap stdout at `<= 80` lines × `<= 200` cols, and `emit_check_failure` (`runner_exec.py:160-163`) surfaces raw `lines[:20]` without filtering repetitive React `act(...)` / `localStorage` stderr noise or runner banners.
   - `.tmp/` is missing from `.gitignore`, whereas existing runner logs write to gitignored `.agent_check/logs/` (asserted by `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py:115`).
   - **SQLAlchemy `INFO` noise**: Commit `d6839e57` partially mitigated this via `_QUIET_SQL_LOGGERS = ("sqlalchemy.engine.Engine", "sqlalchemy.pool")` in `packages/orcia-core/src/orcia_core/observability/logging.py:47` (defaulting to `WARNING` unless `resolved_level <= DEBUG`). **Live gaps remain**:
     - No explicit `ORCIA_SQL_ECHO=1` opt-in override in `logging.py`.
     - `infra/scripts/e2e/e2e_stack_config.py` (`build_api_env`) does not default `LOG_LEVEL=WARNING`, so `create_app()` configures logging at `INFO` while DBOS polls `dbos.workflow_schedules` every `0.1 s` (`dbos_engine.py:97`).
     - `tests/conftest.py` does not quiet `sqlalchemy.engine.Engine` / `sqlalchemy.pool` when `configure_logging()` is not invoked.
     - *Pitfall*: `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py:48,267` asserts `logging.getLogger("sqlalchemy.engine").info(...)` is emitted when `configure_logging(..., log_level="INFO")` is called; keep `sqlalchemy.engine` compatible while quieting `sqlalchemy.engine.Engine` & `sqlalchemy.pool` by default (`ORCIA_SQL_ECHO=1` opt-in) and defaulting E2E `LOG_LEVEL=WARNING`.
2. **Bug 2 — Worktree `PYTHONPATH` trap (CONFIRMED LIVE empirically)**:
   - `$MAIN_ROOT/.venv/lib/python3.12/site-packages/` contains `__editable__.orcia_core-0.1.0.pth`, `__editable__.orcia_monorepo-0.1.0.pth` (`__editable___orcia_monorepo_0_1_0_finder.py`), `_orcia_workspace.pth`, and `orcia_workspace.pth`, all pointing to `$MAIN_ROOT` (`/home/romain/Documents/Projects/ORCIA`).
   - Verified live: running `$MAIN_ROOT/.venv/bin/python -c "import orcia_core"` in this worktree resolves `orcia_core` to `$MAIN_ROOT/packages/orcia-core/src/orcia_core/__init__.py`. Prepending worktree source roots in `PYTHONPATH` shadows `.venv` editable finders cleanly for `orcia_core`, `orcia_api`, `orcia_connectors`, and `orcia_worker`.
   - `scripts/init_worktree.sh:45` currently creates a bare symlink `ln -s "$MAIN_ROOT/.venv" "$ROOT/.venv"`, leaving direct `.venv/bin/python` / `.venv/bin/pytest` invocations trapped on main checkout.
   - `scripts/agent_check_lib/env.py:56-72` only reads `[tool.pytest.ini_options].pythonpath` and does not merge `[tool.setuptools.packages.find].where` / `[tool.uv.workspace].members` or prepend ahead of inherited `PYTHONPATH`.
   - *Pitfalls*: `scripts/run_api.py:11-18` checks `Path(sys.prefix).resolve() != (REPO_ROOT / ".venv").resolve()` and re-execs `.venv/bin/python`; if `.venv` becomes a thin worktree wrapper directory, `run_api.py` must compare `(_venv_dir / "pyvenv.cfg").resolve().parent` (or honor `ORCIA_SKIP_VENV_REEXEC`) to prevent an infinite `os.execv` loop. Also update `tests/unit/tooling/test_init_worktree.py:69-70` which asserts `(wt / ".venv").is_symlink()`.
3. **Bug 3 — Search/read leak guards & polling/timeout friction (CONFIRMED LIVE)**:
   - `.rgignore` and `.ignore` do not exist at repo root.
   - `AGENTS.md` (`3552` bytes vs `4096` B cap) omits `apps/web/dist/` (and `packages/*/dist/`, `.tmp/`, `.gitnexus/`) from `[R-READ-02]` and omits fast-suite socket/DB hermeticity (`e2493875`) from `[R-CORE-03]`.
   - No bounded search script (`scripts/agent_search.py`) exists to exclude generated/bundle/cache dirs and enforce max-line + `<= 200`-column truncation.
4. **Bug 4 — 4×–5× rule duplication & active governance contradictions (CONFIRMED LIVE)**:
   - **`diff-cover` threshold (`80%` canonical vs `85%` drift in 10 places vs `90%` historical)**:
     - Canonical `80%`: `AGENTS.md:11` `[R-CORE-02]`, `coverage_gate.py:21-22`, `gate_runner.py:182`, `.github/workflows/ci.yml` (`b72b39ea`).
     - Live `85%` drift: `.agents/bmad-custom/{config,bmad-agent-dev,bmad-build,bmad-code-review,bmad-review}.toml`, `docs/agent-playbooks/layers/backend.md:21-22`, `docs/agent-playbooks/verifier.md:8-9`, `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md:119,121`, `scripts/agent_check_lib/stages.py:205`, and `scripts/scout_pack.py:211`.
     - Historical `90%`: `ARCHITECTURE-SPINE.md:181,186,269` & `adr/AD-17-strategie-de-tests-a-5-couches.md:8` (flagged for user decision).
   - **Parent turn ceiling**: `.agents/rules/bmad-model-routing.md:16` (`~60` / bounce `> 80`) vs `docs/agent-playbooks/orchestrator.md:6,7,36` (`<= 45` turns).
   - **Review cadence**: `docs/agent-playbooks/architect.md:6` (`[R-ARCH-02]` `T-D3` epic-level batch) vs `orchestrator.md:25,36` & `bmad-model-routing.md:12` (double `pro` review on every story).
   - **`story_intent.md` ownership**: `orchestrator.md:21,28` (Orchestrator writes in Phase 0) vs `coder.md:5` (`[R-CODE-01]`) & `bmad-build*.toml` (`bmad-dev-worker` writes at story start).
5. **Bug 5 — Broken agent harness contracts (CONFIRMED LIVE)**:
   - `AGENTS.md:31` exposes `verifier.md`; `verifier.md:1` binds to `bmad-dev-worker` (`permissionMode: acceptEdits`, write tools in `.agents/agents/bmad-dev-worker.md:7-9`), contradicting `[R-VER-01]`; `orchestrator.md` never dispatches `verifier.md`, and `scripts/agent_check.py gate` (`3a83a5f5`) already performs deterministic verification.
   - `R-ROUTE-03` escalates code/test failures to `pro`, but the only `pro` agent (`bmad-architect-worker.md:7`) has no `run_command` and is docs-only (`_bmad/` / `docs/`).
   - `.agents/agents/bmad-fixer-worker.md:17` and `docs/agent-playbooks/fixer.md:12` (`[R-FIX-04]`) ask the stateless fixer LLM to self-count `<= 3` calls and "second failure on the same root cause".
6. **Bug 6 — No pre-worker story sizing & spec-integrity gate (CONFIRMED LIVE)**:
   - Phantom path verified in `docs/planning-artifacts/epics/epic-33.md:66`: cites `packages/ui/src/primitives/{AssistantFoldersAndCollaborativeThreadView,AssistantUserQuestionBubble}.tsx`, while `AssistantUserQuestionBubble` resides in `AssistantResponseFooterActionsAndCitations.tsx`. No `preflight` gate exists.
7. **Bug 7 — No orchestrator KV-cache phase-boundary rotation (CONFIRMED LIVE)**:
   - `orchestrator.md:6` enforces per-story conversations and `> 45`-turn bounce rotation, but does not mandate phase-boundary / idle-gap / Plan-vs-Execution session rotation.

### 1.2 Exploration, Test Reuse Inventory & Scope Discipline Verdict
- **Existing Rules Linter**: `scripts/check_agent_rules.py` already enforces `AGENTS.md <= 4096 B`, `<truncated` markers, `@[...]` cycle detection, and `[R-*]` ID uniqueness. The new `scripts/lint_agent_governance.py` will complement it (SSOT consistency, playbook wiring, zero `85%` drift, valid escalation targets) without duplicating `[R-*]` ID checks.
- **Canonical domain test files to extend**:
  - `tests/unit/tooling/test_agent_check_runner_exec_and_gates.py`
  - `tests/unit/tooling/test_agent_check_output_and_impact.py`
  - `tests/unit/tooling/test_init_worktree.py`
  - `tests/unit/tooling/test_agent_rules_and_fixture_index.py`
  - `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py`
- **New focused test files (`<= 300` L each)**:
  - `tests/unit/tooling/test_agent_search_and_bounded_exec.py` (bounded search & wrapper edge cases)
  - `tests/unit/tooling/test_preflight_and_governance_lint.py` (preflight story scope + governance drift linter)
- **Scope Discipline Check (`> 15` files safeguard)**:
  - Part A edits: **~13 files** (`9` script/runtime/config + `4` test files).
  - Part B edits: **~22 files** (`1` new SSOT, `2` new scripts, `17` governance/playbook/toml/script reconciliations, `1` retired `verifier.md`, `1` new test file).
  - Combined = **~35 files (> 15)**. **Mandatory Two-Wave Execution**: execute and verify **Wave 1 (Part A)** completely first, stop green, then execute **Wave 2 (Part B)** split into **Lot B1** (SSOT + governance/harness reconciliation, `<= 15` files) and **Lot B2** (`preflight_story_scope.py` + `lint_agent_governance.py` + `static_gates.py` + tests, `<= 8` files).

### 1.3 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | **Bounded Execution & Log Offload**: When any `agent_check.py` subprocess runs (or times out past deadline + `10s` SIGKILL grace), full raw `stdout`+`stderr` is written to a gitignored log file (path printed) and stdout is capped at `<= 80` lines × `<= 200` cols with React `act(...)`/`localStorage`/banner noise filtered. |
| AC2 | **Quiet SQL Default**: When FastAPI/E2E or pytest runs with default settings, `sqlalchemy.engine.Engine` and `sqlalchemy.pool` stay at `WARNING` (E2E `build_api_env` defaults `LOG_LEVEL=WARNING`), unless `ORCIA_SQL_ECHO=1` is set; all `WARNING`/`ERROR` logs and Story 7.0a `sqlalchemy.engine` unit assertions remain preserved. |
| AC3 | **Worktree-Safe `PYTHONPATH`**: Running `.venv/bin/python` or `agent_check.py` inside a git worktree resolves `orcia_core`, `orcia_connectors`, `orcia_api`, and `orcia_worker` to the active worktree ahead of main `.venv` site-packages without mutating `$MAIN_ROOT/.venv` and without breaking `scripts/run_api.py` re-exec. |
| AC4 | **Search & Read Leak Guards**: `.rgignore` and `scripts/agent_search.py` exclude `apps/web/dist/`, `packages/api-client/src/generated/`, lockfiles, `.tmp/`, and `.gitnexus/`, and truncate emitted lines to `<= 200` cols and bounded line count; `AGENTS.md` `[R-READ-02]` includes `apps/web/dist/` and `[R-CORE-03]` states fast-suite socket/DB hermeticity. |
| AC5 | **Governance SSOT & Zero Drift**: One canonical SSOT defines AD-17 (`diff-cover >= 80%`) and model-routing parameters; all secondary playbooks, `.agents/bmad-custom/*.toml`, `TECH-LEAD-REPORT-TEMPLATE.md`, `stages.py`, and `scout_pack.py` cross-reference it with zero `85%` contradictions; `AGENTS.md <= 4096` B. |
| AC6 | **Harness Reconciliation & KV-Cache Rotation**: `verifier.md` dead/edit-capable path is reconciled; `R-ROUTE-03` escalates only to a valid tool-capable/human target (never `docs-only` architect); stateless `bmad-fixer-worker` no longer self-counts failures; `orchestrator.md` enforces phase-boundary / idle-gap session rotation. |
| AC7 | **Preflight Sizing & Governance Drift Gates**: `scripts/preflight_story_scope.py` (and `agent_check.py preflight`) emits JSON `{passed, estimated_files, missing_paths, reason}`, failing closed on phantom existing paths and `> 15` files without `--allow-oversize`; `scripts/lint_agent_governance.py` is wired into `agent_check.py static` and catches byte-cap, playbook-wiring, `85%` drift, and invalid escalation violations. |

### 1.4 Single Canonical Layer Matrix
| Input / Condition | Expected Output / Guard | Canonical Layer & Action |
| :--- | :--- | :--- |
| Large stdout/stderr (`> 500` L, `> 1000` cols) & timeout | `<= 80` L × `<= 200` cols on stdout, full log offloaded, non-zero timeout exit | `L1a` — Extend `test_agent_check_runner_exec_and_gates.py` + Create `test_agent_search_and_bounded_exec.py` |
| Worktree `.venv` & `env.py` `PYTHONPATH` resolution | Worktree package shadows main `.venv` site-packages; main `.venv` untouched | `L1a` — Extend `test_init_worktree.py` & `test_agent_check_runner_exec_and_gates.py` |
| `ORCIA_SQL_ECHO=1` vs default `WARNING` SQL logging | Quiet by default; `ORCIA_SQL_ECHO=1` re-enables SQL INFO/DEBUG | `L1a` — Extend `test_story_7_0a_unified_ecs_logging_and_masking.py` |
| Bounded search excluding `apps/web/dist/` & truncating wide lines | Dist/generated excluded; lines `<= 200` cols | `L1a` — Create `test_agent_search_and_bounded_exec.py` |
| Preflight phantom path, `> 15` files ceiling, `--allow-oversize` | Structured JSON verdict `passed: false/true` | `L1a` — Create `test_preflight_and_governance_lint.py` |
| Governance linter (`<= 4096` B, playbook wiring, `85%` drift, escalation) | Passes on reconciled repo; fails on synthetic drift fixtures | `L1a` — Create `test_preflight_and_governance_lint.py` |
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### Wave 1 — Part A: Runtime & Delta Controls (~13 files, execute first & verify green)
- [x] `.gitignore` & `.rgignore`: Ignore `.tmp/` (`.gitignore`); exclude `apps/web/dist/`, `packages/*/dist/`, `packages/api-client/src/generated/`, lockfiles, `.tmp/`, `.gitnexus/` (`.rgignore`).
- [x] `scripts/agent_check_lib/output.py` & `scripts/agent_check_lib/runner_exec.py`: Extract unified bounded subprocess runner (`timeout -k 10s` process-group kill, unconditional log offloading under `.agent_check/logs/` or `.tmp/agent-check/`, `<= 80` lines × `<= 200` cols stdout cap, React `act(...)`/`localStorage`/banner noise filter) and reuse from `gate_runner.py`.
- [x] `scripts/agent_check_lib/env.py`, `scripts/init_worktree.sh`, & `scripts/run_api.py`: Derive all workspace package source roots from `pyproject.toml`, prepend ahead of inherited `PYTHONPATH` and `.venv` site-packages; replace bare `.venv` symlink in worktree mode with non-mutating `.venv/bin/*` wrapper prepending worktree `PYTHONPATH` (keeping `$MAIN_ROOT/.venv` untouched); fix `run_api.py` re-exec check against wrapper prefix.
- [x] `packages/orcia-core/src/orcia_core/observability/logging.py`, `infra/scripts/e2e/e2e_stack_config.py`, & `tests/conftest.py`: Add `ORCIA_SQL_ECHO=1` explicit opt-in override while defaulting `sqlalchemy.engine.Engine` & `sqlalchemy.pool` to `WARNING`; default `LOG_LEVEL=WARNING` in `build_api_env`; quiet SQL loggers in `tests/conftest.py`.
- [x] `scripts/agent_search.py`: Bounded search CLI excluding `.rgignore` paths and enforcing max-line + `<= 200`-col output limits.
- [x] Wave 1 `L1a` tests (`test_agent_check_runner_exec_and_gates.py`, `test_init_worktree.py`, `test_story_7_0a_unified_ecs_logging_and_masking.py`, `test_agent_search_and_bounded_exec.py`) + Wave 1 verification + Part B handoff checkpoint.

### Wave 2 — Part B: Governance Consolidation & Pre-Worker Sizing Gate (split Lot B1 + Lot B2)
- [x] **Lot B1 (SSOT & Governance Reconciliation, `<= 15` files)**:
  - Create canonical SSOT `docs/agent-playbooks/GOVERNANCE-SSOT.md` (`diff-cover >= 80%`, parent turn cap `<= 45`, `T-D3` review cadence, `story_intent.md` owned by Orchestrator in Phase 0, deterministic `agent_check.py gate` verification, `max_consecutive_failures = 2` tracked by Orchestrator).
  - Reconcile `AGENTS.md` (`<= 4096` B; add `apps/web/dist/` to `[R-READ-02]`, add fast-suite socket/DB hermeticity to `[R-CORE-03]`, remove retired `verifier.md` from `On-Demand Playbooks`).
  - Retire `docs/agent-playbooks/verifier.md` (or update per user Option a/b decision) and update `.agents/rules/bmad-model-routing.md`, `.agents/agents/{bmad-architect-worker,bmad-dev-worker,bmad-fixer-worker}.md`, `.agents/bmad-custom/{config,bmad-agent-dev,bmad-build,bmad-build-auto,bmad-code-review,bmad-review}.toml`, `docs/agent-playbooks/{orchestrator,coder,fixer,architect,layers/backend}.md`, `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, `scripts/agent_check_lib/stages.py`, and `scripts/scout_pack.py` to remove all `85%` drift, self-counting fixer instructions, dead `pro` coder escalation, and add KV-cache phase-boundary rotation in `orchestrator.md`.
- [x] **Lot B2 (Preflight Sizing Gate, Governance Drift Linter & Tests, `<= 8` files)**:
  - Create `scripts/preflight_story_scope.py` and expose `preflight` stage in `scripts/agent_check.py` (spec path existence check excluding paths marked `new`/`create`, scope ceiling `--max-files 15` with `--allow-oversize` + `--reason`, compact JSON verdict).
  - Create `scripts/lint_agent_governance.py` and wire into `scripts/agent_check_lib/static_gates.py` (enforces `AGENTS.md <= 4096` B, playbook existence + `orchestrator.md` wiring, zero `85%` `diff-cover` contradictions across `.agents/`/`playbooks/`/`TECH-LEAD-REPORT-TEMPLATE.md`, and zero escalation rules targeting nonexistent/`docs-only` agents).
  - Create `tests/unit/tooling/test_preflight_and_governance_lint.py` and extend `tests/unit/tooling/test_agent_rules_and_fixture_index.py`.

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped — Mandatory)
| AD-17 Layer | Status | Target File(s) | Locked Invariant / `N/A` Justification | Hard Constraints Applied |
| :--- | :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | `Extend / Create` | `tests/unit/tooling/{test_agent_check_runner_exec_and_gates,test_init_worktree,test_agent_rules_and_fixture_index}.py`, `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py`, new `test_agent_search_and_bounded_exec.py` & `test_preflight_and_governance_lint.py` | Bounded output + timeout, SQL echo toggle, worktree `PYTHONPATH` shadowing, bounded search, preflight sizing/spec gate, governance linter | `< 100 ms`/test (`<= 1.0 s`), `tmp_path` isolation, zero external services, `<= 300` L/file |
| **L1b — TS / Vitest** | `N/A` | — | `N/A: no frontend/TS runtime code modified` | — |
| **L2 — PG18 / Redis / S3** | `N/A` | — | `N/A: no SQL schema, repository, or persistence change` | — |
| **L3 — Contract & Conformance** | `N/A` | — | `N/A: no FastAPI route or Pydantic schema change` | — |
| **L4 — Cognitive Evals (`$0`)** | `N/A` | — | `N/A: no LLM prompt or ontology change` | — |
| **Security / Red-Team** | `N/A` | — | `N/A: no auth, RBAC, or SSRF boundary change` | — |
| **L5 — Playwright E2E** | `N/A` | — | `N/A: no browser UI flow change (only E2E env LOG_LEVEL default)` | — |

### 2.6 Open Decisions Requiring User Confirmation Before `"go"`
1. **Two-wave execution**: Approve Wave 1 (Part A, ~13 files) -> full verification -> Wave 2 (Part B, Lot B1 + Lot B2) per the `> 15`-file safeguard?
2. **`verifier.md` reconciliation**: Approve **Option (b) (Recommended)** — retire `verifier.md` from `AGENTS.md` and wire `orchestrator.md` Phase 3 to deterministic `scripts/agent_check.py gate`, OR prefer Option (a) defining a new read-only `bmad-verifier-worker` agent?
3. **Canonical turn ceiling & review cadence**: Confirm `<= 45` parent turns and `T-D3` post-impl cadence (per-story `pro` review for Tier-1/security/consolidation; epic-level batch for standard stories)?
4. **Historical `90%` in `ARCHITECTURE-SPINE.md` & `AD-17`**: Also align `ARCHITECTURE-SPINE.md:181,186,269` & `adr/AD-17-strategie-de-tests-a-5-couches.md:8` from `90%` to `80%` (requires `pnpm site:sync && pnpm site:check`), or leave historical ADR note untouched?
5. **Log offload directory**: Keep gitignored `.agent_check/logs/` as default (compatible with existing tooling tests) while adding `.tmp/` to `.gitignore` and `.rgignore`?

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Inventory of Files Changed (Baseline `e2493875`)

- **Created (9 files)**:
  - `.rgignore`
  - `docs/agent-playbooks/GOVERNANCE-SSOT.md`
  - `docs/implementation-artifacts/tech-lead-reports/2026-12-04-runtime-hardening-governance-reconciliation-tech-lead-report.md`
  - `scripts/agent_check_lib/bounded_exec.py`
  - `scripts/agent_search.py`
  - `scripts/lint_agent_governance.py`
  - `scripts/preflight_story_scope.py`
  - `tests/unit/tooling/test_agent_search_and_bounded_exec.py`
  - `tests/unit/tooling/test_preflight_and_governance_lint.py`
- **Deleted (1 file)**:
  - `docs/agent-playbooks/verifier.md`
- **Modified (41 files)**:
  - `.agents/agents/bmad-architect-worker.md`, `.agents/agents/bmad-dev-worker.md`, `.agents/agents/bmad-fixer-worker.md`
  - `.agents/bmad-custom/bmad-agent-dev.toml`, `.agents/bmad-custom/bmad-build-auto.toml`, `.agents/bmad-custom/bmad-build.toml`, `.agents/bmad-custom/bmad-code-review.toml`, `.agents/bmad-custom/bmad-review.toml`, `.agents/bmad-custom/config.toml`
  - `.agents/rules/bmad-model-routing.md`
  - `.gitignore`, `AGENTS.md`
  - `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html` *(synced via `pnpm site:sync`)*
  - `docs/agent-playbooks/architect.md`, `docs/agent-playbooks/coder.md`, `docs/agent-playbooks/fixer.md`, `docs/agent-playbooks/layers/backend.md`, `docs/agent-playbooks/orchestrator.md`
  - `docs/implementation-artifacts/TECH-LEAD-REPORT-TEMPLATE.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`
  - `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md`, `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/adr/AD-17-strategie-de-tests-a-5-couches.md`
  - `infra/scripts/e2e/e2e_stack_config.py`, `packages/orcia-core/src/orcia_core/observability/logging.py`
  - `scripts/agent_check.py`, `scripts/agent_check_lib/{env,gate_runner,output,runner_exec,stages,static_gates}.py`, `scripts/init_worktree.sh`, `scripts/run_api.py`, `scripts/scout_pack.py`
  - `tests/conftest.py`, `tests/unit/test_e2e_stack_config.py`, `tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py`, `tests/unit/tooling/{test_agent_check_runner_exec_and_gates,test_agent_rules_and_fixture_index,test_init_worktree}.py`

### 3.2 Key Metrics & Governance Contradictions Resolved
- **Final `AGENTS.md` Byte Size**: `3627` bytes (`<= 4096` B ceiling, verified by `wc -c AGENTS.md`, `scripts/check_agent_rules.py`, and `scripts/lint_agent_governance.py`).
- **Executable `diff-cover` (`--compare-branch=main --fail-under=80`)**: **`88%`** (`597` diff lines, `69` missing; exit `0`).
- **Contradictions & Harness Defects Resolved**:
  1. Consolidated AD-17 `diff-cover >= 80%` across `docs/agent-playbooks/GOVERNANCE-SSOT.md`, playbooks, `.agents/bmad-custom/*.toml`, `TECH-LEAD-REPORT-TEMPLATE.md`, `stages.py`, `scout_pack.py`, `ARCHITECTURE-SPINE.md`, and `AD-17` (zero `85%` / `90%` drift).
  2. Harmonized parent orchestrator ceiling to `<= 45` turns (`R-ROUTE-06`) and `T-D3` review cadence (`GOVERNANCE-SSOT.md` §3).
  3. Locked `.agent_check/story_intent.md` ownership to Parent Orchestrator in Phase 0 (read-only for workers).
  4. Retired `docs/agent-playbooks/verifier.md` in favor of deterministic `scripts/agent_check.py gate`.
  5. Reconciled `R-ROUTE-03` escalation so design/spec ambiguity routes to `bmad-architect-worker` (`pro`, docs-only) and runtime/code/env blockers escalate to human/parent planning (never assigning `run_command`/code edits to `docs-only` agents).
  6. Removed self-counting `<= 3` / `2` retry logic from stateless `bmad-fixer-worker`; Orchestrator tracks `max_consecutive_failures = 2` and fixer budget.
  7. Added KV-cache phase-boundary / Plan-vs-Execution / idle-gap session rotation in `GOVERNANCE-SSOT.md` §5 and `orchestrator.md`.
  8. Added pre-worker `scripts/preflight_story_scope.py` (`agent_check.py preflight`) and `scripts/lint_agent_governance.py` (wired into `static_gates.py`).

### 3.3 Verification Evidence (All Exit `0`)
- `timeout -k 10s 120s .venv/bin/pytest -q --tb=short --no-cov tests/unit/tooling/test_init_worktree.py tests/unit/tooling/test_agent_search_and_bounded_exec.py tests/unit/tooling/test_agent_check_runner_exec_and_gates.py tests/unit/tooling/test_agent_check_output_and_impact.py tests/unit/tooling/test_preflight_and_governance_lint.py tests/unit/tooling/test_agent_rules_and_fixture_index.py tests/unit/test_story_7_0a_unified_ecs_logging_and_masking.py tests/unit/test_e2e_stack_config.py` -> exit `0` (`48 passed`).
- `timeout -k 10s 60s .venv/bin/python scripts/lint_agent_governance.py` -> exit `0` (`PASS [governance-lint]: AGENTS.md=3627 B (<= 4096 B), 0 drift`).
- `timeout -k 10s 60s .venv/bin/python scripts/check_agent_rules.py` -> exit `0` (`PASS [rules-lint]: AGENTS.md=3627 B (<= 4096 B)`).
- `timeout -k 10s 120s .venv/bin/python scripts/agent_check.py static` -> exit `0`.
- `timeout -k 10s 60s .venv/bin/ruff check <24 touched Python files>` -> exit `0` (`All checks passed!`).
- `timeout -k 10s 60s .venv/bin/ruff format --check <24 touched Python files>` -> exit `0` (`24 files already formatted`).
- `timeout -k 10s 90s .venv/bin/mypy --strict <15 non-test Python files>` -> exit `0` (`Success: no issues found in 15 source files`).
- `timeout -k 10s 60s .venv/bin/python scripts/lint_tests.py` -> exit `0` (`0 strict violations`).
- `timeout -k 10s 60s .venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` -> exit `0` (`"ok": true, "total_findings": 0`).
- `.venv/bin/coverage run --parallel-mode ...` + `coverage combine` + `coverage xml` + `.venv/bin/python -m diff_cover.diff_cover_tool coverage.xml --compare-branch=main --fail-under=80` -> exit `0` (`88%`, `597` lines, `69` missing; `.coverage*` and `coverage.xml` cleaned).

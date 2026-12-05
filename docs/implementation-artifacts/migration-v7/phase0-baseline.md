# BMAD v7 Migration — Phase 0 Baseline & Verification Report

- **Date:** 2026-12-05
- **Source Branch / Commit:** `main` @ `af72142d`
- **Clean-Room Worktree:** `/home/romain/Documents/Projects/ORCIA-bmad-v7` (`chore/bmad-v7-cleanroom`)

## 1. Pre-Purge Baseline Metrics (Step 0.1.5)

### 1.1 Exact File Byte Sizes

| File | Size (bytes) | Notes |
| --- | ---: | --- |
| `AGENTS.md` | 3,685 | Pre-purge transitional source |
| `CLAUDE.md` | 956 | Includes playbook directive + GitNexus block |
| `.agents/rules/bmad-model-routing.md` | 4,439 | BMAD v6 routing rule |
| `.agents/agents/bmad-architect-worker.md` | 1,611 | BMAD v6 subagent definition |
| `.agents/agents/bmad-dev-worker.md` | 2,238 | BMAD v6 subagent definition |
| `.agents/agents/bmad-fixer-worker.md` | 1,593 | BMAD v6 subagent definition |
| `.agents/agents/bmad-scout.md` | 1,696 | BMAD v6 subagent definition |
| `.agents/bmad-custom/bmad-agent-dev.toml` | 1,696 | BMAD v6 customization |
| `.agents/bmad-custom/bmad-build-auto.toml` | 2,355 | BMAD v6 customization |
| `.agents/bmad-custom/bmad-build.toml` | 3,380 | BMAD v6 customization |
| `.agents/bmad-custom/bmad-code-review.toml` | 969 | BMAD v6 customization |
| `.agents/bmad-custom/bmad-review.toml` | 1,534 | BMAD v6 customization |
| `.agents/bmad-custom/bmad-sprint-planning.toml` | 477 | BMAD v6 customization |
| `.agents/bmad-custom/config.toml` | 2,391 | BMAD v6 config |
| `.agents/bmad-custom/config.user.toml` | 162 | Gitignored symlink created by `init_worktree.sh` |
| `docs/agent-playbooks/GOVERNANCE-SSOT.md` | 4,435 | Retained in Phase 0 |
| `docs/agent-playbooks/architect.md` | 3,521 | Purged in Step 0.3 |
| `docs/agent-playbooks/coder.md` | 5,735 | Purged in Step 0.3 |
| `docs/agent-playbooks/fixer.md` | 3,532 | Purged in Step 0.3 |
| `docs/agent-playbooks/layers/backend.md` | 4,894 | Retained in Phase 0 |
| `docs/agent-playbooks/layers/frontend.md` | 2,238 | Retained in Phase 0 |
| `docs/agent-playbooks/orchestrator.md` | 9,925 | Purged in Step 0.3 |

### 1.2 Skill Directory Counts

- **`.agent/skills/`:** **12** directories total
  - **9 `bmad-*` directories (purged in Step 0.3):** `bmad-agent-architect`, `bmad-agent-dev`, `bmad-architecture`, `bmad-build`, `bmad-build-auto`, `bmad-code-review`, `bmad-create-epics-and-stories`, `bmad-review`, `bmad-sprint-planning`
  - **3 non-BMAD directories (retained):** `gitnexus-cli`, `gitnexus-debugging`, `gitnexus-impact-analysis`
- **`.bmad-archive/skills/`:** **25** directories total (purged in Step 0.3; `.bmad-archive/README.md` retained)
  - `bmad-advanced-elicitation`, `bmad-agent-analyst`, `bmad-agent-pm`, `bmad-agent-ux-designer`, `bmad-brainstorming`, `bmad-correct-course`, `bmad-customize`, `bmad-deep-recon`, `bmad-forge-idea`, `bmad-help`, `bmad-party-mode`, `bmad-prd`, `bmad-prfaq`, `bmad-product-brief`, `bmad-project-context`, `bmad-qa-generate-e2e-tests`, `bmad-retrospective`, `bmad-spec`, `bmad-ux`, `bmad-walkthrough`, `gitnexus-exploring`, `gitnexus-guide`, `gitnexus-pdg-query`, `gitnexus-refactoring`, `gitnexus-taint-analysis`

### 1.3 Pre-Purge `git grep -n` Matches Across `.github/`, `scripts/`, `tests/`, `.pre-commit-config.yaml`

#### Pattern: `\.agent/skills/bmad-`
```text
.github/workflows/ci.yml:54:              [".venv/bin/python", ".agent/skills/bmad-architecture/scripts/lint_spine.py", "--workspace", "docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24"],
.pre-commit-config.yaml:36:        entry: .venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24
scripts/agent_check_lib/gate_contracts.py:9:SPINE_SCRIPT_REL = ".agent/skills/bmad-architecture/scripts/lint_spine.py"
```

#### Pattern: `lint_spine`
```text
.github/workflows/ci.yml:54:              [".venv/bin/python", ".agent/skills/bmad-architecture/scripts/lint_spine.py", "--workspace", "docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24"],
.pre-commit-config.yaml:36:        entry: .venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24
scripts/agent_check_lib/gate_contracts.py:9:SPINE_SCRIPT_REL = ".agent/skills/bmad-architecture/scripts/lint_spine.py"
scripts/agent_check_lib/token_parser.py:16:    r"site:check|coverage|lint_spine\.py|lint_tests\.py|mutmut|"
tests/unit/tooling/test_deterministic_gate_runner.py:28:    if "lint_spine.py" in " ".join(cmd):
tests/unit/tooling/test_deterministic_gate_runner.py:283:def test_pre_merge_closure_gates_and_lint_spine_fail_closed(tmp_path: Path) -> None:
tests/unit/tooling/test_deterministic_gate_runner.py:330:                if "lint_spine.py" in " ".join(cmd)
tests/unit/tooling/test_runner_budgets_and_hardening.py:211:def test_major4_lint_spine_json_ok_false_fails_even_with_exit_zero() -> None:
```

#### Pattern: `orchestrator\.md`
```text
scripts/lint_agent_governance.py:125:            ("orchestrator", "docs/agent-playbooks/orchestrator.md"),
scripts/lint_agent_governance.py:136:        elif pb != "docs/agent-playbooks/orchestrator.md":
tests/unit/tooling/test_preflight_and_governance_lint.py:43:    (repo / "docs" / "agent-playbooks" / "orchestrator.md").write_text(
```

#### Pattern: `bmad-custom`
```text
scripts/init_worktree.sh:3:# .secrets.baseline, and .agents/bmad-custom overrides. Never mutates main from a worktree.
scripts/init_worktree.sh:25:  if [[ ! -d "$ROOT/.agents/bmad-custom" ]]; then
scripts/init_worktree.sh:26:    echo "skip: .agents/bmad-custom not present yet (pre-merge main); no-op."
scripts/init_worktree.sh:30:    BAK="${ORCIA_BMAD_BACKUP_DIR:-/tmp/orcia-bmad-custom.bak-$(date +%F)}"
scripts/init_worktree.sh:34:      mv "$uf" "$ROOT/.agents/bmad-custom/"
scripts/init_worktree.sh:39:    link_safe "../.agents/bmad-custom" "$ROOT/_bmad/custom"
scripts/init_worktree.sh:159:  if [[ -d "$ROOT/.agents/bmad-custom" ]]; then
scripts/init_worktree.sh:160:    link_safe "../.agents/bmad-custom" "$ROOT/_bmad/custom"
scripts/init_worktree.sh:162:      link_safe "$uf" "$ROOT/.agents/bmad-custom/$(basename "$uf")"
tests/unit/tooling/test_init_worktree.py:32:        ".venv/\n/.venv\n.secrets.baseline\n_bmad/\n.agents/bmad-custom/*.user.toml\n",
tests/unit/tooling/test_init_worktree.py:36:        (main / ".agents" / "bmad-custom").mkdir(parents=True)
tests/unit/tooling/test_init_worktree.py:37:        (main / ".agents" / "bmad-custom" / "config.toml").write_text(
tests/unit/tooling/test_init_worktree.py:84:    assert os.readlink(wt / "_bmad" / "custom") == "../.agents/bmad-custom"
tests/unit/tooling/test_init_worktree.py:85:    assert (wt / ".agents" / "bmad-custom" / "config.user.toml").is_symlink()
tests/unit/tooling/test_init_worktree.py:124:    assert os.readlink(main_post / "_bmad" / "custom") == "../.agents/bmad-custom"
tests/unit/tooling/test_init_worktree.py:125:    assert (main_post / ".agents" / "bmad-custom" / "config.user.toml").is_file()
tests/unit/tooling/test_preflight_and_governance_lint.py:28:    (repo / ".agents" / "bmad-custom").mkdir(parents=True)
```

## 2. Post-Purge Verification Matrix (Step 0.3.4)

### 2.1 Retained File Byte Sizes

- `AGENTS.md`: **3,394 B** (transitional core-invariants file, `<= 3,500 B` and `<= 4,096 B` cap)
- `CLAUDE.md`: **616 B** (`@AGENTS.md` + GitNexus block only)

### 2.2 Gate & Test Verification Results

| # | Check Command | Result | Exact Output / Notes |
| --- | --- | --- | --- |
| 1 | `git grep -n "\.agent/skills/bmad-" -- .github/ scripts/ .pre-commit-config.yaml` | **PASS** (0 hits, exit 1) | Zero remaining `.agent/skills/bmad-` references in CI, scripts, or pre-commit config |
| 2 | `.venv/bin/ruff check scripts/lint_spine.py tests/unit/tooling/test_lint_spine.py scripts/agent_check_lib/static_gates.py` | **PASS** (exit 0) | `All checks passed!` |
| 3 | `.venv/bin/lint-imports` | **PASS** (exit 0) | `Contracts: 5 kept, 0 broken.` (1012 files, 7455 dependencies) |
| 4 | `.venv/bin/python scripts/check_agent_rules.py` | **PASS** (exit 0) | `PASS [rules-lint]: AGENTS.md=3394 B (<= 4096 B), always-on=4010 B (<= 20480 B)` |
| 5 | `.venv/bin/python scripts/lint_tests.py` | **PASS** (exit 0) | `PASS [lint-tests]: 0 strict violations` (`test_loc=173039`, `prod_loc=284950`, `ratio=0.61`) |
| 6 | `.venv/bin/python scripts/generate_test_fixture_index.py --check` | **PASS** (exit 0) | `PASS [fixture-index]: tests/README.md is up to date` |
| 7 | `.venv/bin/python scripts/export_openapi.py --check` | **PASS** (exit 0) | OpenAPI 3.1 SDK 0-diff verified |
| 8 | `pnpm site:check` | **PASS** (exit 0) | `[capabilities] 66/66 capacités live ... · E2E fonctionnels: 63/63 · UJ: 20/20` / `[site:check OK] Manifest (304 reports, 25 routes, 142 UI primitives) is in sync.` |
| 9 | `.venv/bin/python scripts/lint_agent_governance.py` | **FAIL (expected v6)** (exit 1) | 4 expected v6 assertions (scheduled for Phase 3.3 rewrite) |
| 10 | `.venv/bin/pytest -q --no-cov tests/unit/tooling/` | **257 passed, 2 failed (expected v6)** (exit 1) | 257 passed (including all `test_lint_spine.py`, `test_agent_check_*`, `test_deterministic_gate_runner.py`, `test_init_worktree.py`); 2 expected v6 failures |

### 2.3 Expected BMAD v6 Governance Failures (Scheduled for Phase 3.3 Rewrite)

1. **`scripts/lint_agent_governance.py` (4 violations):**
   - `AGENTS.md missing On-Demand Playbooks entries.` (removed v6 `## On-Demand Playbooks` section referencing deleted `orchestrator.md`/`coder.md`/`fixer.md`/`architect.md`)
   - `docs/agent-playbooks/GOVERNANCE-SSOT.md:21: unknown agent 'bmad-dev-worker'` (`.agents/agents/` purged)
   - `docs/agent-playbooks/GOVERNANCE-SSOT.md:23: unknown agent 'bmad-scout'` (`.agents/agents/` purged)
   - `docs/agent-playbooks/GOVERNANCE-SSOT.md:37: unknown agent 'bmad-architect-worker'` (`.agents/agents/` purged)
2. **`tests/unit/tooling/test_operational_scripts_hygiene.py::test_bmad_agent_dev_customization_overrides_archived_skills`:**
   - `FileNotFoundError: [Errno 2] No such file or directory: '.../_bmad/scripts/config_utils.py'` (BMAD v6 `_bmad/` removed from clean-room worktree)
3. **`tests/unit/tooling/test_preflight_and_governance_lint.py::test_governance_lint_passes_real_repo_and_flags_drift_fixtures`:**
   - Fails asserting `lint_agent_governance(REPO_ROOT) == []` due to the 4 expected v6 assertions listed above.

Zero unexpected application or tooling regressions were observed.

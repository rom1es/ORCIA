# Contributor Workflow: ORCIA, `eng-guardrails`, and Optional BMAD

This guide explains how **ORCIA**, **`eng-guardrails`**, and **BMAD** fit together, what human contributors actually need locally, and how CI enforces quality gates on pull requests, merges to `main`, and nightly runs.

---

## 1. TL;DR for New Contributors (Human vs. AI-Assisted)

Three distinct layers coexist around ORCIA, with strict boundaries between them:

- **ORCIA** is the **product monorepo** (`Python >= 3.12` + `uv`, FastAPI, DBOS, Dramatiq, SQLAlchemy 2, PostgreSQL 18 + pgvector, Redis 7.4, SeaweedFS; TypeScript + `pnpm@10.6.0`, Turborepo, React 19, Vite, TanStack Router/Query, Tailwind CSS 4). It has **zero** runtime or dev dependency on `eng-guardrails` in `pyproject.toml`, `uv.lock`, or `package.json`, and no `_bmad/` directory is committed to the repository.
- **`eng-guardrails`** ([`rom1es/eng-guardrails`](https://github.com/rom1es/eng-guardrails), pinned at `v0.1.1`) is an **external, stack-agnostic, zero-runtime-dependency (`dependencies = []`) deterministic verification CLI** invoked out-of-band via `uvx`. It reads repository configuration from `.guardrails.toml` and delegates host checks to ORCIA's own `.venv/bin/*`, `pnpm`, and `node` via `ToolchainEnv`.
- **BMAD** (BMAD-METHOD v7.x, e.g., `bmad-build >= 7.0.0`) is an **optional AI-assisted engineering methodology** for planning and story-driven agentic execution.

> **Human contributors do NOT need BMAD** (and do not need to run `eng-guardrails` locally) to contribute to ORCIA. Standard `git`, `uv`, `pnpm`, `.venv/bin/pre-commit`, and the Tier A checks listed in [`CONTRIBUTING.md`](../CONTRIBUTING.md) work out of the box.

| Persona | Required Tools | Optional Tools | What Each Layer Handles |
| :--- | :--- | :--- | :--- |
| **Human Contributor (Standard)** | `git`, Docker + Compose v2, Python `>= 3.12` + `uv`, Node `>= 22` + `pnpm@10.6.0`, `.venv/bin/pre-commit` | `uvx eng-guardrails@v0.1.1` (for parity checks before opening a PR) | Local edits, pre-commit hooks, Tier A static/contract/test verification, PR submission |
| **Maintainer / Release Verification** | Standard setup + GitHub maintainer permissions | `uvx eng-guardrails@v0.1.1` (`coverage_gate`, `run_mutmut_gate`, `eng-check budget`) | Reviewing fork PRs, applying the `run-e2e` label, triaging Tier-1 coverage, mutation, and nightly reports |
| **AI-Assisted Contributor (Optional BMAD / Plugin)** | Standard setup + `uvx eng-guardrails@v0.1.1` | BMAD v7.x (`bmad-build` + `bmod-eng-guardrails`) or the `eng-guardrails` plugin (`plugin/`, `skills/`) | Planning/story orchestration in BMAD; deterministic, zero-token discovery, gates, and receipts in `eng-guardrails` |

---

## 2. How the Three Layers Interact

### 2.1 System & Boundary Architecture

Dependency direction is strictly one-way: ORCIA references a pinned `eng-guardrails@v0.1.1` tag in GitHub Actions workflows and optional maintainer commands, while `eng-guardrails` contains zero ORCIA-specific hardcoding.

```mermaid
flowchart LR
    subgraph ORCIA["ORCIA Monorepo (Product)"]
        OrciaCode["Source & Tests (apps/, packages/, tests/)"]
        GuardrailsToml[".guardrails.toml (Single Config Bridge)"]
        OrciaVenv["Host Toolchain (.venv/bin/*, pnpm, node)"]
        OrciaCI["GitHub Actions (ci.yml, e2e.yml, nightly-quality.yml)"]
    end

    subgraph EG["eng-guardrails@v0.1.1 (External via uvx)"]
        EGCli["CLI Entrypoints: eng-check, eng-search, eng-scout, eng-lint-tests, eng-finops, eng-tlr"]
        EGCore["Core Engine (core/): config, gate_runner, receipts, bounded_exec, StackAdapter Protocol"]
        EGStacks["Stack Adapters (stacks/): python, typescript"]
        EGSurfaces["Optional Packaging: skills/, plugin/, bmad-module/"]
    end

    subgraph BMAD["BMAD v7.x (Optional AI Methodology)"]
        BmadBuild["bmad-build Workflows & Story Agents"]
        BmodAdapter["bmod-eng-guardrails (bmod.toml + eng_guardrails_cli.py)"]
    end

    OrciaCI -->|"invokes pinned uvx @v0.1.1"| EGCli
    EGCli --> EGCore
    EGCore --> EGStacks
    EGCore -.->|"reads config"| GuardrailsToml
    EGStacks -->|"delegates via ToolchainEnv"| OrciaVenv
    BmadBuild --> BmodAdapter
    BmodAdapter -->|"dispatches zero-token checks"| EGCore
```

**Key boundary properties:**

- `eng-guardrails` runs inside an isolated `uvx` environment with `dependencies = []`, so it never pollutes ORCIA's `uv.lock`, `pip-audit`, or Apache-2.0 `THIRD_PARTY_LICENSES`.
- Its `core/` package depends only on the `StackAdapter` protocol (`src/eng_guardrails/core/stack_adapter.py`); language-specific execution lives in `stacks/python/` and `stacks/typescript/`.
- `eng-guardrails` executes project tools (`ruff`, `mypy`, `pytest`, `lint-imports`, `pnpm`, `node`) using the target repository's own environment (`ToolchainEnv.python_bin` / `pnpm_bin` / `node_bin`), never its own interpreter.
- Optional AI packaging (`skills/`, `plugin/`, and `bmad-module/` where `bmod.toml` defines `skills = []` and requires `bmad-build`) sits entirely outside ORCIA.

### 2.2 End-to-End Contribution Lifecycle

```mermaid
sequenceDiagram
    actor Dev as Contributor
    participant PreCommit as Local pre-commit & Optional uvx
    participant GH as GitHub PR / Maintainer
    participant TierA as CI Tier A (ci.yml Blocking)
    participant TierB as CI Tier B (Coverage, E2E & Nightly)

    Dev->>Dev: Edit code & tests in ORCIA worktree
    Dev->>PreCommit: Run .venv/bin/pre-commit (detect-secrets, ruff-check, mypy-strict, lint-spine, capabilities index)
    opt Optional parity check
        Dev->>PreCommit: uvx eng-guardrails@v0.1.1 eng-check gate --profile post-worker
    end
    Dev->>GH: Open Pull Request (internal branch or external fork)

    GH->>TierA: Trigger .github/workflows/ci.yml
    TierA->>TierA: static-and-contracts (Ruff, mypy --strict, lint-imports, lint_spine, OpenAPI & Vitest mocks, Turborepo, site:check, ds:check)
    TierA->>TierA: supply-chain-and-licenses (deptry, pip-audit, pnpm audit, Apache-2.0 allowlist)
    TierA->>TierA: python-unit-evals-security ($0 cassette LLM) & python-integration-pg18 (testcontainers PG18/Redis/SeaweedFS)
    TierA->>TierB: python-coverage-gate combines coverage & runs diff-cover >= 80% (PR)

    alt Internal / non-fork PR
        GH->>TierB: Auto-run e2e.yml (4-shard Playwright E2E + eng-guardrails ci_reliability_summary e2e)
    else External fork PR
        GH-->>TierB: Defer Playwright E2E until maintainer review
        GH->>TierB: Maintainer applies run-e2e label -> triggers e2e.yml
    end

    GH->>GH: Maintainer reviews & merges PR to main
    GH->>TierB: Push to main runs ci.yml Tier-1 Branch Coverage Gate (uvx eng-guardrails coverage_gate)
    GH->>TierB: nightly-quality.yml runs PG18 perf SLAs, Tier-1 mutmut >= 75%, eng-check budget, opt-in L4b evals & reliability summary
```

**Note on CI workflows:**

- **`.github/workflows/ci.yml`** runs on every `pull_request` and `push` to `main`. The `eng-guardrails` Tier-1 branch coverage gate (`auth_iam`, `destructive_isolation`, `core_worker_packs_rag`, `llm_safety`) executes on `push` to `main`, while PRs run executable `diff-cover --fail-under=80` against `coverage-combined.xml`.
- **`.github/workflows/e2e.yml`** runs on `main`, nightly schedule (`0 3 * * *`), `workflow_dispatch`, and non-fork PRs. External fork PRs wait for a maintainer to add the `run-e2e` label. After the 4 Playwright shards finish, `e2e-merge-and-check` invokes `eng_guardrails.core.ci_reliability_summary e2e`.
- **`.github/workflows/nightly-quality.yml`** runs nightly (`0 2 * * *`) and on `workflow_dispatch`. It invokes `eng-guardrails@v0.1.1` for `run_mutmut_gate` (`apps/api`, `packages/orcia-core`, `--min-score 75`), `eng-check budget --max-unit-test-s 2.5`, and `ci_reliability_summary nightly`.

### 2.3 AI-Assisted Loop with BMAD (Optional)

When an AI coding agent uses BMAD alongside `eng-guardrails`, BMAD handles story planning and orchestration while `eng-guardrails` acts as the deterministic, zero-token, fail-closed gatekeeper.

```mermaid
flowchart TD
    Story["BMAD Story / Planning Spec (bmad-build)"]
    Preflight["Preflight & Discovery: eng-scout / eng-search / preflight (<= 15 files)"]
    Edit["AI Agent Edits Code & Tests"]
    Gate["Deterministic Gate: eng-check gate --profile post-worker / pre-merge"]
    Verdict{"Gate Verdict Passed? (.agent_check/gate_verdict.json)"}
    Fixer["Bounded Fixer Pass (fixer-guard & bounce rules)"]
    Diff["Stage-Diff & Closure: eng-check stage-diff / close-story / eng-tlr"]
    PRReady["Ready for Human Review & PR"]

    Story --> Preflight
    Preflight --> Edit
    Edit --> Gate
    Gate --> Verdict
    Verdict -->|"No (Fail-Closed)"| Fixer
    Fixer --> Edit
    Verdict -->|"Yes (Digest-Verified Receipt)"| Diff
    Diff --> PRReady
```

Why this separation matters for AI-assisted work:

- `eng-guardrails` runs out-of-band with **zero LLM tokens** and records worktree-digest receipts and `.agent_check/gate_verdict.json`.
- Gate verdicts are evaluated independently of the agent's self-report (`worker_claim_contradicted`), preventing false "all tests pass" claims.
- Bounce rules and `fixer-guard` bound fix iterations rather than allowing unbounded retry loops.

---

## 3. Configuration & Contract Reference

### 3.1 `.guardrails.toml` — The Single Bridge

ORCIA's root [`.guardrails.toml`](../.guardrails.toml) is the single configuration contract read by `eng-guardrails`. In `eng_guardrails.core.guardrails_config`, layers resolve in this order (later layers override earlier ones):

1. Generic defaults in `eng-guardrails`
2. `_bmad/config.toml` (`[modules.eng-guardrails]`)
3. `_bmad/custom/config.toml` (`[modules.eng-guardrails]`)
4. `_bmad/custom/eng-guardrails.toml`
5. `.guardrails.toml` (used by ORCIA)
6. Explicit `--config <path>` CLI override

Summary of every section in ORCIA's [`.guardrails.toml`](../.guardrails.toml):

| Section / Keys | Purpose in ORCIA |
| :--- | :--- |
| **Top-level thresholds & exclusions** | `stack = "python-ts"`, `diff_cover_min = 80`, `tier1_branch_min = 80.0`, `max_story_files = 15`, `unit_test_budget_s = 2.5`, `max_mocks_per_test = 10`, `max_agents_bytes = 4096`, `max_always_on_bytes = 20480`, `diff_excludes` (generated OpenAPI client/spec, `pnpm-lock.yaml`, `uv.lock`, `docs/site-catalog/**`, `apps/web/dist/**`), and `barrel_hub_modules`. |
| **Tier-1 risk domains** | `tier1_enforced_domains` (`auth_iam`, `destructive_isolation`, `core_worker_packs_rag`, `llm_safety`), `tier1_wave1_hardened_modules`, and `[tier1_domain_specs]` mapping each domain to critical auth, deletion/isolation, worker/packs/RAG, and LLM-safety paths. |
| **`[workspace]` & `[workspace.ts_packages]`** | Python roots (`packages/orcia-core`, `packages/orcia-connectors`, `apps/api`, `apps/worker`), TypeScript packages (`@orcia/api-client`, `@orcia/ui`, `@orcia/web`), E2E paths (`apps/web/e2e`, `ORCIA_E2E_`, `.orcia-run`), and `site_check_prefixes` that trigger `pnpm site:check`. |
| **`[env]` & `[env.test_env]`** | `digest_prefix = "ORCIA_"` and default test environment `ORCIA_ENV = "test"`. |
| **`[impact]`** | Maps changed hubs (`lifespan_hub_modules`) to mandatory audits (`always_run_audits`), `connector_protocol_tests`, `hub_wiring_smoke_tests`, and `lifespan_pg18_smoke_tests`. |
| **`[lint_tests]`** | Anti-padding and mock-ratio ratchet settings (`min_mocks = 3`, `mock_ratio = 2.0`, `min_tautological_mocks = 3`), forbidden app factories in fast suites (`create_app`, `create_seeded_test_app`), source/test roots, and `route_guard_tokens`. |
| **`[finops]`** | Optional AI-session token/turn telemetry targets and hard caps (`wtu_per_story_target`, `deep_share_cap_pct`, `root_peak_hard_cap`, `dup_read_rate_cap`, etc.). |
| **`[[extra_static_checks]]` & `[[extra_pre_merge_checks]]`** | Repo-specific hooks: `capabilities-index` (`scripts/generate_capabilities_index.py --check`, triggered on `docs/product/capabilities`) and optional `ds-drift` (`scripts/check_ds_drift.mjs`, skipped automatically when sibling `../ORCIA-DS` is absent). |
| **`[architecture]`** | Architecture & security review lens parameters (`lens_id`, `doc_path`, `dag_rule`, `security_invariants`, `rule_prefix`, `layer_docs`). |
| **`[closure]` & `[[closure.post_tlr_steps]]`** | Declarative closure settings (`tlr_dir`, `commit_tlr`, `generated_commit_files`) and post-report hooks (`site:sync` / `site:check` via `{pnpm}`). |
| **`[[review.extra_lenses]]`** | Project-specific review lenses appended to rendered overrides (`ui-alignment` 6-item checklist). |
| **`[[ide.project_skills]]`** | Declarative project skill stubs (`ds-bridge` pointing to `docs/design-system/orcia-ds-sync-workflow.md` + `pnpm ds:check` / `pnpm ds:drift`). |

### 3.2 Key `uvx` Commands (Pinned to `@v0.1.1`)

All commands below are optional for human contributors and run cleanly without modifying `pyproject.toml` or `uv.lock`:

| Category | Command | Purpose |
| :--- | :--- | :--- |
| **Static check** | `eng-check static` | Run static checks across the repo |
| **Gate (fast)** | `eng-check gate --profile post-worker` | Deterministic post-edit verification (`ruff`, `mypy`, `lint-tests`, audits, impacted TS typecheck) |
| **Gate (full)** | `eng-check gate --profile pre-merge` | Pre-merge gate adding `lint-imports`, `lint-spine`, governance checks, extra hooks, and coverage when present |
| **Runtime budget** | `eng-check budget --max-unit-test-s 2.5` | Enforce per-unit-test duration budgets (same check as `nightly-quality.yml`) |
| **Diff review** | `eng-check stage-diff --base main` | Inspect anchored diff scope before review or closure |
| **Discovery** | `eng-search --pattern "<regex>" --path <dir>` | Bounded regex search with automatic noise-directory exclusions |
| **AST scout** | `eng-scout <file>` | Compact AST symbol and line-range summary |
| **Test ratchet** | `eng-lint-tests` | Check mock ratio, anti-padding, and fast-suite hygiene rules |
| **Coverage gate** | `python -m eng_guardrails.stacks.python.coverage_gate ...` | Enforce Tier-1 domain branch coverage against `coverage-combined.xml` (same check as `main` CI) |
| **Mutation gate** | `python -m eng_guardrails.stacks.python.run_mutmut_gate ...` | Run Tier-1 mutation testing gate (same check as `nightly-quality.yml`) |

Copy-pasteable examples:

```bash
# Static checks and deterministic gates
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check static
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check gate --profile post-worker
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check gate --profile pre-merge
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check budget --max-unit-test-s 2.5
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-check stage-diff --base main

# Code discovery and test-quality ratchet
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-search --pattern "def main" --path apps
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-scout apps/api/src/orcia_api/main.py
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 eng-lint-tests

# CI-parity coverage and mutation gates
uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 \
  python -m eng_guardrails.stacks.python.coverage_gate \
  --repo-root . \
  --xml coverage-combined.xml \
  --mode enforce

uvx --from git+https://github.com/rom1es/eng-guardrails@v0.1.1 \
  python -m eng_guardrails.stacks.python.run_mutmut_gate \
  --package apps/api \
  --min-score 75
```

If you use the optional BMAD adapter (`bmad-module/` in `eng-guardrails`), you can inspect its dispatched subcommands with `python3 bmad-module/scripts/eng_guardrails_cli.py --list` inside the `eng-guardrails` repository (`preflight`, `scout`, `gate`, `lint-tests`, `lint-rules`, `lint-governance`, `lint-spine`, `budget`, `stage-diff`, `token-report`, `generate-tlr`).

### 3.3 Optional Local IDE & BMAD Setup (2-Step Materialization)

ORCIA keeps `.agents/`, `_bmad/`, `_bmad-output/`, and `skills-lock.json` gitignored so the repository stays 100% IDE- and BMAD-agnostic in Git. AI-assisted contributors can opt in locally with two steps:

1. **Install `eng-guardrails` and run `eng-sync`:**
   ```bash
   uv tool install git+https://github.com/rom1es/eng-guardrails@v0.2.0
   eng-sync --root . --ide antigravity --bmad
   eng-sync --root . --ide antigravity --bmad --check
   ```
   `eng-sync` reads `.guardrails.toml`, materializes skills into `.agents/skills/` (or `.claude/skills/` / `.cursor/skills/` via `--ide`), and renders BMAD overrides into `_bmad/custom/`. It fails closed via `git check-ignore -q` if any target directory is not gitignored, and supports `--clean` to remove only manifest-owned files.

2. **Optional fresh upstream BMAD v7.x install:**
   Install upstream BMAD locally (untracked under `_bmad/`). It automatically picks up the rendered `_bmad/custom/*.toml` overrides without tracking `_bmad/` in Git.

---

## 4. Troubleshooting & FAQ for First-Time Contributors

### Why does `eng-guardrails` run via `uvx` instead of being listed in `pyproject.toml`?
Keeping `eng-guardrails` out of `pyproject.toml` and `uv.lock` keeps ORCIA's dependency graph, `uvx pip-audit`, `uvx deptry .`, and Apache-2.0 `THIRD_PARTY_LICENSES` strictly scoped to the product and its test suite. Pinning `@v0.1.1` in CI ensures reproducible runs while `ToolchainEnv` still executes all checks inside ORCIA's own `.venv/bin/*`.

### My external fork PR did not run Playwright E2E tests — is something broken?
No. Per [`.github/workflows/e2e.yml`](../.github/workflows/e2e.yml) and [`CONTRIBUTING.md`](../CONTRIBUTING.md), Tier A checks (`ci.yml`) run automatically on fork PRs, but Playwright E2E shards are deferred until a maintainer reviews the diff and applies the `run-e2e` label.

### `pre-commit` fails on `detect-secrets` / `.secrets.baseline` or runs `mypy-strict` on doc edits
- Install hooks from ORCIA's virtualenv rather than a global binary: `.venv/bin/pre-commit install`.
- [`.pre-commit-config.yaml`](../.pre-commit-config.yaml) runs `detect-secrets --baseline .secrets.baseline` (excluding `pnpm-lock.yaml`). Never commit real secrets. If a synthetic fixture or documentation example triggers a false positive, reword or clearly mark the example — do not casually silence real findings. If you need to inspect or update the baseline, use `.venv/bin/detect-secrets`.
- The local `mypy-strict` hook uses `pass_filenames: false` and `uv run --no-sync mypy --strict packages/orcia-core apps/api apps/worker` (note that CI and `CONTRIBUTING.md` also include `packages/orcia-connectors`). Ensure `uv sync --frozen --all-packages --extra dev` has been run so `.venv` is populated before committing.

### Why should I avoid `pytest --cov` with `testcontainers` integration tests?
Running `pytest --cov` directly with `testcontainers` subprocesses can drop or corrupt coverage data. Follow the invariant in [`AGENTS.md`](../AGENTS.md) and [`.github/workflows/ci.yml`](../.github/workflows/ci.yml): run `coverage run --parallel-mode --branch -m pytest ... --no-cov` (with `COVERAGE_PROCESS_START="$(pwd)/pyproject.toml"`), then run `coverage combine` and `coverage xml`.

### What is `.agent_check/` and should I commit it?
`.agent_check/` is a local scratch directory created by `eng-guardrails` and CI/nightly commands for worktree receipts, `gate_verdict.json`, `diff_cover.patch`, perf reports, and mutmut triage reports. It is listed in `.gitignore` and must never be committed.

### I saw `bmad_pack` in `pyproject.toml` — does ORCIA require BMAD?
No. The `orcia.catalog_formats` entry point `bmad_pack` (`orcia_pack_sdlc.formats_and_indexers:get_bmad_pack_format_adapter`) is an ORCIA **runtime product feature** that allows end-users to import BMAD-formatted packs into an ORCIA workspace. Contributors do not need BMAD installed to build, test, or modify ORCIA.

### When do I need to regenerate OpenAPI artifacts, site catalog, or licenses?
- **API routes or schemas changed:** regenerate and verify OpenAPI client/mocks (`scripts/export_openapi.py --check`, `scripts/generate_vitest_openapi_mocks.py --check`).
- **API routes, UI routes, or `docs/product/capabilities.yaml` changed:** run `pnpm site:sync` and then `pnpm site:check`.
- **Python or Node dependencies changed:** run `.venv/bin/python scripts/generate_third_party_licenses.py` and verify with `--check`.

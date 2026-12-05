# Phase 2 ADR — Unified BMAD v7.2 Orchestration Architecture

- **Status:** Proposed (Phase 2 Design Spec — implementation deferred to Phases 3–4)
- **Date:** 2026-12-05
- **Branch / Worktree:** `chore/bmad-v7-cleanroom` (`/home/romain/Documents/Projects/ORCIA-bmad-v7`)
- **Supersedes:** `docs/agent-playbooks/orchestrator.md`, `.agents/rules/bmad-model-routing.md`, `.agents/agents/*.md`, `.agents/bmad-custom/*.toml` (BMAD v6)

---

## 1. Decision & Scope

ORCIA retires its custom v6 orchestrator playbook (`orchestrator.md`) and adopts Git-tracked **BMAD v7.2.0** (`core-tools` + `method`) — specifically `bmad-build` (interactive) and `bmad-build-auto` (unattended) — as the sole story orchestration engine.

All ORCIA-specific invariants, model tiering, retry limits, diff filtering, and closure automation are injected exclusively through two supported v7.2 mechanisms:

1. **Validated customization layers** under `_bmad/custom/`:
   - `_bmad/custom/config.toml` (central `[core]` + `[modules.*]`, setting `standalone = true` and Git-tracked `output_folder = "{project-root}/docs/implementation-artifacts/tickets"`)
   - `_bmad/custom/rules.toml` (cross-skill `[[rules]]` for `bmad-build`, `bmad-build-auto`, `bmad-code-review`, `bmad-review`, and universal read/runtime discipline)
   - Per-skill overrides `_bmad/custom/bmad-build.toml`, `_bmad/custom/bmad-build-auto.toml`, `_bmad/custom/bmad-code-review.toml`, and `_bmad/custom/bmad-review.toml`
   - All overrides must pass `.venv/bin/python _bmad/scripts/resolve_customization.py --check` and `.venv/bin/python _bmad/scripts/resolve_config.py --check`.
2. **Reusable deterministic module (`bmod-eng-guardrails`, `code = "eng-guardrails"`):** Packaged in Phase 3 via the native `bmod.toml` manifest contract to expose ORCIA's `0`-token deterministic gates (`agent_check.py`, `preflight_story_scope.py`, `scout_pack.py`, `generate_story_tlr.py`) without inflating always-on `AGENTS.md` (`<= 4,096 B`) or `C0` prose.

On-demand governance and stack rules remain in [`docs/agent-playbooks/GOVERNANCE-SSOT.md`](../../agent-playbooks/GOVERNANCE-SSOT.md), [`docs/agent-playbooks/layers/backend.md`](../../agent-playbooks/layers/backend.md), and [`docs/agent-playbooks/layers/frontend.md`](../../agent-playbooks/layers/frontend.md), loaded via `persistent_facts` (`file:...`) or plan `context:` only when relevant.

### Locked Decisions (Phase 1 & User Arbitration)

| ID | Decision | Architectural Consequence |
| :--- | :--- | :--- |
| **Q-01** | BMAD v7.2.0 (`core-tools` + `method`) is Git-tracked (`.agents/skills/`, `_bmad/`, `skills-lock.json`). | `init_worktree.sh` drops v6 `_bmad/*` and `.agents/bmad-custom` symlinks; worktrees use Git checkout + native `*.user.toml` fallback. |
| **Q-02** | `review_loop_iteration` is hardcoded at `5` in `step-04-review.md` prose (no TOML key). | Override via `rules.toml` `activation_steps_append` + `persistent_facts`: HALT & escalate when `review_loop_iteration > 2` (same root cause). |
| **Q-03** | Zero manual model switching; `.agents/agents/*.md` hot-discovery failed in Phase 1B. | Route explicitly via `invoke_subagent(..., Model="flash"|"pro")` inside `implementation_handoff`, `quick_lenses`, `thorough_lenses`, and `activation_steps_append`. |
| **Q-04** | Option A: Native `tickets.py` tree during execution + deterministic TLR at closure. | Living state lives in `tickets.toml` + `<leaf-stem>-plan.md`; `scripts/generate_story_tlr.py` generates the committed TLR at `0` LLM tokens. |
| **Q-05** | Option A: Defer `bmad-loop` and `bmad-tea` to a future pass. | Protect `~19.4k` `C0` (29 active skills) while stabilizing `bmad-build*` + `bmod-eng-guardrails`; preserve clean `[verify]` and `trace`/`evaluate` seams. |

---

## 2. End-to-End Story Pipeline (Phases 0–3)

Every story alternates strictly between **`0`-token deterministic Python scripts** and **model-tiered LLM turns** (`Parent Coordinator`, `Model="flash"` -> `gemini-4-hydrogen-tiered-high`, `Model="pro"` -> `gemini-4-hydrogen-tiered-xhigh`).

```mermaid
flowchart TD
    P0A["[0-token] preflight_story_scope.py (--max-files 15)"] --> P0B["[0-token] scout_pack.py -> .agent_check/scout_pack.md + Tier-1 check"]
    P0B --> S1["[Parent Coordinator] bmad-build Step 1: tickets.py find <ref>"]
    S1 --> S2A{"Residual call-graph ambiguity?"}
    S2A -- "Yes" --> SC["[LLM flash / TypeName=research <= 10 turns] Bounded Scout"]
    S2A -- "No" --> S2B["[Parent Coordinator] Step 2: write <leaf-stem>-plan.md + .agent_check/story_intent.md (<500 tok)"]
    SC --> S2B
    S2B --> R1{"risk == high or Tier-1?"}
    R1 -- "Yes" --> ARCH_PRE["[LLM pro / TypeName=research <= 20 turns] Pre-impl architecture check"]
    R1 -- "No" --> CP1["[Human Gate] Checkpoint 1: Approve plan (status: ready-for-dev)"]
    ARCH_PRE --> CP1
    CP1 --> S3["[LLM flash / TypeName=self <= 50 turns, <= 12 files/lot] Step 3 implementation_handoff"]
    S3 --> G1["[0-token] agent_check.py gate --profile post-worker -> .agent_check/gate_verdict.json"]
    G1 --> G1OK{"Gate passed?"}
    G1OK -- "No" --> FIX{"Parent counter: same_root_cause < 2 AND fixer_calls < 3?"}
    FIX -- "Yes" --> FX["[LLM flash / TypeName=self, stateless 1 attempt] Targeted repair"]
    FX --> G2["[0-token] agent_check.py gate --profile post-fixer"]
    G2 --> G1OK
    FIX -- "No (R-ROUTE-03)" --> ESC{"Blocker type?"}
    ESC -- "Design / contract ambiguity" --> PRO_DIAG["[LLM pro / TypeName=research] Docs-only diagnosis -> Parent writes docs/"]
    PRO_DIAG --> HALT["HALT -> Human / Planning Turn (3-point diagnostic)"]
    ESC -- "Code / runtime / env" --> HALT
    G1OK -- "Yes" --> DIFF["[0-token] Stage filtered {diff_file} (exclude generated/, lockfiles, dist/)"]
    DIFF --> S4["[LLM T-D3 Step 4] quick_lenses (flash) OR thorough_lenses (pro/flash)"]
    S4 --> TRI{"Loopback (bad_plan / intent_gap)?"}
    TRI -- "review_loop_iteration <= 2" --> S2B
    TRI -- "> 2 (Q-02 Cap)" --> HALT
    TRI -- "Clean / patched" --> G3["[0-token] agent_check.py gate --profile pre-merge + budget + site:check"]
    G3 --> G3OK{"Pre-merge passed?"}
    G3OK -- "No" --> HALT
    G3OK -- "Yes" --> CL1["[0-token on_complete] agent_token_report.py --format json"]
    CL1 --> CL2["[0-token on_complete] generate_story_tlr.py + generate_tlr_index.py + check_implementation_docs.py"]
    CL2 --> S5["[Parent Coordinator] Step 5: status=built + local commit (no push)"]
    S5 --> DONE["[Human / 0-token] tickets.py mark <dir> <ref> done"]
```

### Phase-Boundary Discipline & Lot Splitting

- **Coordinator Turn Cap (`R-ROUTE-06`):** Parent coordinator rotates at `> 45` turns (`Approve and stop` at Checkpoint 1 cleanly separates Phase 0/1 Planning from Phase 2/3 Execution).
- **Cross-Stack Lot Discipline:** When a story touches both Python (`apps/api`, `packages/orcia-*`) and TypeScript (`apps/web`, `packages/ui`) exceeding `12` files or `50` turns, Step 3 executes sequential backend lot -> `post-worker` gate -> frontend lot -> `post-worker` gate before Step 4 review.
- **Read-Only Intent Contract (`R-ROUTE-04`):** Parent writes `.agent_check/story_intent.md` (`< 500` tokens) before Step 3; `implementation_handoff` and fixer prompts treat both `.agent_check/story_intent.md` and `<frozen-after-approval>` as strictly read-only.

---

## 3. Exact v7.2 Hook & TOML Mapping Table

Every key below is verified directly against `.agents/skills/bmad-{build,build-auto,code-review,review}/customize.toml` and `_bmad/scripts/config_utils.py`. Keys absent from a target skill's shipped `customize.toml` are never placed in `rules.toml` or `<skill>.toml`.

### 3.1 Shipped Legal Keys Summary

| Target File | Legal Top-Level / Table Keys (Verified in v7.2.0) | Notes / Constraints |
| :--- | :--- | :--- |
| `_bmad/custom/config.toml` | `[core]` (`project_name`, `output_folder`, `active_initiative`, `standalone`, `models`, `capabilities`, `tooling`, `knowledge_sources`, `artifact_destinations`); `[modules.core-tools]`; `[modules.method]` | Team central config; never hand-edit `_bmad/config.toml`. |
| `_bmad/custom/rules.toml` | `[[rules]]` (`id`, `match`, `surface`, `[rules.workflow]` with universal keys `activation_steps_prepend`, `activation_steps_append`, `persistent_facts`, `on_complete`) | Only declare keys present in *every* matched skill's `customize.toml` to keep `resolve_customization.py --check` warning-free. |
| `_bmad/custom/bmad-build.toml` | `[workflow]` (`activation_steps_prepend`, `activation_steps_append`, `persistent_facts`, `route`, `route_selection`, `on_complete`, `open_plan`, `implementation_handoff`, `review`, `[[workflow.quick_lenses]]`, `[[workflow.thorough_lenses]]`) | Lens tables keyed by `id` (`id`, `name`, optional `when`, `instruction`). |
| `_bmad/custom/bmad-build-auto.toml` | Identical to `bmad-build.toml` **except NO `open_plan` key** | Unattended build exits `HALT` with `status: blocked` on loop breach. |
| `_bmad/custom/bmad-code-review.toml` | `[workflow]` (`activation_steps_prepend`, `activation_steps_append`, `persistent_facts`, `on_complete`, `review`, `interactive`, `fixes`, `handoff_format`, `handoff_delivery`, `[[workflow.quick_lenses]]`, `[[workflow.thorough_lenses]]`) | Standalone review & epic batch (`1..N-1` + final diff) entrypoint. |
| `_bmad/custom/bmad-review.toml` | `[workflow]` (`activation_steps_prepend`, `activation_steps_append`, `persistent_facts`, `review_guidance`, `on_complete`, `output_format`, `report_path`, `output_preferences`, `reader_type`, `style_guide`, `[[workflow.lenses]]`) | Lens tables keyed by **`code`** (`code`, `name`, `applies_to`, `when`, optional `after`, `instruction`). |

### 3.2 Governance & Optimization Mapping

| Retained Rule / Optimization | Exact v7.2 Target File | Legal TOML Key / Hook | Exact Enforcement Behavior |
| :--- | :--- | :--- | :--- |
| **`R-ROUTE-01` / `R-ROUTE-06`** (Coordinator delegates code & debug loops; `<= 45` turns) | `_bmad/custom/bmad-build*.toml` + `_bmad/custom/rules.toml` | `workflow.route = "full"` + `rules.workflow.persistent_facts` | Forces Step 3 subagent delegation (`implementation_handoff`) for code changes and caps coordinator turn budget at `45` turns before rotation. |
| **`R-ROUTE-02`** (Pre-scout 0-tok; `flash` scout `<= 10` turns; `flash` coder `<= 12` files / `<= 50` turns) | `_bmad/custom/bmad-build*.toml` | `workflow.activation_steps_append` + `workflow.implementation_handoff` | Runs `preflight_story_scope.py` + `scout_pack.py` before LLM scout; dispatches `Model="flash"` with explicit lot cap (`<= 12` files, `<= 50` turns). |
| **`R-ROUTE-03`** (Escalation split: design -> `pro` docs-only; runtime -> human HALT) | `_bmad/custom/rules.toml` | `rules.workflow.persistent_facts` + `rules.workflow.activation_steps_append` | Routes spec/contract ambiguity to `TypeName="research", Model="pro"` (or docs-only diagnosis) and runtime/env blockers to HALT with 3-point diagnostic. |
| **`R-ROUTE-04` / `R-ROUTE-05`** (Read-only intent; stateless fixer; `max_consecutive_failures=2`, `max_fixer_calls=3`) | `_bmad/custom/rules.toml` | `rules.workflow.persistent_facts` + `rules.workflow.activation_steps_append` | Parent tracks retry counters deterministically; dispatches sequential stateless `Model="flash"` fixer (`1` attempt/call) from failure digest only. |
| **`R-ROUTE-07` / `R-ROUTE-08`** (Zero-trust gate; no LLM verifier; `post-worker` / `post-fixer` / `pre-merge`) | `_bmad/custom/bmad-build*.toml` | `workflow.activation_steps_append` + `workflow.on_complete` | Replaces Step 3's raw verification prose with `agent_check.py gate --profile post-worker` and runs `pre-merge` before closure. |
| **`R-READ-01..04`** (`<= 150` L reads, never full-read generated/lockfiles, `tests/README.md` first) | `AGENTS.md` + `_bmad/custom/rules.toml` | `rules.workflow.persistent_facts` (`match = "*"`) | Preserves core `AGENTS.md` rules (`<= 4,096 B`) and reinforces read discipline across every BMAD skill & child subagent. |
| **`Q-02` Loop Cap** (`review_loop_iteration <= 2`, overriding hardcoded `5`) | `_bmad/custom/rules.toml` | `rules.workflow.activation_steps_append` + `persistent_facts` (`match = ["bmad-build", "bmad-build-auto"]`) | Overrides `step-04-review.md:84` / `bmad-build-auto/step-04-review.md:107`: if `review_loop_iteration > 2` (same root cause), HALT & escalate immediately. |
| **`T-D3` Review Cadence** (`quick` baseline; Tier-1/security/arch/final -> `thorough`) | `_bmad/custom/bmad-build*.toml` | `workflow.review = "quick"` + `activation_steps_append` + `[[workflow.quick_lenses]]` + `[[workflow.thorough_lenses]]` | Avoids `review = "auto"` (which forces `thorough` whenever `route == "full"`). Upgrades to `thorough` via `--set workflow.review=thorough` on T-D3 triggers. |
| **Filtered `{diff_file}`** (Exclude `generated/`, `openapi.json`, lockfiles, `dist/`) | `_bmad/custom/rules.toml` | `rules.workflow.activation_steps_append` (`match = ["bmad-build", "bmad-build-auto", "bmad-code-review", "bmad-review"]`) | Stages `{diff_file}` using `git diff <baseline> -- . ':(exclude)packages/api-client/src/generated' ':(exclude)packages/api-client/openapi.json' ':(exclude)pnpm-lock.yaml' ':(exclude)uv.lock' ':(exclude)apps/web/dist'`. |
| **`DEBUG_PRINT_LIMIT=1000` & Wait Discipline** (`WaitMsBeforeAsync` / `NotificationTimeoutSeconds`) | `_bmad/custom/rules.toml` | `rules.workflow.persistent_facts` (`match = "*"`) | Sets `DEBUG_PRINT_LIMIT=1000` on Vitest runs; uses `agent_check.py` `timeout -k 10s`; sets `run_command` `WaitMsBeforeAsync=10000` (harness max) + `NotificationTimeoutSeconds>=120` (or `>=60000` ms on harnesses supporting >= 60s wait) with zero `manage_task` polling. |
| **0-Token TLR Closure** (`generate_story_tlr.py` + `agent_token_report.py` + `site:sync`) | `_bmad/custom/bmad-build*.toml` | `workflow.on_complete` | Runs `pre-merge` gate, captures token JSON, executes `generate_story_tlr.py`, updates index (`pnpm site:sync && pnpm site:check` when triggered), and verifies `check_implementation_docs.py`. |

### 3.3 Design Reference Skeletons (Not Applied Until Phase 3)

#### Reference `_bmad/custom/rules.toml`

```toml
# DESIGN REFERENCE ONLY — applied in Phase 3 after review.

[[rules]]
id = "orcia-global-discipline"
match = "*"
surface = "workflow"

[rules.workflow]
persistent_facts = [
  "file:{project-root}/docs/agent-playbooks/GOVERNANCE-SSOT.md",
  "Use .venv/bin/* for all Python tools (R-CORE-01); never invoke rg or chain commands with && (R-CORE-12).",
  "Set DEBUG_PRINT_LIMIT=1000 on Vitest/RTL commands. Never poll manage_task in a loop; use run_command WaitMsBeforeAsync=10000 with NotificationTimeoutSeconds>=120 (or >=60000 ms where supported).",
  "R-ROUTE-03 Escalation: design/contract/spec ambiguity routes to Model=\"pro\" docs-only diagnosis (zero code edits, zero run_command); code/runtime/env blockers HALT to human/parent with 3-point diagnostic.",
]

[[rules]]
id = "orcia-filtered-diff-and-loop-cap"
match = ["bmad-build", "bmad-build-auto", "bmad-code-review", "bmad-review"]
surface = "workflow"

[rules.workflow]
persistent_facts = [
  "Q-02 Loop Cap: Override step-04-review.md's limit of 5. If review_loop_iteration exceeds 2 consecutive passes on the same root cause, HALT and escalate immediately.",
  "Deterministic Retry Cap: Parent tracks max_consecutive_failures=2 (same root cause) and max_fixer_calls_per_story=3 across post-worker/post-fixer gates.",
]
activation_steps_append = [
  "When staging {diff_file} for review, exclude generated and lockfile noise via pathspecs: `:(exclude)packages/api-client/src/generated` `:(exclude)packages/api-client/openapi.json` `:(exclude)pnpm-lock.yaml` `:(exclude)uv.lock` `:(exclude)apps/web/dist`.",
  "Enforce Q-02: treat review_loop_iteration > 2 (same root cause) as an immediate HALT condition overriding step-04-review.md's default ceiling of 5.",
]
```

#### Reference `_bmad/custom/bmad-build.toml` (Design Delta for `bmad-build-auto.toml`, `bmad-code-review.toml`, `bmad-review.toml`)

```toml
# DESIGN REFERENCE ONLY — applied in Phase 3 after review.
# bmad-build-auto.toml mirrors this file WITHOUT `open_plan`.

[workflow]
route = "full"
review = "quick"
open_plan = ""

activation_steps_append = [
  "Phase 0 Preflight (0 tokens): Run `.venv/bin/python scripts/preflight_story_scope.py --story <story_or_plan> --max-files 15` and `.venv/bin/python scripts/scout_pack.py` before any LLM scout. Only launch a bounded TypeName=\"research\", Model=\"flash\" scout (<=10 turns) if call-graph ambiguity remains.",
  "Phase 0 Intent Lock: Write `.agent_check/story_intent.md` (<500 tokens, read-only for workers). Ensure `<leaf-stem>-plan.md` includes `### AD-17 Test Delta` inside `## Verification`.",
  "T-D3 Upgrade Rule: Upgrade `review` from `quick` to `thorough` if plan `risk == \"high\"`, `scout_pack.py` flags any `TIER1_DOMAIN_SPECS` module, the diff touches security/spine boundaries or `Consolidate/Delete`, or this is the final story of an epic.",
  "Step 3 Gate Hook: Immediately after `implementation_handoff` returns, run `.venv/bin/python scripts/agent_check.py gate --profile post-worker` (0 tokens). Repair failures sequentially with stateless `TypeName=\"self\", Model=\"flash\"` (1 attempt/call) + `--profile post-fixer` within max_consecutive_failures=2 / max_fixer_calls_per_story=3.",
]

implementation_handoff = """
Launch `invoke_subagent` with `TypeName="self"` and `Model="flash"` (zero prior conversation context), with this prompt:

> Read `{plan_file}` and `.agent_check/story_intent.md` (strictly read-only). Load every file in frontmatter `context:` plus the relevant layer playbook (`docs/agent-playbooks/layers/backend.md` or `frontend.md`).
>
> Stay strictly within your assigned lot (`<= 12` files, `<= 50` turns) and the scoped `### AD-17 Test Delta`. Do not invoke `bmad-build*` or `bmad-agent-dev`. Use `.venv/bin/python scripts/agent_check.py impact --files ...` for targeted checks.
>
> Return modified paths, exact commands run, and any incomplete items. Never claim PASS if a check failed.
"""

on_complete = """
Run `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` (and `budget` / `pnpm site:sync && pnpm site:check` when spine/capabilities/routes changed). Capture `.venv/bin/python scripts/agent_token_report.py --format json`, generate the committed TLR via `.venv/bin/python scripts/generate_story_tlr.py --plan "{plan_file}" --gate-verdict .agent_check/gate_verdict.json`, and run `.venv/bin/python scripts/check_implementation_docs.py`. Remind the human to finalize with `tickets.py mark <dir> <ref> done`.
"""

[[workflow.quick_lenses]]
id = "quick"
name = "ORCIA Quick Review (flash)"
instruction = """
Launch `invoke_subagent` with `TypeName="research"` and `Model="flash"`:

Read `{plan_file}`, `AGENTS.md`, touched layer playbooks (`docs/agent-playbooks/layers/{backend,frontend}.md`), and the filtered unified diff at `{diff_file}`.
Report unmet ACs/invariants, broken ORCIA rules (`R-CORE-*`), and concrete bugs (location, bad outcome, code evidence). Inspection only; return Markdown findings list only.
"""

[[workflow.thorough_lenses]]
id = "blind-hunter"
name = "Blind Hunter"
instruction = "" # DISABLED per Phase 2 ADR §5 (artificial floor N = min(floor(sqrt(kB)+1), 10) manufactures noise)

[[workflow.thorough_lenses]]
id = "arch-orcia"
name = "ORCIA Architecture & Security Review (pro)"
instruction = """
Launch `invoke_subagent` with `TypeName="research"` and `Model="pro"`:

Read `{plan_file}`, `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` (relevant ADs), and `{diff_file}`.
Audit hexagonal DAG (`orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/orcia_worker`), tenant/RBAC guards, SSRF/LLM safety, SQL/migration reversibility, and `Consolidate/Delete` safety. Inspection only; return findings only.
"""

[[workflow.thorough_lenses]]
id = "edge-case-hunter"
name = "Edge Case Hunter (pro)"
instruction = """
Launch `invoke_subagent` with `TypeName="research"` and `Model="pro"`:

Read `{skill-root}/review-prompts/edge-case-hunter.md`, leave `{claims_file}` unread until instructed, and inspect `{diff_file}`. Inspection only; return Markdown findings only.
"""

[[workflow.thorough_lenses]]
id = "verification-gap"
name = "Verification Gap Reviewer (flash)"
instruction = """
Launch `invoke_subagent` with `TypeName="research"` and `Model="flash"`:

Read `{skill-root}/review-prompts/verification-gap.md`, inspect `{verbatim_intent}` and `{diff_file}`. Focus on semantic AC-to-test and Alembic SQL-catalog gaps (do not duplicate deterministic `lint_tests.py` checks). Inspection only.
"""

[[workflow.thorough_lenses]]
id = "intent-alignment"
name = "Intent Alignment Auditor"
instruction = "" # DISABLED in per-story bmad-build; enabled in bmad-code-review.toml for epic-level batch & PR reviews
```

**Delta for companion custom files (Phase 3):**
- `_bmad/custom/bmad-build-auto.toml`: identical to `bmad-build.toml` except omit `open_plan` and change `on_complete` HALT/finalization message to unattended status summary (no human interactive prompt).
- `_bmad/custom/bmad-code-review.toml`: sets `interactive = false`, `fixes = "handoff"`, `review = "thorough"`, disables `blind-hunter` (`instruction = ""`), adds `arch-orcia` (`Model="pro"`), keeps `edge-case-hunter` (`Model="pro"`), `verification-gap` (`Model="flash"`), and retains `intent-alignment` (`Model="flash"`, `TypeName="research"`) for epic batch (`1..N-1` + final diff) and PR audits.
- `_bmad/custom/bmad-review.toml`: disables `adversarial` quota (`[[workflow.lenses]]` with `code = "adversarial"`, `instruction = ""`) and tunes `edge-case-hunter` (`Model="pro"`) and `verification-gap` (`Model="flash"`) via `TypeName="research"`.

---

## 4. Automatic `flash`/`pro` Routing & Role Isolation Strategy (Q-03)

Phase 1B empirically proved Antigravity's `invoke_subagent` routing (`a93a1e22-710e-436b-97dc-61c4edd73eae`):

| Subagent Call | Resolved Model | Observed Turn-1 Input | Capability Sandbox |
| :--- | :--- | ---: | :--- |
| `invoke_subagent(TypeName="self", Model="flash")` | `gemini-4-hydrogen-tiered-high` | `19,412` | Full workspace edit + `run_command` |
| `invoke_subagent(TypeName="self", Model="pro")` | `gemini-4-hydrogen-tiered-xhigh` | `19,412` | Full workspace edit + `run_command` |
| `invoke_subagent(TypeName="self")` (`Model` omitted) | `gemini-4-hydrogen-high` (exec model) | `19,402` | Inherits execution model, NOT `gemini-4-neon-high` |
| `invoke_subagent(TypeName="probe-flash")` (`.agents/agents/*.md`) | *Rejected mid-session* | — | Not hot-discovered; do NOT depend on `.agents/agents/*.md` |

### Intentional Override of `step-04-review.md:11`

Shipped `step-04-review.md:11` states *"All review subagents must run at the same model capability as the current session"*. ORCIA intentionally supersedes this prose rule via `workflow.implementation_handoff` and `[[workflow.*_lenses]].instruction` — the mechanism explicitly sanctioned in `bmad-build/customize.toml:80-83, 108-110`.

### Role Isolation Enforcement

| Role | `TypeName` | `Model` | Write / Shell Boundary | Verification |
| :--- | :--- | :--- | :--- | :--- |
| **Scout** (`<= 10` turns) | `"research"` | `"flash"` | **Platform-enforced read-only** (no write, no `run_command`, no network) | Sandbox-guaranteed |
| **Quick & Thorough Reviewers** | `"research"` | `"flash"` / `"pro"` | **Platform-enforced read-only**; returns findings text only | Sandbox-guaranteed |
| **Implementer (`step-03`)** (`<= 50` turns, `<= 12` files) | `"self"` | `"flash"` | Edits assigned lot + scoped `AD-17` tests; `.agent_check/story_intent.md` read-only | `post-worker` gate (`gate_runner.py`) |
| **Fixer (stateless, `1` attempt/call)** | `"self"` | `"flash"` | Edits only failing files from digest; zero retry counting | `post-fixer` gate (`gate_runner.py`) |
| **Architect Escalation (Diagnosis)** | `"research"` (preferred) or `"self"` if file write under `docs/` is strictly needed | `"pro"` | Prefer `"research"` returning Markdown to Parent; if `"self"`, prompt-fenced to `docs/` only (zero `run_command`) | Parent checks `git diff --name-only -- apps/ packages/ tests/ scripts/` is empty (fail-closed) |

---

## 5. `T-D3` Review Cadence & Parallel Wait Overhead Mitigation

### 5.1 Why `review = "quick"` Is the Baseline (Avoiding `review = "auto"` Trap)

In `.agents/skills/bmad-build/step-04-review.md:2-6`, `workflow.review == "auto"` resolves unconditionally to `"thorough"` whenever `route == "full"`. Because ORCIA sets `route = "full"` (`R-ROUTE-01`), setting `review = "auto"` would force expensive multi-lens `thorough` reviews on every trivial story. ORCIA therefore sets **`review = "quick"`** as the baseline and upgrades to **`thorough`** strictly on `T-D3` triggers:

1. `tickets.toml` or plan frontmatter `risk == "high"` (Tier-1: Auth/IAM, LLM safety, destructive ops/isolation, core pack closure/export).
2. `scout_pack.py` flags any touched file matching `TIER1_DOMAIN_SPECS`.
3. Story alters security boundaries, `ARCHITECTURE-SPINE.md` / hexagonal DAG (`lint-imports`), or performs `Consolidate/Delete` test consolidation.
4. Final story of an epic (`done_checkpoint = true` or last open entry), triggering epic-level batch review (`bmad-code-review` across stories `1..N-1` + final diff).

### 5.2 Mitigating the `33.5%` Parallel `no_tool_turn` Overhead

Phase 1B recorded **`155,085` tokens (`33.5%` of `462,546` total billed input; `6/19` turns)** in `no_tool_turn` overhead across parallel child dispatches, where every spawned subagent also pays a `~19.4k` `C0` entry cost.

- **Standard stories (`quick`):** Dispatch **1 single lens** (`quick`, `Model="flash"`, `TypeName="research"`) over the filtered `{diff_file}`. Zero parallel wait barrier; single `~19.4k` `C0` entry.
- **Tier-1 / Epic-Final stories (`thorough`):** Run **3 focused lenses** (`arch-orcia` [`pro`], `edge-case-hunter` [`pro`], `verification-gap` [`flash`]) rather than 4–5 lenses, saving one full `~19.4k` child cold start + triage pass per Tier-1 story.

### 5.3 Explicit Verdicts on `blind-hunter` & `intent-alignment`

- **`blind-hunter` -> DISABLED (`instruction = ""`)** across `bmad-build.toml`, `bmad-build-auto.toml`, and `bmad-code-review.toml` (and `adversarial` disabled in `bmad-review.toml`).
  - *Justification:* `blind-hunter` enforces an artificial finding quota $N = \min(\lfloor\sqrt{\text{kB}} + 1\rfloor, 10)$ and forbids returning an empty list. On clean, gate-verified diffs this manufactures low-value speculation, inflates parent triage tokens, and risks triggering unnecessary `bad_plan` loopbacks under a `Q-02` ceiling of `2`.
- **`intent-alignment` -> DISABLED per-story in `bmad-build*`; RETAINED in `bmad-code-review.toml`:**
  - *Justification:* During single-story `bmad-build`, `verification-gap` + `arch-orcia` + Step 3's Matrix Test Audit already verify `<frozen-after-approval>` intent alignment. Retaining `intent-alignment` (`Model="flash"`, `TypeName="research"`) in `bmad-code-review.toml` preserves descriptive intent-drift detection for epic-level batch and multi-surface PR reviews without taxing individual stories.

---

## 6. `C0` & KV-Cache Strategy Notes for Phase 4

Phase 1B established two structural token costs that Phase 4 will optimize and benchmark:

1. **Child `C0` Inheritance (`~19.4k` tokens):** Every child subagent Turn 1 paid `19,402`–`19,412` fresh input tokens (`0` cached) because Antigravity injects all **29 active skills** (`26` BMAD v7.2 + `3` GitNexus; `8,985 B` frontmatter descriptions) into every subagent context.
   - *Phase 4 Option A (Skill Pruning vs `bmad-method status`):* Measure `C0` reduction from archiving/uninstalling rarely used ideation/editorial skills (`bmad-brainstorming`, `bmad-forge-idea`, `bmad-party-mode`, `bmad-shard-pro`, `bmad-ingest`) versus keeping `npx bmad-method status` green (`24` skills expected by installed `core-tools` + `method` manifests).
   - *Phase 4 Option B (GitNexus MCP ROI — **Q-07**):* Benchmark `C0` impact of the 3 `.agent/skills/gitnexus-*` skills (`593 B` descriptions) + 17 lazy `gitnexus` MCP tool schemas against CLI-only `scout_pack.py` invocation.
2. **`Plan -> Execute` Cold Start (`0%` cache hit):** Switching from `gemini-4-neon-high` (planning) to `gemini-4-hydrogen-high` (execution) on Root Turn 3 incurred `26,349` fresh input tokens (`0` cached).
   - *Phase 4 Action (**Q-08**):* Enforce Phase-boundary rotation via Checkpoint 1 **Approve and stop** and verify the `<= 45` coordinator turn ceiling so long stories never carry stale multi-phase prefixes across model/phase switches; rely strictly on disk handoffs (`<leaf-stem>-plan.md`, `.agent_check/scout_pack.md`, `.agent_check/story_intent.md`, `.agent_check/gate_verdict.json`) and deterministic `generate_story_tlr.py` closure.

# **Consolidated Reference Document: ORCIA Hybrid Agentic Strategy**

> ### Executive Overview ("In One Minute")
>
> ORCIA's hybrid agentic strategy rests on one core thesis: **keep probabilistic LLMs focused on high-judgment engineering (product reasoning, planning, code authoring, and semantic review), while zero-token deterministic Python scripts prove every verifiable invariant** (scope, AST impact, test gates, coverage, budgets, and reports), driven by declarative TOML and Markdown contracts layered cleanly over upstream **BMAD v7.2**.
>
> | If Your Goal Is... | Start Here |
> | :--- | :--- |
> | **Onboarding / Understanding the philosophy** | [Quick Glossary](#quick-glossary-of-codes--terms) → Part I §§1–3 |
> | **Following a story from spec to closure** | Part I §§4–6 |
> | **Auditing quality gates, costs, or worktree tooling** | Part I §§5, 7, 8 |
> | **Adopting `bmod-eng-guardrails` in another repository** | Part I §1 → Part II §§1–6 |

---

## **Table of Contents**

* **Executive Overview & Reading Guide**
* **Quick Glossary of Codes & Terms**
* **Part I — Hybrid Agentic Strategy (ORCIA Reference Implementation)**
  * 1. Guiding Principles and Hybrid Architecture
    * 1.1 Strict Separation Between Deterministic Orchestration and LLM Execution
    * 1.2 Mapping of Hybrid Platform Layers
    * 1.3 Call-Flow Diagram and Dependency Graph (BMAD vs. ORCIA / Deterministic vs. Non-Deterministic)
  * 2. BMAD v7.2 Governance, Fractal Altitudes, and ORCIA Precedence
    * 2.1 Fractal *Intent-Spec* Tree and Blast-Radius Coupling
    * 2.2 Configuration Layer Hierarchy and TOML Merge Rules
    * 2.3 ORCIA Precedence Clauses Over the Upstream BMAD Foundation
  * 3. Multi-Model Routing, Operational Caps, and KV-Cache Strategy (Q-08)
    * 3.1 Role Matrix, Model Tiers, and Turn Caps
    * 3.2 Context and Read-Economy Discipline
    * 3.3 Session Rotation at Phase Boundaries (Q-08)
  * 4. End-to-End Story Lifecycle
    * 4.1 Phase 0: Preflight, AST Scout, and Intent Locking
    * 4.2 Planning, Checkpoint 1, and Implementation Delegation
    * 4.3 Post-Worker Gates, Sequential Repair, and Review
    * 4.4 `on_complete` Closure Sequence (11-step `close-story` pipeline + Local Step 9)
  * 5. Review Cadence (T-D3), Filtered Staging, and AD-17 Quality Requirements
    * 5.1 T-D3 Review Cadence and Lens Matrix
    * 5.2 Workspace-Local Filtered Staging (`stage-diff`)
    * 5.3 AD-17 Targets, Tier-1 Coverage, and Ratchets
  * 6. Loop Control, Escalation (R-ROUTE-03), and Documentation Hygiene
    * 6.1 Artifact Ownership and Attempt Caps
    * 6.2 Escalation Matrix (R-ROUTE-03)
    * 6.3 Retry, Loop, and Escalation State Machine (`post-worker`, `bmad-fixer-worker`, Q-02, R-ROUTE-03)
    * 6.4 Attention Budgets and Anti-Drift Guardrails
  * 7. Deterministic Tooling Chain (`agent_check.py`) and Cost Telemetry
    * 7.1 Bounded Execution, SHA-256 Receipts, and Bounce Rule
    * 7.2 Static AST Impact Selection and Fail-Closed Playwright Sharding
    * 7.3 Weighted Cost Model and Transcript Auditing (`agent_token_report.py`)
  * 8. Git Topology, Worktrees, and Tooling Isolation
* **Part II — Multi-Project Guide for `bmod-eng-guardrails`**
  * 1. Current Architecture and Exact Scope of `bmod-eng-guardrails`
  * 2. CLI Contract and Configuration Resolution
    * 2.1 The 11 Subcommands of `eng_guardrails_cli.py`
    * 2.2 Configuration Resolution Chain (`guardrails_config.py`)
  * 3. Parameter Catalog and Stack Adaptation
    * 3.1 Full Parameter Reference
    * 3.2 Recommended Target Profiles by Stack (`_bmad/custom/eng-guardrails.toml`)
  * 4. Deployment Guide in a New Project
    * 4.1 Installation in a Single Repository (*Monorepo*)
    * 4.2 Multi-Repository (*Polyrepo*) Topologies and Worktrees
  * 5. Current Portability Limits and Decoupling Roadmap
  * 6. Multi-Project Adoption Checklist

---

## **Quick Glossary of Codes & Terms**

| Code / Term | Meaning in This Strategy |
| :--- | :--- |
| **`BMAD v7.2`** | Upstream methodology and skills foundation (`bmod-core-tools` + `bmod-method`) providing workflows, personas, and TOML customization merging. |
| **`bmod-eng-guardrails`** | Bridge module (`.agents/skills/bmod-eng-guardrails/`) connecting BMAD hooks to local deterministic scripts via `eng_guardrails_cli.py`. |
| **`[LLM]` / `[DET]` / `[CFG]` / `[ART]`** | Component tags: probabilistic LLM (`[LLM]`), 0-token deterministic script (`[DET]`), declarative config (`[CFG]`), and disk artifact (`[ART]`). |
| **`AD-17`** | ORCIA's 5-layer quality & test governance baseline (`diff-cover >= 80%`, Tier-1 branch coverage, mutation testing, unit budgets, anti-padding). |
| **`Tier-1` (`TIER1_DOMAIN_SPECS`)** | High-risk security, isolation, core RAG/worker, and LLM-safety modules requiring `>= 80.0%` branch coverage and `>= 75%` mutation score. |
| **`Q-02`** | Strict review loop cap (`review_loop_iteration <= 2`), overriding upstream BMAD's 5-iteration allowance. |
| **`Q-07`** | 0-token local code-intelligence discipline (`scout_pack.py`, `agent_check.py impact`, `agent_search.py`) replacing raw grep/MCP queries. |
| **`Q-08`** | KV-Cache session rotation rule: stop cleanly at Checkpoint 1 (`"Approve and stop"`) and phase/wave boundaries to avoid 0% cache resets. |
| **`T-D3`** | Adaptive review cadence: `quick` (`flash`) by default, escalating to `thorough` (+ `arch-orcia` on `pro`) for high-risk, Tier-1, or final epic stories. |
| **`R-ROUTE-03`** | Escalation split: design/contract ambiguity routes to `bmad-architect-worker` (`pro`, docs-only); runtime/code blocks trigger a 3-point operator HALT. |
| **`R-READ-02`** | Read-economy rule barring full reads of generated code, lockfiles, OpenAPI specs, and oversized reference documents. |
| **`TLR`** | *Tech Lead Report*: the sole committed story report, generated deterministically at 0 tokens by `generate_story_tlr.py`. |
| **`SSOT`** | *Single Source of Truth* (e.g., `GOVERNANCE-SSOT.md` for policy, `guardrails_config.py` for resolved guardrail thresholds). |
| **`EARS`** | Structured requirement syntax (`WHEN` / `IF` / `THEN` / `SHALL`) used in epics and stories for unambiguous verification. |
| **`Split-brain` (`step_index_inversions`)** | Non-monotonic `step_index` transitions in agent transcripts caused by concurrent/raced turns that inflate weighted token cost. |
| **`xhigh` (`deep` `3.0×`)** | Effort-tiered model suffix promoted dynamically to the `deep` cost tier (`3.0×`) by `model_catalog.py` without modifying upstream catalogs. |

---

# **Part I — Consolidated Reference Document: Hybrid Agentic Strategy**

## **1. Guiding Principles and Hybrid Architecture**

> ### Section Brief
>
> - **The Problem:** Purely LLM-driven engineering workflows fail in three recurring ways: (1) *unreliable self-verification* — agents confidently report passing tests or green coverage without proof (as seen with legacy v6 LLM verifiers); (2) *token and latency waste* — burning expensive reasoning turns on mechanical searches, counts, or report formatting; and (3) *upgrade fragility* — editing upstream methodology prompts directly causes merge conflicts and drift.
> - **Chosen Response:** A **two-axis hybrid architecture** that separates **who decides** from **who proves**, and **generic methodology** from **local enforcement**:
>   1. **Probabilistic LLMs (`[LLM]`)** own only high-judgment work (product reasoning, planning, code authoring, semantic edge-case review).
>   2. **Zero-token Python guardrails (`[DET]`)** enforce every provable check (`agent_check.py gate`, AST impact, coverage, budgets, TLR generation, telemetry) via declarative contracts (`[CFG]`).
>   3. **Clean layering** keeps upstream **BMAD v7.2** intact, layers **ORCIA** overrides under `_bmad/custom/*.toml`, and bridges them through **`bmod-eng-guardrails`**.
> - **Key Benefits:**
>   - **Zero-trust reliability:** Machine verdicts (`.agent_check/gate_verdict.json`) verify worker claims independently and explicitly record contradictions (`worker_claim_contradicted`).
>   - **0-token mechanical execution:** Verification, diff filtering, and artifact generation consume zero LLM context.
>   - **Conflict-free maintainability & portability:** Upstream BMAD updates stay painless while the guardrail contract remains reusable across repositories via `bmod-eng-guardrails`.

*How to read this section:* **§1.1** introduces the deterministic-vs-LLM separation with a concrete example; **§1.2** maps the 5 architectural layers; **§1.3** visualizes the end-to-end call flow and cross-couplings.

### **1.1 Strict Separation Between Deterministic Orchestration and LLM Execution**

ORCIA's hybrid agentic strategy rests on a systems-engineering principle: **never delegate to an LLM a verification, count, filter, or state check that deterministic code can prove at 0 tokens**. Probabilistic agents retain responsibility for product reasoning, design, code authoring, and semantic edge-case analysis; all compliance, coverage, wall-clock budget, AST impact, and traceability checks rely on local Python scripts executed in *zero-trust* mode.

This separation is concretized by replacing the legacy v6 LLM verifier (`verifier.md`) with the deterministic gate `scripts/agent_check.py gate`, which emits a machine verdict (`.agent_check/gate_verdict.json`) independent of worker claims and explicitly records any contradiction (`worker_claim_contradicted`).

> **Concrete Example:** Suppose `bmad-dev-worker` finishes implementing a change and reports *"all unit tests pass and diff coverage is green."* The Parent Orchestrator never accepts that claim at face value: it immediately executes `scripts/agent_check.py gate --profile post-worker` at 0 tokens. If `diff-cover` is actually below `80%` or a lint rule fails, the script writes `worker_claim_contradicted: true` into `.agent_check/gate_verdict.json` and triggers the bounded repair loop instead of letting defective code reach review.

### **1.2 Mapping of Hybrid Platform Layers**

| Layer | Role in the Strategy | Reference Implementation |
| :---- | :---- | :---- |
| **Methodological Foundation (`bmod-core-tools` + `bmod-method` v7.2.0)** | Documentation facilitation, specialized personas (Mary, John, Sally, Winston, Sofia, Amelia), fractal ticket tree, and build/review workflows. | `.agents/skills/bmad*`, `_bmad/scripts/`, `_bmad/method/scripts/` |
| **SSOT Governance & Playbooks** | Single source of truth for AD-17 thresholds, model routing, backend/frontend layer rules, and attention budgets. | `AGENTS.md`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`, `layers/backend.md`, `layers/frontend.md` |
| **BMAD v7.2 Customization** | Cross-skill injection of invariants, ORCIA precedence rules, review lenses, and the `on_complete` closure sequence. | `_bmad/custom/config.toml`, `rules.toml`, `bmad-build.toml`, `bmad-build-auto.toml`, `bmad-code-review.toml`, `bmad-review.toml` |
| **`bmod-eng-guardrails` Adapter (v7.2.0)** | Unified CLI entry point and configurable threshold loader decoupling BMAD hooks from local scripts. | `.agents/skills/bmod-eng-guardrails/`, `_bmad/custom/eng-guardrails.toml`, `scripts/agent_check_lib/guardrails_config.py` |
| **Zero-Token Guardrail Engine** | Preflight, AST scout, test/rule/governance/spine linting, `diff-cover` + Tier-1 coverage, `--no-cov` budgets, E2E sharding, TLR, and telemetry. | `scripts/agent_check.py`, `scripts/agent_check_lib/*`, `scripts/lint_*.py`, `scripts/generate_story_tlr.py`, `scripts/agent_token_report.py` |

### **1.3 Call-Flow Diagram and Dependency Graph (BMAD vs. ORCIA / Deterministic vs. Non-Deterministic)**

This diagram models actual call flows and file dependencies across two orthogonal axes: component origin (**BMAD** upstream v7.2 foundation vs. **ORCIA** local specialization) and execution nature (**Deterministic `[DET]`** at 0 tokens vs. **Non-Deterministic `[LLM]`** probabilistic, parameterized by **`[CFG]`** contracts).

#### **Legend of Quadrants and Link Types**

| Code | Origin | Nature | Role and Representative Files |
| :---- | :---- | :---- | :---- |
| **`[BMAD \| LLM]`** | BMAD v7.2 | Non-deterministic | Foundation workflows and agents (`.agents/skills/bmad-build`, `bmad-build-auto`, `bmad-code-review`, `bmad-dev-worker`, `bmad-fixer-worker`, `bmad-scout`, `bmad-architect-worker`, `flash` lenses). |
| **`[ORCIA \| LLM]`** | ORCIA | Non-deterministic | Specialized architecture lens injected via customization (`arch-orcia`, the sole `pro` lens). |
| **`[BMAD \| DET]`** | BMAD v7.2 | Deterministic (0 tokens) | Upstream TOML merge, worktree resolution, and ticket-management scripts (`_bmad/scripts/resolve_config.py`, `resolve_customization.py`, `config_utils.py`, `_bmad/method/scripts/tickets.py`). |
| **`[BMAD↔ORCIA \| DET]`** | Bridge | Deterministic (0 tokens) | CLI adapter for the `bmod-eng-guardrails` module (`_bmad/eng-guardrails/scripts/eng_guardrails_cli.py`) relaying the 11 subcommands to `scripts/*.py`. |
| **`[ORCIA \| DET]`** | ORCIA | Deterministic (0 tokens) | Local engine for guardrails, AST, coverage, budgets, TLR, and telemetry (`scripts/agent_check.py`, `scripts/agent_check_lib/*`, `preflight_story_scope.py`, `scout_pack.py`, `lint_*.py`, `agent_token_report.py`, `generate_story_tlr.py`). |
| **`[BMAD / ORCIA \| CFG]`** | BMAD / ORCIA | Configuration / Contract | TOML and Markdown files driving behavior without execution (`bmod.toml`, `customize.toml`, `model-catalog.toml`, `_bmad/custom/*.toml`, `eng-guardrails.toml`, `AGENTS.md`, `GOVERNANCE-SSOT.md`, `ARCHITECTURE-SPINE.md`). |

#### **Visual Call-Flow Diagram (Primary View)**

```mermaid
flowchart TD
    %% Classes: distinction between Origin (BMAD vs ORCIA) and Nature (DET vs LLM vs CFG)
    classDef bmadLLM fill:#E8F0FE,stroke:#1A73E8,stroke-width:2px,color:#0D47A1
    classDef orciaLLM fill:#F3E8FD,stroke:#8E24AA,stroke-width:2px,color:#4A148C
    classDef bmadDET fill:#E6F4EA,stroke:#1E8E3E,stroke-width:2px,color:#137333
    classDef orciaDET fill:#FEF7E0,stroke:#F9AB00,stroke-width:2px,color:#B06000
    classDef bridgeDET fill:#E4F7FB,stroke:#00838F,stroke-width:2px,color:#004D40
    classDef cfgNode fill:#F1F3F4,stroke:#5F6368,stroke-dasharray: 4 3,color:#202124

    subgraph BMAD["BMAD v7.2 Foundation"]
        direction TB
        B_CFG["[BMAD | CFG]<br/>bmod.toml · customize.toml<br/>_bmad/config.toml · model-catalog.toml"]:::cfgNode
        B_RES["[BMAD | DET]<br/>resolve_config.py<br/>resolve_customization.py<br/>config_utils.py"]:::bmadDET
        B_PARENT["[BMAD | LLM]<br/>Parent Orchestrator<br/>(bmad-build / bmad-build-auto)"]:::bmadLLM
        B_SCOUT["[BMAD | LLM]<br/>bmad-scout (flash)"]:::bmadLLM
        B_DEV["[BMAD | LLM]<br/>bmad-dev-worker (flash)"]:::bmadLLM
        B_FIX["[BMAD | LLM]<br/>bmad-fixer-worker (flash)"]:::bmadLLM
        B_ARCH["[BMAD | LLM]<br/>bmad-architect-worker (pro, docs-only)"]:::bmadLLM
        B_REV["[BMAD | LLM]<br/>Flash Lenses:<br/>quick · edge-case-hunter<br/>verification-gap · intent-alignment"]:::bmadLLM
        B_TKT["[BMAD | DET]<br/>tickets.py (mark done)"]:::bmadDET
    end

    subgraph BRIDGE["bmod-eng-guardrails Bridge"]
        BR_CLI["[BMAD↔ORCIA | DET]<br/>eng_guardrails_cli.py"]:::bridgeDET
    end

    subgraph ORCIA["ORCIA Layer (Custom & 0-token Guardrails)"]
        direction TB
        O_CFG["[ORCIA | CFG]<br/>_bmad/custom/*.toml · rules.toml<br/>eng-guardrails.toml · AGENTS.md<br/>GOVERNANCE-SSOT.md · ARCHITECTURE-SPINE.md"]:::cfgNode
        O_GCFG["[ORCIA | DET]<br/>guardrails_config.py"]:::orciaDET
        O_PRE["[ORCIA | DET]<br/>preflight_story_scope.py<br/>scout_pack.py"]:::orciaDET
        O_IMP["[ORCIA | DET]<br/>agent_check.py impact (impact.py)<br/>agent_search.py"]:::orciaDET
        O_GATE["[ORCIA | DET]<br/>agent_check.py gate & fixer-guard<br/>(gate_runner · bounded_exec · receipts · bounce<br/>lint_tests · check_agent_rules · lint_spine)"]:::orciaDET
        O_GOV["[ORCIA | DET]<br/>lint_agent_governance.py"]:::orciaDET
        O_DIFF["[ORCIA | DET]<br/>agent_check.py stage-diff<br/>(stage_diff.py -> .agent_check/tmp/)"]:::orciaDET
        O_ARCH["[ORCIA | LLM]<br/>arch-orcia Lens (pro)"]:::orciaLLM
        O_CLOSE["[ORCIA | DET]<br/>agent_check.py close-story<br/>(close_story.py — 11-step fail-fast)"]:::orciaDET
        O_FULL["[ORCIA | DET]<br/>agent_check.py full & budget<br/>(coverage_gate · tier1_risk · budgets)"]:::orciaDET
        O_TOK["[ORCIA | DET]<br/>agent_token_report.py<br/>(multi---conv · xhigh · inversions)"]:::orciaDET
        O_TLR["[ORCIA | DET]<br/>generate_story_tlr.py<br/>check_implementation_docs.py<br/>pnpm site:sync / site:check"]:::orciaDET
    end

    %% Configuration Resolution
    B_CFG -.-> B_RES
    O_CFG -.-> B_RES
    B_RES --> B_PARENT
    O_CFG -.-> O_GCFG
    B_CFG -.-> O_GCFG
    O_GCFG -.-> O_PRE & O_IMP & O_GATE & O_GOV & O_DIFF & O_FULL

    %% Phase 0 & Plan
    B_PARENT --> BR_CLI --> O_PRE
    B_PARENT -.->|if ambiguous| B_SCOUT

    %% Implementation
    B_PARENT -->|Checkpoint 1 Q-08| B_DEV
    B_DEV --> O_IMP

    %% Post-worker Gates & Repair
    B_PARENT --> O_GATE
    O_GATE -->|FAIL + fixer-guard OK| B_FIX --> B_PARENT
    B_PARENT -->|R-ROUTE-03 design| B_ARCH

    %% Multi-Lens Review
    B_PARENT --> O_DIFF
    O_DIFF -.-> B_REV & O_ARCH
    B_PARENT --> B_REV & O_ARCH

    %% on_complete Closure & Cross-Couplings
    B_PARENT -->|on_complete close-story| O_CLOSE
    O_CLOSE --> O_FULL --> O_GATE --> O_GOV
    O_GOV -->|--check validation| B_RES
    O_CLOSE --> O_TOK --> O_TLR
    B_CFG -.->|model-catalog.toml| O_TOK
    O_GATE -.->|gate_verdict.json| O_TLR
    B_PARENT -.->|Human validation| B_TKT
```

#### **Call Dependency Matrix and BMAD ↔ ORCIA Cross-Coupling Points**

| Phase | Caller | Origin & Nature | Target Called / Read | Origin & Nature | Contract or Exchanged Artifact |
| :---- | :---- | :---- | :---- | :---- | :---- |
| **Boot** | `_bmad/scripts/resolve_config.py` & `resolve_customization.py` | BMAD \| DET | `_bmad/custom/*.toml`, `rules.toml`, `bmod.toml`, `customize.toml` | ORCIA + BMAD \| CFG | Merged configuration injected into skill prompts |
| **Boot** | `scripts/agent_check_lib/guardrails_config.py` | ORCIA \| DET | `_bmad/custom/eng-guardrails.toml` → `_bmad/config.toml` | ORCIA + BMAD \| CFG | AD-17 thresholds, `diff_excludes`, `barrel_hub_modules`, `tier1_domain_specs` |
| **Phase 0** | Parent (`bmad-build*`) | BMAD \| LLM | `eng_guardrails_cli.py` → `preflight_story_scope.py`, `scout_pack.py` | Bridge → ORCIA \| DET | Scope verdict `<= 15` files + plan `> 1,600` tokens warning; `.agent_check/tmp/scout_pack-<story_id>.md` |
| **Implementation** | Parent (`bmad-build*`) → `bmad-dev-worker` | BMAD \| LLM | `agent_search.py`, `agent_check.py impact` (`impact.py`) | ORCIA \| DET | Bounded results; targeted list of impacted tests (AST + Alembic + Vitest) |
| **Gates & Fix** | Parent (`bmad-build*`) | BMAD \| LLM | `agent_check.py gate` & `fixer-guard` (`gate_runner.py`, `fixer_guard.py`, `lint_tests.py`, `receipts.py`, `bounce.py`) | ORCIA \| DET | `.agent_check/gate_verdict.json`, `.agent_check/state/last_failure.json`, `fixer-guard` counters |
| **Escalation** | Parent (`bmad-build*`) | BMAD \| LLM | `bmad-fixer-worker` (`flash`) or `bmad-architect-worker` (`pro`) | BMAD \| LLM | Minimal failure digest or docs-only diagnostic (`docs/`, `_bmad/`) |
| **T-D3 Review** | Parent (`bmad-build*`) | BMAD \| LLM | `stage_diff.py` → `flash` lenses (BMAD) + `arch-orcia` (`pro`, ORCIA) | ORCIA \| DET → BMAD & ORCIA \| LLM | Absolute path `.agent_check/tmp/diff-<sha>.diff`; findings in `## Review Triage Log` |
| **Unified Closure** | Parent (`bmad-build*`) | BMAD \| LLM | `agent_check.py close-story` (`close_story.py`) | ORCIA \| DET | Fail-closed execution of steps 1–8 (`full` → `pre-merge` → `budget` → `token-report` → TLR → `site:sync` → `check_docs` → `site:check`) |
| **Reverse Coupling #1** | `scripts/lint_agent_governance.py` (in `pre-merge`) | ORCIA \| DET | `_bmad/scripts/resolve_config.py --check` & `resolve_customization.py --check` | BMAD \| DET | Structural validation of `_bmad/custom/` TOML files |
| **Reverse Coupling #2** | `scripts/agent_token_report.py` (in `close-story`) | ORCIA \| DET | `.agents/skills/bmad/assets/model-catalog.toml` | BMAD \| CFG | Normalized weights (`router`/`quick`/`standard`/`deep` + `*-xhigh` → `deep`) + `step_index_inversions` → `token_report.json` |
| **TLR Closure** | `scripts/generate_story_tlr.py` & `check_implementation_docs.py` | ORCIA \| DET | `<plan>`, `gate_verdict.json`, `token_report.json` | ORCIA \| ART | Zero-token deduplicated TLR + `pre-merge` & `### 3.4` validation (`>= 2026-12-11`) |
| **Final Validation** | Human operator | Human | `_bmad/method/scripts/tickets.py` | BMAD \| DET | Status transition `built` → `done` |

<details>
<summary><strong>Expand detailed plain-text / ASCII end-to-end call flow (step-by-step reference)</strong></summary>

Flow conventions in the diagram below:

* `──▶` : direct call (CLI invocation, subagent, or subprocess)
* `╌╌▶` : configuration or artifact read/write on disk (shared memory with zero context cost)
* `↺` : loop bounded by a deterministic counter

```text
================================================================================
0. BOOT & CONFIGURATION RESOLUTION (before execution)
================================================================================
[BMAD | CFG] <module>/bmod.toml, <skill>/customize.toml, _bmad/config.toml
[ORCIA | CFG] _bmad/custom/{config,rules,bmad-build*,bmad-code-review}.toml
     │
     ├──╌╌▶ [BMAD | DET] _bmad/scripts/{resolve_config.py, resolve_customization.py}
     │           │       (+ _bmad/scripts/config_utils.py in worktree)
     │           └──▶ injects rules, lenses & hooks into [BMAD | LLM] bmad-build / bmad-build-auto
     │
[ORCIA | CFG] _bmad/custom/eng-guardrails.toml (fallback _bmad/custom/config.toml -> _bmad/config.toml)
     └──╌╌▶ [ORCIA | DET] scripts/agent_check_lib/guardrails_config.py
                 └──╌╌▶ parameterizes all [ORCIA | DET] scripts (AD-17 thresholds, globs, Tier-1)

================================================================================
1. PHASE 0: PREFLIGHT, AST SCOUT & INTENT LOCKING
================================================================================
[BMAD | LLM] Parent Orchestrator (.agents/skills/bmad-build or bmad-build-auto)
     │
     ├──▶ ([BMAD↔ORCIA | DET] eng_guardrails_cli.py preflight)
     │         └──▶ [ORCIA | DET] scripts/preflight_story_scope.py (max_story_files = 15, fail-closed > 1,600 tok excl. triage log, plan_conv_id + AD-17 schema)
     │
     ├──▶ ([BMAD↔ORCIA | DET] eng_guardrails_cli.py scout)
     │         └──▶ [ORCIA | DET] scripts/scout_pack.py (AST + TIER1_DOMAIN_SPECS)
     │                   └──╌╌▶ [ORCIA | ART] .agent_check/tmp/scout_pack-<story_id>.md
     │
     ├──▶ [optional if ambiguous] [BMAD | LLM] bmad-scout (flash, <= 10 turns, read-only)
     │
     └──╌╌▶ writes [ORCIA | ART] .agent_check/story_intent.md (< 500 tokens, RO for workers)

================================================================================
2. PLANNING (step-02-plan.md) & IMPLEMENTATION (step-03-implement.md)
================================================================================
[BMAD | LLM] Parent Orchestrator
     ├──╌╌▶ produces <leaf-stem>-plan.md (frozen block + ### AD-17 Test Delta)
     ├──▶ Checkpoint 1: "Approve and stop" -> KV-Cache session rotation (Q-08)
     └──▶ dispatches [BMAD | LLM] bmad-dev-worker (flash, <= 50 turns, zero context)
               ├──╌╌▶ reads <leaf-stem>-plan.md & .agent_check/story_intent.md
               ├──▶ [ORCIA | DET] scripts/agent_search.py (0-token bounded search)
               └──▶ [ORCIA | DET] scripts/agent_check.py impact
                         └──▶ [ORCIA | DET] agent_check_lib/impact.py (reverse AST graph, Alembic, Vitest)

================================================================================
3. ZERO-TRUST GATES, FIXER LOOP & ESCALATION (R-ROUTE-03)
================================================================================
[BMAD | LLM] Parent Orchestrator
     │
     ├──▶ [ORCIA | DET] scripts/agent_check.py gate --profile post-worker
     │         ├──▶ [ORCIA | DET] agent_check_lib/{gate_runner.py, static_gates.py, bounded_exec.py, receipts.py, bounce.py}
     │         ├──▶ [ORCIA | DET] scripts/lint_tests.py (anti_padding.py), ruff, mypy, audits
     │         └──╌╌▶ writes [ORCIA | ART] .agent_check/gate_verdict.json + .agent_check/state/last_failure.json
     │
     ├──▶ ↺ if FAIL — [ORCIA | DET] agent_check.py fixer-guard --story <id> --check (exit 2 => HALT_OPERATOR_REQUIRED):
     │         [ORCIA | DET] fixer-guard --record-dispatch ──▶ [BMAD | LLM] bmad-fixer-worker (flash, stateless, 1 attempt)
     │              └──▶ return to Parent (isolated turn) ──▶ [ORCIA | DET] agent_check.py gate --profile post-fixer + fixer-guard --record-outcome
     │
     └──▶ if cap exceeded:
               ├── design/contract ambiguity ──▶ [BMAD | LLM] bmad-architect-worker (pro, docs-only under docs/ & _bmad/)
               └── code/runtime block        ──▶ HALT to human operator (3-point diagnostic)

================================================================================
4. MULTI-LENS REVIEW (step-04-review.md, T-D3 cadence)
================================================================================
[BMAD | LLM] Parent Orchestrator
     ├──▶ [ORCIA | DET] scripts/agent_check.py stage-diff --base <baseline_rev>
     │         └──▶ [ORCIA | DET] agent_check_lib/stage_diff.py ╌╌▶ .agent_check/tmp/diff-<short_sha>.diff + diff-<short_sha>-signatures.md
     │
     ├──▶ parallel dispatch (read staged diff path, never raw diff in prompt):
     │         ├── [BMAD | LLM] quick (flash, <= 15)                   [always active in quick mode]
     │         ├── [BMAD | LLM] edge-case-hunter (flash, <= 20)        [thorough / T-D3 mode]
     │         ├── [BMAD | LLM] verification-gap (flash, <= 20)        [thorough / T-D3 mode]
     │         ├── [BMAD | LLM] intent-alignment (flash, <= 15)        [bmad-code-review only]
     │         └── [ORCIA | LLM] arch-orcia (pro, <= 12 turns, <= 15 read_file calls) [thorough / T-D3 mode — sole pro lens]
     │
     └──▶ ↺ Parent triage in ## Review Triage Log (HALT if review_loop_iteration > 2, Q-02)

================================================================================
5. on_complete CLOSURE (11-step fail-fast close-story + local Step 9) & VALIDATION
================================================================================
[BMAD | LLM] Parent Orchestrator (if status in {built, done} and baseline_revision valid — short-circuited on HALT)
     ├── 1. [ORCIA | DET] agent_check.py close-story (close_story.py — isolated turn, fail-closed on status/baseline, 11 steps)
     │         ├── 1.1 [ORCIA | DET] ruff-check (.venv/bin/ruff check .)
     │         ├── 1.2 [ORCIA | DET] ruff-format (.venv/bin/ruff format --check .)
     │         ├── 1.3 [ORCIA | DET] pre-merge-fast (gate --profile pre-merge --skip-docs-site --skip-coverage)
     │         ├── 1.4 [ORCIA | DET] budget (agent_check.py budget --no-cov, <= 1.0 s/test)
     │         ├── 1.5 [ORCIA | DET] full (agent_check.py full --skip-docs-site -> coverage_gate.py + tier1_risk.py)
     │         ├── 1.6 [ORCIA | DET] pre-merge (gate --profile pre-merge --reuse-fast-verdict -> .agent_check/gate_verdict.json)
     │         │         ├──▶ [ORCIA | DET] scripts/lint_tests.py & scripts/lint_spine.py (reads ARCHITECTURE-SPINE.md)
     │         │         ├──▶ [ORCIA | DET] scripts/check_agent_rules.py (reads AGENTS.md, CLAUDE.md, GEMINI.md, .agents/rules/*)
     │         │         ├──▶ [ORCIA | DET] scripts/lint_agent_governance.py (reads guardrails_config.py)
     │         │         │         └──▶ [cross-dependency] calls back [BMAD | DET] resolve_config.py --check
     │         │         │                                            & resolve_customization.py --check
     │         │         └──▶ [ORCIA | DET] export_openapi.py --check & generate_vitest_openapi_mocks.py --check
     │         ├── 1.7 [ORCIA | DET] token-report (agent_token_report.py --plan / --conv / --project-id, 25k cliff)
     │         │         ├──╌╌▶ [cross-dependency] reads [BMAD | CFG] .agents/skills/bmad/assets/model-catalog.toml
     │         │         └──╌╌▶ writes .agent_check/token_report.json
     │         ├── 1.8 [ORCIA | DET] generate-tlr (generate_story_tlr.py --sync-index -> TLR + README.md)
     │         ├── 1.9 [ORCIA | DET] site:sync (pnpm site:sync)
     │         ├── 1.10 [ORCIA | DET] check_docs (auto-syncs tech-lead-reports/README.md + check_implementation_docs.py)
     │         └── 1.11 [ORCIA | DET] site:check (pnpm site:check)
     │         ├── 1.6 [ORCIA | DET] pnpm site:sync
     │         ├── 1.7 [ORCIA | DET] scripts/check_implementation_docs.py (validates TLR, README.md + pre-merge & ### 3.4 if >= 2026-12-11)
     │         └── 1.8 [ORCIA | DET] pnpm site:check
     └── 2. Step 9: Selective local commit of closure artifacts & git status --porcelain check (no git push)

[Human] ──▶ [BMAD | DET] _bmad/method/scripts/tickets.py mark <container-dir> <ref> done
```

</details>

> **Key Takeaway (Part I §1):** Treat LLMs as *authors and semantic reviewers*, never as *auditors*. Every rule expressible as code runs deterministically at 0 tokens via `agent_check.py`, communicating through disk artifacts rather than prompt prose.

## **2. BMAD v7.2 Governance, Fractal Altitudes, and ORCIA Precedence**

> ### Section Brief
>
> - **The Problem:** Without clear governance boundaries, teams fall into three traps: *"AI waterfall"* (over-specifying low-level requirements before an initiative is validated), *upstream drift* (patching installed BMAD skill files directly, breaking future upgrades), and *unsafe generic defaults* (such as 5-iteration review loops or unguarded `/tmp/` diff paths).
> - **Chosen Response:** A **three-part governance model**: (1) a 4-level fractal *Intent-Spec* tree scoped by blast radius, (2) a strict TOML merge hierarchy confined to `_bmad/custom/`, and (3) five explicit ORCIA precedence clauses overriding upstream BMAD behavior.
> - **Key Benefits:**
>   - **Just-in-time specification:** Each altitude locks only the seams between its direct children, avoiding premature rigid specs.
>   - **Upgrade-safe customization:** Team and personal overrides merge predictably without touching `.agents/skills/bmad*`.
>   - **Hard local invariants:** Tiered model routing, workspace-local diff staging, `Q-02` loop caps, 0-token code-intel, and isolated gate turns are enforced across all workflows.

### **2.1 Fractal *Intent-Spec* Tree and Blast-Radius Coupling**

Work is structured by *blast radius* across three everyday altitudes (Story → Epic → Initiative) and one optional altitude (Program) in case of cross-initiative coupling. Each level locks only the *seams* between its direct children to avoid "AI waterfall":

* **Altitude 0 — Program (`program-*`)**: portfolio of coupled initiatives (`prd-program`, `arch-enterprise`, `INIT-01..`), without epic cards or granular requirements.
* **Altitude 1 — Initiative (`initiative-*`)**: thin backbone (`prd`, `ux-system`, `arch-spine`) locking `OKR-N` (Passable / Good / Excellent bands), binary invariants `INV-N`, shared names, and the `CAP-N` capability matrix; `FR` and `REQ` prefixes are forbidden there (`forbid_id_prefixes: [FR, REQ]`).
* **Altitude 2 — Epic (`epic-*`)**: *large-boulder* delivery unit refined just-in-time during *Epic Inception* (`prd-epic`, `ux-epic`, `arch-epic` + `contract.yaml`), introducing atomic EARS requirements `E0X-REQ-xx` and measurement clauses (`OKR-N`).
* **Altitude 3 — Story (`story-*.md` + `story-*-plan.md`)**: end-to-end verifiable vertical slice (atomic EARS clauses, `INV-N` constraints, repo-root-relative `context:` paths) executed via an ephemeral local plan carrying `status` (`draft` → `ready-for-dev` → `in-progress` → `in-review` → `built` → `done` validated by a human).
* **Isolated Specialists**: Sofia (`bmad-agent-po`) owns the ticket tree's source of truth and never loads John, Sally, or Winston into her own session; every discipline switch happens in a fresh conversation.

> **Concrete Example:** At Initiative level, ORCIA locks only cross-epic seams — such as `OKR-1`, `INV-1`, and `CAP-1` — while forbidding `FR` or `REQ` IDs. Atomic `E0X-REQ-xx` clauses appear only later during *Epic Inception* and are sliced into `story-*.md` right before implementation, preventing stale top-down specs from invalidating downstream work.

### **2.2 Configuration Layer Hierarchy and TOML Merge Rules**

Customizations live exclusively under `_bmad/custom/` without ever modifying installed skill directories or `_bmad/config.toml` (owned by `bmad setup`).
**Skill customization precedence (highest to lowest):**

> 1. `_bmad/custom/<skill>.user.toml` (personal, gitignored; read-only fallback to the main checkout in a worktree)
> 2. `_bmad/custom/rules.user.toml` (personal cross-cutting rules, gitignored)
> 3. `_bmad/custom/<skill>.toml` (team, committed)
> 4. `_bmad/custom/rules.toml` (team cross-cutting rules by glob match, committed)
> 5. `<skill>/customize.toml` (shipped defaults)

**Core configuration precedence (highest to lowest):**

> 1. `_bmad/custom/config.user.toml`
> 2. `_bmad/custom/config.toml` (in ORCIA: `standalone = true`, `output_folder = "{project-root}/docs/implementation-artifacts/bmad"`)
> 3. `_bmad/config.toml` (initial setup answers)
> 4. `<module>/bmod.toml` `[bmod.config_defaults]`

**Structural merge rules:** scalars are overwritten by the higher layer; tables merge recursively key by key; arrays of tables keyed by `code` or `id` (e.g., review lenses, menus) replace the matching entry (`instruction = ""` disables the lens) and append new ones; all other lists (`persistent_facts`, `activation_steps_*`, `principles`) concatenate from the lowest layer to the highest.

### **2.3 ORCIA Precedence Clauses Over the Upstream BMAD Foundation**

Five rules injected via `_bmad/custom/rules.toml`, `bmad-build.toml`, `bmad-build-auto.toml`, and `bmad-code-review.toml` explicitly override generic BMAD v7.2 instructions:

| ORCIA Clause | Overridden Upstream BMAD Behavior | Enforced ORCIA Behavior |
| :---- | :---- | :---- |
| **Tiered reviewer routing** | All review subagents must run at the same model level as the current session. | Strict compliance with `Model="flash"` and `Model="pro"` assignments: only the `arch-orcia` lens uses `pro`; `quick`, `edge-case-hunter`, `verification-gap`, and `intent-alignment` run on `flash`. |
| **Workspace-local diff staging** | Writing diffs and claims to the system `/tmp/` directory outside the repository. | Mandatory staging under `{project-root}/.agent_check/tmp/` via `scripts/agent_check.py stage-diff --base <baseline_revision>` to guarantee reliable reads by sandboxed `research` subagents. |
| **Review loop cap (Q-02)** | Stop after 5 iterations of a `bad_plan` loop. | Immediate stop (`HALT` + escalation) once `review_loop_iteration > 2` on the same root cause; iterations 3 to 5 are forbidden. |
| **Tooling & code-intel hygiene (R-CORE-01, R-CORE-12, Q-07)** | Unrestricted shell calls and generic search. | `.venv/bin/*` mandatory for Python; `rg` and `&&` chaining forbidden; **GitNexus MCP tool calls inside the LLM loop are forbidden** in favor of local 0-token scripts (`scout_pack.py`, `agent_check.py impact`, `agent_search.py`). Optional **deterministic local GitNexus API** (`scripts/agent_check_lib/gitnexus_client.py`) runs fail-open at 0 tokens inside `phase0`, `scout_pack.py`, and `stage-diff` for 1-hop caller/callee signatures. |
| **Isolated Gate Turns** | Opportunistically running checks in parallel with edits or subagents. | Every deterministic gate or closure command (`agent_check.py gate --profile <post-worker|post-fixer|pre-merge>`, `static`, `close-story`) runs in its own isolated turn, never in parallel with `invoke_subagent`, `send_message`, or file edits. |

> **Key Takeaway (Part I §2):** Specify only to the blast radius of the current altitude, keep every override under `_bmad/custom/`, and never modify upstream `.agents/skills/bmad*` files.

## **3. Multi-Model Routing, Operational Caps, and KV-Cache Strategy (Q-08)**

> ### Section Brief
>
> - **The Problem:** Running expensive `pro` models on routine implementation, allowing coordinators to run unbounded debug loops, rereading large generated artifacts, and switching models mid-conversation (which resets the KV cache to `0%`) silently dominate token cost and latency.
> - **Chosen Response:** Strict **role-to-tier routing** (`flash` for workers and standard lenses; `pro` reserved solely for `arch-orcia` and docs-only `bmad-architect-worker`), hard turn/file caps, read-economy rules (`R-READ-02`, `Q-07`), and **Q-08 session rotation** at Checkpoint 1 (`Approve and stop`) and wave boundaries.
> - **Key Benefits:**
>   - **Controlled `pro` spend:** Routine coding and first-pass reviews stay at `1.0×` (`flash`) instead of `3.0×` (`deep`/`pro`).
>   - **Lean, deduplicated context:** `duplicate_read_rate < 5%` and zero token burn on lockfiles, OpenAPI bundles, or `dist/`.
>   - **Maximized KV-cache reuse:** Avoiding mid-session model flips and rotating cleanly at Checkpoint 1 preserves cached-input pricing (`0.10×` vs `1.00×` fresh).

### **3.1 Role Matrix, Model Tiers, and Turn Caps**

| Role / Agent | Invocation Type & Tier | Strict Caps | Scope and Prohibitions |
| :---- | :---- | :---- | :---- |
| **Parent Orchestrator** | Coordinator | `<= 45` turns (mandatory rotation beyond) | Planning, dispatch, triage, and closure. No direct edits under `apps/`, `packages/`, or `tests/`, and no debug loops (`R-ROUTE-01`, `R-ROUTE-06`). |
| **Native Plan-Execute (2-Session)** | Planning `< 60k` / Exec-A + Exec-B | Exec-A stops at `post-worker`; soft rotate `> 100k` / `> 45` turns (`{plan_file}` + `.agent_check/gate_verdict.json`); hard cap `> 220k` tokens or `> 65` turns | Unless delegating to `bmad-dev-worker`, plan `< 60k` with single batched `exit_plan_mode`, stop Exec-A after `gate --profile post-worker`, and run `stage-diff` + `T-D3` review + Triage + `close-story` in a fresh Exec-B session. |
| **`bmad-dev-worker`** | `TypeName="self"`, `Model="flash"` | `<= 50` turns (`<= 220k` tokens / `<= 65` turns hard cap), `<= 12` files/batch | Implements only the assigned batch and the scoped `### AD-17 Test Delta` (`R-ROUTE-02`). Must never invoke `bmad-build*` or `bmad-agent-dev`. |
| **`bmad-architect-worker`** | `TypeName="research"`, `Model="pro"` | `<= 20` turns | **Docs-only** mode (`docs/` and `_bmad/` only). Zero code/test edits and zero `run_command` (`R-ARCH-01`). |
| **`bmad-scout`** | `TypeName="research"`, `Model="flash"` | `<= 10` turns | Read-only; invoked only after `.venv/bin/python scripts/agent_check.py phase0 --story <story_path>` (`scout_pack.py`) if call-graph or prototype ambiguity remains. |
| **`bmad-fixer-worker`** | `TypeName="self"`, `Model="flash"` | 1 targeted attempt / call | **Stateless and sequential** execution (only 1 active at a time) on a minimal digest. Never counts its own retries. |
| **Reviewers (`arch-orcia` / others)** | `TypeName="research"`, `Model="pro"` (`arch-orcia` only; `deep <= 7%`) / `Model="flash"` | `<= 12` turns & `<= 15` `read_file` calls (`arch-orcia`), `<= 20` (`edge-case-hunter`, `verification-gap`), `<= 15` (`quick`, `intent-alignment`) | Inspection only on `diff-<short_sha>.diff` + `diff-<short_sha>-signatures.md` in `.agent_check/tmp/`. Compact return only. |

### **3.2 Context and Read-Economy Discipline**

* **Batching and anti-reread**: independent reads are batched in a single turn; no unchanged file range already in context may be reread (`duplicate_read_rate < 5%`).
* **R-READ-02 exclusions**: full reads are prohibited on generated or large artifacts (`packages/api-client/src/generated/`, `apps/web/dist/`, `openapi.json`, `pnpm-lock.yaml`, `uv.lock`, `epics.md`, `architecture.md`, `docs/testing-strategy.md`, `tech-lead-reports/README.md`, `capabilities.yaml`) — tracked automatically by `agent_token_report.py`.
* **Local 0-token search (Q-07)**: `scripts/agent_search.py` applies `.rgignore` plus 24 built-in exclusion patterns and caps output (40 lines default, 80 max, 200 columns); `tests/README.md` (index generated by `scripts/generate_test_fixture_index.py`) is consulted before searching `tests/`.
* **Non-blocking execution without polling**: polling `manage_task` in a loop is forbidden; use `run_command` with `WaitMsBeforeAsync=10000` and `NotificationTimeoutSeconds>=120`, and `DEBUG_PRINT_LIMIT=1000` for Vitest/RTL.

### **3.3 Session Rotation at Phase Boundaries (Q-08)**

Switching models between the planning phase and the execution phase resets the KV cache to 0%. Rule Q-08 therefore formalizes four strict behaviors:

* **Pre-stop write hygiene at Checkpoint 1**: finalize `.agent_check/story_intent.md`, `.agent_check/tmp/scout_pack-<story_id>.md`, and `{plan_file}` **before** stopping at Checkpoint 1, and never rewrite frozen or read-only prompt artifacts mid-wave so the KV-cache prefix stays intact.
* **Rotation at Checkpoint 1 (`Approve and stop`)**: for any story with `route="full"` or multi-batch (`W_plan > 3k` tokens, `N_threshold = 1`), the orchestrator explicitly recommends **"Approve and stop"** (not "Approve and continue") so implementation resumes in a fresh conversation without carrying planning history.
* **Hot-cache preservation, 2-session execution split, and wave partitioning**: Keep planning `< 60k` context. In Native Plan-Execute (unless delegating to `bmad-dev-worker`), Exec-A implements and stops cleanly after `gate --profile post-worker` passes, and Exec-B runs `stage-diff`, `T-D3` review lenses, Triage, and `close-story` in a fresh session; soft rotation trigger: rotate proactively before `close-story` / Exec-B at `> 100k` tokens or `> 45` turns (including Playwright E2E debug loops), handing off only `{plan_file}` and `.agent_check/gate_verdict.json`; enforce a hard rotation ceiling whenever cumulative context exceeds `220k` tokens or `65` turns. Do not rotate mid-execution for a story `<= 25` turns to maximize `cache_hit_rate` (hard coordinator cap `<= 45` turns). If a story exceeds `> 3` batches or `> 25` files, split it into sequential waves (`<= 6` files/batch) and stop cleanly at each wave boundary after `gate --profile post-worker` passes to resume in a fresh session.
* **Post-Close Git Isolation (`Q-08b`)**: Never send post-close `git commit`, `git merge`, ticket housekeeping, or worktree cleanup into a finished Exec thread `> 200k` tokens or idle `> 5 min`; always open a fresh single-model session (no Plan->Execute handoff, `<= 0.35M WtU`) with concise operational responses (`<= 8` lines).
* **Story and wave boundaries**: open a fresh conversation between each story, between multi-batch waves, and after idle periods; continuity flows exclusively through disk (`.agent_check/story_intent.md`, `.agent_check/tmp/scout_pack-<story_id>.md`, `<leaf-stem>-plan.md`, TLR).

> **Before vs. After (`Q-08` Session Rotation):**
> * **Without Q-08 ("Approve and continue"):** The execution coordinator inherits the full planning transcript across a model switch (`0%` KV-cache hit), hitting recurring KV-cache cliffs and pushing parent turns to `68–170`.
> * **With Q-08 ("Approve and stop"):** Planning writes `.agent_check/story_intent.md`, the scout pack, and `<leaf-stem>-plan.md` to disk and stops. Execution starts in a clean session on disk artifacts only, cutting fresh-token waste and keeping coordinator runs `<= 45` turns.

> **Key Takeaway (Part I §3):** Reserve `pro` strictly for architecture judgment, search with 0-token local scripts, and rotate sessions cleanly at Checkpoint 1 (`Approve and stop`) so continuity lives on disk rather than stale prompt history.

## **4. End-to-End Story Lifecycle**

> ### Section Brief
>
> - **The Problem:** Ad-hoc agent builds drift toward oversized `3k–4k`-token plans, inconsistent worker handoffs, and multi-turn manual closure sequences (`on_complete` 1–8) where steps or telemetry get skipped.
> - **Chosen Response:** A unified 4-phase lifecycle for both interactive (`bmad-build`) and autonomous (`bmad-build-auto`) builds: 0-token preflight/AST scout, compact `<= 1,300`-token planning with Checkpoint 1 rotation, isolated `flash` implementation + zero-trust gates/review, and a single fail-closed CLI command (`agent_check.py close-story`) executing the 11-step closure pipeline sequentially.
> - **Key Benefits:**
>   - **Small, crisp plans:** Linking `.agent_check/tmp/scout_pack-<story_id>.md` by path keeps plans within `<= 1,300` tokens (`preflight` fails closed above `1,600` excluding `## Review Triage Log`, unless `--allow-oversize --reason`).
>   - **Zero skipped closure checks:** `close-story` runs `ruff-check`, `ruff-format`, `pre-merge-fast`, `budget`, `full`, `pre-merge`, telemetry, TLR, and `site:sync`/`check_docs`/`site:check` atomically and aborts without side effects if preconditions fail.
>   - **Clear human ownership:** `built` → `done` transitions remain strictly human via `tickets.py`.

The flow unifies interactive execution (`bmad-build`) and unattended execution (`bmad-build-auto`), both configured with `route = "full"` and `review = "quick"` by default.

> **At a Glance — A Story's Lifecycle in 5 Steps:**
> 1. **Scope & Scout (§4.1):** Check `<= 15` impacted files, generate the AST scout pack at 0 tokens, and lock `.agent_check/story_intent.md`.
> 2. **Plan & Rotate (§4.2):** Write a `<= 1,300`-token plan, pause at Checkpoint 1 (`Approve and stop`), then dispatch `bmad-dev-worker` (`flash`) from disk contracts.
> 3. **Gate & Repair (§4.3):** Run `gate --profile post-worker` (0 tokens); if it fails, dispatch stateless `bmad-fixer-worker` under `fixer-guard` caps.
> 4. **Review & Triage (§4.3):** Stage the filtered diff in `.agent_check/tmp/`, run T-D3 lenses in parallel, and log triage decisions.
> 5. **Close Fail-Closed (§4.4):** Execute the 11-step `agent_check.py close-story` pipeline + selective local Step 9 commit, leaving final `done` sign-off to the human operator.

### **4.1 Phase 0: Preflight, AST Scout, and Intent Locking**

> 1. **Turn-1 consolidated Phase 0 (`phase0`, 0 tokens)**: `.venv/bin/python scripts/agent_check.py phase0 --story <story_path>` executes `preflight_story_scope.py` (fail-closed scope cap `max_story_files = 15` and fail-closed `est_tokens > 1,600` excluding `## Review Triage Log`, target `<= 1,300` tokens, overridable only with `--allow-oversize --reason "..."`; for `*-plan.md`, also fails closed on missing/placeholder `plan_conv_id` frontmatter or invalid `### AD-17 Test Delta` schema), `scout_pack.py --story <story_path>` -> `.agent_check/tmp/scout_pack-<story_id>.md` (`TIER1_DOMAIN_SPECS` flags), and ticket lookup synchronously (parallel async `run_command` calls in Phase 0 are forbidden).
> 2. **Residual AST scout**: A `bmad-scout` subagent (`flash`, `<= 10` turns) is launched only if residual call-graph ambiguity remains after `phase0`.
> 3. **Intent locking & plan hygiene**: the orchestrator writes `.agent_check/story_intent.md` (`< 500` tokens, strictly read-only for workers), keeps `<leaf-stem>-plan.md` compact (`<= 1,300` tokens) by linking `.agent_check/tmp/scout_pack-<story_id>.md` by path rather than pasting the symbol inventory inline, annotates `baseline_revision:` in frontmatter with `# pragma: allowlist secret` (`detect-secrets` anti-bounce), and verifies the presence of `### AD-17 Test Delta` inside the `## Verification` section.

### **4.2 Planning, Checkpoint 1, and Implementation Delegation**

> 1. **Lean Planning (`step-02-plan.md`)**: caps planning `< 60k` context and produces the target plan (`900–1300` tokens, fail-closed above `1,600` excluding `## Review Triage Log` unless `--allow-oversize --reason`) containing the frozen block (`<frozen-after-approval>` or `<intent-contract>`), the Code Map, the I/O & edge-case matrix, EARS tasks and acceptance criteria, and the `context:` list of upstream contracts (`DESIGN.md`, `EXPERIENCE.md`, `contract.yaml`), handed off via a single batched `exit_plan_mode` write.
> 2. **Checkpoint 1**: in interactive mode (`bmad-build`), human validation followed by `Approve and stop` rotation (Q-08). In autonomous mode (`bmad-build-auto`), direct pass-through if the *Ready-for-Development Gate* succeeds (or stop with `Halt after planning.` if a `plan_checkpoint` is set on the input).
> 3. **Implementation (`step-03-implement.md` / Exec-A)**: records the Git `baseline_revision`, then runs Native Plan-Execute (single-lot) or dispatches `bmad-dev-worker` (`TypeName="self"`, `Model="flash"`, zero context, `<= 220k` tokens / `<= 65` turns cap). Execution uses `.venv/bin/python scripts/agent_check.py fmt-fix <files>` and `.venv/bin/python scripts/agent_check.py impact --files ...`, banning post-`exit_plan_mode` short-command backgrounding, serial raw `pytest` loops, `&&` chains, and confirmatory re-reads (`FIN-03`).

### **4.3 Post-Worker Gates, Sequential Repair, and Review**

> 1. **Deterministic post-worker gate (0 tokens) & Exec-A stop**: immediately upon edit/worker return, the parent runs `.venv/bin/python scripts/agent_check.py gate --profile post-worker --auto-format` (`ruff-check`, `ruff-format`, targeted `mypy --strict`, `lint-tests`, `english-dev` and `no-manual-app-state` audits, conditional `ts-typecheck` and `ui-vitest-audits` on touched frontend/TS packages, and `site-check` if route/capability/spine is touched). In the 2-session `Q-08` split, Exec-A stops cleanly once `post-worker` passes and hands off to Exec-B.
> 2. **Sequential repair**: on failure, the parent dispatches a `bmad-fixer-worker` (`TypeName="self"`, `Model="flash"`, stateless, 1 attempt/call) followed by `gate --profile post-fixer`, under the strict caps `max_consecutive_failures = 2` and `max_fixer_calls_per_story = 3`.
> 3. **Multi-lens review (`step-04-review.md` / Exec-B)**: stages the filtered diff and signatures in `.agent_check/tmp/` via `scripts/agent_check.py stage-diff --base <baseline_revision>`, launches active lenses in parallel according to the T-D3 cadence (`flash`-only default, `deep <= 7%`), then performs parent triage (`high`/`medium`/`low`/`false`/`maybe-false` → `intent_gap`, `bad_plan`, `patch`, or `defer`) with exhaustive logging in `## Review Triage Log`.

### **4.4 `on_complete` Closure Sequence (`close-story` 11-Step Pipeline + Local Step 9)**

Closure is protected by two strict guardrails applied in *fail-closed* mode: the **Completion Guard** (runs only if final status is `built` or `done` and the plan file exists on disk; short-circuited on any `blocked`/`dropped` HALT) and the **Baseline Revision Guard** (forbids passing `--base-rev ""` or `NO_VCS` to `agent_check.py`).
The orchestrator runs two sequential steps in isolated turns (never chained with `&&`):

> 1. **Consolidated Steps 1–8 (11-step deterministic fail-closed pipeline)**: `.venv/bin/python scripts/agent_check.py close-story --plan "{plan_file}" --story <story_id> --domain "<Domain (feature|fix|chore)>" --conv <plan_uuid>,<exec_a_uuid>,<exec_b_uuid> --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" [--mutmut-results .agent_check/tmp/mutmut-results-<story_id>.json]`. When context exceeds `> 150k` tokens, omit `NotificationTimeoutSeconds` or set `>= 600` s to avoid premature async task-wakeup cliffs. Before any execution, `scripts/agent_check_lib/close_story.py` verifies that `status` is `built` or `done` and that `baseline_revision` is non-empty and different from `NO_VCS` (non-zero exit, 0 side effects otherwise), then executes the 11 steps sequentially:
>    * 1.1 `ruff-check` — `.venv/bin/ruff check .`
>    * 1.2 `ruff-format` — `.venv/bin/ruff format --check .`
>    * 1.3 `pre-merge-fast` — `agent_check.py gate --profile pre-merge --base-rev <baseline_rev> --skip-docs-site --skip-coverage`
>    * 1.4 `budget` — `agent_check.py budget` (raw `--no-cov` wall-clock budgets and the `<= 1.0 s` per-unit-test cap).
>    * 1.5 `full` — `agent_check.py full --base-rev <baseline_rev> --skip-docs-site` (runs `tests/unit`, `tests/evals`, `tests/security`, `tests/contract`, impacted PG18 tests under parallel coverage, `.agent_check/coverage.xml`, `diff-cover >= 80%` + Tier-1, and full Vitest).
>    * 1.6 `pre-merge` — `agent_check.py gate --profile pre-merge --base-rev <baseline_rev> --skip-docs-site --reuse-fast-verdict` (reuses `pre-merge-fast` checks when `compute_code_digest` matches, enforces `coverage-gate` and `diff-cover`, and writes `.agent_check/gate_verdict.json`).
>    * 1.7 `token-report` — `scripts/agent_token_report.py` (aggregates `--plan` `plan_conv_id` / `--conv` UUIDs / `--project-id`, reports `cliff_excess_wtu` at `25k` fresh-token cliff threshold, falls back to `~/.gemini/antigravity/brain` when `ORCIA_TRANSCRIPTS_DIR` is unset with explicit `--conv` or `--project-id`, and writes `.agent_check/token_report.json` without shell `>` redirection).
>    * 1.8 `generate-tlr` — `scripts/generate_story_tlr.py --sync-index` (0-token *Tech Lead Report* via `derive_tlr_filename` + index update).
>    * 1.9 `site:sync` — `pnpm site:sync` (synchronizes the web manifest, catalog, and capabilities index).
>    * 1.10 `check_docs` — `close_story.py` auto-syncs `docs/implementation-artifacts/tech-lead-reports/README.md` via `generate_tlr_index.run()` then invokes `scripts/check_implementation_docs.py` (verifies TLR structural compliance, `profile=pre-merge` verdict, and `### 3.4` telemetry table for non-exempt reports `>= 2026-12-11`).
>    * 1.11 `site:check` — `pnpm site:check` (checks integrity of the catalog and generated manifests).
> 2. **Step 9 — Selective Closure Commit & `Q-08b` Git Isolation** — Per `Q-08b`, if the active thread exceeds `> 200k` tokens or was idle `> 5 min`, defer post-close `git commit`, `git merge`, and ticket housekeeping to a fresh single-model session (no Plan->Execute handoff, `<= 0.35M WtU`) with concise operational responses (`<= 8` lines). Otherwise, if the story was committed in Step 5 / `step-oneshot`, execute four separate `run_command` sub-steps (NEVER chain with `&&` and NEVER run `git push`):
>    * `9a`: Run `git add <tlr> docs/implementation-artifacts/tech-lead-reports/README.md` plus only modified files among `apps/web/src/generated/orciaSiteManifest.ts`, `docs/site-catalog/index.html`, `docs/product/capabilities-index.md`.
>    * `9b`: Run `git diff --cached --quiet` (exit `0` skips `9c`; exit `1` proceeds to `9c`).
>    * `9c`: Conditional — run `git commit -m "docs(tlr): add tech lead report and sync catalog for <story>"` only when `9b` exited `1` (**without ever running `git push`**).
>    * `9d`: Run `git status --porcelain` and verify it is empty. If the user deferred the story commit, keep the generated artifacts on disk without a closure commit.

The final transition to `done` remains exclusively human via `tickets.py mark <container-dir> <ref> done`.

> **Key Takeaway (Part I §4):** Keep plans compact by linking disk artifacts, verify every worker batch with zero-trust gates, and close every built story through the single fail-closed `close-story` pipeline.

## **5. Review Cadence (T-D3), Filtered Staging, and AD-17 Quality Requirements**

> ### Section Brief
>
> - **The Problem:** Running full `pro` multi-lens reviews on every trivial change wastes budget, pasting raw diffs with lockfiles/generated artifacts pollutes reviewer context, and LLM claims easily mask test padding (`*_cov.py`, mock-only tests) or slow unit regressions.
> - **Chosen Response:** Adaptive **T-D3** review cadence (`quick` `flash` by default, escalating to `thorough` + `arch-orcia` `pro` only on high-risk, Tier-1, spine, or final epic stories), workspace-local filtered diff staging (`stage-diff` in `.agent_check/tmp/`), and mechanized **AD-17** quality/coverage/anti-padding gates.
> - **Key Benefits:**
>   - **Right-sized review spend:** Expensive `pro` architectural review runs only where risk justifies it.
>   - **Noise-free review inputs:** Sandboxed reviewers inspect one filtered `.diff` path excluding generated bundles and lockfiles.
>   - **Objective quality floor:** `diff-cover >= 80%`, Tier-1 branch coverage (`>= 80%` + anti-regression ratchets), `mutmut >= 75%`, `<= 1.0 s` unit budgets, and zero AST padding violations.

### **5.1 T-D3 Review Cadence and Lens Matrix**

* **Default mode (`quick`, `deep <= 7%`)**: standard stories run `flash`-only reviews (`edge-case-hunter` + `verification-gap` or `quick`, `<= 15` turns) during build, keeping `deep` share `<= 7%`, complemented by an end-of-epic `thorough` audit across the full batch (`1..N-1` + final diff).
* **T-D3 escalation rule (`quick` → `thorough`)**: restricted strictly to (a) Tier-1 / auth / ACL / crypto (`TIER1_DOMAIN_SPECS`), (b) cross-package contract / DB schema / security / spine boundaries, or (c) final end-of-epic cumulative audit.
* **Disabling redundant or inflationary lenses**: `blind-hunter` (in `bmad-build*` and `bmad-code-review`) and `adversarial` (in `bmad-review`) are explicitly disabled (`instruction = ""`); `intent-alignment` is disabled in `bmad-build*` and kept on `flash` in `bmad-code-review`.

| Lens | Skill(s) | Model | Cap | Specific Focus |
| :---- | :---- | :---- | :---- | :---- |
| `quick` | `bmad-build*`, `bmad-code-review` | `flash` | `<= 15` turns | Uncovered ACs/invariants, `R-CORE-*` rules, concrete bugs. |
| `arch-orcia` | `bmad-build*`, `bmad-code-review` | `pro` (sole `pro` lens; `deep <= 7%`) | `<= 12` turns, `<= 15` `read_file` calls | Hexagonal DAG (`orcia_kernel <- orcia_core <- orcia_connectors <- orcia_api/orcia_worker`), RBAC/tenant, SSRF/LLM, SQL reversibility, Consolidate/Delete on `diff-<short_sha>.diff` + `diff-<short_sha>-signatures.md`. |
| `edge-case-hunter` | `bmad-build*`, `bmad-code-review`, `bmad-review` | `flash` | `<= 20` turns | Exhaustive branch enumeration, handle lifetime, deletion check, and deferred claims check. |
| `verification-gap` | `bmad-build*`, `bmad-code-review`, `bmad-review` | `flash` | `<= 20` turns | Semantic gaps AC → tests and Alembic SQL catalog (without duplicating `lint_tests.py`). |
| `intent-alignment` | `bmad-code-review` (only) | `flash` | `<= 15` turns | Descriptive alignment between verbatim intent and the surface actually tested/modified. |

### **5.2 Workspace-Local Filtered Staging (`stage-diff`)**

`scripts/agent_check.py stage-diff --base <sha>` generates a filtered unified diff in `.agent_check/tmp/diff-<short_sha>.diff` alongside a companion AST signature summary `diff-<short_sha>-signatures.md`, including relevant untracked files and automatically excluding `.agent_check/` as well as all `diff_excludes` patterns from `guardrails_config.py` (`packages/api-client/src/generated/**`, `packages/api-client/openapi.json`, `pnpm-lock.yaml`, `uv.lock`, `docs/site-catalog/**`, `apps/web/dist/**`). Lenses never receive the raw diff text in their prompt — only its absolute path.

> **Before vs. After (`stage-diff`):**
> * **Before:** Pasting a raw `git diff` into 4 parallel review prompts floods every lens with lockfiles and generated OpenAPI clients, inflating token cost and masking real logic bugs.
> * **After:** `stage-diff` strips excluded artifacts once at 0 tokens and gives all lenses the single path `.agent_check/tmp/diff-<short_sha>.diff` inside the workspace sandbox.

### **5.3 AD-17 Targets, Tier-1 Coverage, and Ratchets**

| AD-17 Requirement | Target / Threshold | Enforcement Mechanism |
| :---- | :---- | :---- |
| **Executable `diff-cover` coverage** | `>= 80%` on modified Python lines | `coverage run --parallel-mode --branch` + `combine` + `xml` + `diff-cover --fail-under=80` (never `pytest --cov` with `testcontainers`). |
| **Tier-1 branch coverage** | `>= 80.0%` across 4 domains (`auth_iam`, `destructive_isolation`, `core_worker_packs_rag`, `llm_safety`) | `scripts/agent_check_lib/tier1_risk.py`: 18 *Wave 1* modules strictly at `>= 80.0%`; 16 not-yet-hardened modules protected by anti-regression ratchets (`floor(live) - 2.0pp`, e.g., `assistant_folders_and_sharing.py` at `62.0%` until post-33.3). In `pre-merge`, evaluated `--touched-only`. |
| **Mutation score (`mutmut`)** | `>= 75%` on Tier-1; 0 new survivors on Consolidate/Delete | Run from `apps/api` for `orcia_api.*`, followed by cleanup of `mutants/` and `apps/api/mutants/`. |
| **L1a Budget & Mocks (Unit)** | `< 100 ms` target, `<= 1.0 s` hard; `<= 5` mocks target, `> 10` forbidden; raw suites `<= 120 s` (unit) and `<= 45 s` (ESC) | `scripts/agent_check.py budget` (JUnit XML `--no-cov`, stale-ID check in allowlist) + `scripts/lint_tests.py`. Zero `create_app()`/`app.openapi()` per test. |
| **L2 Integration (PG18)** | `SharedIntegrationTopology` mandatory; pinned images (`pgvector:pg18`, `redis:7.4.2-alpine`, `seaweedfs:4.17`) | Isolated containers only if crash/kill/restart approved in TLR §1.2; Alembic tests verifying `information_schema` / `pg_indexes` / triggers. |
| **Anti-padding & Contract parity** | 0 AST violations (`lint_tests.py`); 0-diff OpenAPI + Vitest mocks | `test_story_*`, `*_cov.py`, assertionless tests, mock-only tests, `waitForTimeout`, and untracked `.only`/`.skip` forbidden; `export_openapi.py --check` + `generate_vitest_openapi_mocks.py --check`. |

> **Key Takeaway (Part I §5):** Reserve `pro` lenses for high-risk `T-D3` surfaces, pass reviewers a filtered `.agent_check/tmp/` diff path rather than raw diffs, and enforce AD-17 quality floors mechanically.

## **6. Loop Control, Escalation (R-ROUTE-03), and Documentation Hygiene**

> ### Section Brief
>
> - **The Problem:** Unchecked repair and review loops burn dozens of turns repeating the same failing fix, workers can drift away from the approved story intent, and unmanaged instruction files silently exceed Antigravity's `24,000 B` truncation ceiling.
> - **Chosen Response:** Strict parent-owned read-only `.agent_check/story_intent.md`, deterministic `fixer-guard` retry caps (`<= 2` consecutive / `<= 3` total), `Q-02` review loop cap (`<= 2`), deterministic `R-ROUTE-03` escalation routing, and automated attention-budget/governance/spine linters.
> - **Key Benefits:**
>   - **Guaranteed loop termination:** `fixer-guard --check` exits `2` (`HALT_OPERATOR_REQUIRED`) before a third consecutive failure can burn tokens.
>   - **Clean escalation:** Spec ambiguities go to `bmad-architect-worker` (`pro`, docs-only); runtime/code blocks stop cleanly with a 3-point diagnostic.
>   - **Zero silent instruction drift:** `AGENTS.md <= 4,096 B` and total always-on rules `<= 20,480 B` are mechanically verified in Stage 1 and `pre-merge`.

### **6.1 Artifact Ownership and Attempt Caps**

* **`.agent_check/story_intent.md`** belongs exclusively to the Parent Orchestrator (Phase 0, `< 500` tokens) and is **read-only** for `bmad-dev-worker` and `bmad-fixer-worker`.
* **Deterministic retry tracking (`fixer-guard`)**: caps `max_consecutive_failures = 2` (on the same root cause) and `max_fixer_calls_per_story = 3` across all `post-worker` / `post-fixer` gates are enforced deterministically via `scripts/agent_check.py fixer-guard --story <id> --check|--record-dispatch|--record-outcome (--success|--failure)`; an `exit 2` (`HALT_OPERATOR_REQUIRED`) return code immediately triggers a HALT with escalation without launching a fixer.
* **Review loop cap (Q-02)**: any `review_loop_iteration > 2` triggers an immediate HALT with escalation.

### **6.2 Escalation Matrix (R-ROUTE-03)**

* **Design, contract, or specification ambiguity** → routed to `bmad-architect-worker` (`TypeName="research"`, `Model="pro"`) producing a **docs-only** diagnostic under `docs/` (zero code edits, zero `run_command`).
* **Code, runtime, or environment execution block** → HALT to human operator or parent planning turn with a **3-point diagnostic**: (1) exact command and error, (2) identified root cause, (3) attempts made and blocking point.

> **Concrete Scenario (`fixer-guard` + `R-ROUTE-03`):** If `gate --profile post-worker` and two subsequent `post-fixer` runs fail on the same missing migration constraint, the third `fixer-guard --check` returns `exit 2` (`HALT_OPERATOR_REQUIRED`). Instead of launching another blind fixer turn, the Parent stops immediately: if the migration contract itself is ambiguous, it asks `bmad-architect-worker` (`pro`, docs-only) to clarify; if it is a runtime/env failure, it hands the operator a crisp 3-point diagnostic.

### **6.3 Retry, Loop, and Escalation State Machine (`post-worker`, `bmad-fixer-worker`, Q-02, R-ROUTE-03)**

This state machine formalizes all deterministic transitions driven by the **Parent Orchestrator** across implementation (`bmad-dev-worker`), zero-trust gates (`post-worker` / `post-fixer`), stateless sequential repair (`bmad-fixer-worker`), the multi-lens review loop (Q-02), and the escalation tree (R-ROUTE-03).

#### **State Variables and Invariants (Held Exclusively by the Parent Orchestrator)**

* **`consecutive_failures`** (initialized to `0`) and **`fixer_calls`** (initialized to `0`): tracked deterministically by `scripts/agent_check.py fixer-guard --story <id>` (strict caps `max_consecutive_failures = 2` on the same root cause, reset to `0` once a gate passes or to `1` if the cause changes, and `max_fixer_calls_per_story = 3` across the story). The Parent runs `fixer-guard --check` before each dispatch (`exit 2` = `HALT_OPERATOR_REQUIRED`), then `--record-dispatch` and `--record-outcome (--success|--failure)` after `gate --profile post-fixer`. The fixer is **stateless and sequential** (only 1 active at a time, 1 attempt/call) and never counts its own retries.
* **`review_loop_iteration`** (initialized to `0`): counter of `bad_plan` / `intent_gap` loops from review; strict **Q-02** cap at `<= 2` (any excess `> 2` triggers an immediate HALT + escalation; upstream BMAD iterations 3 to 5 are forbidden).
* **`gate_verdict.json`** and **`last_failure.json`** (`.agent_check/state/last_failure.json`): machine verdict independent of worker claims (explicitly flagging `worker_claim_contradicted`) and state feeding the `bounce.py` bounce rule (`ONLY_FAILED_CHECK` vs. `STAGE1_STAGE2_AND_FAILED`).
* **`story_intent.md`** (`.agent_check/story_intent.md`, `< 500` tokens): frozen intent contract, **read-only** for `bmad-dev-worker` and `bmad-fixer-worker`.
* **Completion Guard & Baseline Revision Guard**: `close-story` (11-step pipeline) and Step 9 run only if the terminal status reaches `built` (or `done`), the plan file exists on disk, and `baseline_revision` is non-empty and different from `NO_VCS`; any HALT (`blocked` / `dropped`) or invalid precondition short-circuits closure entirely.

#### **Visual State Machine (Primary View)**

```mermaid
stateDiagram-v2
    [*] --> DEV_WORKER_RUN : Phase 0 OK + story_intent.md (RO)

    DEV_WORKER_RUN --> GATE_POST_WORKER : bmad-dev-worker (flash) batch complete

    GATE_POST_WORKER --> IN_REVIEW : PASS (consecutive = 0)
    GATE_POST_WORKER --> EVAL_FIX_BUDGET : FAIL (gate_verdict.json + last_failure.json)

    state EVAL_FIX_BUDGET <<choice>>
    EVAL_FIX_BUDGET --> FIXER_RUN : fixer-guard --check == 0 (consecutive <= 2 && fixer_calls < 3)
    EVAL_FIX_BUDGET --> ESCALATION_R_ROUTE_03 : fixer-guard --check == 2 (HALT_OPERATOR_REQUIRED)

    FIXER_RUN --> GATE_POST_FIXER : fixer-guard --record-dispatch + bmad-fixer-worker (flash, 1 attempt)

    GATE_POST_FIXER --> IN_REVIEW : PASS (fixer-guard --record-outcome --success)
    GATE_POST_FIXER --> EVAL_FIX_BUDGET : FAIL (fixer-guard --record-outcome --failure + bounce.py)

    IN_REVIEW --> TRIAGE_PARENT : stage-diff + T-D3 lenses

    state TRIAGE_PARENT <<choice>>
    TRIAGE_PARENT --> ON_COMPLETE : No blockers (OK / defer / false)
    TRIAGE_PARENT --> EVAL_FIX_BUDGET : minor patch
    TRIAGE_PARENT --> EVAL_Q02 : bad_plan / intent_gap (review_loop++)

    state EVAL_Q02 <<choice>>
    EVAL_Q02 --> DEV_WORKER_RUN : review_loop <= 2
    EVAL_Q02 --> ESCALATION_R_ROUTE_03 : review_loop > 2 (Q-02 cap)

    state ESCALATION_R_ROUTE_03 <<choice>>
    ESCALATION_R_ROUTE_03 --> ARCHITECT_DIAGNOSTIC : Design / contract / spec ambiguity
    ESCALATION_R_ROUTE_03 --> HALT_OPERATOR : Code / runtime / env block

    ARCHITECT_DIAGNOSTIC --> DEV_WORKER_RUN : Valid pro docs-only diagnostic -> resume
    ARCHITECT_DIAGNOSTIC --> HALT_OPERATOR : Human decision required

    HALT_OPERATOR --> [*] : status blocked|dropped (on_complete short-circuited + 3-pt diagnostic)

    ON_COMPLETE --> BUILT : close-story (11-step fail-fast) + Step 9 local commit (no git push)
    BUILT --> DONE : Human -> tickets.py mark done
    DONE --> [*]
```

#### **Table of Transitions, Guards, and Actions**

| Source State | Event / Guard | Target State | Action / Effect on Counters |
| :---- | :---- | :---- | :---- |
| `DEV_WORKER_RUN` | `bmad-dev-worker` batch complete | `GATE_POST_WORKER` | Systematic 0-token execution (`agent_check.py gate --profile post-worker`). |
| `GATE_POST_WORKER` | `passed == true` | `IN_REVIEW` | `consecutive_failures = 0`; launch `stage-diff` + T-D3 lenses. |
| `GATE_POST_WORKER` | `passed == false` | `EVAL_FIX_BUDGET` | Write `gate_verdict.json` (`worker_claim_contradicted` if applicable), `last_failure.json`, and run `agent_check.py fixer-guard --check`. |
| `EVAL_FIX_BUDGET` | `fixer-guard --check == exit 0` | `FIXER_RUN` | Call `fixer-guard --record-dispatch`, then sequentially dispatch a `bmad-fixer-worker` (`flash`, stateless, minimal digest). |
| `EVAL_FIX_BUDGET` | `fixer-guard --check == exit 2` (`HALT_OPERATOR_REQUIRED`) | `ESCALATION_R_ROUTE_03` | Immediate stop of automatic attempts (`consecutive_failures > 2` or `fixer_calls >= 3`). |
| `GATE_POST_FIXER` | `passed == true` | `IN_REVIEW` | `fixer-guard --record-outcome --success` (`consecutive_failures = 0`; cumulative `fixer_calls` preserved). |
| `GATE_POST_FIXER` | `passed == false` | `EVAL_FIX_BUDGET` | `fixer-guard --record-outcome --failure` (increment or reset to 1 on new cause); apply `bounce.py`. |
| `TRIAGE_PARENT` | No blocking finding (`OK` / `defer` / `false`) | `ON_COMPLETE` | Transition to `built` status; run 11-step `close-story` then local Step 9. |
| `TRIAGE_PARENT` | Targeted `patch` finding | `EVAL_FIX_BUDGET` | Bounded fix within remaining `fixer_calls` budget, then `post-fixer` re-verification. |
| `TRIAGE_PARENT` | `bad_plan` or `intent_gap` finding | `EVAL_Q02` | `review_loop_iteration += 1` (logged in `## Review Triage Log`). |
| `EVAL_Q02` | `review_loop_iteration <= 2` | `DEV_WORKER_RUN` / `EVAL_FIX_BUDGET` | Targeted resumption after plan or implementation adjustment. |
| `EVAL_Q02` | `review_loop_iteration > 2` (Q-02) | `ESCALATION_R_ROUTE_03` | Strict ORCIA cap (upstream BMAD iterations 3 to 5 are forbidden). |
| `ESCALATION_R_ROUTE_03` | Design, contract, or specification ambiguity | `ARCHITECT_DIAGNOSTIC` | Route to `bmad-architect-worker` (`research`, `pro`, `<= 20` turns, docs-only under `docs/` and `_bmad/`). |
| `ESCALATION_R_ROUTE_03` | Code, runtime, or environment block | `HALT_OPERATOR` | `status = blocked` (or `dropped`); Completion Guard skips `on_complete`; deliver 3-point diagnostic. |
| `ON_COMPLETE` | 11-step `close-story` green + Step 9 local commit + empty `git status --porcelain` | `DONE` (after human action) | Local `docs(tlr): ...` commit without `git push`; `built` → `done` transition only via `tickets.py`. |

<details>
<summary><strong>Expand detailed plain-text / ASCII state machine diagram</strong></summary>

```text
                       ┌───────────────────────────────────────────┐
                       │  INIT_EXECUTION (status: in-progress)     │
                       │  consecutive_failures = 0                 │
                       │  fixer_calls = 0                          │
                       │  review_loop_iteration = 0                │
                       │  .agent_check/story_intent.md (RO worker) │
                       └─────────────────────┬─────────────────────┘
                                             │ dispatch (Model="flash", <= 50 turns, <= 12 files/batch)
                                             ▼
                       ┌───────────────────────────────────────────┐
                       │  DEV_WORKER_RUN [BMAD | LLM]              │
                       │  bmad-dev-worker (zero context)           │
                       │  + scripts/agent_check.py impact          │
                       └─────────────────────┬─────────────────────┘
                                             │ worker return (untrusted claims / zero-trust)
                                             ▼
                       ┌───────────────────────────────────────────┐
                       │  GATE_POST_WORKER [ORCIA | DET] (0 token) │
                       │  agent_check.py gate --profile post-worker│
                       │  -> writes .agent_check/gate_verdict.json │
                       │     (+ worker_claim_contradicted flag)    │
                       └──────────┬───────────────────────┬────────┘
                                  │ PASS                  │ FAIL (writes last_failure.json)
                                  │                       ▼
                                  │         ┌─────────────────────────────────────────────┐
                                  │         │  EVAL_FIX_BUDGET [ORCIA | DET]              │
                                  │         │  agent_check.py fixer-guard --story <id>    │
                                  │         │  --check (max_consec<=2, fixer_calls<3)     │
                                  │         │  + bounce.py (ONLY_FAILED / STAGE1+2+FAIL)  │
                                  │         └───────┬──────────────────────────┬──────────┘
                                  │                 │                          │
                                  │                 │ exit 0                   │ exit 2
                                  │                 │                          │ (HALT_OPERATOR_REQUIRED)
                                  │                 ▼                          │
                                  │   ┌───────────────────────────────────┐    │
                                  │   │  FIXER_RUN [BMAD | LLM]           │    │
                                  │   │  fixer-guard --record-dispatch    │    │
                                  │   │  bmad-fixer-worker (flash)        │    │
                                  │   │  stateless, sequential (1 active),│    │
                                  │   │  1 attempt on minimal digest      │    │
                                  │   └─────────────────┬─────────────────┘    │
                                  │                     │                      │
                                  │                     ▼                      │
                                  │   ┌───────────────────────────────────┐    │
                                  │   │  GATE_POST_FIXER [ORCIA | DET]    │    │
                                  │   │  gate --profile post-fixer (isol.)│    │
                                  │   │  + fixer-guard --record-outcome   │    │
                                  │   └────────┬────────────────┬─────────┘    │
                                  │            │ PASS           │ FAIL         │
                                  │            │ (reset         └──────↺───────┘ (back to EVAL_FIX_BUDGET)
                                  │            │  consecutive=0)               │
                                  ▼            ▼                               │
                       ┌───────────────────────────────────────────┐           │
                       │  IN_REVIEW: STAGE_DIFF & T-D3 LENSES      │           │
                       │  1. [ORCIA|DET] stage-diff -> .agent_check│           │
                       │  2. [LLM] quick (flash) or thorough       │           │
                       │     (+ edge-case, verif-gap, arch-orcia)  │           │
                       └─────────────────────┬─────────────────────┘           │
                                             │                                 │
                                             ▼                                 │
                       ┌───────────────────────────────────────────┐           │
                       │  TRIAGE_PARENT (## Review Triage Log)     │           │
                       │  high / medium / low / false / maybe-false│           │
                       └──┬──────────────┬────────────────────┬────┘           │
                          │              │                    │                │
         no blockers      │        minor │           bad_plan │ / intent_gap   │
         (OK/defer/false) │        patch │                    ▼                │
                          │              │      ┌──────────────────────────┐   │
                          │              │      │  EVAL_Q02 (Parent)       │   │
                          │              │      │  review_loop_iteration++ │   │
                          │              │      └────┬────────────────┬────┘   │
                          │              │           │                │        │
                          │              │     <= 2  │          > 2   │ (Q-02) │
                          │              │           ▼                │        │
                          │              │    Replan / fix            │        │
                          │              │    (loop -> DEV/FIXER)     │        │
                          │              └───────↺ (to EVAL_FIX)      │        │
                          │                                           ▼        ▼
                          │                           ┌────────────────────────────────────┐
                          │                           │  ESCALATION_R_ROUTE_03 (cause)     │
                          │                           └────────┬──────────────────┬────────┘
                          │                                    │                  │
                          │             design / contract /    │                  │ code / runtime /
                          │             spec ambiguity         │                  │ env block
                          │                                    ▼                  ▼
                          │                     ┌────────────────────────┐  ┌─────────────────────────┐
                          │                     │ ARCHITECT_DIAGNOSTIC   │  │ HALT_OPERATOR           │
                          │                     │ bmad-architect-worker  │  │ status: blocked|dropped │
                          │                     │ (research, pro, <=20)  │  │ Completion Guard active │
                          │                     │ DOCS-ONLY (docs/,_bmad)│  │ (short-circuits 1..9)   │
                          │                     │ zero code, zero cmd    │  │                         │
                          │                     └───────────┬────────────┘  │ 3-point diagnostic:     │
                          │                                 │               │ 1. command + error      │
                          │                                 ▼               │ 2. root cause           │
                          │                        Resume parent plan       │ 3. attempts + block     │
                          │                        or HALT operator         └─────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────┐
│  ON_COMPLETE (status: built — Completion & Base Guards)  │
│  1. close-story (11-step fail-fast): ruff-check ->         │
│     ruff-format -> pre-merge-fast -> budget -> full ->     │
│     pre-merge (--reuse-fast-verdict) -> token-report ->    │
│     TLR -> site:sync -> check_docs (auto README sync) ->   │
│     site:check                                             │
│  2. Step 9: selective local commit + empty git status    │
└─────────────────────────────┬────────────────────────────┘
                              │ exclusive human validation:
                              │ _bmad/method/scripts/tickets.py mark <dir> <ref> done
                              ▼
                  ┌───────────────────────┐
                  │  DONE (terminal state)│
                  └───────────────────────┘
```

</details>

### **6.4 Attention Budgets and Anti-Drift Guardrails**

Dedicated linters executed starting in Stage 1 and in `pre-merge` prevent silent instruction degradation:

* **`scripts/check_agent_rules.py`**: verifies that `AGENTS.md` stays `<= 4,096 B`, that the cumulative unique volume of *always-on* rules (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agents/rules/*.md` after recursive `@[...]` expansion and cycle detection) stays `<= 20,480 B` (safety margin under Antigravity's `24,000 B` truncation ceiling), that no `<truncated` marker appears, and that every `[R-<GROUP>-<NN>]` identifier is globally unique across *always-on* rules and playbooks.
* **`scripts/lint_agent_governance.py`**: blocks any reappearance of retired v6 tokens (`verifier.md`, `orchestrator.md`, `.agents/bmad-custom`, `[[workflow.review_layers]]`), checks for zero numeric drift of `diff-cover` and Tier-1 thresholds across docs/CI/scripts relative to `guardrails_config.py`, and runs `resolve_config.py --check` and `resolve_customization.py --check` on all team files under `_bmad/custom/`.
* **`scripts/lint_spine.py`**: mechanically verifies `ARCHITECTURE-SPINE.md` (zero `TBD`/`TODO`/`similar to AD-n`, monotonicity and uniqueness of `AD-n`, mandatory `Binds`/`Prevents`/`Rule` fields, version pinning in `## Stack`).

> **Key Takeaway (Part I §6):** Cap repair and review loops deterministically via `fixer-guard` and `Q-02`, route ambiguities cleanly via `R-ROUTE-03`, and keep always-on instructions safely below truncation limits.

## **7. Deterministic Tooling Chain (`agent_check.py`) and Cost Telemetry**

> ### Section Brief
>
> - **The Problem:** Hung or chatty subprocesses flood agent context, redundant full test suites waste wall-clock minutes on every small edit, partial E2E shards silently pass when specs go unexecuted, and transcript telemetry misses multi-session `Q-08` costs, `*-xhigh` weights, or concurrent `split-brain` turns.
> - **Chosen Response:** A unified deterministic engine (`agent_check.py`) combining bounded subprocess execution (`300 s`, `80`-line stdout cap), SHA-256 worktree receipts + `bounce.py`, static AST reverse-import impact selection, fail-closed Playwright sharding, and multi-session `agent_token_report.py` auditing.
> - **Key Benefits:**
>   - **Fast, bounded feedback:** Valid receipts emit one-line `SKIP`s, `bounce.py` reruns only failing checks when code is unchanged, and raw logs offload cleanly to `.agent_check/logs/`.
>   - **Fail-closed E2E reliability:** Missing specs or malformed JSON in any Playwright shard fail the run explicitly.
>   - **End-to-end cost & anomaly visibility:** Accurate `Q-08` Plan+Exec aggregation, `*-xhigh` → `deep` weighting (`3.0×`), and `step_index_inversions` alerts.

### **7.1 Bounded Execution, SHA-256 Receipts, and Bounce Rule**

* **Bounded execution (`bounded_exec.py`)**: each subprocess runs in a dedicated session (`start_new_session=True`) with `timeout_s=300` and a `10 s` `SIGTERM -> SIGKILL` grace period. Raw output is offloaded to `.agent_check/logs/`, repetitive noise (React `act(...)` warnings, `localStorage`, banners) is filtered, and stdout is capped at `<= 80` lines × `<= 200` columns with `STATUS` and `LOG:` footers.
* **Deterministic split receipts (`receipts.py`) and fast-verdict reuse**: `receipts.py` separates `compute_code_digest` (Git index, code/test contents, `.venv` distributions, `pnpm-lock.yaml`, Python/Node versions, `ORCIA_*` hash, `PYTHONPATH`, and `scripts/`) from `compute_docs_digest` so docs-only edits never invalidate code receipts (`static`, `full-unit`, `full-pg18`, `full-vitest`, `full-diff-cover`). In `close-story`, `pre-merge` passes `--reuse-fast-verdict` when `compute_code_digest` matches `pre-merge-fast`.
* **Bounce rule (`bounce.py`)**: if the last recorded failure (`.agent_check/state/last_failure.json`) concerns a state where no non-docs file has changed, re-running executes only the failing check (`ONLY_FAILED_CHECK`, or even only the failing test files resolved from JUnit XML); if code was modified, it chains Stage 1 (`static`) + Stage 2 (`impact`) + the originally failing check (`STAGE1_STAGE2_AND_FAILED`).

> **Concrete Scenario (`receipts` + `bounce`):** Suppose `static` already passed on the current worktree and `full-unit` failed on a single test file. Re-running without code edits skips `static` via its SHA-256 receipt (`SKIP`) and executes `ONLY_FAILED_CHECK` on that failing test file; once you edit Python code to fix it, `bounce.py` switches to `STAGE1_STAGE2_AND_FAILED` so static checks and impacted tests re-verify before clearing the failure.

### **7.2 Static AST Impact Selection and Fail-Closed Playwright Sharding**

* **Impact selection (`impact.py`)**: builds the Python AST reverse-import graph, filters *barrel* hubs (`barrel_hub_modules`) to avoid combinatorial explosion while triggering dedicated *smoke tests* when a composition hub is touched, propagates FastAPI router prefixes, maps `infra/migrations/` to Alembic PG18 tests, includes the 6 permanent audits (`DEFAULT_ALWAYS_RUN_AUDITS`, including `test_story_4_1a_bimodal_sandbox_and_roles.py`), triggers the connector protocol guard (`tests/unit/connectors/test_connector_protocol_and_write_preview.py` on any `connector`-matching path), and resolves impacted Vitest packages (`vitest related`). Optional deterministic GitNexus local API calls (`scripts/agent_check_lib/gitnexus_client.py`) run fail-open at 0 tokens inside `phase0`, `scout_pack.py`, and `stage-diff` — distinct from GitNexus MCP tool calls in the LLM loop, which remain forbidden.
* **Playwright sharding (`playwright_shards.py`)**: runs E2E specs across N isolated shards (dedicated web/API ports and state files per shard, `--retries=0`, `--reporter=json`) and fails *fail-closed* if any shard fails, times out, produces malformed JSON, or leaves expected specs unexecuted (`missing_specs`).

### **7.3 Weighted Cost Model and Transcript Auditing (`agent_token_report.py`)**

Strictly a dev-only tool (never run in CI), `scripts/agent_token_report.py` aggregates JSONL transcripts of one or more root conversations and their subagents (`sender=<parent_uuid>`), then computes the normalized weighted cost (`1.0` = 1 fresh input token on a `quick` model) backed by the BMAD catalog `.agents/skills/bmad/assets/model-catalog.toml`:

* **Multi-session Q-08 aggregation, `--plan`, `--project-id`, and default brain fallback**: `--conv` accepts repeated or comma-separated UUIDs (`--conv <plan_uuid>,<exec_uuid>`, also forwarded by `close-story`), `--plan` reads `plan_conv_id` from frontmatter, and `--project-id` rolls up all conversations for a project/epic (including post-close and Git maintenance threads) while deduplicating shared subagents. When `ORCIA_TRANSCRIPTS_DIR` is unset and `--conv` or `--project-id` is explicitly passed, `agent_token_report.py` falls back automatically to `~/.gemini/antigravity/brain` if that directory exists before emitting `SKIP`.
* **Dynamic `*-xhigh` tier promotion**: `scripts/agent_check_lib/model_catalog.py` (`classify_catalog_model`) automatically classifies any `xhigh`-suffixed model (e.g., `gemini-4-hydrogen-tiered-xhigh`) in the `deep` tier (`3.0×`) without modifying upstream `.agents/skills/bmad/assets/model-catalog.toml` (1:1 parity preserved with `FALLBACK_MODEL_CATALOG`).
* **Split-brain (`step_index_inversions`) and cache-cliff (`cliff_excess_wtu`, `25k` threshold) telemetry**: `scripts/agent_check_lib/token_parser.py` counts non-monotonic `step_index` transitions (`step_index_inversions`) and flags KV-cache cliffs starting at `KV_CLIFF_FRESH_MIN = 25_000` fresh tokens (`< 20%` cache hit rate, catching sub-50k cold handoff cliffs); `agent_token_report.py` computes and exposes `cliff_excess_wtu` in JSON and Markdown reports alongside the `> WARNING: Split-brain transcript detected` banner whenever an inversion is detected.

| Cost Parameter / Tier | Default Weight | Notes |
| :---- | :---- | :---- |
| Fresh input token (`fresh_input`) | `1.00×` | Normalization baseline |
| Cached input token (`cached_input`) | `0.10×` | Direct measure of Q-08 savings |
| Output token (`output`) | `4.00×` | Generation weighting |
| `router` tier | `0.5×` | e.g., `gemini-decision`, `jev` |
| `quick` tier (alias `flash`) | `1.0×` | e.g., `gemini-flash`, `claude-haiku`, `gpt-mini` |
| `standard` tier | `1.5×` | e.g., `claude-sonnet`, `claude-opus`, `gemini-neon` |
| `deep` tier (alias `pro`) | `3.0×` | e.g., `gemini-pro`, `gemini-carbon`, `claude-fable`, `gpt-astra` + `*-xhigh` models |
| Unrecognized model (`unknown`) | `1.0×` | Explicitly flagged in `unrecognized_models` |

> **Key Takeaway (Part I §7):** Offload execution noise to `.agent_check/logs/`, trust SHA-256 receipts and AST impact to avoid redundant reruns, and audit multi-session Q-08 and split-brain telemetry via `agent_token_report.py`.

## **8. Git Topology, Worktrees, and Tooling Isolation**

> ### Section Brief
>
> - **The Problem:** Running parallel stories in linked Git worktrees breaks relative `_bmad/` paths, risks mutating personal configs in the main checkout, and causes shared Python virtualenvs to import code from the wrong branch.
> - **Chosen Response:** Track `_bmad/` in Git (resolved automatically via `.git` → `commondir` with read-only fallback to main `*.user.toml`) and bootstrap each worktree idempotently with `scripts/init_worktree.sh` proxy shims that prepend the active worktree's `PYTHONPATH`.
> - **Key Benefits:**
>   - **Safe parallel stories:** Multiple worktrees run isolated tests, `mypy`, and `alembic` checks concurrently without cross-branch contamination.
>   - **Zero main-checkout pollution:** Local `.secrets.baseline` and `*.user.toml` links leave the primary checkout untouched.

In BMAD v7.2, `_bmad/` is tracked in Git and is never symlinked as a whole. In a linked Git worktree:

* BMAD scripts (`config_utils.py`, `tickets.py`) automatically resolve the `_bmad/` root via `.git` → `gitdir` → `commondir`, and fall back (read-only) to personal `*.user.toml` files from the main checkout if they are absent from the worktree.
* `scripts/init_worktree.sh` idempotently configures a proxy `.venv` directory containing executable shims (`python`, `pytest`, `alembic`, `lint-imports`, `coverage`, `diff-cover`, `uvicorn`, `dramatiq`, `mutmut`, `mypy`) that dynamically prepend `PYTHONPATH` to the **current worktree's** sources (and not the main checkout), while linking `.secrets.baseline` and any `_bmad/custom/*.user.toml` without ever mutating the main checkout.

> **What Breaks Without Worktree Isolation:** If a worker in `worktree-feat-b` invokes the main checkout's `.venv/bin/pytest` without `init_worktree.sh` shims, editable installs resolve `orcia_core` from `main` instead of `worktree-feat-b` — producing false green tests against stale code.

> **Key Takeaway (Part I §8):** Never share a raw `.venv` or symlink `_bmad/` across worktrees; initialize every worktree with `scripts/init_worktree.sh` so shims always bind `PYTHONPATH` to the active branch.

---

# **Part II — Multi-Project Guide for `bmod-eng-guardrails`**

## **1. Current Architecture and Exact Scope of `bmod-eng-guardrails`**

> ### Section Brief
>
> - **The Problem:** Hardwiring BMAD workflow hooks directly to repository-specific Python scripts couples methodology to one codebase and hides which parts are portable versus host-specific.
> - **Chosen Response:** `bmod-eng-guardrails` (`7.2.0`) isolates the **configuration and CLI interface layer** (`bmod.toml`, `_bmad/custom/eng-guardrails.toml`, `eng_guardrails_cli.py`, `guardrails_config.py`) from the **host repository's check implementations** under `scripts/`.
> - **Key Benefits:**
>   - **Single stable integration seam:** BMAD workflows call one predictable adapter without embedding raw local paths.
>   - **Honest reuse boundary:** Teams see immediately what is portable today (`CFG`/CLI) vs. what still delegates to host `scripts/`.

`bmod-eng-guardrails` (version `7.2.0`, module code `eng-guardrails`) is a BMAD v7.2 module located in `.agents/skills/bmod-eng-guardrails/` that exposes zero-token deterministic guardrails through a lightweight CLI adapter (`scripts/eng_guardrails_cli.py`, copied to `_bmad/eng-guardrails/scripts/eng_guardrails_cli.py` by `bmad setup`).
**Current portability status (important)**: as shipped today, `bmod-eng-guardrails` is explicitly an **internal ORCIA adapter** (`update_source = "file:./.agents/skills"`, `skills = []`, dependency `bmad-build >= 7.0.0`) that dispatches its commands to the host repository's local scripts under `scripts/`. It already cleanly separates:

> 1. **The configuration and interface layer** (portable, TOML-driven via `bmod.toml`, `_bmad/custom/eng-guardrails.toml`, and `guardrails_config.py`).
> 2. **The check implementation layer** (currently coupled to Python scripts located in ORCIA's `scripts/`).

### **Module Structure**

```text
.agents/skills/bmod-eng-guardrails/
├── bmod.toml                         # Module metadata, defaults & config_questions
├── customize.toml                    # [workflow] surface (config_file, hooks, persistent_facts)
├── SKILL.md                          # Required registration (not directly invocable)
├── README.md                         # Scope contract and subcommands
├── help/routing.toml                 # BMAD Help routing to bmad-build / eng_guardrails_cli.py
├── assets/eng-guardrails.example.toml# Project configuration template
└── scripts/eng_guardrails_cli.py     # CLI adapter (11 subcommands)
```

> **Key Takeaway (Part II §1):** Today `bmod-eng-guardrails` is a clean interface adapter decoupling BMAD hooks from host `scripts/`, establishing the boundary needed for standalone packaging later.

## **2. CLI Contract and Configuration Resolution**

> ### Section Brief
>
> - **The Problem:** Inconsistent script invocations, wrong Python interpreter selection (`.venv` vs. system), and shadowed threshold keys across TOML layers cause subtle drift between local runs and CI.
> - **Chosen Response:** A unified **11-subcommand CLI wrapper** (`eng_guardrails_cli.py`, auto-resolving `.git`, `.venv/bin/python`, and `PYTHONPATH`, failing closed with `exit 2` if a target script is missing) paired with a deterministic **5-level resolution chain** (`guardrails_config.py`) and layer-by-layer alias normalization.
> - **Key Benefits:**
>   - **Predictable cross-environment execution:** Every hook resolves the right repo root and virtualenv automatically.
>   - **Zero unintended shadowing:** Higher TOML layers (`--config` → `_bmad/custom/eng-guardrails.toml` → `config.toml` → defaults) override cleanly, even across legacy `max_unit_test_s` / `unit_test_budget_s` aliases.

### **2.1 The 11 Subcommands of `eng_guardrails_cli.py`**

The adapter automatically resolves the repository root (`.git` or `scripts/agent_check.py`), selects `.venv/bin/python` if present (otherwise `sys.executable`), injects the root into `PYTHONPATH`, and forwards all arguments after the subcommand verbatim (explicit `exit 2` if the target script is absent from the host repository).

| Subcommand | Target Script in Host Repository | Lifecycle Usage |
| :---- | :---- | :---- |
| `preflight` | `scripts/preflight_story_scope.py` | Phase 0 — `max_story_files` check, fail-closed `> 1,600` tokens (excl. `## Review Triage Log`) unless `--allow-oversize --reason`, and `*-plan.md` `plan_conv_id` + `AD-17` schema validation |
| `scout` | `scripts/scout_pack.py` | Phase 0 — AST pack generation and Tier-1 detection |
| `gate` | `scripts/agent_check.py gate` | Step 3 (`post-worker`, `post-fixer`) and closure (`pre-merge`) |
| `lint-tests` | `scripts/lint_tests.py` | Stage 1 & gate — AST anti-padding, naming, mocks, Playwright |
| `lint-rules` | `scripts/check_agent_rules.py` | Stage 1 & `pre-merge` — `AGENTS.md` / always-on budgets and IDs |
| `lint-governance` | `scripts/lint_agent_governance.py` | Stage 1 & `pre-merge` — threshold drift, v6 tokens, BMAD v7.2 TOML |
| `lint-spine` | `scripts/lint_spine.py` | Stage 1 & `pre-merge` — mechanical `ARCHITECTURE-SPINE.md` integrity |
| `budget` | `scripts/agent_check.py budget` | Closure — `--no-cov` wall-clock budgets and `<= 1.0 s / test` |
| `stage-diff` | `scripts/agent_check.py stage-diff` | Step 4 — filtered diff staging under `.agent_check/tmp/` |
| `token-report` | `scripts/agent_token_report.py` | Closure — JSON/Markdown telemetry and weighted cost |
| `generate-tlr` | `scripts/generate_story_tlr.py` | Closure — 0-token *Tech Lead Report* generation |

Quick adapter check:

```bash
.venv/bin/python _bmad/eng-guardrails/scripts/eng_guardrails_cli.py --list
```

### **2.2 Configuration Resolution Chain (`guardrails_config.py`)**

`scripts/agent_check_lib/guardrails_config.py` resolves thresholds and selectors across 5 levels (first defined wins):

> 1. Explicit `--config <path.toml>` file (root key or `[eng-guardrails]` / `[guardrails]` / `[modules.eng-guardrails]` table)
> 2. `_bmad/custom/eng-guardrails.toml` (dedicated team file, recommended)
> 3. `_bmad/custom/config.toml` → `[modules.eng-guardrails]` table
> 4. `_bmad/config.toml` → `[modules.eng-guardrails]` table (populated by `bmad setup` from `config_defaults` and `config_questions`)
> 5. Default constants in `guardrails_config.py` (ORCIA values)

*Alias normalization*: `unit_test_budget_s` (canonical `bmod.toml` key) and `max_unit_test_s` (internal legacy key) are normalized layer by layer so that a higher layer cleanly overrides a lower layer without unintended shadowing.

> **Key Takeaway (Part II §2):** Always invoke guardrails through the 11-subcommand CLI or `guardrails_config.py` so repo root, `.venv`, and 5-level TOML precedence behave identically everywhere.

## **3. Parameter Catalog and Stack Adaptation**

> ### Section Brief
>
> - **The Problem:** Guardrails built for a Python + TypeScript monorepo fail on pure frontend (`ts-react`), Java/Quarkus, or Go repositories if exclusions, module hubs, and risk domains remain hardcoded.
> - **Chosen Response:** Expose a clear **11-parameter TOML catalog** in `_bmad/custom/eng-guardrails.toml` and stack profiles (`python-ts`, `ts-react`, `java-quarkus`, `go`) that reuse language-agnostic governance/diff/telemetry tools while swapping only the stack's linter, test runner, and Cobertura coverage export.
> - **Key Benefits:**
>   - **Immediate polyglot governance:** Rules, attention budgets, `stage-diff`, `token-report`, and `generate-tlr` work out of the box on any stack.
>   - **Stack-accurate enforcement:** Each repo tunes `diff_excludes`, `barrel_hub_modules`, and `[tier1_domain_specs]` declaratively.

### **3.1 Full Parameter Reference**

| TOML Key | `bmod.toml` Source | Default | Direct Consumers |
| :---- | :---- | :---- | :---- |
| `stack` | `config_questions` (team) | `"python-ts"` | Stack routing / project metadata |
| `diff_cover_min` | `config_questions` (team) | `80` | `coverage_gate.py`, `gate_runner.py`, `stages.py`, `lint_agent_governance.py` |
| `tier1_branch_min` | `config_defaults` | `80.0` | `coverage_gate.py`, `tier1_risk.py`, `lint_agent_governance.py` |
| `max_story_files` | `config_questions` (team) | `15` | `preflight_story_scope.py` |
| `unit_test_budget_s` | `config_questions` (team) | `1.0` | `budgets.py` (takes precedence over `scripts/test_budgets.json` if defined) |
| `max_mocks_per_test` | `config_defaults` | `10` | `lint_tests.py` / `anti_padding.py` |
| `max_agents_bytes` | `config_defaults` | `4096` | `check_agent_rules.py`, `lint_agent_governance.py` |
| `max_always_on_bytes` | `config_defaults` | `20480` | `check_agent_rules.py`, `lint_agent_governance.py` |
| `diff_excludes` | Optional (`eng-guardrails.toml`) | 6 ORCIA globs | `stage_diff.py`, `ai_lint.py` |
| `barrel_hub_modules` | Optional (`eng-guardrails.toml`) | 13 ORCIA hubs | `impact.py` |
| `[tier1_domain_specs]` | Optional (`eng-guardrails.toml`) | 4 ORCIA domains | `tier1_risk.py`, `coverage_gate.py`, `scout_pack.py` |

### **3.2 Recommended Target Profiles by Stack (`_bmad/custom/eng-guardrails.toml`)**

The `stack` field in `bmod.toml` explicitly provides `python-ts`, `ts-react`, `java-quarkus`, and `go` profiles. Below is how to adapt `_bmad/custom/eng-guardrails.toml` to another repository:

#### **Profile A — `python-ts` Monorepo (ORCIA-style, operational immediately)**

```toml
stack = "python-ts"
diff_cover_min = 80
tier1_branch_min = 80.0
max_story_files = 15
unit_test_budget_s = 1.0
max_mocks_per_test = 10
max_agents_bytes = 4096
max_always_on_bytes = 20480
diff_excludes = [
  "packages/api-client/src/generated/**",
  "packages/api-client/openapi.json",
  "pnpm-lock.yaml",
  "uv.lock",
]
barrel_hub_modules = ["my_app", "my_app.api", "my_app.core"]

[tier1_domain_specs]
auth_iam = ["my_app/auth/", "my_app/rbac/"]
billing_tx = ["my_app/billing/ledger.py"]
```

#### **Profile B — `ts-react` Frontend / BFF**

* **Directly reusable (language-agnostic)**: `check_agent_rules.py`, `lint_agent_governance.py`, `lint_spine.py`, `stage_diff.py`, `agent_search.py`, `agent_token_report.py`, `generate_story_tlr.py`, `playwright_shards.py`.
* **To adapt in the host repository**: `diff_excludes` (`dist/**`, `coverage/**`, `pnpm-lock.yaml`, `*.gen.ts`), `barrel_hub_modules = []`, replacing `pytest`/`mypy`/`ruff` steps in `gate_runner.py` with `eslint`, `tsc --noEmit`, `vitest --coverage` (Cobertura XML format compatible with `diff-cover` and `tier1_risk.py`).

#### **Profile C — `java-quarkus` (e.g., Microservices / Keycloak) or `go` Backend**

* **Directly reusable**: all BMAD governance (`rules.toml`, `bmad-build*.toml`, `bmad-code-review.toml`), attention budgets (`check_agent_rules.py`), drift checking (`lint_agent_governance.py`), `lint_spine.py`, `stage-diff`, `token-report`, and `generate-tlr`.
* **To wire in `gate_runner.py` / `coverage_gate.py`**:
  * **Java/Quarkus**: `diff_excludes = ["target/**", "**/generated-sources/**"]`, JaCoCo coverage export converted or read as Cobertura XML to feed `diff-cover` / `tier1_domain_specs` (`"src/main/java/.../security/"`), `mvn test` / `spotless:check` / `archunit` replacing `ruff` / `mypy` / `lint-imports`.
  * **Go**: `diff_excludes = ["vendor/**", "**/*.pb.go", "go.sum"]`, `golangci-lint`, `go test -race -coverprofile=...` converted to Cobertura (`gocover-cobertura`) to reuse `diff-cover` and `tier1_domain_specs` domains.

> **Key Takeaway (Part II §3):** Keep governance, diff staging, TLR, and telemetry shared across stacks; adapt only `diff_excludes`, `tier1_domain_specs`, and Cobertura-compatible test/lint runners per language.

## **4. Deployment Guide in a New Project**

> ### Section Brief
>
> - **The Problem:** Onboarding a new monorepo, polyrepo, or worktree environment without a repeatable bootstrap sequence leads to broken TOML merges, accidental parent inheritance, or unvalidated rules failing mid-story.
> - **Chosen Response:** A **6-step monorepo installation sequence** (`bmad setup`, `standalone = true`, `eng-guardrails.toml`, `_bmad/custom/` overrides, and pre-commit schema checks) plus explicit patterns for shared-parent polyrepos, distributed polyrepos (`git config bmad.workspace`), and parallel worktrees.
> - **Key Benefits:**
>   - **Verified first-commit readiness:** `resolve_config.py --check`, `resolve_customization.py --check`, `lint-rules`, and `lint-governance` catch misconfigurations before any story starts.
>   - **Clean multi-repo scaling:** Team rules inherit cleanly without duplicating cross-cutting policies.

### **4.1 Installation in a Single Repository (*Monorepo*)**

> 1. **Install BMAD v7.2 modules** (`core-tools`, `method`) and copy `.agents/skills/bmod-eng-guardrails/` into the target repository (or point `update_source` to a dedicated internal Git repository).
> 2. **Run `bmad setup`**: setup installs `_bmad/scripts/`, copies `eng_guardrails_cli.py` into `_bmad/eng-guardrails/scripts/`, asks the 4 questions (`stack`, `diff_cover_min`, `max_story_files`, `unit_test_budget_s`), and initializes `_bmad/config.toml`.
> 3. **Enable isolation if needed**: in `_bmad/custom/config.toml`, set `standalone = true` if the repository must not inherit from a parent `_bmad/`, and define `output_folder`.
> 4. **Create `_bmad/custom/eng-guardrails.toml`** from `.agents/skills/bmod-eng-guardrails/assets/eng-guardrails.example.toml`, replacing `diff_excludes`, `barrel_hub_modules`, and `[tier1_domain_specs]` with the project's values.
> 5. **Deploy governance overrides** under `_bmad/custom/` (`rules.toml`, `bmad-build.toml`, `bmad-build-auto.toml`, `bmad-code-review.toml`, `bmad-review.toml`) and create `docs/agent-playbooks/GOVERNANCE-SSOT.md` + an `AGENTS.md <= 4,096 B` via `bmad-project-context`.
> 6. **Validate TOML schemas** before the first commit:

```bash
uv run _bmad/scripts/resolve_config.py --project-root . --root .agents/skills --check
uv run _bmad/scripts/resolve_customization.py --project-root . --skill .agents/skills/bmad-build --check
.venv/bin/python _bmad/eng-guardrails/scripts/eng_guardrails_cli.py lint-rules
.venv/bin/python _bmad/eng-guardrails/scripts/eng_guardrails_cli.py lint-governance
```

### **4.2 Multi-Repository (*Polyrepo*) Topologies and Worktrees**

BMAD v7.2 natively supports three multi-repository layouts:

| Topology | `_bmad/` Location | Inheritance Behavior | `bmod-eng-guardrails` Watchout |
| :---- | :---- | :---- | :---- |
| **Shared-parent polyrepo** | Parent directory above sibling repositories | Each repository inherits team rules (`rules.toml`, `config.toml`) and can layer its own `_bmad/custom/eng-guardrails.toml`. | Global thresholds (e.g., `diff_cover_min`, `max_agents_bytes`) live in the parent; selectors (`diff_excludes`, `tier1_domain_specs`, `barrel_hub_modules`) stay per repository. |
| **Distributed polyrepo** | Dedicated workspace folder + `git config bmad.workspace <path>` in each repo | Automatic resolution via the shared Git config without duplicating cross-cutting rules. | Install skills globally or per repository for harnesses that stop discovery at `.git` (e.g., Antigravity). |
| **Parallel worktrees** | `_bmad/` tracked in Git; `commondir` resolves the main checkout | Read-only fallback to `*.user.toml` in the main checkout; never a global symlink on `_bmad/`. | Run an equivalent of `scripts/init_worktree.sh` per worktree to isolate `PYTHONPATH` and `.venv` shims. |

> **Key Takeaway (Part II §4):** Validate every new monorepo, polyrepo, or worktree setup with `--check`, `lint-rules`, and `lint-governance` before running the first build.

## **5. Current Portability Limits and Decoupling Roadmap**

> ### Section Brief
>
> - **The Problem:** Assuming an internal adapter is already plug-and-play hides real ORCIA couplings (`scripts/` dispatch, hardcoded module lists, Python/TS gate commands, playbook paths, and local `file:` install source).
> - **Chosen Response:** Document all **5 concrete couplings** explicitly alongside targeted decoupling actions: packaging agnostic scripts into an installable package, moving ORCIA defaults/ratchets into config, declaring `[[gate.profiles.<name>]]` in TOML, parameterizing doc/spine paths, and publishing to an internal Git release repo.
> - **Key Benefits:**
>   - **Zero adoption surprises:** Engineering teams know the exact extraction cost before adopting `bmod-eng-guardrails` elsewhere.
>   - **Incremental roadmap:** Agnostic tooling can be packaged first without waiting for every stack adapter.

To evolve from the current **internal ORCIA adapter** to a **standalone distributable BMOD module** across an organization's projects, five explicit couplings present in the current codebase must be removed:

| Current Observed Coupling | Location | Recommended Decoupling Action |
| :---- | :---- | :---- |
| **Dispatch to host repository `scripts/`** | `eng_guardrails_cli.py` (`SUBCOMMAND_SCRIPTS` points to `scripts/*.py`) | Package the agnostic scripts (`guardrails_config.py`, `bounded_exec.py`, `stage_diff.py`, `check_agent_rules.py`, `lint_spine.py`, `token_parser.py`, `agent_token_report.py`, `tlr_generator_lib`) into a versioned Python package (`orcia-eng-guardrails` or `bmod-eng-guardrails/scripts/`), and keep only the stack plugin in the host repository. |
| **Hardcoded ORCIA defaults and modules** | `tier1_risk.py` (`TIER1_WAVE1_HARDENED_MODULES`, `TIER1_MODULE_RATCHET_FLOORS`), `static_gates.py` (`TS_PACKAGE_FILTERS`, `orcia-*`), `gate_runner.py` (`_FULL_MYPY_PKGS`, `tests/unit/test_*` audits), `impact.py` (`DEFAULT_ALWAYS_RUN_AUDITS`, `_LIFESPAN_HUB_MODULES`) | Move package lists, mandatory audits, hardened modules, and ratchets into `_bmad/custom/eng-guardrails.toml` (or `scripts/ratchets.toml`) with empty defaults outside ORCIA. |
| **Python/TS-specific gate commands** | `gate_runner.py` (`ruff`, `mypy`, `lint-imports`, `pnpm site:check`) | Introduce a declarative `[[gate.profiles.<name>]]` table in `eng-guardrails.toml` (or per-stack adapters: `python-ts`, `ts-react`, `java-quarkus`, `go`) while keeping the single `gate_verdict.json` JSON contract. |
| **Hardcoded playbook and spine paths** | `rules.toml`, `bmad-code-review.toml`, `gate_contracts.py` (`docs/architecture/ARCHITECTURE-SPINE.md`, `docs/agent-playbooks/layers/*.md`) | Parameterize `spine_workspace`, `governance_ssot`, and `layer_playbooks` under `[modules.eng-guardrails]` to remove any reference to the ORCIA slug. |
| **Local `file:./.agents/skills` source** | `bmod-eng-guardrails/bmod.toml` | Publish the module to an internal Git repository (`github:<org>/bmod-eng-guardrails/skills`) with `stamp_release.py` and `validate_manifests.py` in CI to gain `bmad status` and `npx skills update`. |

> **CLI Evolution Note**: `eng_guardrails_cli.py` currently exposes 11 subcommands; the local ORCIA commands `close-story` and `fixer-guard` (currently hosted directly by `scripts/agent_check.py`) are natural candidates for future exposure in the BMOD CLI during the decoupling phase.

> **Key Takeaway (Part II §5):** Extracting the agnostic Python core into a versioned package and making gate profiles and spine/playbook paths declarative turns `bmod-eng-guardrails` into a true standalone org-wide module.

## **6. Multi-Project Adoption Checklist**

> ### Section Brief
>
> - **The Problem:** Enabling autonomous or hybrid workflows in production before verifying module alignment, TOML schemas, rule budgets, diff exclusions, and closure artifacts causes preventable failures on the first real story.
> - **Chosen Response:** A mandatory **7-item pre-flight checklist** verifying `bmad status`, `--check` schema validation, complete `eng-guardrails.toml` keys, `lint-rules` / `lint-governance`, `stage-diff`, and one full end-to-end pilot `bmad-build` story.
> - **Key Benefits:**
>   - **High-confidence go-live:** Every guardrail, verdict artifact, token report, and 0-token TLR is proven end-to-end before team-wide rollout.

Before enabling the hybrid agentic strategy in production on a new project, verify the following 7 items:

* `[ ]` `bmad status` returns `current: true` with `core-tools`, `method`, and `eng-guardrails` at aligned versions.
* `[ ]` `resolve_config.py --check` and `resolve_customization.py --check` return `ok: true` and 0 errors across all skills targeted by `rules.toml`.
* `[ ]` `_bmad/custom/eng-guardrails.toml` explicitly defines `stack`, `diff_cover_min`, `tier1_branch_min`, `max_story_files`, `unit_test_budget_s`, `diff_excludes`, and `[tier1_domain_specs]`.
* `[ ]` `eng_guardrails_cli.py lint-rules` confirms `AGENTS.md <= 4,096 B`, total always-on `<= 20,480 B`, and zero duplicate `[R-*-NN]` identifiers.
* `[ ]` `eng_guardrails_cli.py lint-governance` confirms zero threshold drift between `GOVERNANCE-SSOT.md`, CI, and `eng-guardrails.toml`.
* `[ ]` `eng_guardrails_cli.py stage-diff --base HEAD~1` produces a clean filtered diff under `.agent_check/tmp/` excluding generated files and lockfiles.
* `[ ]` A complete `bmad-build` cycle on a pilot story produces a valid `.agent_check/gate_verdict.json` (`passed: true`), an `.agent_check/token_report.json` (if transcripts are available), and a 0-token generated TLR validated by the documentation check.

> **Key Takeaway (Part II §6):** Do not declare rollout complete until all 7 checklist items and one full pilot `bmad-build` story produce a green `gate_verdict.json`, `token_report.json`, and validated TLR.

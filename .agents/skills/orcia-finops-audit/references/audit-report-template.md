# ORCIA FinOps Audit Report Template

Use this canonical structure for every FinOps audit so reports stay compact, comparable across waves, and reproducible at zero cost.

- **Length budget:** `<= 1,500` words (single conversation) / `<= 2,500` words (project or epic).
- **Source of truth:** Copy exact numbers directly from `scripts/agent_finops_audit.py` output. Never invent estimates without labeling them `Est.`.

---

```markdown
# FinOps Audit — <Target Label>

> **Scope:** `<conv_uuid(s) | project_name | epic>` (`<root>` root, `<subagents>` subagents, `<turns>` LLM turns)
> **Workspace DB:** `<workspace_project_id>` (`<N>` total convs in DB)
> **Reproduce:** `<exact scripts/agent_finops_audit.py command>`
> **Self-Audit Footprint:** `<turns>` turns, `<peak>` peak context, `<wtu>` WtU (optional)

## 1. Executive Scorecard

| Metric | Observed | Wave 3 Target / Baseline | Status |
| :--- | ---: | ---: | :--- |
| **Total `WtU`** | `<value>` | — | `<INFO>` |
| **`WtU / story`** | `<value or N/A>` | `<= 3.79M WtU` | `<PASS/FAIL/N/A>` |
| **`WtU / 1k LOC`** | `<value or N/A>` | — | `<INFO/N/A>` |
| **Cache Hit %** | `<value>%` | `> 90%` ideal | `<PASS/WARN>` |
| **`deep` (`3.0x`) share** | `<value>%` | `<= 7.0%` (`6.1%` baseline) | `<PASS/FAIL>` |
| **`cliff_excess_wtu`** | `<value>` (`<count>` cliffs) | `0` target | `<PASS/WARN>` |
| **Root peak context** | `<value>` tokens | `<= 180k` target (`<= 220k` hard) | `<PASS/WARN/FAIL>` |

### Model Breakdown

| Model | Tier | Turns | Billed Input | Cache Hit | Output | WtU | Share |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `<model>` | `<tier>` | `<n>` | `<n>` | `<x.x>%` | `<n>` | `<n>` | `<x.x>%` |

## 2. Wave 3 Compliance Audit

Include the 12 deterministic rows emitted by `scripts/agent_finops_audit.py`:

| Control | Target | Observed | Verdict |
| :--- | :--- | :--- | :--- |
| WtU / story | <= 3.79M WtU | `<observed>` | **<PASS/FAIL/N/A>** |
| deep (3.0x) share | <= 7.0% (6.1% baseline) | `<observed>` | **<PASS/FAIL>** |
| Root peak context | <= 180k target (<= 220k hard) | `<observed>` | **<PASS/WARN/FAIL>** |
| Planning phase (Q-08) | <= 60k tokens, <= 12 turns | `<observed>` | **<PASS/WARN/N/A>** |
| Session rotation / turn cap | <= 45 coord (<= 65 hard) | `<observed>` | **<PASS/WARN/FAIL>** |
| Q-08b Git isolation | <= 350k WtU post-close tail | `<observed>` | **<PASS/FAIL/N/A>** |
| duplicate_read_rate & R-READ-02 | < 5.0%, 0 R-READ-02 full | `<observed>` | **<PASS/FAIL>** |
| shell_and_chain_count & raw grep | 0 chains, 0 raw grep/rg | `<observed>` | **<PASS/FAIL>** |
| KV-cache cliffs | 0 cliffs | `<observed>` | **<PASS/WARN>** |
| close-story retries | 1 run (0 retries) | `<observed>` | **<PASS/WARN/N/A>** |
| Unrecognized models | 0 unknown-tier models | `<observed>` | **<PASS/WARN>** |
| Split-brain inversions | 0 step_index_inversions | `<observed>` | **<PASS/FAIL>** |

## 3. Forensic Waste, KV-Cache Cliffs & TLR Attribution Gap

### 3.1 Exact KV-Cache Cliff Triggers

| Conv | Step | Trigger Category | Model Transition | Fresh In | Hit % | Gap (s) | Excess WtU |
| :--- | ---: | :--- | :--- | ---: | ---: | ---: | ---: |
| `<short>` | `S<n>` | `<category>` | `<prev> -> <model>` | `<n>` | `<x.x>%` | `<s or ->` | `<n>` |

### 3.2 Lifecycle Churn, Tool Errors & Top Cost Turns

- **Lifecycle counts:** `<close_story, gate_post_worker, gate_pre_merge, fmt_check, fmt_fix, stage_diff, phase0, scout_pack>`
- **Review lenses detected:** `<list or none>`
- **Tool errors / wrong-flag retries:** `<error_tool_count>` total (`<wrong_flag_errors>` wrong-flag)
- **Multi-prompt scope creep / post-close tail:** `<multi_prompt_conversations>` convs, `<post_close_tail_wtu>` WtU tail
- **Verbose output turns (`>= 1,500` out):** `<short:step (n out)>`
- **Top cost turns:** `<top 3-5 turns with short id, step, model, WtU, tools>`

### 3.3 TLR §3.4 Attribution Gap

- **Matched TLRs:** `<count and filenames>`
- **Committed TLR §3.4 Total:** `<attributed_wtu>` WtU
- **Actual Audited Total:** `<actual_wtu>` WtU
- **Attribution Gap:** **`<gap_wtu>` WtU (`<gap_pct>%`)** — `<reason: off-ledger ad-hoc fix, missing plan_conv_id, post-close tail, etc.>`

## 4. Ranked Actionable Findings & Optimization Potential

| Priority | Finding / Root Cause | Quantified WtU Impact | Target Lever (Tooling / Rule / Workflow) | Effort |
| :--- | :--- | ---: | :--- | :--- |
| **P0** | `<finding>` | `<Est. WtU / %>` | `<file or rule>` | `<Low/Med/High>` |
| **P1** | `<finding>` | `<Est. WtU / %>` | `<file or rule>` | `<Low/Med/High>` |
| **P2** | `<finding>` | `<Est. WtU / %>` | `<file or rule>` | `<Low/Med/High>` |

### Projected Savings

| Scenario | Est. Turns | Est. Peak Context | Est. WtU | Savings vs Actual |
| :--- | ---: | ---: | ---: | ---: |
| **Actual** | `<turns>` | `<peak>` | `<actual_wtu>` | — |
| **Optimized Hybrid (Wave 3)** | `<turns>` | `<peak>` | `<est_wtu>` | `<-X%>` |
| **Single-Model Fast Path** *(if trivial)* | `<turns>` | `<peak>` | `<est_wtu>` | `<-X%>` |

## 5. Fresh-Session Remediation Handoff

> Audit complete. Per `Q-08` / `Q-08b`, **do not implement fixes in this thread**. Open a fresh session and paste one of the scoped prompts below:

- **Remediation 1 (`P0`):** `<1-3 line copy-pasteable prompt naming exact file(s) and verification command>`
```

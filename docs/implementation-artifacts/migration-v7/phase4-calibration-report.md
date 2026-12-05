# Phase 4B — Live `research` Sandbox Probe, Post-`bmod` `C0` Verification & Q-07/Q-08 Calibration Report

- **Date**: 2026-12-05
- **Branch**: `chore/bmad-v7-cleanroom`
- **Root Conversation ID**: `28be9045-c834-40b0-a7f2-8f1535469db0`
- **Child Probe Conversation ID**: `b68a8b3c-de4e-4547-8871-e30071ccf64c`
- **Transcripts Dir**: `${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}`

---

## 1. Live `TypeName="research"` Sandbox Verdict

| Attribute | Observed Value |
| :--- | :--- |
| **Target File** | `.agent_check/tmp/probe_diff.patch` (4-line synthetic unified diff) |
| **Gitignore Status** | Gitignored (`.gitignore:L4` contains `.agent_check/`) |
| **Invocation** | `invoke_subagent(TypeName="research", Model="flash", Role="Sandbox Diff Reader Probe")` |
| **Child Conversation ID** | `b68a8b3c-de4e-4547-8871-e30071ccf64c` |
| **Resolved Model** | `gemini-4-hydrogen-tiered-high` (`flash` tier) |
| **Verbatim Reply** | ``Read access confirmed: added line is `+x = 1`.`` |
| **Verdict** | **PASS** — `TypeName="research"` read `.agent_check/tmp/probe_diff.patch` directly on the first attempt without gitignore blocking. |

**Phase 5 Operational Conclusion**:
- `.agent_check/tmp/` and `.agent_check/scout_pack.md` can be passed directly by path to `TypeName="research"` review lenses (`quick_lenses`, `thorough_lenses`) with zero file-staging or non-gitignored copy workarounds required.
- `.agent_check/tmp/probe_diff.patch` was deleted immediately after capturing the probe reply.

---

## 2. Post-`bmod` `C0` & Weighted Telemetry Verification

### 2.1 Verbatim `agent_token_report.py --format markdown` Output

> Snapshot captured immediately after the `TypeName="research"` probe returned and `.agent_check/tmp/probe_diff.patch` was deleted (`15` turns across `2` conversations).

```markdown
### Token Telemetry Report
- Conversations: `2` (root `1`, subagents `1`), Turns: `15`
- Billed Input: `536,585` (fresh `155,912`, cached `380,673` [`70.9%` hit], avg/turn `35,772`)
- Test-Related Input: `142,140` (`26.5%` of billed input)
- Output: `22,434`
- Weighted Cost: `648,796.90` units (pro share `71.2%`)
- Read Discipline: Duplicate `read_file` `0.0%` (`0/7`), `generated/` full reads `0`, `R-READ-02` full reads `0`

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 4 | 218,497 | 56.8% | 1,894 | 171,561.00 | 26.4% |
| `gemini-4-hydrogen-tiered-high` | 3 | 25,669 | 49.7% | 300 | 15,394.00 | 2.4% |
| `gemini-4-neon-high` | 8 | 292,419 | 83.4% | 20,240 | 461,841.90 | 71.2% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 2 | 63,760 |
| `other_tool` | 3 | 109,486 |
| `read_docs` | 2 | 82,756 |
| `read_src` | 1 | 8,294 |
| `run_test_or_check` | 4 | 142,140 |
| `shell_explore` | 2 | 76,280 |
| `write_src` | 1 | 53,869 |
```

### 2.2 UUID & Weighted-Cost JSON Verification

Verified in `agent_token_report.py --format json`:
- `"matched_conv_ids"`: `["28be9045-c834-40b0-a7f2-8f1535469db0", "b68a8b3c-de4e-4547-8871-e30071ccf64c"]` (real UUIDs, confirming the Phase 4A `_conv_id_from_path()` fix resolved the Phase 1B `"logs"` bug).
- `"weighted_cost_units"`: `648796.9` (`"flash": 15394.0`, `"standard": 171561.0`, `"pro": 461841.9`), matching `cost_share_pct` (`2.37%`, `26.44%`, `71.18%`).

### 2.3 Turn-1 `C0` Comparison vs Phase 1B

Extracted from `PLANNER_RESPONSE` records in `transcript_full.jsonl`:

| Session / Role | Phase | Type / Model | Turn-1 Fresh | Turn-1 Cached | Output | Delta vs Phase 1B |
| :--- | :--- | :--- | ---: | ---: | ---: | :--- |
| Root `T1` (planning) | 1B | `gemini-4-neon-high` | 20,988 | 0 | 1,385 | Baseline |
| Root `T1` (planning) | 4B | `gemini-4-neon-high` | 21,150 | 0 | 1,881 | **`+162` tokens (`+0.8%`)** |
| Root exec cold-start | 1B (`T3`) | `gemini-4-hydrogen-high` | 26,349 | 0 | 395 | Baseline (`0%` cache hit) |
| Root exec cold-start | 4B (`T9`) | `gemini-4-hydrogen-high` | 53,869 | 0 | 529 | `+27,520` (longer 8-turn plan context, **`0%` cache hit**) |
| Child `flash` | 1B | `TypeName="self"`, `Model="flash"` (`gemini-4-hydrogen-tiered-high`) | 19,412 | 0 | 517 | Baseline |
| Child `flash` | 4B | `TypeName="research"`, `Model="flash"` (`gemini-4-hydrogen-tiered-high`) | **8,294** | 0 | 136 | **`-11,118` tokens (`-57.3%`)** |

**Key Findings**:
1. **`bmod-eng-guardrails` `C0` overhead is negligible**: Root `T1` moved by only `+162` tokens (`20,988 -> 21,150`), reflecting the `48 B` (`~12` tokens) `bmod-eng-guardrails` stub plus normal `<USER_REQUEST>` length variance.
2. **`TypeName="research"` has a much slimmer `C0` (`8,294` vs `19,412`)**: Running review lenses as `TypeName="research"` instead of `TypeName="self"` cuts Turn-1 fresh input by **`57.3%` (`-11,118` tokens)** per lens while preserving full read access to `.agent_check/tmp/`.

---

## 3. Q-07 Quantitative Analysis: GitNexus MCP vs Local 0-Token Scripts

### 3.1 Measured Footprint Breakdown

| Surface | Path | Disk Size | Passive `C0` Impact | On-Demand Impact |
| :--- | :--- | ---: | :--- | :--- |
| 3 GitNexus skills (`SKILL.md` frontmatter descriptions) | `.agent/skills/gitnexus-*/SKILL.md` | `617 B` descriptions (`20,408 B` full bodies) | `~155` tokens (`0.8%` of `19.4k`) | `~5,100` tokens if a skill body is read |
| 17 GitNexus MCP schemas | `~/.gemini/antigravity/mcp/gitnexus/*.json` | `68,862 B` (`17` files) | `~45` tokens (names listed lazily in `<mcp_servers>`) | Up to `~17,200` tokens if schemas are read on demand |
| **Total passive `C0` overhead** | — | — | **`~200` tokens (`~1.0%` of `19.4k`)** | — |

### 3.2 Coverage Comparison vs ORCIA Local 0-Token Scripts

| Capability | Local 0-Token Scripts (`impact.py`, `scout_pack.py`, `agent_search.py`) | GitNexus MCP / CLI |
| :--- | :--- | :--- |
| Python AST reverse-import & test selection | **Covered** (`scripts/agent_check_lib/impact.py`, `0` LLM tokens) | Redundant |
| Python & TS/React symbol listing + search | **Covered** (`scripts/scout_pack.py` `_extract_ts_symbols` regex + `scripts/agent_search.py`, `0` LLM tokens) | Overlaps |
| TS/React test selection | **Covered** (`vitest related` dispatch via `impact.py` for `apps/web`, `packages/ui`, `packages/api-client`, `0` LLM tokens) | Redundant |
| Multi-hop TS/React call-graph & rename impact | **Gap** (`scout_pack.py` lists exports but does not build a TS AST call graph) | **Covered** via `npx gitnexus` or MCP |

### 3.3 Ranked Recommendation for Q-07

1. **Rank #1 (Recommended): Disable GitNexus MCP server in IDE; keep CLI-only (`npx gitnexus`) on demand.**
   - *Why*: Eliminates the risk of agents lazily pulling `68,862 B` (`~17k` tokens) of MCP schema JSON on Python tasks where `scout_pack.py` + `impact.py` + `agent_search.py` already run at `0` tokens, while keeping `npx gitnexus` CLI available for rare multi-hop TS refactors.
2. **Rank #2: Keep lazy GitNexus MCP enabled.**
   - *Why*: Because Antigravity loads the 17 schemas lazily, passive `C0` cost is only `~45` tokens (`~0.2%`), making it low-harm if TS/React multi-hop refactoring is frequent.
3. **Rank #3: Archive `.agent/skills/gitnexus-*` as well.**
   - *Why*: Saves an extra `~155` tokens in `C0` (`~0.8%`), a marginal gain unless combined with Rank #1 when completely retiring GitNexus from normal workflows.

---

## 4. Q-08 Quantitative Analysis: Intra-Story KV-Cache Rotation Breakeven ($N_{\text{seuil}}$)

### 4.1 Model & Constants (from `scripts/agent_token_report.py` & Phase 1B/4B)

- Cached-to-fresh input discount: $\alpha = 0.10$ (`DEFAULT_CACHED_INPUT_WEIGHT = 0.10`, so $\text{fresh}/\text{cached} = 10\times$).
- Baseline full-session cold prefix: $C_0 = 19.4\text{k}$ tokens (`19,412` in Phase 1B).
- Per-turn context growth $\Delta \in [2\text{k}, 5\text{k}]$ tokens (`2.3k`–`3.8k` observed in Phase 4B root/child turns); accumulated stale context above $C_0$ is $W = k \cdot \Delta$.
- Handoff reload cost on Turn 1 of the rotated session: $H \in \{0, 2\text{k}\}$ tokens (disk artifacts: `<leaf-stem>-plan.md`, `.agent_check/scout_pack.md`, `.agent_check/story_intent.md`).

### 4.2 Exact Breakeven Formulas & Table

1. **Same-model warm-cache rotation** (paying fresh `1.0` on $C_0 + H$ on Turn 1, then $\alpha$ on $C_0 + H$ for $N-1$ turns, vs staying warm at $\alpha$ on $C_0 + W$ for $N$ turns):
   $$N_{\text{seuil}} = \left\lceil \frac{(1 - \alpha)(C_0 + H)}{\alpha(W - H)} \right\rceil = \left\lceil \frac{9(C_0 + H)}{W - H} \right\rceil \quad (W > H)$$

2. **Antigravity `Plan -> Execute` cold-start transition** (`gemini-4-neon-high` $\to$ `gemini-4-hydrogen-high`):
   - Both Phase 1B (`T3`: `26,349` fresh, `0` cached) and Phase 4B (`T9`: `53,869` fresh, `0` cached) confirm that switching from planning to execution **resets the KV cache to `0%`**.
   - Therefore Turn 1 of execution already pays fresh rate `1.0`:
     $$\text{Stay} = (1 + (N-1)\alpha)(C_0 + W_{\text{plan}}) \quad \text{vs} \quad \text{Rotate} = (1 + (N-1)\alpha)(C_0 + H)$$
     **$N_{\text{seuil}} = 1$ turn whenever $W_{\text{plan}} > H$** (immediate Turn-1 savings).

3. **Mid-execution weighted-cost penalty (`pro = 3.0x`, `standard = 1.5x`)**:
   - Starting a brand-new conversation mid-execution incurs 1 `pro` (`3.0x`) planning turn plus 1 `standard` (`1.5x`) execution cold start before resuming warm `standard` caching (`0.15x` per turn):
     $$N_{\text{seuil, weighted}} = \left\lceil \frac{29(C_0 + H)}{W - H} \right\rceil$$

| Stale Context $W$ (above $C_0$) | Warm Same-Model ($H=0$) | Warm Same-Model ($H=2\text{k}$) | `Plan -> Execute` Switch ($H=2\text{k}$) | Mid-Exec w/ `pro`+`std` Cold Start ($H=2\text{k}$) |
| ---: | ---: | ---: | ---: | ---: |
| `10k` (`~3–5` turns) | 18 turns | 25 turns | **1 turn** | 78 turns |
| `20k` (`~5–8` turns) | 9 turns | 11 turns | **1 turn** | 35 turns |
| `30k` (`~8–12` turns) | 6 turns | 7 turns | **1 turn** | 23 turns |
| `40k` (`~10–16` turns) | 5 turns | 6 turns | **1 turn** | 17 turns |
| `60k` (`~15–25` turns) | 3 turns | 4 turns | **1 turn** | 11 turns |

### 4.3 Actionable Phase 5 Policy

1. **Always rotate at Checkpoint 1 (`Approve and stop`)** when $W_{\text{plan}} > 3\text{k}$: since `Plan -> Execute` already clears the KV cache to `0%` and human approval enters a fresh turn anyway, starting a clean execution session saves $W_{\text{plan}} - H$ fresh tokens on Turn 1 ($N_{\text{seuil}} = 1$).
2. **Stay inside the warm execution cache** for standard stories (`<= 25` execution turns): a mid-execution rotation costs an extra `pro` (`3.0x`) + `standard` (`1.5x`) cold start and needs `17–35` remaining turns even at $W = 20\text{k}$–`40k` to break even on weighted cost.
3. **Rotate mid-execution only on runaway stories**: trigger a disk-handoff rotation only if approaching the `<= 45` coordinator turn ceiling or when stale context exceeds $W \ge 50\text{k}$ with $\ge 12$ execution turns still ahead.

---

## 5. `DEFAULT_ALWAYS_RUN_AUDITS` Latency & `impact.py` Recall Findings

### 5.1 Individual `DEFAULT_ALWAYS_RUN_AUDITS` Timings (`--no-cov -q --durations=5`)

Measured sequentially against `scripts/agent_check_lib/impact.py:13-20`:

| Audit File | Collected | Elapsed | Status | Slowest Individual Test (`--durations=5`) |
| :--- | ---: | ---: | :--- | :--- |
| `tests/unit/test_integration_no_manual_app_state_audit.py` | 2 | `1.67s` | PASS | `0.26s` `test_integration_suite_uses_real_composition_root_without_overrides_or_state_tampering` |
| `tests/unit/test_i18n_backend_catalog_and_english_dev_audit.py` | 3 | `8.61s` | **FAIL(1)** | `1.79s` `test_rfc9457_error_catalog_bilingual_completeness` |
| `tests/unit/test_capabilities_registry.py` | 15 | `1.66s` | PASS | `0.11s` `test_real_registry_is_valid_and_covers_all_surfaces` |
| `tests/unit/test_e2e_stack_config.py` | 11 | `1.57s` | PASS | `<0.01s` (none `>= 0.01s` reported) |
| `tests/unit/test_e2e_sql_coverage_audit.py` | 2 | `1.46s` | PASS | `0.01s` `test_all_e2e_specs_invoke_domain_postgresql_18_assertions_in_every_test_block` |
| `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` | 2 | `3.86s` | PASS | `1.39s` `test_assistant_and_rag_routes_require_rag_guard_audit` |
| **Total** | **35** | **`18.83s`** | **5/6 PASS** | — |

**Latency & Pre-Phase 5 Findings**:
- `test_i18n_backend_catalog_and_english_dev_audit.py` consumes **`8.61s` (`45.7%` of total audit time)** and **currently fails** on `chore/bmad-v7-cleanroom` in `test_english_only_comments_and_docstrings_on_diff_against_main`, flagging vendored upstream BMAD script docstrings:
  - `.agents/skills/bmod-method/scripts/tickets.py:L2726`
  - `_bmad/method/scripts/tickets.py:L2726`
- **Recommendation**:
  1. **Before Phase 5 pilot stories**: exclude vendored `_bmad/` and `.agents/skills/` from `test_english_only_comments_and_docstrings_on_diff_against_main` so `agent_check.py impact` / `static` is green on `chore/bmad-v7-cleanroom`.
  2. **Move `test_i18n_backend_catalog_and_english_dev_audit.py` out of `DEFAULT_ALWAYS_RUN_AUDITS` (`impact`) to `static` / `gate` (pre-merge)**: cuts per-edit `impact` audit latency by **`45.7%` (`18.83s -> 10.22s`)** while keeping full enforcement before merge. Keep the remaining 5 fast audits (`1.46s–3.86s`) in `impact`.

### 5.2 Cross-Router AST Import Scan & `_is_public_router_rel` Recall Verdict

Scanned all `63` non-underscore `.py` files under `apps/api/src/orcia_api/routers/` via Python `ast`:
- **File breakdown**: `55` modules instantiate `APIRouter(`; **`8` modules do NOT instantiate `APIRouter(`** (`orchestration_sql_wiring`, `assistant_llm_prompts`, `ontology_rag_helpers`, `assistant_llm_providers`, `assistant_llm_resolver`, `assistant_llm_gemini_adapter`, `assistant_background_turns`, `assistant_llm_bridge`).
- **Directed cross-router edges**: `68` unique directed edges (`71` `ImportFrom` nodes) across `51` distinct importers and `18` distinct targets:
  - `auth` (`APIRouter=True`): imported by `47` routers — intentional hub pruning when walking from an upstream dependency of `auth` (editing `auth.py` directly puts `auth` in `seed_set`, so its 47 importers are still selected at depth 1).
  - `9` sub-router mounts / shared constants (`APIRouter=True`, `9` edges): e.g. `finops -> finops_cognitive/finops_remote`, `org_and_workspaces -> org_units/org_unit_invitations`, `auth_settings -> enterprise_connectors`.
  - **`8` non-`APIRouter` helper modules (`12` directed edges)**, including multi-hop chains such as `assistant_llm_gemini_adapter -> assistant_llm_providers -> assistant_llm_bridge -> assistant_turns`.

**Recall Verdict**:
- `_is_public_router_rel()` (`scripts/agent_check_lib/impact.py:177-178`) stops BFS on **any** non-underscore file under `/routers/`, regardless of whether it defines `APIRouter(`.
- For `auth` and sub-router mounts (`APIRouter=True`), stopping at depth 1 avoids over-triggering `47` unrelated routers while still capturing direct test importers (`impact.py:267-272`).
- For the **`8` non-`APIRouter` helper modules** under `routers/`, stopping BFS causes a **real false-negative hazard** when editing transitive dependencies (e.g. editing `assistant_llm_gemini_adapter.py` records `assistant_llm_providers` tests but stops before reaching `assistant_llm_bridge` and `assistant_turns`).
- **Recommendation**: In a small hygiene fix, refine `_is_public_router_rel()` (or check for `APIRouter(` / route decorators) so BFS only prunes at actual endpoint router files (`55` files), not the `8` helper modules.

---

## 6. BMAD v7.2 26-Skill (+1 `bmod-eng-guardrails`) Footprint Note

| Skill Group | Count | `SKILL.md` Frontmatter Description Bytes | Est. `C0` Tokens | Share of `19.4k` `C0` |
| :--- | ---: | ---: | ---: | ---: |
| `bmad*` (`core-tools` + `method`) | 24 | `8,368 B` | `~2,092` | `~10.8%` |
| `bmod-*` (`bmod-core-tools`, `bmod-method`, `bmod-eng-guardrails`) | 3 | `144 B` (`48 B` each) | `~36` | `~0.2%` |
| **Combined BMAD + `bmod` Surface** | **27** | **`8,512 B`** | **`~2,128`** | **`~11.0%`** |

- `npx --no-install bmad-method status` is **GREEN** (`BMad Core Tools 7.2.0: 11`, `eng-guardrails 0.1.0: 0`, `BMad Method 7.2.0: 13`).
- Pruning the 5 rarely used editorial/ideation skills (`bmad-brainstorming`, `bmad-forge-idea`, `bmad-party-mode`, `bmad-shard-pro`, `bmad-ingest`: `1,269 B` descriptions / `~317` tokens) would save only **`~1.6%` of `19.4k` `C0`** while breaking `bmad-method status` manifest parity.
- **Verdict**: **No pruning warranted** before Phase 5 pilot stories; keep all 24 BMAD skills + 3 `bmod-*` metadata stubs intact (`bmod-eng-guardrails` itself adds only `48 B` / `~12` tokens).

---

## 7. Summary & Phase 5 Go/No-Go Verdict

- **Go for Phase 5** with **one small pre-pilot hygiene prerequisite**: exclude vendored `_bmad/` and `.agents/skills/` from `test_english_only_comments_and_docstrings_on_diff_against_main` (currently the sole failure blocking a green `agent_check.py impact` run on `chore/bmad-v7-cleanroom`), optionally moving that `8.61s` audit to `static`/`gate` and narrowing `_is_public_router_rel()` to `APIRouter` modules.

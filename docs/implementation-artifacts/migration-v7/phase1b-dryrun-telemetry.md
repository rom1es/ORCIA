# Phase 1B — Virgin BMAD v7.2.0 C0 Telemetry & Automatic `flash`/`pro` Routing Proof (Q-03)

- **Date**: 2026-12-05
- **Branch**: `chore/bmad-v7-cleanroom`
- **Root Conversation ID**: `a93a1e22-710e-436b-97dc-61c4edd73eae`
- **Transcripts Dir**: `${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}`
- **Active Skills Footprint**: 29 skills (26 BMAD v7.2 + 3 GitNexus)

---

## 1. Root Session Models & Full Telemetry Output

The root session operated under Antigravity's dual-model Plan/Execute routing:
- **Planning model (`T1`–`T2`)**: `gemini-4-neon-high` (selected via User Setting `Gemini 4 Neon (High)`).
- **Execution model (`T3+`)**: `gemini-4-hydrogen-high` (automatically switched when `exit_plan_mode` transitioned to execution mode).

### Verbatim `agent_token_report.py --format markdown` Output

> Captured after all 3 probe subagents returned and temporary `.agents/agents/probe-*.md` files were deleted (snapshot covering root `T1`–`T11` + 3 subagents × 3 turns = `19` turns).

```markdown
### Token Telemetry Report
- Conversations: `4` (root `1`, subagents `3`), Turns: `19`
- Billed Input: `462,546` (fresh `206,443`, cached `256,103` [`55.4%` hit], avg/turn `24,345`)
- Test-Related Input: `0` (`0.0%` of billed input)
- Output: `17,449`
- Read Discipline: Duplicate `read_file` `0.0%` (`0/3`), `generated/` full reads `0`, `R-READ-02` full reads `0`

| Model | Turns | Billed Input | Cache Hit | Output |
| :--- | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 11 | 290,828 | 54.7% | 4,262 |
| `gemini-4-hydrogen-tiered-high` | 3 | 61,875 | 58.4% | 1,309 |
| `gemini-4-hydrogen-tiered-xhigh` | 3 | 66,264 | 62.7% | 4,359 |
| `gemini-4-neon-high` | 2 | 43,579 | 44.2% | 7,519 |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 6 | 155,085 |
| `other_tool` | 6 | 140,629 |
| `read_docs` | 3 | 58,226 |
| `shell_explore` | 3 | 82,257 |
| `write_docs` | 1 | 26,349 |
```

---

## 2. Turn-1 `C0` Telemetry (Root & Child Subagents)

Extracted directly from `PLANNER_RESPONSE` records in each conversation's `transcript_full.jsonl`:

| Role / Probe | Conversation ID | Dispatch Mode | Resolved Model | Fresh (`input_tokens`) | Cached (`cache_read_tokens`) | Total Turn-1 Input | Output Tokens |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: |
| `root` (`T1`, planning) | `a93a1e22-710e-436b-97dc-61c4edd73eae` | Root session | `gemini-4-neon-high` | 20,988 | 0 | 20,988 | 1,385 |
| `root` (`T3`, execution cold-start) | `a93a1e22-710e-436b-97dc-61c4edd73eae` | Plan -> Execute handoff | `gemini-4-hydrogen-high` | 26,349 | 0 | 26,349 | 395 |
| `probe-flash` (`.agents/agents/probe-flash.md`) | — | `TypeName="probe-flash"` | *Rejected mid-session* | — | — | — | — |
| `probe-pro` (`.agents/agents/probe-pro.md`) | — | `TypeName="probe-pro"` | *Rejected mid-session* | — | — | — | — |
| `generic-subagent` | `9671e484-3f2d-4bad-abc1-4589e81cb1da` | `TypeName="self"` (`Model` omitted) | `gemini-4-hydrogen-high` | 19,402 | 0 | 19,402 | 230 |
| `probe-flash-param` | `204a2111-be10-4040-9937-4c75f2526b18` | `TypeName="self"`, `Model="flash"` | `gemini-4-hydrogen-tiered-high` | 19,412 | 0 | 19,412 | 517 |
| `probe-pro-param` | `0b80763a-7206-4769-bf1d-e9a65c242177` | `TypeName="self"`, `Model="pro"` | `gemini-4-hydrogen-tiered-xhigh` | 19,412 | 0 | 19,412 | 1,822 |

### Child `C0` Footprint Observation
- All three child subagents (`generic-subagent`, `probe-flash-param`, `probe-pro-param`) started Turn 1 with **`19,402`–`19,412` fresh input tokens** (`0` cached).
- Root Turn 1 had `20,988` fresh input tokens with a `5,857`-char `<USER_REQUEST>`, whereas child Turn 1 had a `430`-char `<SYSTEM_MESSAGE>` + short prompt (`~1,586` tokens smaller).
- Therefore, **child subagents carry the exact same `~19.3k`-token `C0` system/skill-index footprint (all 29 active skills: 26 BMAD v7.2 + 3 GitNexus) as the root session**—delegating to a subagent does not shed the root skill catalog `C0`.

---

## 3. Factual Verdict on Q-03 (Automatic `flash` vs `pro` Routing)

1. **Did `.agents/agents/*.md` profiles work mid-session (hot-discovery)?**
   - **No.** Creating `.agents/agents/probe-flash.md` and `.agents/agents/probe-pro.md` mid-session and calling `invoke_subagent(TypeName="probe-flash")` / `invoke_subagent(TypeName="probe-pro")` failed immediately with:
     - `Encountered error in tool execution: subagent "probe-flash" not found or not allowed to be invoked`
     - `Encountered error in tool execution: subagent "probe-pro" not found or not allowed to be invoked`
   - *Note*: Antigravity's subagent dispatcher does not hot-register newly written `.agents/agents/*.md` files mid-session (requires a fresh session/reload to test static discovery, if supported at all).
2. **Did `probe-flash` (`Model="flash"`) execute on a distinct `flash`-tier model?**
   - **Yes** via `invoke_subagent`'s native `Model` parameter (`TypeName="self"`, `Model="flash"`): it routed automatically without manual model switching to **`gemini-4-hydrogen-tiered-high`** (3 turns, `61,875` input tokens, `517` Turn-1 output tokens).
3. **Did `probe-pro` (`Model="pro"`) execute on a distinct `pro`-tier model?**
   - **Yes** via `invoke_subagent`'s native `Model` parameter (`TypeName="self"`, `Model="pro"`): it routed automatically without manual model switching to **`gemini-4-hydrogen-tiered-xhigh`** (3 turns, `66,264` input tokens, `1,822` Turn-1 output tokens).
4. **Which model did the generic subagent inherit?**
   - `generic-subagent` (`TypeName="self"`, `Model` omitted) inherited **`gemini-4-hydrogen-high`**—the active **execution** model (NOT the planning model `gemini-4-neon-high`).
5. **Recommendation for Phase 2 (`implementation_handoff`, `quick_lenses`, `thorough_lenses`)**:
   - **Go** for Phase 2 using **`invoke_subagent`'s explicit `Model` parameter (`Model="flash"` / `Model="pro"`)** encoded directly in ORCIA's BMAD v7.2 customization overrides (`_bmad/custom/`) for `implementation_handoff`, `quick_lenses`, and `thorough_lenses`.
   - Do **not** depend solely on `.agents/agents/*.md` `TypeName` routing without verifying static startup discovery across a new session, because mid-session `.agents/agents/*.md` dispatch was rejected while `invoke_subagent(TypeName="self"|"research", Model="flash"|"pro")` routed deterministically across all three tiers (`high`, `tiered-high`, `tiered-xhigh`).

---

## 4. Telemetry Script Anomalies Observed (`v7.2` Transcripts)

- **`matched_conv_ids` reports `"logs"` instead of UUIDs**: In `agent_token_report.py --format json`, `"matched_conv_ids"` returned `["logs", "logs", "logs", "logs"]`. Cause observed in `scripts/agent_check_lib/token_parser.py:82-83`: `_conv_id_from_path()` returns `jsonl_path.parent.name` when `jsonl_path.stem.startswith("transcript")`, which resolves to the `logs` directory in `<brain>/<uuid>/.system_generated/logs/transcript.jsonl` rather than `<uuid>` (`jsonl_path.parents[2].name`).
- **Aggregation unaffected**: `conversations_matched: 4` (`root_conversations: 1`, `subagent_conversations: 3`) and all token/model/activity totals parsed accurately because `_extract_parent_from_head()` extracts `sender=<parent_uuid>` from line 0 `SYSTEM_MESSAGE` and compares against `own_id`.
- **Snapshot timing**: `agent_token_report.py` was executed immediately after Step 1B.1 cleanup (`19` turns across 4 conversations); root turns after that snapshot (writing and committing this report) are excluded from the verbatim report above.

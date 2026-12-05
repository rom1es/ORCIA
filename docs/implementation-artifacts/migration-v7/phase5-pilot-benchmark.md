# Phase 5 Pilot Benchmark — `ACTION_ITEM-33.2` (BMAD v7.2) vs v6 Baseline

- **Date**: `2026-12-05`
- **Branch / Pilot Commits**: `chore/bmad-v7-cleanroom` (`0b4e5c3d` implementation intact; `70ce2391` recalibration)
- **Pilot Ticket**: `backlog/6` (`ACTION_ITEM-33.2` — full-stack 36-file Tier-1 `high`-risk `thorough` story covering Backend/PG18/Worker/Connectors + Frontend/i18n/Vitest/Playwright E2E)
- **Root Conversation UUID**: `6f4ade37-3569-485a-ae68-4be9dd667b71` (single root session spanning Phase 5B.1a planning + Phase 5B.1b execution, 4 worker lots, `thorough` 3-lens review + patch pass, and deterministic TLR closure; auto-discovered `11` child subagents = `12` conversations total)
- **Excluded Conversations**: `45b51b27-d0ff-4e5f-8e08-fee2f0b31c3a` (21-line halted invocation), `f3e79275-ea8d-401e-93dd-6d921a0c2fb1` (this Phase 5C recalibration & verification session)

---

## 1. Before / After KPI Comparison

| KPI | v6 Median Baseline | v6 Heavy Multi-Subagent (`b8ba13f4`) | v7.2 Pilot (`ACTION_ITEM-33.2`, `6f4ade37`) | Delta / Interpretation |
| :--- | ---: | ---: | ---: | :--- |
| **Conversations (`root` + `subagents`)** | — | `16` (`1` + `15`) | `12` (`1` + `11`) | `-25.0%` fewer conversations |
| **Total Turns** | — | `819` | `682` | `-16.7%` fewer turns |
| **Turn-1 Cold Prefix (`C0`)** | `~21k+` | — | `21,016` fresh (`0` cached) | Confirms Q-07 GitNexus removal / Phase 4B `C0` parity (`21,150`) |
| **Billed Input Tokens** | `66,600,000` | `146,533,058` | `138,646,404` | `-5.4%` vs heavy `b8ba13f4`; `+108.2%` vs median (36-file 4-lot Tier-1 scope + single-thread Plan->Exec) |
| **Fresh / Cached Input** | — | `7,303,509` / `139,229,549` | `7,285,463` / `131,360,941` | Fresh `-0.2%` vs `b8ba13f4` |
| **Cache Hit Rate** | — | `95.0%` | `94.8%` | High KV-cache retention (`94.8%`) |
| **Weighted Cost Units** | — | `33,708,542.20` | `40,463,442.35` | `+20.0%` vs `b8ba13f4` (driven by `pro` tier share) |
| **`pro` Tier Cost Share** | — | `32.4%` (`10.91M` units) | `51.0%` (`20.62M` units) | Higher `pro` share (`38.5%` `xhigh` lenses + `12.5%` `neon` root) |
| **Test-Related Input** | `27,400,000` (`41.1%`) | `47,690,123` (`32.5%`) | `45,596,382` (`32.9%`) | `-4.4%` vs `b8ba13f4`; share down `8.2pp` vs v6 `41.1%` median |
| **Duplicate `read_file` Rate** | — | `10.4%` (`134/1288`) | `13.9%` (`163/1175`) | `+3.5pp` (multi-lot cross-reads + review patches) |
| **`no_tool_turn` Share** | — | `12.9%` (`106/819`) | `10.1%` (`69/682`) | `-2.8pp` fewer idle/narrative turns |
| **`R-READ-02` / `generated/` Full Reads** | — | `0` / `0` | `0` / `0` | Zero rule violations |

### Key Analytical Takeaways
1. **Why Billed Input Was `138.6M` (vs `66.6M` v6 median):** `ACTION_ITEM-33.2` was a 36-file full-stack Tier-1 `high`-risk story (`4` sequential worker lots + `25` `thorough`-review findings patched + `L1a`/`L1b`/`L2`/`Security`/`L5` migrations), comparable in complexity to `b8ba13f4` (`146.5M`), which it beat by `-5.4%` billed input and `-16.7%` turns (`682` vs `819`). Moreover, `5B.1b` resumed inside the same root planning session (`Approve and continue`) rather than rotating at Checkpoint 1 per Q-08 ($N_{\text{seuil}} = 1$ turn), carrying planning context forward into execution.
2. **Why `pro` Cost Share Reached `51.0%`:** Three `thorough` review lenses (`edge-case-hunter`, `arch-orcia` on `pro`) accounted for `38.5%` (`15,563,633.70` units across `130` turns), and the `pro` root (`gemini-4-neon-high`) accounted for `12.5%` (`5,058,955.50` units across `58` turns), while `flash` (`23.7%`, `327` turns) and `standard` (`25.3%`, `167` turns) handled worker lots and verification.
3. **Deterministic 0-Token Tooling Impact:** `scout_pack.md` + `generate_story_tlr.py` + `agent_check.py gate` eliminated manual TLR authoring and reduced `no_tool_turn` share from `12.9%` to `10.1%` with zero `R-READ-02` violations.

---

## 2. Verbatim Token Telemetry Report (`5B.1a + 5B.1b`)

```markdown
### Token Telemetry Report
- Conversations: `12` (root `1`, subagents `11`), Turns: `682`
- Billed Input: `138,646,404` (fresh `7,285,463`, cached `131,360,941` [`94.8%` hit], avg/turn `203,294`)
- Test-Related Input: `45,596,382` (`32.9%` of billed input)
- Output: `720,520`
- Weighted Cost: `40,463,442.35` units (pro share `51.0%`)
- Read Discipline: Duplicate `read_file` `13.9%` (`163/1175`), `generated/` full reads `0`, `R-READ-02` full reads `0`

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 167 | 41,835,577 | 94.3% | 126,943 | 10,234,237.35 | 25.3% |
| `gemini-4-hydrogen-tiered-high` | 327 | 58,263,300 | 95.3% | 330,407 | 9,606,615.80 | 23.7% |
| `gemini-4-hydrogen-tiered-xhigh` | 130 | 30,433,072 | 95.0% | 191,163 | 15,563,633.70 | 38.5% |
| `gemini-4-neon-high` | 58 | 8,114,455 | 92.0% | 72,007 | 5,058,955.50 | 12.5% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `code_intel` | 1 | 39,281 |
| `no_tool_turn` | 69 | 18,133,873 |
| `other_tool` | 43 | 11,444,950 |
| `poll_task` | 2 | 255,766 |
| `read_docs` | 13 | 1,507,097 |
| `read_src` | 225 | 38,781,900 |
| `read_test` | 110 | 24,954,972 |
| `run_test_or_check` | 87 | 16,092,656 |
| `shell_explore` | 86 | 16,846,826 |
| `write_docs` | 11 | 3,209,336 |
| `write_src` | 15 | 2,830,993 |
| `write_test` | 20 | 4,548,754 |
```

---

## 3. Five Pilot Frictions Caught & Fixed in Step 5C.1 (`70ce2391`)

1. **Multi-Lot TLR `§2.1`–`§2.4` Parsing, `detect-secrets` Pragma, Heading Demotion & Weighted Cost (`scripts/tlr_generator_lib/{parsers,renderer,lineage}.py`, `scripts/generate_story_tlr.py`):**
   - `route_execution_tasks` now matches `**Execution...:**` headers with `### Lot ...` subsections, populating TLR `§2.1`–`§2.4` (all `35` `ACTION_ITEM-33.2` bullets routed cleanly).
   - `baseline_commit:` automatically emits `# pragma: allowlist secret` for pre-commit `detect-secrets`.
   - `demote_embedded_headings` demotes `.agent_check/scout_pack.md` headings (`#`/`##` -> `####`, `###` -> `#####`, preserving fenced code blocks) inside TLR `§1.2`.
   - `_format_token_kpis` renders `Weighted Cost / Pro Share` and per-model weighted units/shares in TLR `§3.4`; `--head-rev` allows clean historical TLR regeneration (`e060c76e..0b4e5c3d`).
2. **Local `tier1-coverage` Scope (`scripts/agent_check_lib/{tier1_risk,coverage_gate,gate_runner}.py`):**
   - Added `--touched-files` and `--touched-only` so `agent_check.py full` and `agent_check.py gate --profile pre-merge` enforce Tier-1 branch floors strictly on touched Tier-1 modules locally (matching scoped PG18 runs), while CI (`.github/workflows/ci.yml` without `--touched-*`) enforces all 4 Tier-1 domains globally with zero weakening.
3. **Always-On Telemetry & Explicit Domain in `on_complete` (`_bmad/custom/bmad-build{,-auto}.toml`):**
   - Updated `on_complete` step 4 to always pass `--transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}"` and step 5 to pass `--domain` and `--token-report-json .agent_check/token_report.json`.
4. **Pre-Existing `reset_day0` Unit Test Drift (`tests/unit/test_e2e_reset_day0_guard.py`):**
   - Fixed `_fake_read_state(state_file: Path | None = None)` mock signature to match `reset_day0.py:249` (`read_state(resolve_state_file())`), restoring `16/16` pass without weakening assertions.
5. **`CAP-032` & Site Catalog Sync (`docs/product/capabilities.yaml`, `pnpm site:sync`):**
   - Verified `CAP-032` links both `06-gates-review-and-anti-rubber-stamping.spec.ts` and `19-orchestration-whatif-replay-and-gates.spec.ts`, and re-synced `orciaSiteManifest.ts` and `docs/site-catalog/index.html` (`305` reports, `66/66` live capabilities).

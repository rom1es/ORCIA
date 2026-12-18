---
title: "Execution Architecture T-D3 Review Discipline and Strategy Sync"
ticket: "docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/tickets/story-execution-architecture-t-d3-review-discipline-and-strategy-sync.md"
epic: "epic-finops-hardening-wave-3"
status: built
route: full
review: quick
risk: medium
plan_conv_id: "7339c696-2487-4004-a327-6b7de321fc4f"
baseline_revision: "8b51c1f68077723a458c41161bf68a7bfa95f660" # pragma: allowlist secret
covers: [REQ-06, REQ-07, REQ-08, REQ-09, REQ-10, REQ-11]
okrs: [OKR-1, OKR-2]
invariants: [INV-1, INV-4, INV-5]
context:
  - _bmad/custom/bmad-build.toml
  - _bmad/custom/rules.toml
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - docs/strategy/strategie-agentique-hybride.md
  - tests/unit/tooling/test_bmad_cli_drift.py
  - tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py
  - tests/unit/tooling/test_read_waste_governance_rules.py
  - tests/unit/tooling/test_bmad_tickets_layout.py
---

<frozen-after-approval>

## Goal & Code Map

Codify Wave 3 FinOps rules & strategy sync (`REQ-06..11`: `FIN-01..04, 09, 11`; `INV-1, 4, 5`) referencing Story 1 (`fmt-fix`, `diff-<short_sha>-signatures.md`, `cliff_excess_wtu`, `--project-id`). Both docs stay English-only (`check_markdown_english.py` checks `strategie-agentique-hybride.md`).
Scout: `.agent_check/tmp/scout_pack-story-execution-architecture-t-d3-review-discipline-and-strategy-sync.md` | Intent: `.agent_check/story_intent.md`.

## Tasks

1. **`_bmad/custom/bmad-build.toml` (`REQ-06..10`):** Add to `[workflow].persistent_facts`: (a) 2-session `Q-08` Exec split (`post-worker` stop before Session B `stage-diff`/review/`close-story`) or `bmad-dev-worker` capped at `220k` tokens / `65` turns; (b) `Q-08b` banning post-close `git commit`/`merge` in `> 200k` or `> 5 min` idle threads and mandating fresh `<= 0.35M WtU` Git threads; (c) `FIN-03` banning post-`exit_plan_mode` short-command backgrounding, serial `pytest`, `&&`, confirmatory re-reads, and mandating `agent_check.py impact` & `fmt-fix`; (d) `FIN-04` `T-D3` `flash`-only default (`deep <= 7%`) & `arch-orcia` cap (`<= 12` turns, `<= 15` reads); (e) `FIN-09` lean planning (`< 60k`, turn-1 `phase0` + `scout_pack`, single batched `exit_plan_mode`). Keep `"Approve and stop"` once; omit `"Tiered Reviewer Model Routing"`/`"R-READ-05"`; preserve all `on_complete` tokens (`{plan_file}`, `built`/`done`/`blocked`, `--base-rev`, `agent_check.py close-story`, `Step 9`, `git status --porcelain`, `git push`) + Step 9 `Q-08b` note.
2. **`_bmad/custom/rules.toml` (`REQ-08, 09`):** Cap `arch-orcia` at `<= 12` turns & `<= 15` `read_file` calls on `{diff_file}` + `diff-<short_sha>-signatures.md`, narrow triggers (Tier-1, contract/schema, epic audits), default `flash`-only (`deep <= 7%`). Add `FIN-03` hygiene (`impact`, `fmt-fix`, no post-`exit_plan_mode` short backgrounding/serial `pytest`/`&&`/confirmatory re-reads) in `orcia-build-shared-orchestration`, preserving `R-READ-06..08`, `R-EDIT-01`, `fmt-check`, and existing TOML test tokens.
3. **`docs/agent-playbooks/GOVERNANCE-SSOT.md` (`REQ-06..09`, English):** Sync §2/§5 (`Q-08` `220k`/`65` split, `Q-08b` `<= 0.35M WtU`), §3 (`T-D3` `deep <= 7%`, `arch-orcia` `<= 12` turns/`<= 15` reads + signatures), §6 (`FIN-03` `fmt-fix`/`impact`/KV-cache). Keep unique `[R-*]` IDs.
4. **`docs/strategy/strategie-agentique-hybride.md` (`REQ-07, 11`, English):** Sync §3.1/§3.3 (`arch-orcia` caps, Native Plan-Execute 2-session `< 60k` / `220k`/`65` turns, `Q-08b`), §4.1–§4.4 (turn-1 `phase0`, fail-closed `preflight`, `fmt-fix`, batched `exit_plan_mode`, 11-step `close-story` `ruff-check`..`site:check`, Step 9 `Q-08b`), §5.1–§5.2 (`T-D3`, `diff-<short_sha>-signatures.md`), §7.1–§7.3 (split receipts `compute_code_digest`/`compute_docs_digest`/`--reuse-fast-verdict`, `cliff_excess_wtu`, `--project-id`).
5. **Extend `L1a` tests (`<= 400` L):** `test_bmad_cli_drift.py` (`fmt-fix`/`--project-id` help, `REQ-06/09`), `test_guardrails_ssot_and_p2_hardening.py` (`REQ-06/07/10/11`), `test_read_waste_governance_rules.py` (`REQ-08/09b`), `test_bmad_tickets_layout.py` (`on_complete` + `Q-08b`).

## Acceptance Criteria

- **AC-1 (`REQ-06`):** `bmad-build.toml` & `GOVERNANCE-SSOT.md` mandate 2-session `Q-08` (`post-worker` stop) or `bmad-dev-worker` capped at `220k` tokens / `65` turns.
- **AC-2 (`REQ-07, 07b`):** `Q-08b` in `bmad-build.toml` & strategy doc bans post-close Git in `> 200k` / `> 5 min` idle threads and requires `<= 0.35M WtU` Git threads.
- **AC-3 (`REQ-08, 08b`):** `rules.toml` & `bmad-build.toml` ban post-`exit_plan_mode` short backgrounding, serial `pytest`, `&&`, confirmatory re-reads and mandate `impact` + `fmt-fix`.
- **AC-4 (`REQ-09, 09b`):** `flash`-only default (`deep <= 7%`), narrow `arch-orcia` triggers, and `<= 12` turns / `<= 15` reads on diff + signatures enforced.
- **AC-5 (`REQ-10, 11, INV-4, 5`):** `< 60k` batched handoff & `FIN-11` strategy sync pass all `L1a` suites, `test_stage_diff_and_bmad_overrides.py`, `test_check_markdown_english.py`, and `agent_check.py static`.

</frozen-after-approval>

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariants |
| :--- | :--- | :--- | :--- |
| `L1a` Unit / Tooling | `Extend` | `test_bmad_cli_drift.py`, `test_guardrails_ssot_and_p2_hardening.py`, `test_read_waste_governance_rules.py`, `test_bmad_tickets_layout.py` | Covers `REQ-06..11`, `INV-4/5`, CLI drift, English prose, `on_complete`. |
| `L1b` Frontend Unit | `N/A` | `N/A` | No `apps/web` or `packages/ui` files touched. |
| `L2` Integration (PG18) | `N/A` | `N/A` | No DB, migration, or runtime repo touched. |
| `L3` Contract / API | `N/A` | `N/A` | No FastAPI routes, DTOs, or OpenAPI touched. |
| `L4` Eval / Replay | `N/A` | `N/A` | No LLM pipeline or eval harness touched. |
| `Security` | `N/A` | `N/A` | No auth/RBAC/sandbox code touched (`INV-1` via `static`). |
| `L5` E2E (Playwright) | `N/A` | `N/A` | No UI routes or browser flows touched. |

**Commands:**
- `.venv/bin/pytest tests/unit/tooling/test_bmad_cli_drift.py tests/unit/tooling/test_guardrails_ssot_and_p2_hardening.py tests/unit/tooling/test_read_waste_governance_rules.py tests/unit/tooling/test_bmad_tickets_layout.py tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_check_markdown_english.py -q`
- `.venv/bin/python scripts/agent_check.py static`

## Review Triage Log

- **Mode (`T-D3` `review: quick`, `flash`-only):** Ran `edge-case-hunter` (`flash`) and `verification-gap` (`flash`) in parallel against `.agent_check/tmp/diff-8b51c1f68077.diff` + `.agent_check/tmp/diff-8b51c1f68077-signatures.md` (10 findings total: 6 edge-case, 4 verification-gap; `0` High, `10` Medium).
- **Accepted & Fixed (9 Medium):**
  - `_bmad/custom/rules.toml`, `_bmad/custom/bmad-build.toml`, `docs/agent-playbooks/GOVERNANCE-SSOT.md`: added `(if present)` for `diff-<short_sha>-signatures.md`, aligned `FIN-04` and `T-D3` `arch-orcia` trigger scope (`Tier-1`, `contract/schema/security/spine`, `risk == "high"`, semantics-changing `Consolidate/Delete`, epic closure audits), aligned `bmad-dev-worker` turn soft target (`<= 50` turns / `<= 220k` tokens or `<= 65` turns hard cap), added `fmt-fix` alongside `fmt-check` for `bmad-fixer-worker`, and updated `bmad-build.toml` `on_complete` `--conv` template to `--conv <plan_uuid>,<exec_a_uuid>,<exec_b_uuid>`.
  - `tests/unit/tooling/{test_bmad_cli_drift.py,test_bmad_tickets_layout.py,test_read_waste_governance_rules.py}`: strengthened assertions to eliminate vacuous substring matches (`Exec-A`/`Exec-B`, `<= 12 turns, <= 15 \`read_file\` calls`, `Q-08b` `> 200k` / `idle > 5 min` / `0.35M WtU`), and verified resolved `bmad-build`, `bmad-build-auto`, and `bmad-code-review` workflows via `_load_wf(...)`.
- **Deferred / Out of Scope (1 Medium):**
  - `_bmad/custom/bmad-build-auto.toml` `Q-08b` / 11-step `on_complete` sync: deferred as out of Story 2's frozen scope (`_bmad/custom/bmad-build-auto.toml` not in Story 2 `context` or tasks).
- **Post-Triage Verification:** `fmt-fix` PASS (3 Python files), `pytest` PASS (74 `L1a` tests across all 6 suites including `test_check_markdown_english.py`).

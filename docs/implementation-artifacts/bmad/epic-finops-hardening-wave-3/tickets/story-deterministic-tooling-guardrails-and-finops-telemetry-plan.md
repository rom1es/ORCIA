---
title: "Deterministic Tooling Guardrails and FinOps Telemetry"
ticket: 1
story_id: "story-deterministic-tooling-guardrails-and-finops-telemetry"
source: "docs/implementation-artifacts/bmad/epic-finops-hardening-wave-3/tickets/story-deterministic-tooling-guardrails-and-finops-telemetry.md"
status: done
route: "full"
review: "quick"
risk: "medium"
covers: [REQ-01, REQ-02, REQ-03, REQ-04, REQ-05]
okrs: [OKR-1, OKR-2, OKR-3]
invariants: [INV-1, INV-2, INV-5]
plan_conv_id: "55659a77-b512-4a92-92ae-1740642a6c40"
baseline_revision: "676258340939f20b7bfc59dc498baa04d393709c"  # pragma: allowlist secret
---

# Plan: Deterministic Tooling Guardrails & FinOps Telemetry

## Context & Code Map

- **Scout Pack:** `.agent_check/tmp/scout_pack-story-deterministic-tooling-guardrails-and-finops-telemetry.md`
- **Reused Helpers (`INV-5` `<= 400` L/file cap):** `scout_story.py` (`extract_py_symbol_slices`, `extract_ts_symbol_slices`, `format_symbol_manifest_table`), `parsers.py` (`parse_yaml_frontmatter`, `parse_and_validate_ad17_table`), `token_kpi.py` (`normalize_conv_ids`).

## Tasks

1. **`REQ-01` (`FIN-05`) — `scripts/agent_check_lib/stage_diff.py` (`211` L):** Add `signatures_path: Path | None = None` to `StageDiffResult`. Union `git diff --name-only --diff-filter=ACMR` with `untracked`, slice `.py`/`.ts`/`.tsx` via `scout_story.py`, format via `format_symbol_manifest_table()`, write `<stem>-signatures.md` (default `diff-<short_sha>-signatures.md`) when non-empty else `None`; keep `main()` stdout unchanged.
2. **`REQ-02` (`FIN-06`) — `scripts/preflight_story_scope.py` (`307` L):** Strip `## Review Triage Log` (outside fences) before `est_tokens = (len(trimmed) + 3) // 4`; fail closed `> 1600` unless `--allow-oversize` with non-empty `--reason`. On `*-plan.md`, require non-placeholder `plan_conv_id` and valid 4-col 7-layer `### AD-17 Test Delta` (`parse_and_validate_ad17_table()` + `>= 4` cols/row); schema errors never bypass.
3. **`REQ-03` (`FIN-07`) — `scripts/agent_check_lib/impact.py` (`379` L):** Add `test_story_4_1a_bimodal_sandbox_and_roles.py` to `DEFAULT_ALWAYS_RUN_AUDITS`. Add `CONNECTOR_PROTOCOL_TESTS` (`test_connector_protocol_and_write_preview.py`, connectors subdir), triggered (`connector_protocol:<rel>`) on `connector` touches (like `lifespan_touched`).
4. **`REQ-04` (`FIN-08`) — `scripts/agent_check.py` (`351` L), `scripts/agent_check_lib/finops_helpers.py` (`297` L):** Add `run_fmt_fix()`/`fmt_fix_main()` running `ruff check --fix`, `ruff format`, and `_classify_line_limit()` (`<= 400` L fail-closed on prod files) in one call; wire `fmt-fix` in `agent_check.py` and `TEST_CMD_RE`.
5. **`REQ-05` (`FIN-10`) — `scripts/agent_check_lib/token_parser.py` (`298` L), `scripts/agent_check_lib/token_discovery.py` (`136` L), `scripts/agent_token_report.py` (`386` L):** Track `model_cliff_fresh_input_tokens` on `ConversationStats` (resolve `model` before cliff check). Compute `cliff_excess_wtu = round(sum((m_cliff_fresh * (1.0 - cached_input_weight)) * mult), 2)` in `aggregate_reports()`; append `, cliff excess <val> WtU` to `- Session Hygiene:` in `format_markdown()`. Add `resolve_project_conv_ids()` in `token_discovery.py` (read-only SQLite `conversation_summaries.db` + JSONL head fallback); wire `--project-id`/`--summaries-db` in `agent_token_report.py` (ignore ambient `ANTIGRAVITY_CONVERSATION_ID`).

## Acceptance Criteria (EARS)

- **AC-1 (`REQ-01`, `OKR-2`):** `stage_filtered_diff()` writes `<stem>-signatures.md` via `scout_story.py` for `.py`, `.ts`, `.tsx` and sets `signatures_path` (`None` if empty).
- **AC-2 (`REQ-02`, `OKR-1`, `INV-2`):** `preflight_story_scope.py` strips `## Review Triage Log`, fails `> 1600` tokens unless `--allow-oversize --reason`, and rejects missing `plan_conv_id` or bad AD-17.
- **AC-3 (`REQ-03`, `OKR-3`, `INV-1`):** `select_impacted_targets()` always includes bimodal sandbox audit and includes connector protocol test on `connector` touches.
- **AC-4 (`REQ-04`, `OKR-1`, `INV-2`, `INV-5`):** `agent_check.py fmt-fix <files>` runs `ruff check --fix`, `ruff format`, and `<= 400` L checks, failing closed `> 400` L.
- **AC-5 (`REQ-05`, `OKR-2`, `OKR-3`):** `aggregate_reports()`/`format_markdown()` emit `cliff_excess_wtu` per formula; `--project-id` rolls up epic and Git threads.

## Verification

### AD-17 Test Delta

| Layer | Status | Targets | Justification / Invariant |
| :--- | :--- | :--- | :--- |
| L1a | Extend | `tests/unit/tooling/test_{stage_diff_and_bmad_overrides,preflight_and_governance_lint,agent_check_output_and_impact,finops_phase0_and_fmt_check,agent_token_report}.py` | Hermetic `tooling` `L1a` for `REQ-01..REQ-05` (`INV-1`, `INV-2`, `INV-5`, `diff-cover >= 80%`). |
| L1b | N/A | — | CLI only; web and UI untouched. |
| L2 | N/A | — | No API, core, connectors, PG18, or Redis. |
| L3 | N/A | — | No OpenAPI, DTO, or `api-client` changes. |
| L4 | N/A | — | No LLM, RAG, or cassette runtime. |
| Security | N/A | — | No auth/sandbox code; `REQ-03` hardens audits (`INV-1`). |
| L5 | N/A | — | No web journeys or E2E specs affected. |

**Commands:** `.venv/bin/pytest -q` on the 5 `L1a` targets above; `.venv/bin/python scripts/agent_check.py static`.

## Review Triage Log

`quick` review (`edge-case-hunter` + `verification-gap`, `flash`-only) on staged diff `676258340939`:

- **Fixed (`verification-gap`, `token_discovery.py:180`):** Added `sqlite_only_id` and `prefix_id` assertions in `test_agent_token_report.py` so SQLite lookup is verified independently of JSONL head fallback.
- **Fixed (`verification-gap`, `stage_diff.py:110`):** Asserted `diff-<sha>-signatures.md` includes `src/app.py` and omits `diff_excludes` `.ts` files in `test_stage_diff_and_bmad_overrides.py`.
- **Fixed (`edge-case-hunter`, `token_discovery.py:155-160`):** Short-circuited on explicit mismatched `project_id`/`projectId` records and switched head fallback to boundary-aware regex matching.
- **Fixed (`edge-case-hunter`, `token_discovery.py:145-146`):** Wrapped `_read_head_lines()` in `try/except OSError` inside `_head_matches_project()` to skip vanished/unreadable files.
- **Fixed (`edge-case-hunter`, `agent_token_report.py:362-377`):** Normalized whitespace-only `--project-id` to `None` before selector validation so empty strings fail closed with exit `2`.
- **Fixed (`edge-case-hunter`, `preflight_story_scope.py:172-187`):** Matched CommonMark fence char/length in `_strip_review_triage_log()` and covered nested fences in `test_preflight_and_governance_lint.py`.

# Phase 2 Contract — BMAD v7.2 Living Ticket Tree & Deterministic TLR Generator (Q-04 Option A)

- **Date:** 2026-12-05
- **Status:** Accepted (Phase 2 Design Specification — Implementation in Phase 3)
- **Branch:** `chore/bmad-v7-cleanroom`
- **Governs:** `_bmad/method/scripts/tickets.py`, `_bmad/custom/config.toml`, `<leaf-stem>-plan.md`, `scripts/generate_story_tlr.py`, `scripts/check_implementation_docs.py`, `scripts/generate_tlr_index.py`

---

## 1. Living Ticket Tree Workflow (`_bmad/method/scripts/tickets.py`)

### 1.1 Directory Convention & Git Tracking

Because `.gitignore` (line 43) ignores `_bmad-output/` for transient runtime artifacts, ORCIA's Git-tracked ticket store lives under `docs/implementation-artifacts/bmad/` via `_bmad/custom/config.toml` (`[core] output_folder = "{project-root}/docs/implementation-artifacts/bmad"`), keeping all `304` historical TLRs under `docs/implementation-artifacts/tech-lead-reports/` completely untouched.

```text
docs/implementation-artifacts/
  sprint-status.yaml                     # Legacy status tracker (frozen / retained for historical epics)
  tech-lead-reports/                     # 304 historical TLRs + newly generated v7 TLRs + generated README.md
  bmad/                                  # BMAD v7.2 active output & ticket store ([core] output_folder)
    backlog/                             # Standalone bugs/spikes/ad-hoc fixes (no container .md)
      bug-<slug>.md
      bug-<slug>-plan.md
    initiative-<slug>/
      initiative-<slug>.md
      tickets/
        tickets.toml                     # [[epic]] table array
        epic-<slug>/
          epic-<slug>.md
          tickets/
            tickets.toml                 # [[entry]] table array
            story-<slug>.md              # Refined story leaf (immutable during bmad-build)
            story-<slug>-plan.md         # SINGLE-HYPHEN <leaf-stem>-plan.md (carries `status`)
```

**Hard Structural Rules (verified against `_bmad/method/scripts/tickets.py` & `bmad-build/step-01-clarify-and-route.md`):**
1. **Single-Hyphen Plan Filename:** Every leaf plan uses `<leaf-stem>-plan.md` (e.g. `story-35-1-oidc-pkce-plan.md`), never `--plan.md`.
2. **Single Status Owner:** `status` lives **only** in `<leaf-stem>-plan.md` YAML frontmatter (never in `tickets.toml` or `story-<slug>.md`, which only carries optional `tracker_status` via `tickets.py mirror`).
3. **No Mid-Build Ticket Mutation:** During `bmad-build`, Steps 1–5 never edit `story-<slug>.md` and never invoke `tickets.py pull` or `tickets.py mark`. The sole exception is `tickets.py note <folder> <id> "<note>"` when deferring follow-up work for a later sibling ticket (`step-01-clarify-and-route.md:53`).

### 1.2 ORCIA Metadata Mapping onto Native `tickets.toml` `[[entry]]`

Every field aligns 1:1 with `.agents/skills/bmad-agent-po/assets/tickets-template.toml`:

| Native `[[entry]]` Key | Type | ORCIA Semantics & Mapping |
| :--- | :--- | :--- |
| `id` | `int` | Permanent story sequence within the epic (`1`, `2`, ...); external ref `<epic-id>.<entry-id>` |
| `type` | `str` | `"story"` \| `"spike"` \| `"bug"` |
| `title` | `str` | Concise domain title (seeds TLR `# H1` and slug) |
| `description` | `str` | 1–2 outcome sentences (seeds TLR `§1.1 Context & Problem Statement`) |
| `verify` | `str` | Observable acceptance verification statement (seeds TLR `§1.3`) |
| `covers` | `list[str]` | Verbatim `CAP-*`, `FR-*`, `NFR-*`, or `E<NN>-REQ-<MM>` IDs (links to `docs/product/capabilities.yaml`) |
| `okrs` | `list[str]` | Optional KPI/OKR IDs (e.g., `T-D9`) |
| `invariants` | `list[str]` | Binding `AD-*`, `R-CORE-*`, `INV-*` identifiers (e.g., `AD-17`, `AD-19`, `R-CORE-08`) |
| `context` | `list[str]` | `{project-root}`-relative files verified by `tickets.py trace` (e.g., layer playbooks, `ARCHITECTURE-SPINE.md`, `DESIGN.md`, `contract.yaml`) |
| `after` | `list[int \| str]` | Prerequisite sibling IDs or `<epic>.<entry>` refs (loaded by `bmad-build` Step 1 for continuity) |
| `risk` | `str` | **`"high"` = ORCIA Tier-1** (triggers `T-D3` `thorough` review + `>= 80%` branch + `>= 75%` `mutmut`); `"medium"` / `"low"` = Standard |
| `hitl` | `bool` | `true` when human intervention or manual environment step is required |
| `refine` | `bool` | Default `true`; blocks readiness until refined |
| `plan_checkpoint` | `bool` | Set `true` on Tier-1 or architecture-boundary stories (enforces Checkpoint 1 human review) |
| `done_checkpoint` | `bool` | Set `true` on epic-final or release-gating stories |
| `references` / `notes` / `unknown` | `list[str] \| str` | Native usage preserved (`unknown` blocks `tickets.py next` until cleared) |

### 1.3 `<leaf-stem>-plan.md` Structure & Embedded `AD-17` `Test Delta`

`<leaf-stem>-plan.md` preserves every native frontmatter key and section from `.agents/skills/bmad-build/plan-template.md` (`title`, `type`, `ticket`, `created`, `status`, `baseline_revision`, `route`, `route_source`, `risk`, `review`, `review_source`, `lenses_ran`, `review_loop_iteration`, `context`) so `bmad-build` Steps 1–5 and `tickets.py` execute unmodified.

To keep `<frozen-after-approval>` under the `1,300`–`1,600` token ceiling while making test scoping machine-parseable for `generate_story_tlr.py`, every non-trivial plan embeds a canonical `### AD-17 Test Delta` subsection inside `## Verification`:

```markdown
## Verification

### AD-17 Test Delta
| AD-17 Layer | Status (`Extend \| Create \| Consolidate/Delete \| N/A`) | Target File(s) / Matrix | Locked Invariant / `N/A` Justification |
| :--- | :--- | :--- | :--- |
| **L1a — Python Unit** | Extend | `tests/unit/...` | ... |
| **L1b — TS / Vitest** | N/A | — | N/A: backend-only change |
| **L2 — PG18 / Redis / S3** | Extend | `tests/integration/...` | `SharedIntegrationTopology` |
| **L3 — Contract & Conformance** | N/A | — | N/A: no OpenAPI/port change |
| **L4 — Cognitive Evals ($0)** | N/A | — | N/A: no prompt/eval change |
| **Security / Red-Team** | Extend | `tests/security/...` | Single canonical matrix |
| **L5 — Playwright E2E** | N/A | — | N/A: not required by story ACs |

**Commands:**
- `.venv/bin/python scripts/agent_check.py gate --profile pre-merge` -- expected: exit 0 (`passed: true`)
```

**Mapping `**Execution:**` Tasks to TLR `§2.1–§2.4`:** Task bullets under `## Tasks & Acceptance` keep the native `- [ ] \`<repo-relative-path>\` -- <action> -- <rationale>` format so `generate_story_tlr.py` routes each bullet deterministically by path prefix (`infra/migrations/` -> `§2.1`, `packages/orcia-core/` or `apps/worker/` -> `§2.2`, `apps/api/` or `packages/api-client/` -> `§2.3`, `apps/web/` or `packages/ui/` -> `§2.4`).

### 1.4 Status Lifecycle & Closure Transition (`built` -> `done`)

| State | Set By | Trigger & Meaning |
| :--- | :--- | :--- |
| `draft` | `bmad-build` Step 2 | Initial plan created; awaiting Open Questions resolution and Checkpoint 1 |
| `ready-for-dev` | `bmad-build` Step 2 | Checkpoint 1 human approval; `<frozen-after-approval>` locked |
| `in-progress` | `bmad-build` Step 3 | `baseline_revision` recorded; implementation subagent active |
| `in-review` | `bmad-build` Step 4 | `post-worker` gate passed; `quick_lenses` / `thorough_lenses` & triage active |
| `built` | `bmad-build` Step 5 | Completed tasks ticked `[x]`, `pre-merge` gate green, TLR generated, local commit created |
| `done` | Closure / Human sign-off via `tickets.py mark` | Executed via `.venv/bin/python _bmad/method/scripts/tickets.py mark <dir> <ref> done` once local commit + TLR + `CAP-*` sync (`pnpm site:check`) are verified |
| `blocked` / `dropped` | `tickets.py mark --blocked "<reason>"` or `bmad-build-auto` HALT | Halted on non-convergence (`review_loop_iteration > 2`) or external blocker |

---

## 2. Deterministic 0-Token TLR Generator (`scripts/generate_story_tlr.py`)

At story closure (`on_complete` in `bmad-build` / `bmad-build-auto`, or invoked standalone), `scripts/generate_story_tlr.py` deterministically synthesizes the **sole committed story artifact (`[R-CORE-11]`)** directly from verified disk artifacts and Git state — consuming **`0` LLM tokens** and eliminating manual metric transcription.

### 2.1 CLI Contract

```text
.venv/bin/python scripts/generate_story_tlr.py \
  (--plan <path/to/leaf-plan.md> | --ticket-dir <epic_or_backlog_dir> --ref <ref>) \
  [--scout-pack .agent_check/scout_pack.md] \
  [--gate-verdict .agent_check/gate_verdict.json] \
  [--token-report-json .agent_check/token_report.json] \
  [--rules-bytes-json .agent_check/rules_bytes.json] \
  [--base-rev <git-sha>] \
  [--date YYYY-MM-DD] \
  [--domain "<Domain / Modules> (feature|hygiene|ux|doc)"] \
  [--out docs/implementation-artifacts/tech-lead-reports/<filename>] \
  [--sync-index] \
  [--allow-partial] \
  [--check]
```

**Behavioral & Fail-Closed Rules:**
1. **Filename Derivation (when `--out` omitted):**
   - Ticketed story (`ticket` / `--ref` numeric or `<epic>.<id>`): `{date}-story-{id_kebab}-{slug}-tech-lead-report.md` (matching `^[\w\-]+-tech-lead-report\.md$`).
   - Standalone/backlog entry: `{date}-{slug}-tech-lead-report.md`.
2. **Fail-Closed Validation (unless `--allow-partial` is explicitly passed for blocked/aborted runs):**
   - Rejects missing `baseline_revision` (or `NO_VCS`), missing `<leaf-stem>-plan.md`, missing any of the 7 layers in `### AD-17 Test Delta`, or missing/failing `.agent_check/gate_verdict.json` (`profile != "pre-merge"` or `passed != true` or `worker_claim_contradicted == true`).
3. **`--sync-index` & `--check`:**
   - `--sync-index` invokes `scripts/generate_tlr_index.py` in-process after writing the TLR so `tech-lead-reports/README.md` stays in sync.
   - `--check` compares rendered output against the existing `--out` file byte-for-byte and exits `1` on drift.

### 2.2 Field-by-Field Data Lineage

| Generated TLR Section | Exact Disk / Git Source | Transformation & Tamper-Proof Rule |
| :--- | :--- | :--- |
| **YAML Frontmatter** (`date`, `story`, `domain`, `summary`, `status`, `route`, `baseline_commit`, `review_loop_iteration`) | `<leaf-stem>-plan.md` frontmatter, `tickets.toml`, `--date`, `--domain` | `story` = `<epic>.<id>` (or plan `ticket`); `summary` = sanitized single line `<= 200` chars (`\|` -> `/`), matching `generate_tlr_index.py`; `route` maps `full -> dispatch`, `oneshot -> oneshot` |
| **Header Metadata** (`Date`, `Story / Sprint Key`, `Capability(ies)`, `Author / Context`, `Associated Commits`) | `tickets.toml` (`covers`, `description`), `<leaf-stem>-plan.md` (`**Traces:**`), `git log --format=%h <base>..HEAD` | Pure deterministic formatting; if `covers` contains `CAP-*`, emit checklist reminder for `docs/product/capabilities.yaml` + `pnpm site:check` |
| **`## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)`** (`<!-- frozen-after-approval:start/end -->`) | `<leaf-stem>-plan.md` `<frozen-after-approval>` + `## Design Notes` + `tickets.toml` (`risk`, `verify`) + `.agent_check/scout_pack.md` | `§1.1` = Intent + Risk tier (`Tier-1` if `risk == "high"`, else `Standard`); `§1.2` = Scout Pack GitNexus & test-reuse inventory + Boundaries; `§1.3` = Acceptance Criteria + `verify`; `§1.4` = I/O & Edge-Case Matrix |
| **`## 2. Implementation Plan`** (`§2.1`–`§2.5`) | `<leaf-stem>-plan.md` (`## Code Map`, `**Execution:**`, `### AD-17 Test Delta`) | `**Execution:**` checkboxes routed by path prefix into `§2.1`–`§2.4`; `§2.5` embeds verbatim `### AD-17 Test Delta` 7-layer table |
| **`## 3.1 Created & Modified Files`** | `git diff --name-status <base>..HEAD` + `--numstat` | Deterministic table (`A` -> Created, `M` -> Modified, `R` -> Refactored, `D` -> Deleted) |
| **`## 3.2 Quantitative Metrics, Honest Coverage & Static Quality`** | `.agent_check/gate_verdict.json` (`GateVerdict.checks[]`) | Parses `diff-cover` (`%`), `coverage-gate` (Tier-1 branch), `lint-tests`, `ruff-check`/`ruff-format`, `mypy`, `lint-imports`, `lint-spine`, `openapi-check`, `vitest-openapi-mocks`, `rules-lint`, `governance-lint`, `fixture-index` directly from `GateCheckResult` (`passed`, `exit_code`, `excerpt`) |
| **`## 3.3 Scoped AD-17 Verification & Test Delta`** | `.agent_check/gate_verdict.json` + `git diff --stat <base>..HEAD -- tests/ apps/web/e2e/` | Lists exact executed commands, durations (`duration_s`), and added/removed test file counts |
| **`## 3.4 Token, Test-Efficiency KPIs & Flake Log`** | `agent_token_report.py --format json` (`aggregate_reports` dict) + `check_agent_rules.py` | Injects `total_input_tokens`, `test_related_input_tokens`, `cache_hit_rate`, `duplicate_read_rate`, `r_read_02_full_read_count`, `model_breakdown`, `activity_breakdown`, `matched_conv_ids`, and `AGENTS.md` / always-on byte counts; renders `— (ORCIA_TRANSCRIPTS_DIR unset)` if JSON absent |
| **`## 3.5 Spec Change Log & Review Triage`** | `<leaf-stem>-plan.md` (`## Plan Change Log`, `## Review Triage Log`, `lenses_ran`) | Verbatim transfer of recorded loopbacks, lens IDs, and triage dispositions |

### 2.3 Downstream Compatibility Proof

1. **`scripts/check_implementation_docs.py`:**
   - Filename matches `re.compile(r"^[\w\-]+-tech-lead-report\.md$", re.UNICODE)`.
   - Top-level headings match all three `MANDATORY_SECTIONS` regexes verbatim:
     - `## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)` matches `^##\s+1\.\s+.*(analyse\s+du\s+besoin|needs\s+analysis)`
     - `## 2. Implementation Plan` matches `^##\s+2\.\s+.*(plan\s+d['’]impl[ée]mentation|implementation\s+plan)`
     - `## 3. Summary of Changes & Results (Post-Implementation)` matches `^##\s+3\.\s+.*(bilan\s+des\s+modifications|summary\s+of\s+changes)`
2. **`scripts/generate_tlr_index.py`:**
   - Leading YAML frontmatter (`---\n...\n---`) defines `date`, `story`, `domain`, `summary` (`<= 200` chars), matching `_parse_frontmatter()` and `collect_entries()` without falling back to regex heuristics.
3. **`pnpm site:sync && pnpm site:check` & `docs/product/capabilities.yaml`:**
   - `--sync-index` updates `docs/implementation-artifacts/tech-lead-reports/README.md` via `generate_tlr_index.run()`, ensuring `pnpm site:check` passes immediately; when `tickets.toml` `covers` references `CAP-*`, `generate_story_tlr.py` verifies or reminds the operator to sync `docs/product/capabilities.yaml` before `pnpm site:check`.

### 2.4 Coexistence & Immutability Contract

- All **304** historical TLRs under `docs/implementation-artifacts/tech-lead-reports/` and `scripts/tlr_index_legacy.json` remain **immutable**.
- New BMAD v7.2 stories never author TLRs manually during planning or coding: planning/execution happens in `<leaf-stem>-plan.md`, and `generate_story_tlr.py` emits the permanent TLR deterministically at closure as the sole committed story report (`[R-CORE-11]`).

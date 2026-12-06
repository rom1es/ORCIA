---
title: 'ORC-02: BMAD v7 stateless-fixer precedence, reviewer guardrails, R-READ-01 diff carve-out, and worker hygiene'
type: feature
ticket: '2'
created: '2026-12-06'
status: built
baseline_revision: 'd7c68e40905fd6003ab3659ab5abf096c5f1a2e2'  # pragma: allowlist secret
route: full
route_source: pinned
risk: medium
review: thorough
review_source: pinned
lenses_ran:
  - edge-case-hunter
  - verification-gap
  - arch-orcia
review_loop_iteration: 0
context:
  - docs/agent-playbooks/GOVERNANCE-SSOT.md
  - _bmad/custom/rules.toml
  - _bmad/custom/bmad-code-review.toml
  - AGENTS.md
  - .agents/skills/bmad-build/step-04-review.md
  - .agents/skills/bmad-build/step-03-implement.md
  - .agents/skills/bmad-build/review-prompts/edge-case-hunter.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** REQ-05, REQ-06, REQ-07, REQ-08, INV-1, INV-2, INV-3, INV-6, OKR-1..5

**Problem:** `OPT-06` hit a 303k cache miss from dev-worker re-engagement (`step-04-review.md` L87), Markdown-vs-JSON conflict on `edge-case-hunter`, 274k `arch-orcia` peak from 150 L diff slicing + static/governance drift, and worker cache eviction + `edit_file` churn.

**Approach:** Single 6-file lot adding stateless-fixer precedence, strict JSON on `edge-case-hunter`, diff-scoped reviewer guardrails (1-line `post-worker` verdict + `Code Map` reuse), `AGENTS.md` `[R-READ-01]` `.diff` carve-out (`<= 4,096 B`), worker hygiene, and unit tests.

## Boundaries & Constraints

**Always:** `INV-1` (`GOVERNANCE-SSOT.md` `§5` `W_plan > 3k` intact; `AGENTS.md <= 4,096 B`; always-on `<= 20,480 B`; `lint_agent_governance.py` `0` drift); `INV-2` (`edge-case-hunter` blind until Step 5, raw JSON array, zero plan injection); `INV-3` (zero 4th manifest — reuse `{plan_file}` `## Code Map`, `.agent_check/scout_pack.md`, 1-line `post-worker` `gate_verdict.json` verdict); `INV-6` (`6 <= 12` files); `R-CORE-11` (`<= 400 L`).

**Never:** Edit `.agents/skills/bmad-build/*`; weaken `W_plan > 3k`; duplicate `"Approve and stop"` into `rules.toml` (`len(q08_hits) == 1` in `bmad-build.toml`); match non-code skills; touch `core.active_initiative`.

## I/O & Edge-Case Matrix

| ID | Case | Input | Expected Output | On Violation |
|---|---|---|---|---|
| REQ-05 | Step 4 `patch` | `bmad-build*` facts | Supersedes `step-04-review.md` L87 & `step-03-implement.md` L31; fresh stateless `bmad-fixer-worker` (`flash`, 1 attempt, findings+paths+lines) | Unit test fails |
| REQ-06 | `edge-case-hunter` | `rules.toml` & `bmad-code-review.toml` | Raw JSON array per `.agents/skills/bmad-build/review-prompts/edge-case-hunter.md`; no Markdown; `{claims_file}` unread until Step 5; no plan ref | Unit test fails |
| REQ-07 | Reviewers & `.diff` | `arch-orcia`/`flash` lenses + `AGENTS.md` | No `agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, or diff-visible re-reads; 1-line verdict + `Code Map` (non-blind); `400-600` L `.diff` reads | Governance lint / test fails |
| REQ-08 | Worker hygiene | `implementation_handoff` | `agent_check.py impact --files ...`/targeted tests (no full `tests/integration/ -n 4`), 1 `ruff format` pass/batch or hunk re-read, `<= 400 L` upfront extraction (no `<= 350 L` golfing), zero `&&` | Unit test fails |

</frozen-after-approval>

## Code Map

- `_bmad/custom/rules.toml` (126 L): `orcia-build-shared-orchestration` — `persistent_facts` (L60-63), Gate Hook (L68), `implementation_handoff` (L70-78), `quick` (L80-88), `arch-orcia` (L95-103), `edge-case-hunter` (L105-112, conflict L111), `verification-gap` (L114-121).
- `_bmad/custom/bmad-code-review.toml` (68 L): `quick` (L11-20), `arch-orcia` (L27-35), `edge-case-hunter` (L37-44, conflict L43), `verification-gap` (L46-53).
- `docs/agent-playbooks/GOVERNANCE-SSOT.md` (55 L): `§3` (L26-39), `§4` (L41-47), `§5` `W_plan > 3k` (L51, untouched).
- `AGENTS.md` (29 L, `3,791 B`/`4,096 B`): `[R-READ-01]` (L20).
- `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` (342 L, cap `<= 400 L`): `_resolve_skill` (L262), override & dedup tests (L285-342).
- `tests/unit/tooling/test_preflight_and_governance_lint.py` (275 L): governance lint & TOML checks (L182-255).

## Tasks & Acceptance

**Execution (6 Files):**
- [x] `_bmad/custom/rules.toml` -- Add `ORCIA Precedence — Stateless Fixer Only` to `persistent_facts`; pass 1-line `post-worker` `gate_verdict.json` verdict in Gate Hook (L68); tighten `implementation_handoff` (L70-78); align `quick`/`arch-orcia`/`edge-case-hunter`/`verification-gap` -- `REQ-05..08`.
- [x] `_bmad/custom/bmad-code-review.toml` -- Sync `quick`/`arch-orcia`/`edge-case-hunter` (raw JSON, blind)/`verification-gap` guardrails (L11-53) -- `REQ-06..07`.
- [x] `docs/agent-playbooks/GOVERNANCE-SSOT.md` -- Add concise cross-refs in `§3` (1-line `post-worker` verdict; no static/test runs in reviewers) & `§4` (stateless `bmad-fixer-worker` only; never re-engage `bmad-dev-worker`); preserve `§5` -- `REQ-05,07`, `INV-1,3`.
- [x] `AGENTS.md` -- Add `400-600` L `.agent_check/tmp/*.diff` carve-out to `[R-READ-01]` (L20) within `<= 4,096 B` -- `REQ-07`, `INV-1`.
- [x] `tests/unit/tooling/test_stage_diff_and_bmad_overrides.py` -- Parametrized assertions (`<= 400 L`) for REQ-05..08 & INV-2..3.
- [x] `tests/unit/tooling/test_preflight_and_governance_lint.py` -- Assert `AGENTS.md` carve-out `<= 4,096 B`, `check_agent_rules.py` `<= 20,480 B`, and `GOVERNANCE-SSOT.md` `§3`/`§4`/`§5` (`W_plan > 3k`).

**Acceptance Criteria:**
- REQ-05: WHEN Step 4 emits `patch` findings, resolved `bmad-build*` facts mandate stateless `bmad-fixer-worker` (`flash`), superseding `step-04-review.md` L87 & `step-03-implement.md` L31 while keeping `W_plan > 3k` in `§5`.
- REQ-06: WHEN `edge-case-hunter` runs in `bmad-build*`/`bmad-code-review`, it mandates raw JSON array output (zero Markdown), `{claims_file}` unread until Step 5, and zero plan/Code-Map injection.
- REQ-07: WHEN reviewers run, they forbid `agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, and diff-visible re-reads; non-blind lenses reuse `## Code Map` + 1-line `post-worker` verdict; `AGENTS.md` allows `400-600` L `.diff` reads (`<= 4,096 B`).
- REQ-08: WHEN `bmad-dev-worker` runs `implementation_handoff`, it restricts tests to `agent_check.py impact`/targeted files, mandates 1 `ruff format` pass/batch or hunk re-read, enforces `<= 400 L` upfront extraction, and forbids `&&`.

## Implementation Notes

- Executed single bounded 6-file lot via fresh `ORC-02 Dev Worker` (`flash`).
- Step 3 verification passed: `gate --profile post-worker` (`6/6` checks), `lint_agent_governance.py` (`AGENTS.md=3843 B <= 4096 B`, `0` drift), `check_agent_rules.py` (`always-on=3854 B <= 20480 B`), `pytest` (`24 passed`), `test_stage_diff_and_bmad_overrides.py` (`400 L <= 400 L`).
- Staged default blind diff at `.agent_check/tmp/diff-d7c68e40905f.diff` (`269` lines, `0` plan/claims/TLR leaks).

## Plan Change Log

## Review Triage Log

### 2026-12-07 — Thorough Review Pass (`arch-orcia`, `verification-gap`, `edge-case-hunter`)
- verdicts: 6 findings (`arch-orcia`: 1, `verification-gap`: 0, `edge-case-hunter`: 5) — medium 3, low 2, false 0 (partial false on `step-oneshot` inside finding 5)
- findings:
  - `[low]` `[patch]` `tests/unit/tooling/test_preflight_and_governance_lint.py:187` (`arch-orcia`) — `ssot.split("## 4.")` checked `§1–§3` combined instead of strictly `§3`; patched via stateless `ORC-02 Review Fixer` to split on `"## 3."` before `"## 4."`.
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:58-69` (`edge-case-hunter` #1, grouped with #5) — `intent-alignment` omitted the 3 reviewer prohibitions (`agent_check.py static`/`pytest`/`ruff`/`mypy`, unmodified governance audits, diff-visible re-reads); patched via stateless `ORC-02 Review Fixer` + `ORC-02 Ruff Fixer` (`SIM905`) and asserted in `test_stage_diff_and_bmad_overrides.py` (`397 L`).
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:58-69` (`edge-case-hunter` #5, `kind: claim`, grouped with #1) — REQ-07 claim contradicted by `intent-alignment` omitting the 3 prohibitions; resolved in the same patch above.
  - `[low]` `[patch]` `_bmad/custom/rules.toml:76-126` (`edge-case-hunter` #2) — `gate_verdict.json` lacked `(if present)` / `post-fixer` fallback for `oneshot` or post-fixer passes; patched via stateless `ORC-02 Review Fixer` to mark `(if present; latest post-worker or post-fixer verdict)`.
  - `[medium]` `[patch]` `_bmad/custom/bmad-code-review.toml:17,33,53` (`edge-case-hunter` #3) — `no-plan` mode leaves `{plan_file}`/`{ticket_file}` empty; patched via stateless `ORC-02 Review Fixer` to mark `{ticket_file}` and `{plan_file}` as `(if present)`.
  - `[low]` `[patch]` `_bmad/custom/rules.toml:68` (`edge-case-hunter` #4) — `bmad-build-auto` L115/L117/L40 & `route=full` direct-patch fallbacks patched via stateless `ORC-02 Review Fixer`; `step-oneshot` direct patching is `false` (no dev worker in `oneshot` mode).
- Post-fixer verification: `gate --profile post-fixer` (`6/6` checks PASS after `ORC-02 Ruff Fixer`), `lint_agent_governance.py` (`AGENTS.md=3843 B`, `0` drift), `check_agent_rules.py` (`always-on=3854 B`), `pytest` (`24 passed`), `test_stage_diff_and_bmad_overrides.py` (`397 L <= 400 L`).

## Verification

### AD-17 Test Delta

| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/tooling/{test_stage_diff_and_bmad_overrides,test_preflight_and_governance_lint}.py` | Precedence, JSON contract, guardrails, byte budget |
| **L1b — TS/Vitest** | N/A | — | Governance/prompt docs only |
| **L2 — PG18/Redis/S3** | N/A | — | No DB/Redis/S3 code |
| **L3 — Contract** | N/A | — | No API/connector schema change |
| **L4 — Evals ($0)** | N/A | — | Deterministic governance lint + telemetry |
| **Security/Red-Team** | N/A | — | No runtime auth/RBAC/SSRF change |
| **L5 — Playwright E2E** | N/A | — | No UI/E2E change |

**Commands:**
- `.venv/bin/python scripts/lint_agent_governance.py` -- `AGENTS.md <= 4096 B, 0 drift`
- `.venv/bin/python scripts/check_agent_rules.py` -- `always-on <= 20480 B`
- `.venv/bin/pytest tests/unit/tooling/test_stage_diff_and_bmad_overrides.py tests/unit/tooling/test_preflight_and_governance_lint.py --no-cov -q` -- `0` failures
- `.venv/bin/python scripts/agent_check.py gate --profile post-worker` -- `0` static/governance errors

# Orchestrator Playbook — Story Execution Pipeline

Load this playbook **once** in the parent thread when executing any Epic story or multi-file feature (`R-ROUTE-07`).

## Core Operating Rules
- **1 Story = 1 Fresh Conversation (`R-ROUTE-06`)**: Always start each story in a brand-new conversation (never chain two stories in one thread). Keep parent `<= 45` turns; on heavy `CHANGES_REQUIRED` bounces after `> 45` parent turns, commit WIP and continue in a fresh conversation passing only TLR and review report paths.
- **Thin Parent (`<= 45` turns)**: Parent reads ONLY `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities-index.md`, the target `docs/planning-artifacts/epics/epic-NN.md` section, relevant `AD-*` files, and the story's Tech Lead Report (TLR). Batch independent reads in one turn (`R-ROUTE-08`).
- **Zero Direct Coding or Debug Loops**: Parent MUST NEVER edit `apps/`, `packages/`, or `tests/` directly and MUST NEVER run iterative test/fix cycles.
- **Strict Scope Fence**: Implement ONLY the current story's acceptance criteria and the scoped `AD-17` layers declared in TLR `§2.5`. Do NOT bleed into later stories, do NOT add unrequested test layers or coverage-padding tests, and do NOT modify Playwright E2E specs or `docs/product/capabilities.yaml` unless explicitly required by the current story.
- **Read/Edit Prohibitions**: NEVER full-read `docs/testing-strategy.md`, `architecture.md`, `epics.md`, `docs/implementation-artifacts/tech-lead-reports/README.md`, or `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`. NEVER manually edit `tech-lead-reports/README.md` or `docs/product/capabilities-index.md` (`pnpm site:sync` regenerates them).
- **Hygiene & Controlled Test Consolidation**: English only for code/tests/docs/TLR; bilingual `fr`/`en` parity for UI labels; every created/modified file `<= 300–400` lines (split test suites by coherent subdomain, never by story; split monolithic UI test files `> 1,000` L when touched); zero legacy confidential terms. Assertion removal or merging is permitted ONLY when explicitly planned as `Consolidate/Delete` in TLR `§2.5` (Architect-approved) and verified with `0` new surviving mutants via `mutmut` (never delete OpenAPI/AST gates, security/decision matrices, or clean fast `< 100 ms` / `<= 3`-mock unit tests on coverage subsumption alone). If the epic cites a read-only prototype reference, never copy mock data, timers, raw `#hex` literals, or `@radix-ui/*` into `apps/web` (`AD-22`).

---

## 4-Phase Execution Pipeline

### Phase 0 — Bounded Scout, Frozen TLR & Pre-Impl Architect Gate
1. Run the zero-token deterministic pre-scout first:
   `.venv/bin/python scripts/scout_pack.py --targets <candidate_files> --query "<domain keywords>"`
   Read `.agent_check/scout_pack.md` once (contains target symbol ranges, reusable `@pytest.mark.parametrize` matrices, overlap warnings, `CAP-*` candidates, and shared fakes/fixtures). Dispatch **`bmad-scout` (`flash`, `<= 10` turns)** ONLY if unresolved ambiguity, call-graph questions, or read-only prototype files remain — passing `.agent_check/scout_pack.md` so the scout never re-scans already indexed files.
2. Author the unified TLR (`docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-<id>-<slug>-tech-lead-report.md` for sprint stories, or `<YYYY-MM-DD>-<short-slug>-tech-lead-report.md` ad-hoc; YAML frontmatter `status: ready-for-dev`) and `.agent_check/story_intent.md` (`< 500` tokens):
   - Place `<!-- frozen-after-approval:end -->` strictly **above** `## 2.` so `§2` checkboxes can be ticked cleanly without modifying frozen `§1`.
   - Populate `§1.2` (*Existing Test Estate & Reuse Inventory*, defaulting standalone containers to `None`), `§1.4` (*Single Canonical Layer* per invariant), and `§2.5` (*Test Delta & Reuse Plan* with explicit `Extend | Create | Consolidate/Delete | N/A` statuses).
   - Define exact bounded implementation lots (`<= 12` files / `<= 50` turns per worker; split backend and frontend into separate lots on fullstack stories) and explicit negative scope fences.
3. Dispatch **`bmad-architect-worker` (`pro`, `<= 15` turns)** to review TLR `§1–§2` against `ARCHITECTURE-SPINE.md`, impacted `AD-*` files, and the Anti-Bloat & Test Reuse checklist (`R-ARCH-04`) until **`APPROVED`**.

### Phase 1 — Bounded Lot Implementation (`bmad-dev-worker`, `flash`)
- Dispatch **one fresh `bmad-dev-worker` (`flash`, `<= 50` turns)** per lot sequentially, passing only TLR `§1–§2` path, `.agent_check/story_intent.md`, the assigned lot scope (including `§2.5` Test Delta constraints), and the relevant layer playbook (`docs/agent-playbooks/layers/{backend,frontend}.md`).
- Require batched tool calls (`R-ROUTE-08`), compact test output (`-q --tb=short` / `DEBUG_PRINT_LIMIT=1000 ... --reporter=dot`), and a concise file/verification summary on return.

### Phase 2 — Localized Remediation (`bmad-fixer-worker`, `flash`)
- Route ANY test, lint, typecheck, or review failure to **`bmad-fixer-worker` (`flash`)** sequentially (1 at a time, `<= 3` calls/story) with `.agent_check/story_intent.md` + `<= 20`-line failure digest + target line ranges.
- Enforce `R-ROUTE-03`: after **2 consecutive failures on the same root cause**, stop immediately and escalate a 3-point diagnostic to `pro`.

### Phase 3 — Architect Diff Review, Sequential Gates & Closure
1. Dispatch **`bmad-architect-worker` (`pro`, `<= 20` turns)** for post-implementation **filtered** diff review against `main` (excluding generated SDK, `openapi.json`, lockfiles, and `docs/site-catalog/*`, per `R-ARCH-03`) until **`APPROVED`** (route any findings to `bmad-fixer-worker`, or open a fresh conversation if parent exceeds `45` turns).
2. Run final verification gates **sequentially** (never in parallel, to avoid CPU/DB contention; use `WaitMsBeforeAsync >= 60000` on `< 60 s` checks per `R-ROUTE-08`):
   - If API schemas changed: `.venv/bin/python scripts/export_openapi.py --check` and `.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` (`0`-diff)
   - `pnpm site:sync && pnpm site:check`
   - `timeout -k 10s 120s .venv/bin/python scripts/check_implementation_docs.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/check_agent_rules.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/generate_test_fixture_index.py --check`
   - `timeout -k 10s 120s .venv/bin/python scripts/lint_tests.py` (`0` violations)
   - `.venv/bin/pytest -q --tb=short --no-cov tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/agent_check.py static`
   - `timeout -k 10s 300s .venv/bin/python scripts/agent_check.py impact`
   - `timeout -k 10s 180s .venv/bin/python scripts/agent_check.py budget`
   - *(If Tier-1 modules were modified or `Consolidate/Delete` was performed)* Confirm `mutmut` score (`>= 75%` Tier-1 / `0` new surviving mutants on consolidation) before cleanup.
3. Update the story key to `done` in `docs/implementation-artifacts/sprint-status.yaml`.
4. Complete TLR `§3` (`status: done`, tick all `§2` checkboxes, record honest `diff-cover` / Tier-1 / `mutmut` / `budget` in `§3.2`, `Test Delta` + runtime/containers in `§3.3`, pre/post Architect verdicts in `§3.5`, and empirical telemetry in `§3.4` via `.venv/bin/python scripts/agent_token_report.py --transcripts-dir "${ORCIA_TRANSCRIPTS_DIR:-$HOME/.gemini/antigravity/brain}" --conv <current_conv_id> --format markdown`, falling back to `--story <story_id>` if `<current_conv_id>` is unavailable).
5. Re-run `pnpm site:sync && pnpm site:check`, verify clean `git status` (`0` `.coverage*`, `coverage.xml`, `mutants/`, or `apps/api/mutants/` residue), and commit cleanly (**no push**).

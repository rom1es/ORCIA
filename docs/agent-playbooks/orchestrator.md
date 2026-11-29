# Orchestrator Playbook — Story Execution Pipeline

Load this playbook **once** in the parent thread when executing any Epic story or multi-file feature (`R-ROUTE-07`).

## Core Operating Rules
- **Thin Parent (`<= 45` turns)**: Parent reads ONLY `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities-index.md`, the target `docs/planning-artifacts/epics/epic-NN.md` section, relevant `AD-*` files, and the story's Tech Lead Report (TLR).
- **Zero Direct Coding or Debug Loops**: Parent MUST NEVER edit `apps/`, `packages/`, or `tests/` directly and MUST NEVER run iterative test/fix cycles.
- **Strict Scope Fence**: Implement ONLY the current story's acceptance criteria. Do NOT bleed into later stories, and do NOT modify Playwright E2E specs or `docs/product/capabilities.yaml` unless explicitly required by the current story.
- **Read/Edit Prohibitions**: NEVER read or manually edit `docs/implementation-artifacts/tech-lead-reports/README.md` or `docs/implementation-artifacts/archive/sprint-status-epics-01-32-archive.yaml`. NEVER manually edit `docs/product/capabilities-index.md` (`pnpm site:sync` regenerates it).
- **Hygiene Standards**: English only for code/tests/docs/TLR; bilingual `fr`/`en` parity for UI labels; every created/modified file `<= 300` lines; zero legacy confidential terms; `added_assert_lines >= removed_assert_lines` per modified test file (`scripts/lint_tests.py`). If the epic cites a read-only prototype reference, never copy mock data, timers, raw `#hex` literals, or `@radix-ui/*` into `apps/web` (`AD-22`).

---

## 4-Phase Execution Pipeline

### Phase 0 — Bounded Scout, Frozen TLR & Pre-Impl Architect Gate
1. Dispatch **`bmad-scout` (`flash`, `<= 20` turns)** on the exact target files, symbols, and impacted tests (plus read-only prototype files if referenced by the story).
2. Author the unified TLR (`docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-story-<id>-<slug>-tech-lead-report.md` with YAML frontmatter, `status: ready-for-dev`) and `.agent_check/story_intent.md` (`< 500` tokens):
   - Place `<!-- frozen-after-approval:end -->` strictly **above** `## 2.` so §2 checkboxes can be ticked cleanly without modifying frozen §1.
   - Define exact bounded implementation lots (`<= 12` files / `<= 50` turns per worker; split backend and frontend into separate lots on fullstack stories) and explicit negative scope fences.
3. Dispatch **`bmad-architect-worker` (`pro`, `<= 15` turns)** to review TLR `§1–§2` against `ARCHITECTURE-SPINE.md` and impacted `AD-*` files until **`APPROVED`**.

### Phase 1 — Bounded Lot Implementation (`bmad-dev-worker`, `flash`)
- Dispatch **one fresh `bmad-dev-worker` (`flash`, `<= 50` turns)** per lot sequentially, passing only TLR `§1–§2` path, `.agent_check/story_intent.md`, the assigned lot scope, and the relevant layer playbook (`docs/agent-playbooks/layers/{backend,frontend}.md`).
- Require compact test output (`-q --tb=short` / `--reporter=dot`) and a concise file/verification summary on return.

### Phase 2 — Localized Remediation (`bmad-fixer-worker`, `flash`)
- Route ANY test, lint, typecheck, or review failure to **`bmad-fixer-worker` (`flash`)** sequentially (1 at a time, `<= 3` calls/story) with `.agent_check/story_intent.md` + `<= 20`-line failure digest + target line ranges.
- Enforce `R-ROUTE-03`: after **2 consecutive failures on the same root cause**, stop immediately and escalate a 3-point diagnostic to `pro`.

### Phase 3 — Architect Diff Review, Sequential Gates & Closure
1. Dispatch **`bmad-architect-worker` (`pro`, `<= 20` turns)** for post-implementation diff review against `main` until **`APPROVED`** (route any findings to `bmad-fixer-worker`, or open a fresh session if parent exceeds `80` turns).
2. Run final verification gates **sequentially** (never in parallel, to avoid CPU/DB contention):
   - If API schemas changed: `.venv/bin/python scripts/export_openapi.py --check` and `.venv/bin/python scripts/generate_vitest_openapi_mocks.py --check` (`0`-diff)
   - `pnpm site:sync && pnpm site:check`
   - `timeout -k 10s 120s .venv/bin/python scripts/check_implementation_docs.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/check_agent_rules.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/lint_tests.py` (`0` violations)
   - `.venv/bin/pytest -q --tb=short --no-cov tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`
   - `timeout -k 10s 120s .venv/bin/python scripts/agent_check.py static`
   - `timeout -k 10s 300s .venv/bin/python scripts/agent_check.py impact`
3. Update the story key to `done` in `docs/implementation-artifacts/sprint-status.yaml`.
4. Complete TLR `§3` (`status: done`, tick all `§2` checkboxes, record pre/post Architect verdicts in `§3.5`, and record empirical telemetry in `§3.4` via `ORCIA_TRANSCRIPTS_DIR=/home/romain/.gemini/antigravity/brain .venv/bin/python scripts/agent_token_report.py --conv <current_conv_id> --format markdown`).
5. Re-run `pnpm site:sync && pnpm site:check`, verify clean `git status` (`0` `.coverage*` / `coverage.xml` residue), and commit cleanly (**no push**).

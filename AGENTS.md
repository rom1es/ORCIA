## ORCIA

TS (pnpm/Turborepo/Vite/TanStack Router/React/Tailwind) + Py (uv: orcia-{core,connectors}, apps/{api,worker}; FastAPI/DBOS/Dramatiq/SQLAlchemy/PG18+pgvector/Redis/SeaweedFS).

## Core Invariants

- **[R-CORE-01]** Use `.venv/bin/*` (python/pytest/ruff/mypy/alembic/lint-imports), never global tools.
- **[R-CORE-02]** TDD, scoped `AD-17` (impacted layers, explicit `N/A`, N:N cap links), `diff-cover >=80%` + Tier-1 targets, no padding (extend matrices; no `*_cov.py`/no-assert/mock-only tests), wiring `web->api-client->api->core->PG18`.
- **[R-CORE-03]** Real PG18/Redis in integration (`SharedIntegrationTopology`; `L4a` PR `DeterministicCassetteLLM`, `$0`); `L1a` units socket/DB-hermetic; no `pytest --cov` w/ `testcontainers` (`coverage run --parallel-mode`+`--no-cov`; no `@pytest.mark.perf` tracing).
- **[R-CORE-04]** DAG (`lint-imports`): `orcia_kernel<-orcia_core<-orcia_connectors<-orcia_api/orcia_worker`; no cycles/cross-domain `_internal`/SDKs in kernel/domain/ports; DTOs `orcia_api/schemas/`, errors `<domain>/errors.py`, DI root, `InMemory*` in `tests/unit/fakes/`, `domain_events_outbox`.
- **[R-CORE-06]** No deps outside `ARCHITECTURE-SPINE.md` unless updated (`lint_spine.py`=0).
- **[R-CORE-07]** No orphan `TODO`/`FIXME`; `TODO(key)` cites an active BMAD v7 ticket (`docs/implementation-artifacts/bmad/`).
- **[R-CORE-11]** Intent in `*-plan.md` (no manual §1-§2 TLR); sole closure artifact is TLR via `agent_check.py close-story`/`generate_story_tlr.py` (docs/config/hygiene exempt; commit TLR before non-docs/config merge). Never touch its `README.md`; check `capabilities-index.md` before `capabilities.yaml`; on cap/spine/route edits run `pnpm site:sync` then `pnpm site:check`. Files `<=400` L (split by subdomain).
- **[R-CORE-12]** Run `.venv/bin/python scripts/agent_check.py {static|impact|full|gate|stage-diff|close-story|...}` (`timeout -k 10s`; no `&&`, raw `grep -rn`/`rg`, `manage_task`/`schedule()` polling on bg `run_command`, short `NotificationTimeoutSeconds` (<600s) on `close-story` >150k, or weaker checks); 0-token intel (`scripts/scout_pack.py --story <id>`, `agent_check.py impact`, `scripts/agent_search.py`; no GitNexus MCP). Non-trivial stories (incl. native Plan-Execute): run `quick` flash review lens on `stage-diff` before `agent_check.py close-story`; stop once `gate --profile pre-merge` or `close-story` passes (no extra `static`/`impact`).
- **[R-CORE-13]** Never delete active `PWD` worktree without rotate-session warning; `Q-08` rotate before heavy execution (`>40-50k` tok), plans `<=1,300` tok, no heavy-thread post-merge Git/worktree cleanup; rotate at >100k/45t via `{plan_file}`+`gate_verdict.json` (hard <220k/65t, incl. E2E loops).
- **Bootstrap**: Missing `.venv`/`.secrets.baseline`/`node_modules` -> `bash scripts/init_worktree.sh`.

## Read Discipline

- **[R-READ-01]** Read by symbol/non-overlapping slices (`<=150` L if `>200` L, `StartLine=prev_EndLine+1`; `.agent_check/tmp/*.diff` `<=400-600` L); never re-read unchanged files, overlaps, `*-plan.md`, or `.agent_check/gate_verdict.json` in context.
- **[R-READ-02]** Never full-read `apps/web/dist/`, `packages/api-client/src/generated/`, `openapi.json`, lockfiles, `capabilities.yaml`, `architecture.md`, `docs/testing-strategy.md`, `tech-lead-reports/README.md`, `docs/implementation-artifacts/archive-v6/` (`bmad/archive/`).
- **[R-READ-03]** Check `tests/README.md` before searching `tests/`.
- **[R-READ-04]** Before editing, use `scripts/agent_search.py` + bounded symbol reads; batch same-file edits in one `edit_file(Edits=[...])` call (no confirmatory re-reads).

## Where Things Are

- Spine/ADRs: `docs/architecture/{ARCHITECTURE-SPINE.md,adr/}`
- Epics/Caps: `docs/implementation-artifacts/bmad/`, `docs/product/capabilities{-index.md,.yaml}`
- Testing: `scripts/{agent_check.py,init_worktree.sh}`, `tests/README.md`, `pnpm db:reset` (`docs/testing-strategy.md` ref)

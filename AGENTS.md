## ORCIA

Hybrid TS (pnpm/Turborepo, Vite/TanStack Router, React, Tailwind) + Python (uv: orcia-core, orcia-connectors, apps/api, apps/worker; FastAPI, DBOS, Dramatiq, SQLAlchemy, PG18+pgvector, Redis, SeaweedFS).

## Core Invariants

- **[R-CORE-01]** Use `.venv/bin/*` (`python`, `pytest`, `ruff`, `mypy`, `alembic`, `lint-imports`); never global/system tools.
- **[R-CORE-02]** Strict TDD, scoped `AD-17` (impacted layers; explicit `N/A`; N:N cap traceability), executable `diff-cover >=80%` + Tier-1 targets, zero padding (extend canonical matrices; no `*_cov.py`/no-assertion/mock-only tests), vertical wiring (`web->api-client->api->core->PG18`).
- **[R-CORE-03]** Never mock PG18/Redis in integration (`SharedIntegrationTopology`; `L4a` PR `DeterministicCassetteLLM`, `$0`); keep fast unit suites (`L1a`) socket/DB-hermetic; never use `pytest --cov` with `testcontainers` (`coverage run --parallel-mode` + `--no-cov` in Stage 3/CI; never trace `@pytest.mark.perf`).
- **[R-CORE-04]** Modular DAG (`lint-imports`): `orcia_kernel<-orcia_core<-orcia_connectors<-orcia_api/orcia_worker`; no cycles, cross-domain `_internal`, or SDKs in kernel/domain/ports; DTOs in `orcia_api/schemas/`, errors in `<domain>/errors.py`, Composition Root DI, `InMemory*` in `tests/unit/fakes/`, side effects via `domain_events_outbox`.
- **[R-CORE-06]** No deps outside `ARCHITECTURE-SPINE.md` without updating it (`lint_spine.py` = `0`).
- **[R-CORE-07]** No orphan `TODO`/`FIXME`; every `TODO(key)` cites an active BMAD v7 ticket or backlog entry (`docs/implementation-artifacts/bmad/`).
- **[R-CORE-11]** Pre-edit intent lives solely in `*-plan.md` (no manual §1-§2 TLR); sole committed closure artifact is the TLR (`docs/implementation-artifacts/tech-lead-reports/<YYYY-MM-DD>-{story-<id>-<slug>|<slug>}-tech-lead-report.md`) emitted once at closure via `agent_check.py close-story` / `generate_story_tlr.py` (docs/config/hygiene exempt). Never read/edit its `README.md`; check `capabilities-index.md` before `capabilities.yaml`; `pnpm site:sync && pnpm site:check` on cap/spine/route changes. Files `<=400` L (split tests by subdomain, not story).
- **[R-CORE-12]** Run `.venv/bin/python scripts/agent_check.py {static|impact|full|budget|all|fuzz|gate|e2e-shards|preflight|run|search|stage-diff|close-story}` (`timeout -k 10s`; no `&&` chains, raw `grep -rn`/`rg`, `manage_task` polling, or weaker assertions/timeouts); use 0-token code-intel (`scripts/scout_pack.py --story <story>`, `agent_check.py impact`, `scripts/agent_search.py`) and `agent_check.py close-story` at story closure.
- **[R-CORE-13]** Never delete the worktree matching active `PWD` without explicitly warning the operator to rotate sessions immediately; apply `Q-08` rotation before execution on heavy ad-hoc planning (`>40-50k` tokens), compact plans (`<=1,300` tokens), and no heavy-thread reuse for post-merge Git/worktree housekeeping.
- **Bootstrap**: Missing `.venv`, `.secrets.baseline`, or `node_modules` -> `bash scripts/init_worktree.sh` once.

## Read Discipline

- **[R-READ-01]** Read by symbol or bounded lines (`<=150` L if `>200` L, except `.agent_check/tmp/*.diff` up to `400-600` L); never re-read unchanged context.
- **[R-READ-02]** Never full-read `apps/web/dist/`, `packages/api-client/src/generated/`, `openapi.json`, lockfiles, `capabilities.yaml`, `architecture.md`, `docs/testing-strategy.md`, `tech-lead-reports/README.md`, or `docs/implementation-artifacts/archive-v6/` (`bmad/archive/`).
- **[R-READ-03]** Check `tests/README.md` before searching `tests/`.
- **[R-READ-04]** On edited files, `grep -n` + bounded read target symbols before editing.

## Where Things Are

- Spine/ADRs: `docs/architecture/{ARCHITECTURE-SPINE.md,adr/}`
- Epics/Caps: `docs/implementation-artifacts/bmad/`, `docs/product/capabilities{-index.md,.yaml}`
- Testing/Reset: `scripts/{agent_check.py,init_worktree.sh}`, `tests/README.md`, `pnpm db:reset` (`docs/testing-strategy.md`: human ref)

# Unified Master Prompt to Copy-Paste into Antigravity (v3)

Copy and paste the block below into **Antigravity** to execute both **package simplification (`orcia-connectors` + declarative `packs/`)** and **Process Studio v2** simultaneously:

```
@antigravity /orchestrate-epic

Context & Authority:
You are working on the ORCIA monorepo. We are jointly delivering the architectural simplification of Packs/Connectors (Epic 10) and the deployment of ORCIA Process Studio v2 (Epic 9).
The reference specification documents are:
- `specs/epic-10-packs-simplification/00-principes-packs-et-epic-simplification.md`
- `specs/epic-09-process-studio/00-epic-brief-and-stories.md`
- `specs/epic-09-process-studio/01-ux-ascii-wireframes.md`
- `specs/epic-09-process-studio/02-backend-architecture-and-schemas.md`
- `specs/epic-09-process-studio/03-antigravity-tasks-breakdown.md`
The reference functional prototype for SDLC business content is `Workflow agentique 2.html`.

7 Non-Negotiable Architectural Golden Rules:
1. Python Package Simplification (`packages/`): Only 2 backend Python packages may remain in `packages/`:
   - `packages/orcia-core` (which absorbs `orcia-kernel` into `orcia_core.kernel`, manages DBOS, the Permission Broker, the 4 generic deterministic Gate runners, S3 Claim-Check storage, and `DeclarativePackLoader`).
   - `packages/orcia-connectors` (which consolidates all technical connectors: Jira, Confluence, Git, SQL, and MCP Client behind the single 4-method interface `OrciaConnectorProtocol`: `healthcheck`, `read`, `preview_write`, `execute_write`).
2. 100% Declarative Packs (`packs/<domain>/`): A business Pack contains ZERO Python or React code. Convert and move `packages/orcia-pack-sdlc` and `packages/orcia-pack-builder` into the declarative directories `packs/sdlc/` and `packs/orcia-docs/` (YAML and Markdown files only), then permanently delete `packages/orcia-pack-sdlc/`, `packages/orcia-pack-builder/`, and `packages/orcia-kernel/`.
3. Zero Business Leakage in `orcia-core`: No keyword `jira`, `confluence`, `git`, `prd`, `wsjf`, `rovo`, `copilot`, or `safe` may exist in `packages/orcia-core`.
4. Separation of Value Stream (Macro-VSM) vs Unit Bounded Workflows: The 11-step chain from the HTML POC is loaded from `packs/sdlc/workflows/vsm-portal-core-idea-to-prod.yaml` (`ValueStreamMapSpec`), and each tooled step points to a short, standalone DBOS workflow (`wf-01-qualification-prd.yaml`, `wf-03-etude-architecture.yaml`, `wf-06-decoupe-us.yaml`, `wf-08-dev-external-gate.yaml`).
5. Zero "Orchestrator Agent" Reading Chat (ADR-01 & ADR-02): All transitions between sub-steps are driven by `DeterministicSubStepSpec` and DBOS signals (`DBOS.recv`).
6. Gates Pipeline (ADR-06): The 4 generic deterministic runners always execute first with bounded auto-remediation (max 3 attempts) before invoking probabilistic challenger/evaluator agents.
7. S3 Claim-Check & Cyclic Idempotency: Every artifact or diff > 4 KB is stored in SeaweedFS via `ClaimCheckPointer(s3_uri, sha256, byte_size)`. Every step idempotency key includes `:iter-{iteration}` to support return loops in `corrections` mode.

Execution Plan:
Execute tasks `TASK-01` through `TASK-08` described in `specs/epic-09-process-studio/03-antigravity-tasks-breakdown.md` in strict order.
Validate each task with `ruff check`, `pytest`, `pnpm lint`, and `pnpm typecheck`, starting immediately with `TASK-01`.
```

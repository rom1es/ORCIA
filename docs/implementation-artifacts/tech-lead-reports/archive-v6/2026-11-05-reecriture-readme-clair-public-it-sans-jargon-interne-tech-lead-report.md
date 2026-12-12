# 2026-11-05 — Complete Rewrite of README.md for an IT Audience Without Internal Jargon

- **Date** : 2026-11-05
- **Story / Sprint Key** : `2026-11-05-reecriture-readme-clair-public-it-sans-jargon-interne` (`Cross-Cutting Documentation Adjustment`)
- **Author / Context** : Complete rewrite of the repository root `README.md` file to replace internal BMAD/ORCIA design jargon with clear, fluid, standard documentation immediately understandable by IT professionals (developers, architects, DevOps engineers, project managers, CIOs) discovering the platform for the first time.
- **Associated Commits** : `ac515c9`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Identified Issue** : The existing `README.md` file (325 lines) was written using internal project design vocabulary (identifiers `AD-1`..`AD-21`, `UX-DR1`..`UX-DR16`, `FR-*`, `NFR-*`, `UJ-*`, `Direction C`, `Verrou V1..V5`, `Palier 1a / 1b / 2`, `Couche 5`, `HumanLedAnchorCard`, `ProgressiveDay0AccostageBanner`, `AssistantHarness`, `Blackboard append-only`, `run-lock.json`, `DNA DIRECTIVE -> NORME -> MECANISME`, `Passthrough vs Service Principal`, `Tie-Break`, `Rubber-stamping`, `orcia://system/bootstrap/*`, internal personas). For an external IT professional discovering the repository, these terms obscure the value proposition, how the 8 application screens work, and the technical architecture.
- **Expected Behavior** :
  1. Completely remove all codes, identifiers, and acronyms specific to ORCIA's internal design from `README.md`.
  2. Clearly explain what ORCIA is: a human-governed platform for orchestrating AI agents, reusable skills (*Skills*), and business processes.
  3. Present the 4 concrete problems solved for IT and business teams: human control and source traceability (ending the "black box" effect), organization by workspaces connected to enterprise tools (Git, Confluence, Jira, databases, MCP tools), clear distinction between Conversational Assistant, Agents, Skills, and Processes, and control over security and AI model usage costs.
  4. Describe the 8 application screens (*Cockpit*, *My Assistant*, *My Workspaces*, *My Agents & Skills*, *My Processes*, *Control Center & Costs*, *Settings*, *Contextual Help*), the technical architecture using standard industry terms, the monorepo layout, the quickstart guide (including creating the first administrator account on initial launch and resetting via `pnpm db:reset`), and useful day-to-day commands.
- **Specific Constraints** : No changes to application code or architecture documents (`docs/planning-artifacts/`); maintain `lint_spine.py` compliance (`0 findings`).

### 1.2 Exploration, GitNexus Impact Analysis, Refactoring & Technical Debt
- **GitNexus Impact Analysis** :
  - Strictly documentation scope (`README.md` and Tech Lead reports registry `docs/implementation-artifacts/tech-lead-reports/`). No Python or TypeScript symbol indexed in the call graph is modified.
- **Exploration & Key Figures** :
  - Analysis of the existing `README.md` (325 lines) and exhaustive inventory of internal terms to prohibit so as to guarantee `0` residual occurrences.
  - Verification of quickstart commands (`pnpm db:up`, `pnpm db:migrate`, `pnpm db:seed`, `pnpm db:reset`, `./manage.sh`, ports `3100` and `8000`) to confirm operational accuracy.
- **Factorization Opportunities & Mitigating Emerging Technical Debt** :
  - Clear, modular structuring of `README.md` into 8 readable sections with a standardized Mermaid diagram, summary tables, and step-by-step walkthroughs. No additional technical debt ticket required.

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- Not applicable (documentation-only change, no Alembic migration).

### 2.2 Hexagonal Domain Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- Not applicable (no modification to the Python core or workers).

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- Not applicable (no modification to FastAPI routes or OpenAPI client).

### 2.4 User Interface & Experience (`apps/web/`) and Root Documentation (`README.md`)
- Complete rewrite of `README.md` following this outline:
  1. **General Overview of ORCIA** : Clear definition of the platform (human-governed orchestration of AI agents, reusable skills, and business processes).
  2. **What Concrete Problems Does ORCIA Solve?** :
     - Breaking out of the AI "black box" effect (explicit human validation steps, verifiable source citations);
     - Organizing work through Workspaces connected to the information system (Git, Confluence, Jira, databases, MCP servers);
     - Clearly structuring usage patterns: Conversational Assistant, Specialized Agents, Skills, and Processes;
     - Controlling security (role- and scope-based access control, secret encryption, isolated execution) and costs (budget tracking and quotas).
  3. **Key Concepts** : Summary table distinguishing *Workspace*, *Conversational Assistant*, *Agent*, *Skill*, and *Process*.
  4. **Functional Overview (The 8 Application Screens)** : User-oriented presentation of *Cockpit*, *My Assistant*, *My Workspaces*, *My Agents & Skills*, *My Processes*, *Control Center & Costs*, *Settings*, and *Contextual Help*.
  5. **Technical Architecture** : Mermaid diagram and table of standard technology stack components (React 19 / TypeScript / Vite frontend, Python 3.12 / FastAPI REST API, asynchronous processing and crash-resilient workflows, PostgreSQL 18 with vector and full-text search, Redis 7.4, SeaweedFS S3 object storage, isolated script execution).
  6. **Repository Organization (Monorepo)** : Annotated directory tree (`apps/web`, `apps/api`, `apps/worker`, `packages/`, `infra/`, `scripts/`, `tests/`, `docs/`).
  7. **Quickstart Guide** : Prerequisites, `.env` configuration, Docker launch, Python/Node installation, database initialization, Web (`http://localhost:3100`) and API (`http://localhost:8000/docs`) access, creating the first administrator account on initial launch, and database reset (`pnpm db:reset`).
  8. **Useful Day-to-Day Commands** : Service management (`./manage.sh`, `pnpm dev:*`), running tests, code quality checks, and environment reset.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification / Refactoring) | Summary Description |
| :--- | :--- | :--- |
| `README.md` | Modification (Complete Rewrite) | Full replacement of the former `README.md` (325 lines of internal jargon) with clear, structured documentation in 7 sections (256 lines) aimed at IT professionals discovering ORCIA: value proposition, solutions to 4 concrete challenges, comparison table for Assistant / Agents / Skills / Processes, overview of the 8 application screens, standard technical architecture (Mermaid + table), monorepo structure, step-by-step quickstart guide (`http://localhost:3100`, first administrator account creation on initial launch, `pnpm db:reset`), and daily commands. |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-05-reecriture-readme-clair-public-it-sans-jargon-interne-tech-lead-report.md` | Creation | Tech Lead analysis and implementation report documenting the `README.md` rewrite. |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modification | Added the `2026-11-05` report entry to the Tech Lead reports index. |

### 3.2 Quantitative Results, Metrics & Quality
- **Verification of absence of internal jargon in `README.md`** : `0` occurrences of internal terms (`AD-*`, `UX-DR*`, `FR-*`, `NFR-*`, `UJ-*`, `Direction C`, `Verrou V*`, `Palier 1/2`, `Couche 5`, internal personas, `HumanLedAnchorCard`, `ProgressiveDay0AccostageBanner`, `AssistantHarness`, `Blackboard`, `run-lock.json`, `DIRECTIVE -> NORME -> MECANISME`, `Passthrough`, `Service Principal`, `Tie-Break`, `Rubber-stamping`, `orcia://system/bootstrap/*`).
- **Static Quality & Architecture** :
  - `lint_spine.py` : `{"ok": true, "spine": "ARCHITECTURE-SPINE.md", "total_findings": 0}`
  - Application code impact: `0` Python or TypeScript files modified.

### 3.3 Validation & Test Procedure
- **Documentary and structural verification** :
  - Extended regex verification confirming total absence of internal jargon in `README.md` (`exit code 0`).
  - Architecture linter validation `.venv/bin/python .agent/skills/bmad-architecture/scripts/lint_spine.py --workspace docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24` (`0 findings`).
  - Accuracy verification of all Quickstart commands (`./manage.sh init-secrets`, `pnpm db:up`, `pnpm db:migrate`, `pnpm db:seed`, `./manage.sh start all`, `pnpm dev:api`, `pnpm dev:web`, `pnpm db:reset`) and URLs (`http://localhost:3100`, `http://localhost:8000/docs`).

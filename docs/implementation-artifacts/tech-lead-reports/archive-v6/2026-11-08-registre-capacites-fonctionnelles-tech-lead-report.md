# 2026-11-08 — Functional Capabilities Registry (Single Source of Truth for "What Is in Place")

- **Date**: 2026-11-08
- **Story / Sprint Key**: `2026-11-08-registre-capacites-fonctionnelles` (`Cross-Cutting Adjustment` — documentation governance)
- **Author / Context**: user-validated audit (artifact `audit-fonctionnalites-orcia.md`). Capabilities were scattered across the PRD (30 FRs, without Epics 8–12), `epics.md`, `sprint-status.yaml`, and 92 Tech Lead reports (38 of them outside any epic). Goal: a single registry `docs/product/capabilities.yaml`, linked to FRs, epics/reports, and surfaces (route, router, UI component, migration).
- **Associated commits**: to be filled in at validation.

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- No document answered "what is delivered today?". The PRD did not cover My Spaces, My Assistant, pack-builder, wizards, or the MCP/A2A test bench; `GEMINI.md` advertised 33 FRs whereas 30 actually existed.
- At least 8 functional capabilities emerged outside epics (activity log, agents & skills, AI model authentication, IAM, etc.). Possible overlap between Activity Log and Story 6.1 (`backlog`).
- **Documentation and tooling change only**: no migrations, no `orcia_core`/`api`/`web` application code.

### 1.2 Exploration, GitNexus Impact, Factorization & Debt
- **GitNexus**: only `infra/scripts/sync_site_catalog.py` (standalone script, outside the application graph) will be touched; no `orcia_core`/`orcia_api`/`apps/web` symbols modified $\rightarrow$ zero application impact. (`gitnexus_detect_changes` run at end of batch.)
- **Exploration**: 20 active routes (manifest), 31 FastAPI routers, 27 Alembic migrations, 66 UI primitives, 92 reports.
- **Factorization**: the `/showcase` manifest is already generated; the registry will feed it rather than creating a second inventory. The coverage check will be added inside `sync_site_catalog.py` (line count checked before editing; split if > 400 lines).
- **Debt / tickets**: Epic 13 "Continuous Evolutions" + Epic 6/7 reconciliation + PRD v2 (`FR-31+`) to be recorded in `sprint-status.yaml` `action_items` (`CAP-ACT-1..4`).

---

## 2. Implementation Plan

### 2.1 Alembic
- Not applicable.

### 2.2 Hexagonal Core & Workers
- Not applicable.

### 2.3 Backend / SDK / Tooling
- Create `docs/product/capabilities.yaml` (schema: `id`, `title`, `fr`, `origin`, `origin_ref`, `status`, `surfaces{route,api,ui,migration}`, `verified`), backfilled from epics, ad-hoc reports, routes, and routers.
- Next step (subsequent batch, after registry validation): add the `capability` field to the report template; CI check for routes/routers without a capability in `sync_site_catalog.py`.
- Record the above `action_items` in `sprint-status.yaml`.

### 2.4 SPA Interface
- Not applicable (`/showcase` will consume the registry in a subsequent batch).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files
| File | Kind | Description |
| :--- | :--- | :--- |
| `docs/product/capabilities.yaml` | Created | 57 capabilities (54 live, 1 partial, 2 planned; 40 from epics, 17 ad-hoc), `proposed_fr` blocks `FR-31..36` |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified | `action_items` `CAP-ACT-1..4` (runtime verification + CI check, PRD v2, Epic 6 reconciliation, Epic 13 + `capability` field) |
| `docs/implementation-artifacts/tech-lead-reports/README.md` | Modified | Entry for this report |

### 3.2 Results & Limitations
- **Audit correction**: the initial audit cited 75 reports / 24 ad-hoc (manifest from 06/11). The actual count is 92 reports including 38 ad-hoc; the 14 missing reports from 06–08/11 (assistant, team notifications, team/billing attachment, FAQ, etc.) were integrated (`CAP-043`, `067`, `068`, `075`, `076`, `084`, `092`).
- YAML validated with `yaml.safe_load` (unique IDs, 4 readable `action_items`).
- No application code touched: 5-layer `AD-17` tests, coverage, and `pnpm site:sync` not affected (the registry is not yet wired to the manifest $\rightarrow$ `CAP-ACT-1`).
- **Limitation**: registry `verification: docs` (inferred from reports/routers), not replayed at runtime. Status of `CAP-065` / `CAP-200` to be confirmed (`CAP-ACT-3`).

# 2026-11-06 — Architecture & Domain Model FAQ Documentation: Link Between Workspace (`Workspace`) and Organization Units (`OrgUnit`)

> **File Naming Convention (Mandatory — create BEFORE any code change)**:
> - Adjustment, fix, or out-of-story evolution request: `docs/implementation-artifacts/tech-lead-reports/{YYYY-MM-DD}-{short-description}-tech-lead-report.md`

- **Date**: 2026-11-06
- **Story / Sprint Key**: `2026-11-06-documentation-faq-lien-workspace-org-unit` (`Architecture & Domain Model Documentation — Winston`)
- **Author / Context**: Winston (ORCIA System Architect) — Permanent formalization in the architecture documentation (`architecture.md`), in a dedicated FAQ sheet (`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md`), and in user help (`docs/help/fr/spaces-sources.md` & `docs/help/en/spaces-sources.md`) of the distinction and relational links between the **Workspace object (`Workspace` / `workspaces` table)** and **Organization Units (`OrgUnit` / `org_units` table)** (`AD-6`, `AD-14`, `AD-21`, `FR-3`, `FR-21`, migration `0002_story_1_2_auth_org_workspaces_permissions.py`).
- **Associated Commits**: `HEAD`

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Question raised**: *"What is the relationship between the Workspace object (what is its internal term in ORCIA) and organization units?"*
- **Observed gap**: Although the decoupling between the organizational hierarchy tree (`org_units`) and operational work environments (`workspaces`) has been implemented since Alembic revision `0002_story_1_2_auth_org_workspaces_permissions.py` and in the authorization engine (`AD-6`, `AD-14`, `AD-21`), the architecture documentation and contextual help lacked an **Architecture & Domain Model FAQ (Winston)** section clearly summarizing:
  1. The exact internal terms in ORCIA (`OrgUnit` / `org_units` table vs. `Workspace` / `workspaces` table) and their respective roles (*"Who we are"* vs. *"What we work on"*).
  2. The **two SQL relational links** (`owner_org_unit_id` as `N ➔ 1` ownership with `ON DELETE RESTRICT`, and `workspace_memberships.invited_org_unit_id` for `N ➔ N` cross-team collaboration).
  3. The complete **entity-relationship (ER Mermaid) diagram** connecting `ORG_UNITS`, `USERS`, `WORKSPACES`, `WORKSPACE_MEMBERSHIPS`, `WORKSPACE_DATASOURCES`, and `WORKFLOW_RUNS`.
  4. The **4-level governance inheritance cascade** (`GLOBAL ➔ BU ➔ TEAM ➔ WORKSPACE`) and the isolation behavior of confidential spaces (`CONFIDENTIAL_RESTRICTED` / `INHERITANCE_BLOCK`).

### 1.2 Exploration, GitNexus Impact Analysis, Factorization & Technical Debt
- **Impact Analysis (`0002_story_1_2_auth_org_workspaces_permissions.py`, `architecture.md`, `docs/help/`)**:
  - Purely documentation intervention (no SQL schema changes or executable UI code being edited by another subagent).
  - Strict compliance with editorial separation rules:
    - In `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md` (Section 8) and `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md`: complete technical documentation (internal `OrgUnit`/`Workspace` terms, PostgreSQL 18 DDL, Mermaid ER diagram, 4-level cascade).
    - In `docs/help/fr/spaces-sources.md` and `docs/help/en/spaces-sources.md`: enrichment of the `## Questions fréquentes` / `## Frequently asked questions` section in clear business language for end users (zero internal technical jargon per the 3 mandatory `GEMINI.md` microcopy rules and the `HelpArticleDeterministicValidator`).

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations (`infra/migrations/versions/...`, if applicable)
- No new migration required: exact documentation of the `org_units`, `users`, `workspaces`, `workspace_memberships`, and `workspace_datasources` tables defined in [`0002_story_1_2_auth_org_workspaces_permissions.py`](file:///home/romain/Documents/Projects/ORCIA/infra/migrations/versions/0002_story_1_2_auth_org_workspaces_permissions.py).

### 2.2 Hexagonal Core, Orchestration & Workers (`packages/orcia-core/`, `apps/worker/`, `infra/sandbox/`)
- No changes to the domain core.

### 2.3 Backend API Layer, Security & Contracts (`apps/api/`, `packages/api-client/`)
- No changes to API routes or the OpenAPI SDK.

### 2.4 Architecture Documentation & User Help (`docs/`)
1. **Addition of Section `## 8. Architecture & Domain Model FAQ (Winston)` in [`architecture.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md)**:
   - Comparison table of internal terms (`OrgUnit` / `org_units` vs. `Workspace` / `workspaces`).
   - Details of the 2 SQL relational links (`owner_org_unit_id` `N ➔ 1` and `workspace_memberships` `N ➔ N`) with PostgreSQL 18 DDL excerpts.
   - Mermaid `erDiagram` (`ORG_UNITS`, `USERS`, `WORKSPACES`, `WORKSPACE_MEMBERSHIPS`, `WORKSPACE_DATASOURCES`, `WORKFLOW_RUNS`).
   - Explanation of the 4-level governance cascade (`GLOBAL ➔ BU ➔ TEAM ➔ WORKSPACE`) and the `CONFIDENTIAL_RESTRICTED` circuit breaker (`INHERITANCE_BLOCK`).
2. **Creation of the dedicated reference document [`faq-architecture-modele-metier.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md)** for direct consultation.
3. **Bilingual enrichment of help sheets [`docs/help/fr/spaces-sources.md`](file:///home/romain/Documents/Projects/ORCIA/docs/help/fr/spaces-sources.md) and [`docs/help/en/spaces-sources.md`](file:///home/romain/Documents/Projects/ORCIA/docs/help/en/spaces-sources.md)** covering the link between Business Units/Teams and Workspaces.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Developed & Modified Files
| File | Type (Creation / Modification) | Summary Description |
| :--- | :--- | :--- |
| [`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/architecture.md) | Modification | Added **Section 8 — Architecture & Domain Model FAQ (Winston)** detailing internal terms (`OrgUnit` / `org_units` vs. `Workspace` / `workspaces`), the 2 SQL relational links (`owner_org_unit_id` `N ➔ 1` with `ON DELETE RESTRICT` and `workspace_memberships` `N ➔ N`), the complete Mermaid ER diagram, and the 4-level inheritance cascade (`GLOBAL ➔ BU ➔ TEAM ➔ WORKSPACE`). |
| [`docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md`](file:///home/romain/Documents/Projects/ORCIA/docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/faq-architecture-modele-metier.md) | Creation | Standalone reference document "Architecture & Domain Model FAQ — ORCIA (Winston)" consolidating the `OrgUnit` / `Workspace` comparison, SQL excerpts, Mermaid ER diagram, and `CONFIDENTIAL_RESTRICTED` inheritance/isolation rules. |
| [`docs/help/fr/spaces-sources.md`](file:///home/romain/Documents/Projects/ORCIA/docs/help/fr/spaces-sources.md) | Modification | Enriched the `## Questions fréquentes` section (in business language without technical jargon) on the relationship between an organization entity (Business Unit, Team) and a Workspace. |
| [`docs/help/en/spaces-sources.md`](file:///home/romain/Documents/Projects/ORCIA/docs/help/en/spaces-sources.md) | Modification | English equivalent under `## Frequently asked questions` explaining the link between *Organization entity (Business Unit, Team)* and *Workspace*. |
| [`docs/implementation-artifacts/tech-lead-reports/2026-11-06-documentation-faq-lien-workspace-org-unit-tech-lead-report.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/tech-lead-reports/2026-11-06-documentation-faq-lien-workspace-org-unit-tech-lead-report.md) | Creation | This Tech Lead report documenting the intervention. |
| [`docs/implementation-artifacts/tech-lead-reports/README.md`](file:///home/romain/Documents/Projects/ORCIA/docs/implementation-artifacts/tech-lead-reports/README.md) | Modification | Referenced the Tech Lead report in the chronological index. |

### 3.2 Quantitative Results, Metrics & Quality
- **Contextual help & documentation validation tests**: `6 passed` (`tests/unit/test_epic_9_story_9_5_contextual_help.py` & `tests/unit/test_epic_11_story_11_5_help_generator_and_validator.py`).
- **Static Quality & Architecture**:
  - `lint_spine.py`: `ok: true, 0 findings`.
  - Editorial separation respected: SQL/DDL/Mermaid details in `architecture.md` and `faq-architecture-modele-metier.md`, pure business language in `docs/help/{fr,en}/spaces-sources.md`.

### 3.3 Validation & Testing Procedure
- **Layer 1 — Unit Tests (`pytest`)**: Validated Git-seeded loading of `docs/help/{fr,en}/spaces-sources.md` by `ContextualHelpResolutionService` and deterministic validation by `HelpArticleDeterministicValidator` (`100% PASS`).

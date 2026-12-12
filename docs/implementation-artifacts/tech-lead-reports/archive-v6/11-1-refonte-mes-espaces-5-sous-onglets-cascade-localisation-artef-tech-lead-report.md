# Tech Lead Analysis & Implementation Report — Story 11.1: Redesign of `Mes Espaces` into 5 Sub-Tabs, 4-Level Artifact Location Cascade, `ExternalEditRebaser` (`Lock V2`), DNA Chain-Governed `workspace_exception_waivers` (`Lock V1`) & Pilot Workflow `sdlc/ticket-to-tech-spec`

- **Story Key**: `11-1-refonte-mes-espaces-5-sous-onglets-cascade-localisation-artef`
- **Epic**: Epic 11 — Workspace Business Governance, MCP/A2A Exposure & `orcia-pack-builder` Studio
- **Date**: `2026-10-31`
- **Author**: Antigravity (Tech Lead / Senior Dev)
- **Status**: `done`

---

## 1. Needs Analysis & Tech Lead Impact Assessment (Pre-Coding)

### 1.1 Business Context & Problem Statement (`epics.md`, `ARCHITECTURE-SPINE.md`, `DESIGN.md`)
In an organization using ORCIA daily, two major operational risks (identified during the October 31 Red Team review) must be structurally neutralized:
1. **Human saturation (`Gate Fatigue`) on recurring documentation discrepancies (`Lock V1`)**:
   - When a Confluence page has a known divergence from Git code (`[STALE_WARNING]` / `ONTOLOGY_CONFLICT`) on a local team or workspace norm (`3_WORKSPACE` / `3_TEAM`), the Tech Lead must be able to check **`[✓] Acquitter cet écart tant que la source ne change pas`** (`workspace_exception_waivers` indexed by `(workspace_id, source_uri, source_sha256, conflict_rule_id)`).
   - **DNA Causal Chain Safeguard (`DIRECTIVE ➔ NORM ➔ MECHANISM`, `AD-7`)**: if the conflicting rule traces via `dna_chain` up to a `1_ENTERPRISE` level `DIRECTIVE` marked `inviolable: true`, a `TEAM_LEAD` **cannot** waive the discrepancy locally (`HTTP 403 ERR_ENTERPRISE_DIRECTIVE_WAIVER_FORBIDDEN` — badge `🔒 Directive Organisationnelle`); only a `PLATFORM_ADMIN` or `SECOPS` is authorized.
2. **Prompt Rebase friction during external human edits (`Lock V2`)**:
   - Once a validated artifact (`@vN`) is published to Git or Confluence, the external tool becomes sovereign again (`Principle J`). If a developer edits 20% of the specification in their IDE (external `@v(N+1)`), **`ExternalEditRebaser`** detects the `SHA-256` divergence, runs a section-by-section diff, imports the external version without ever overwriting it, marks human-modified sections as **`HUMAN_AMENDED_EXTERNAL`** (`🔒` inviolable by downstream agents), and marks contradictory assumptions in `step_memlog_jsonb` as `[SUPERSEDED_BY_HUMAN_COMMIT]`.
3. **Redesign of `Mes Espaces` into 5 sub-tabs & 4-Level Location Cascade (`Principles I & J`)**:
   - `1. Vue d'ensemble`, `2. Documents & Sources` (`📚 RÉFÉRENCE` vs `🛠️ ACTIF` and `👁️ Lecture seule` vs `✍️ Lecture & Écriture (Cible d'artefacts)` qualification + Workspace default destination), `3. Livrables & Artefacts`, `4. Glossaire & Règles métier`, `5. Membres & Équipe`.
   - Deterministic resolution of a deliverable's destination via the **4-Level Cascade**:
     1. Run execution override (`run_destination_override_uri`),
     2. Workflow step configuration (`step_target_destination_uri`),
     3. Workspace default destination (`workspace_default_destination_uri`),
     4. Sovereign fallback: ORCIA internal S3 CAS Vault (`cas/<sha256>`) with canonical alias `orcia://workspaces/<ws_slug>/artifacts/<type>/<slug>@v<N>`.
   - Strict confinement of `local://` via `os.path.realpath` (`HTTP 403 ERR_PATH_TRAVERSAL_DENIED` on any `../` outside allowed root) and lease acquisition `ResourceLeasePort` (`AD-4`) on shared publication.
4. **Week 1 Pilot Workflow `orcia://pack-sdlc/workflows/ticket-to-tech-spec`**:
   - Full 3-step execution with orthogonality confinement by `SovereigntyTier` (`Lock V3`: `C3_RESTRICTED` forbids any external Cloud model and enforces two distinct local families).

### 1.2 GitNexus Impact Analysis
- `gitnexus_impact({target: "AdaptiveHumanGateService", direction: "upstream", repo: "ORCIA"})` and `MultiProjectJiraStagedActionService`: zero breaking changes to existing contracts (`risk: LOW`).
- Creation of a dedicated module `packages/orcia-core/src/orcia_core/orchestration/workspace_governance_and_rebaser.py` strictly adhering to `AD-19`.

---

## 2. Implementation Plan

### 2.1 Alembic Migration (`0026_story_11_1_waivers_and_external_rebase.py`)
- Table `workspace_exception_waivers` (`waiver_id`, `workspace_id`, `source_uri`, `source_sha256`, `conflict_rule_id`, `dna_root_level`, `inviolable_directive`, `waived_by_user_id`, `justification`, `expires_at`, `created_at` + unique constraint `(workspace_id, source_uri, source_sha256, conflict_rule_id)`).
- Extension of `chunk_approvals_status_check` on `chunk_approvals` to include `'HUMAN_AMENDED_EXTERNAL'` (`Lock V2`).

### 2.2 Hexagonal Core (`packages/orcia-core/src/orcia_core/orchestration/workspace_governance_and_rebaser.py`)
- `WorkspaceGovernanceAndArtifactRoutingService`:
  - 5-sub-tab `Mes Espaces` structure and source qualification (`REFERENCE`/`ACTIVE`, `READ_ONLY`/`READ_WRITE_TARGET`).
  - `register_exception_waiver(...)` (`Lock V1`) with DNA Causal Chain check (`1_ENTERPRISE` + `inviolable: true` $\rightarrow$ `EnterpriseDirectiveWaiverForbiddenError` for `TEAM_LEAD`, allowed for `PLATFORM_ADMIN` / `SECOPS`) and automatic invalidation whenever `source_sha256` changes.
  - `resolve_artifact_destination(...)`: 4-level Cascade + `os.path.realpath` confinement on `local://` (`PathTraversalDeniedError`) + canonical URI `orcia://workspaces/<ws_slug>/artifacts/<type>/<slug>@v<N>` + fingerprint `cas/<sha256>`.
  - `rebase_external_artifact_edits(...)` (`ExternalEditRebaser`, `Lock V2`): `SHA-256` divergence detection, section-by-section diff, `HUMAN_AMENDED_EXTERNAL` tagging, and `[SUPERSEDED_BY_HUMAN_COMMIT]` annotation in `step_memlog`.
  - `run_pilot_ticket_to_tech_spec_workflow(...)`: execution of the 3 steps of `orcia://pack-sdlc/workflows/ticket-to-tech-spec` with `Lock V3` (`SovereigntyTier` `C0..C3`).

### 2.3 FastAPI Backend (`apps/api/src/orcia_api/routers/epic11_workspace_governance.py`)
- REST endpoints under `/api/v1/workspaces/{workspace_id}/governance/*` (5-sub-tab view, `waivers` acknowledgment, 4-level routing, `Lock V2` external rebase, and launching the pilot workflow `ticket-to-tech-spec`).

### 2.4 `@orcia/ui` SPA Interface (`packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx`)
- Direction C 5-sub-tab component (`Vue d'ensemble`, `Documents & Sources`, `Livrables & Artefacts`, `Glossaire & Règles métier`, `Membres & Équipe`), `🔒 Directive Organisationnelle` badge, `🔒 HUMAN_AMENDED_EXTERNAL` status, and 4-level Cascade selector.

---

## 3. Summary of Changes & Results

| File | Action | Role |
| :--- | :--- | :--- |
| `infra/migrations/versions/0026_story_11_1_waivers_and_external_rebase.py` | Created | `workspace_exception_waivers` table + `HUMAN_AMENDED_EXTERNAL` on `chunk_approvals` |
| `packages/orcia-core/src/orcia_core/orchestration/workspace_governance_and_rebaser.py` | Created | 5-tab `Mes Espaces` service, `Lock V1`, 4-level Cascade, `ExternalEditRebaser` (`Lock V2`) & pilot workflow `ticket-to-tech-spec` (`Lock V3`) |
| `apps/api/src/orcia_api/schemas/epic11_governance.py` | Created | Pydantic v2 schemas for Epic 11 (`Story 11.1`) |
| `apps/api/src/orcia_api/routers/epic11_workspace_governance.py` | Created | Story 11.1 REST endpoints |
| `packages/ui/src/primitives/WorkspaceFiveTabsAndExternalRebaseView.tsx` | Created | Direction C UI primitive for 5-sub-tab `Mes Espaces` |
| `packages/ui/src/__tests__/epic11-governance.test.tsx` | Created | Story 11.1 Vitest tests |
| `tests/unit/test_epic_11_story_11_1_workspace_5tabs_waivers_rebaser.py` | Created | Story 11.1 unit & API tests |
| `tests/integration/test_story_11_1_waivers_and_external_rebase_postgres18.py` | Created | Real PostgreSQL 18 `testcontainers` integration tests |

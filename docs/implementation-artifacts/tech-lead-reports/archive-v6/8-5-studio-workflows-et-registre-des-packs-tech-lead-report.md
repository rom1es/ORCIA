# Tech Lead & Senior Dev Report — `8-5-studio-workflows-et-registre-des-packs`

- **Story Key**: `8-5-studio-workflows-et-registre-des-packs`
- **Title**: Visual Workflow Studio (Governance Bar, Layers, Contract, Pre-Prompt, Dry-Run Simulator) & Pack Registry
- **Epic**: `Epic 8` — Post-Day 0 Settings Hub (`/settings/*`), Enterprise Governance, Abstract Cognitive Routing, Advanced Visual Studio & Durable Wizards
- **Analysis Date**: `2026-10-30`
- **Status**: `done`
- **Author**: Tech Lead / Senior Dev Agent

---

## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Business Requirements & Problem Statement

Provide a full Visual Workflow Studio in `/settings/studio` and `/settings/packs` inspired by AI workflow engineering best practices:
1. **Top governance bar (`WorkflowTopGovernanceBar`)**: name editing, SemVer version selector, status badge (`DRAFT | VALIDATED | PUBLISHED | DEPRECATED`), scope selector (`GLOBAL | BU | TEAM | WORKSPACE`), sensitivity level selector (`PUBLIC | INTERNAL | CONFIDENTIAL | RESTRICTED`), `Layers` button, and `Dry-Run`, `Validate`, `Publish` actions.
2. **Layers Inspector (`LayersInspectorPopover`)**: toggles DAG canvas display (`Model & Effort Badges`, `Connectors & Tools`, `Governance Gates`, `FinOps Guardrails`) and highlights by layer (`AGENT | GATE | HUMAN_ANCHOR | SUB_WORKFLOW`).
3. **Advanced per-node configuration**: **I/O Contract** (`input_contract_json_schema`, `output_contract_json_schema`, `context_slicing_policy`) and **Pre-prompt & Persona** (`system_preprompt_template` with `{{variable}}` interpolation, `role_persona`, `temperature`, `few_shot_examples`) tabs, along with `InferenceTierAndEffortSelector` while preserving the `human_authored_required: true` invariant (non-bypassable Purple `#6D28D9` `HumanLedAnchorCard`).
4. **Dry-Run Simulator (`POST /api/v1/settings/studio/dry-run`)**: deterministic preview of the assembled prompt, JSON Schema contract validation, and FinOps estimation (`preview_markdown_output`, `estimated_cost_eur`) without writing to `blackboard_snapshots`.
5. **Pack Registry (`/api/v1/settings/packs`)**: export/import of `SHA-256`-signed YAML/JSON bundles and immutable SemVer promotion (`DRAFT -> VALIDATED -> PUBLISHED`).

### 1.2 GitNexus Impact Analysis (Call Graph & Blast Radius)

| Target Symbol / File | Type | GitNexus `risk` | Direct Callers (`d=1`) | Affected Execution Flows | Required Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `StudioAndPacksService` (`orchestration/studio_and_packs.py`) | Service | `LOW` | `settings_and_studio.py` | `/api/v1/settings/studio/*`, `/api/v1/settings/packs/*` | New Orchestration domain service |
| `WorkflowTopGovernanceBar` (`packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx`) | UI Primitive | `LOW` | `settings.tsx` | `/settings` (Studio) | New `@orcia/ui` component |
| `LayersInspectorPopover` (`packages/ui/src/primitives/LayersInspectorPopover.tsx`) | UI Primitive | `LOW` | `settings.tsx` | `/settings` (Studio) | New `@orcia/ui` component |

### 1.3 Database Exploration & Existing Metrics

- Strict adherence to the `Story 3.2f` invariant (`test_ac_f2_zero_private_dbos_recovery_and_zero_simulated_in_orchestration`): preview field named `preview_markdown_output`.

### 1.4 Refactoring & Modular Decomposition Opportunities (`DRY`)

- Dedicated and reusable `@orcia/ui` components (`WorkflowTopGovernanceBar`, `LayersInspectorPopover`, `InferenceTierAndEffortSelector`).

### 1.5 Identified Technical Debt & Created Tickets

| Ticket ID (`sprint-status.yaml` / `epics.md`) | Debt / Refactoring Description | Scope (`Pre-Story` / `Story N.Ma` / `action_items`) | Status |
| :--- | :--- | :--- | :--- |
| `NONE` | No residual debt (`studio_and_packs.py` = 328 lines) | `N/A` | `done` |

---

## 2. Implementation Plan

### 2.1 Database & Migrations (`infra/migrations/`)

- Storage of enriched definitions and `SHA-256`-signed packs compatible with `catalog_artifacts` and `0022_epic_8`.

### 2.2 Business Core, Ports & Adapters (`packages/orcia-kernel`, `packages/orcia-core`, `apps/worker`)

- Created [`studio_and_packs.py`](file:///home/romain/Documents/Projects/ORCIA/packages/orcia-core/src/orcia_core/orchestration/studio_and_packs.py):
  - Validation of human anchor invariants (`ERR_STUDIO_HUMAN_ANCHOR_IMMUTABLE` on any attempt to inject an LLM model or disable `human_authored_required` on a `HUMAN_ANCHOR` node).
  - Validation of input/output JSON Schema contracts (`ERR_STUDIO_CONTRACT_INVALID`) and `{{var}}` variables in `system_preprompt_template` (`ERR_STUDIO_PREPROMPT_VARIABLE_UNBOUND`).
  - `run_node_dry_run(...)` simulator producing `assembled_system_prompt`, `preview_markdown_output`, and `estimated_cost_eur`.
  - Pack lifecycle management (`export_pack_bundle`, `import_pack_bundle` with `sha256_manifest_hash` verification `ERR_PACK_SIGNATURE_INVALID`, and `promote_pack_status` `DRAFT -> VALIDATED -> PUBLISHED`).

### 2.3 FastAPI API & OpenAPI 3.1 Contract (`apps/api`, `packages/api-client`)

- Routes `/api/v1/settings/studio/workflows`, `/api/v1/settings/studio/dry-run`, `/api/v1/settings/packs`, and `/api/v1/settings/packs/{pack_key}/{semver}/promote` in [`settings_and_studio.py`](file:///home/romain/Documents/Projects/ORCIA/apps/api/src/orcia_api/routers/settings_and_studio.py).

### 2.4 Direction C User Interface (`packages/ui`, `apps/web`)

- Created [`WorkflowTopGovernanceBar.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx) and [`LayersInspectorPopover.tsx`](file:///home/romain/Documents/Projects/ORCIA/packages/ui/src/primitives/LayersInspectorPopover.tsx) in `@orcia/ui`.
- Full integration into [`settings.tsx`](file:///home/romain/Documents/Projects/ORCIA/apps/web/src/routes/settings.tsx) (`studio` and `packs` tabs).

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Files Created, Modified or Deleted

| File | Action (`Created` / `Modified` / `Deleted`) | Lines (`+/-`) | Single Responsibility |
| :--- | :--- | :--- | :--- |
| `packages/orcia-core/src/orcia_core/orchestration/studio_and_packs.py` | `Created` | `+328 / -0` | Visual Studio (Contract, Pre-prompt, Dry-Run) & SemVer Pack Registry |
| `packages/ui/src/primitives/WorkflowTopGovernanceBar.tsx` | `Created` | `+172 / -0` | Studio top governance bar |
| `packages/ui/src/primitives/LayersInspectorPopover.tsx` | `Created` | `+135 / -0` | Studio visual layers inspector |

### 3.2 Quality, Coverage & Size Metrics

| Metric | Project Target (`AD-17` / `AD-19`) | Observed Result | Status |
| :--- | :--- | :--- | :--- |
| Unit test coverage (`pytest --cov`) | $\ge 90\%$ | `91.48%` (`orcia-kernel` + `orcia-core`) | `PASS` |
| Max size of touched files | $< 350$ lines | `328 lines` (`studio_and_packs.py`) | `PASS` |
| Strict typing (`mypy --strict` & `pnpm typecheck`) | `0 errors` | `0 errors` | `PASS` |
| Architecture contracts (`lint-imports` & `lint_spine.py`) | `0 violations` | `7/7 kept, 0 broken` / `0 findings` | `PASS` |

### 3.3 Validation of the 5 Test Layers (`AD-17`)

- [x] **Layer 1 — Pure Unit & Property-Based (`Hypothesis`)**: `test_story_8_5_studio_workflows_contracts_preprompt_dry_run_and_packs` (`PASSED`).
- [x] **Layer 2 — DB & Worker Integration (`Testcontainers`)**: validated with no regressions (`test_ac_f2_zero_private_dbos_recovery_and_zero_simulated_in_orchestration` `PASSED`).
- [x] **Layer 3 — HTTP/SSE Contracts & Fuzzing (`Schemathesis` + `0-diff` OpenAPI)**: `test_openapi_contract.py` (`PASSED`).
- [x] **Layer 4 — Agentic Golden Tasks (`DeterministicCassetteLLM`)**: 100% deterministic Dry-Run (`0 $`).
- [x] **Layer 5 — Full-Stack E2E & Accessibility (`Vitest` + `@orcia/ui`)**: `WorkflowTopGovernanceBar` and `LayersInspectorPopover` tested in `epic8-primitives.test.tsx` (`PASSED`).

### 3.4 Post-Change GitNexus Verification (`detect_changes`)

- **Command executed**: `npx gitnexus analyze` + `detect_changes({scope: "all", repo: "ORCIA"})`
- **Regression verdict**: `0 cross-domain regressions`.

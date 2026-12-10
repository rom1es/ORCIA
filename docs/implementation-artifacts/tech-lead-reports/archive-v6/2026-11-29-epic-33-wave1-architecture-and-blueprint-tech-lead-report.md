---
date: 2026-11-29
story: "2026-11-29-epic-33-wave1-architecture-and-blueprint"
domain: "Architecture & UX Blueprint (doc)"
summary: "Lock AD-14 Amendment A3 (Alternative A contextual sidebar), update ARCHITECTURE-SPINE.md, author Epic 33 (Stories 33.1, 33.2a, 33.2b, 33.3-33.5), and register backlog in epics.md and sprint-status.yaml"
status: done
route: oneshot
baseline_commit: "7d350a17"
review_loop_iteration: 1
---

# 2026-11-29 — Epic 33 Wave 1: Architecture & Planning Blueprint (Space-Centric UX Redesign — Alternative A)

- **Date**: 2026-11-29
- **Story / Sprint Key**: `2026-11-29-epic-33-wave1-architecture-and-blueprint` (`Epic 33` / Planning & Architecture Blueprint)
- **Capability(ies)**: `CAP-010`, `CAP-022`, `CAP-032`, `CAP-040..042`, `CAP-055..058`, `CAP-060..064`, `CAP-067`, `CAP-071..075`, `CAP-080..084`, `CAP-090..092`, `CAP-100`, `CAP-140`, `CAP-150`, `CAP-160`, `CAP-180`, `CAP-200`, `CAP-203`, `CAP-260` — classification: `doc`
- **Author / Context**: Architecture & Planning Wave 1 for Epic 33 (Space-Centric UX Redesign — Alternative A), superseding the WIP `D1` 2-rail proposal with the validated Gemini AI Studio prototype (`/home/romain/antigravity/ORCIA/`) while preserving all `AD-1..AD-25` invariants and zero edits to `apps/`, `packages/`, or `tests/`.
- **Associated Commits**: `7d350a17` (baseline)

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Problem**: Current ORCIA shell (`packages/ui/src/primitives/FourZoneSidebarRail.tsx`, `apps/web/src/components/ShellContainer.tsx`, `apps/web/src/components/useShellContainerState.ts`) relies on a global `"scope-global"` (`"Tous mes espaces"`) dropdown persisted in `localStorage` (`orcia.shell.active_scope_id.v1`), nested 5-tab workspace views (`/workspaces/$wsId`), competing glossary surfaces (`/ontology` vs Space Tab 4), raw `422 ERR_PACK_SLOT_UNBOUND` pack activation friction, 3x duplicated assistant responses with folder state leakage (`WIP-UX-05..09`, `14..15`, `20`), and Cockpit quick-access/launch duplication (`WIP-UX-12..13`).
- **Expected Blueprint Behavior**: Lock `AD-14` Amendment `A3` (Alternative A: single contextual `240px`/`64px` sidebar transitioning cleanly between Platform Mode and Space Mode under canonical `/spaces/$workspaceId/*` URLs), relocate displaced surfaces (`Revues`, Admin MCP Test Bench + Global Packs Registry, Org Glossary), define the two-phase soft pack activation contract (`D4`), record Wave 0 exclusions, and decompose implementation into 5 atomic Strangler-Fig stories (`33.1`–`33.5`) in `docs/planning-artifacts/epics/epic-33.md`.
- **Constraints**: Strictly documentation-only session (`0` manual edits to `apps/`, `packages/`, `tests/`); every new/edited doc `<= 300` lines and strictly in English (French UI labels documented as bilingual `fr`/`en` copy specs); zero legacy confidential tokens (`tests/unit/tooling/test_confidentiality_scrub_hygiene.py`); zero raw `#hex` literals in `ARCHITECTURE-SPINE.md`.

### 1.2 Prototype & Codebase Audit and Boundary Constraints
- **Prototype Reference Audit (`/home/romain/antigravity/ORCIA/src/`)**: Inspected `App.tsx`, `Sidebar.tsx` (`240px`/`64px` desktop, `260px max-w-[85vw]` mobile drawer, Mode A `Plateforme` + `Mes Espaces` pinned personal space vs Mode B `← Retour Plateforme` + `Space Switcher ⌄` + `Travail` / `Configuration`), `TopBar.tsx` (`h-14`), `CommandPalette.tsx`, `HelpDrawer.tsx` (`300px`), `NewSpaceModal.tsx` (2-field form), and all views (`CockpitView`, `AssistantView`, `PacksView`, `AgentsView`, `ProcessesView`, `SpaceSecondaryViews`, `PlatformViews`). Prototype mock state (`mockData.ts`) is strictly forbidden from being copied.
- **ORCIA Target Mapping**:
  - Shell & Primitives: `packages/ui/src/primitives/{FourZoneSidebarRail,FourZoneShellTypes,OrciaDrawer}.tsx`, `packages/ui/src/styles/tokens-{palette,shell}.css` (`AD-22`: zero `@radix-ui/*` or raw `#hex` in `apps/web`).
  - Routing & Scope: `apps/web/src/router.tsx` (`/spaces/$workspaceId/*`, `/admin`, `/processes/{vsm,studio,runs}/*`), `apps/web/src/components/{ShellContainer,useShellContainerState,shellBreadcrumbAndScope,shellPresets}.ts*`.
  - Backend Deltas: `apps/api/src/orcia_api/routers/{workspace_packs,_pack_readiness_preflight}.py` + `schemas/_workspace_packs.py` + `packages/orcia-core/src/orcia_core/packs/{workspace_packs_service,slot_guard,_internal/_sql_workspace_pack_mutations,_internal/_sql_workspace_pack_views}.py` (targeted soft activation `D4`, preserving `422 ERR_PACK_SLOT_UNBOUND` on targeted execution); `apps/api/src/orcia_api/routers/{bootstrap_accostage,workflows}.py` + `schemas/{bootstrap,process_studio_v2}.py` (`blocked_by_profile`, `24h`/`7d` feed, `BoundedWorkflowRunState.workspace_id`).
  - Governance & E2E: `docs/planning-artifacts/epics.md`, `docs/implementation-artifacts/sprint-status.yaml`, `docs/product/capabilities.yaml`, `apps/web/e2e/*.spec.ts` (`lint_tests.py` monotonic assertion rules).

### 1.3 Acceptance Criteria
| # | Given / When / Then Criterion |
| :--- | :--- |
| AC1 | `AD-14` includes Amendment `A3` (Alternative A contextual `240px`/`64px` sidebar, URL truth `/spaces/$workspaceId/*` + Strangler Fig shims, explicit landing zones, two-phase `D4` soft pack contract, Wave 0 exclusions) and `ARCHITECTURE-SPINE.md` reflects the concise delta without raw `#hex`. |
| AC2 | `docs/planning-artifacts/epics/epic-33.md` (`<= 300` L) defines Stories `33.1`–`33.5`, a full Prototype-to-ORCIA Mapping Table, and an Impacted Capabilities & E2E Specs Matrix, registered in `docs/planning-artifacts/epics.md` and `docs/implementation-artifacts/sprint-status.yaml` (with `ACTION_ITEM-33.1` for `D3` folders). |
| AC3 | `bmad-architect-worker` (`pro`) returns `APPROVED`; `pnpm site:sync && pnpm site:check`, `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py`, tooling pytests, and `agent_check.py static` all pass with `0` manual edits to `apps/`, `packages/`, or `tests/`. |

### 1.4 I/O & Edge Cases / Wave 0 Exclusions
- **Already merged on `main` (Excluded from Epic 33)**: `D10` confidentiality scrub (`4b3c46e2`), `WIP-UX-03d` `org-units` privacy isolation (`7d350a17`), `WIP-UX-11` temp-password banner spacing (`7d350a17`), `WIP-UX-12` Admin PII scrub & accostage layout (`7d350a17`), `D8` backend/Admin `supports_tools` toggle + Gemini native REST tool loop (`7d350a17`), and `ACTION_ITEM-32.4` Studio pre-hydration UUID guard (implemented in `7d350a17`; `0dc1aae4` logged open item).
- **Edge Cases**: Personal space (`PRIVATE_USER`) excludes `Équipe` (`L3`) glossary inheritance and team FinOps budgets; RBAC `authorize_settings_admin_connector_access` (Route #14) stays `PLATFORM_ADMIN`/`SECOPS`-only inside `Administration`; `403 READ_ONLY_OBSERVER` and `AD-11` anti-rubber-stamping remain enforced on Space `Revues`.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Architecture & ADR Updates
- [x] Update `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/adr/AD-14-decouplage-arbre-d-equipes-espace-solution.md` (`<= 220` L, English) with `Amendment A3` locking Alternative A, URL truth + shims, displaced surfaces, two-phase soft pack contract, and Wave 0 exclusions.
- [x] Update `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` (`updated: '2026-11-29'`, concise `AD-14` bullet delta, `ACTION_ITEM-33.1` deferred line, zero raw `#hex`).

### 2.2 Epic 33 Blueprint & Backlog Registration
- [x] Create `docs/planning-artifacts/epics/epic-33.md` (`<= 300` L, English) with Stories `33.1`, `33.2a`, `33.2b`, `33.3`–`33.5`, Prototype-to-ORCIA Mapping Table, and Impacted Capabilities & E2E Specs Matrix.
- [x] Register Epic 33 in `docs/planning-artifacts/epics.md` and `docs/implementation-artifacts/sprint-status.yaml` (`epic-33` + `33-1`, `33-2a`, `33-2b`, `33-3`..`33-5` + `ACTION_ITEM-33.1`).

### 2.3 Architect Gate, Verification & Closure
- [x] Dispatch `bmad-architect-worker` (`pro`) and resolve any findings until `APPROVED`.
- [x] Run `pnpm site:sync && pnpm site:check`, `check_implementation_docs.py`, `check_agent_rules.py`, `lint_tests.py`, tooling pytests, and `agent_check.py static`.
- [x] Complete Section 3 with `agent_token_report.py` telemetry, re-sync site catalog, verify `0` manual edits to `apps/`, `packages/`, `tests/`, and commit cleanly.

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Concise Summary |
| :--- | :--- | :--- |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/adr/AD-14-decouplage-arbre-d-equipes-espace-solution.md` | Modified (`52` L) | Translated to English; added Amendment A3 locking Alternative A, hydrated `403`/`404`, `/admin` per-tab RBAC, MCP split, and targeted `D4` soft pack contract |
| `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` | Modified (`391` L) | Updated `updated: '2026-11-29'`, added concise `AD-14` A3 bullets (zero `#hex`, zero placeholder tokens), and added `ACTION_ITEM-33.1` under Deferred |
| `docs/planning-artifacts/epics/epic-33.md` | Created (`129` L) | Authored 6 atomic Strangler-Fig stories (`33.1`, `33.2a`, `33.2b`, `33.3`–`33.5`), Prototype-to-ORCIA Mapping Table, and CAP/E2E Matrix |
| `docs/planning-artifacts/epics.md` | Modified (`67` L) | Registered Epic 33 in the master Epic Index |
| `docs/implementation-artifacts/sprint-status.yaml` | Modified (`553` L) | Registered `epic-33` (`backlog`), `33-1`, `33-2a`, `33-2b`, `33-3`..`33-5`, and `ACTION_ITEM-33.1` (`D3` folders deferred) |
| `docs/implementation-artifacts/tech-lead-reports/2026-11-29-epic-33-wave1-architecture-and-blueprint-tech-lead-report.md` | Created (`<= 160` L) | Unified Tech Lead Report (§1–§3) |
| `docs/implementation-artifacts/tech-lead-reports/README.md`, `docs/site-catalog/index.html`, `dist/orcia-site/index.html`, `apps/web/src/generated/orciaSiteManifest.ts` | Generated (`pnpm site:sync`) | Deterministic catalog/manifest synchronization (zero manual edits to `apps/`, `packages/`, or `tests/`) |

### 3.2 Quantitative Metrics, Coverage & Static Quality
- **Documentation Line Limits**: `AD-14` (`52` L), `epic-33.md` (`129` L), `epics.md` (`67` L), TLR (`<= 160` L) — all `<= 300` L.
- **`agent_check.py static`**: `PASS [static]: 12 gates in 42.95s` (`ruff`, `mypy`, `tsc`, `lint-imports`, `lint-spine`, `check_agent_rules`, `lint_tests`, etc.).
- **`check_agent_rules.py`**: `PASS [rules-lint]: AGENTS.md=3927 B (<= 4096 B)`.

### 3.3 Governance & Tooling Verification
- **`pnpm site:sync && pnpm site:check`**: `268 reports, 29 routes, 134 UI primitives, 66/66 live CAPs (63/63 E2E, 20/20 UJs)` in sync (`exit 0`).
- **`scripts/check_implementation_docs.py`**: `All 268 Tech Lead report(s) comply with standards and README.md is in sync` (`exit 0`).
- **`scripts/lint_tests.py`**: `0 strict violations` (`fake_sql=0, redundancy_exempt=0, unguarded_routes=0`, `exit 0`).
- **`.venv/bin/pytest -q --no-cov tests/unit/tooling/test_generate_capabilities_index.py tests/unit/tooling/test_confidentiality_scrub_hygiene.py`**: `7 passed` (`exit 0`).

### 3.4 Token, Duration KPIs & Flake Log (`T-D9` / Epic 32 Instrumentation)
- **Token Telemetry (`agent_token_report.py --conv 71049159-4bbf-432a-9990-c16a259ecae1`, measured pre-closure at turn `37`)**:
  - Billed input tokens: `4,516,850` (fresh `755,394`, cached `3,761,456`, avg/turn `122,077`); Output: `83,857`.
  - Duplicate `read_file`: `5.3%` (`1/19`, target `< 15%`), `generated/` reads: `0`.
- **Flake Log**: none observed (`ts-typecheck` initial `ENOENT` resolved via `pnpm install --frozen-lockfile --offline` in fresh worktree; `lint-spine` `{slug}` placeholder fixed to `<slug>` in `ARCHITECTURE-SPINE.md`).

### 3.5 Spec Change Log & Review Triage
- **Spec Changes (User Checkpoint + Architect Round 1)**:
  1. Fixed `ACTION_ITEM-32.4` commit ref (`7d350a17`; `0dc1aae4` logged open item).
  2. Added hydrated non-enumerable `403`/`404` Space guard (`← Retour au Cockpit`), `PRIVATE_USER` / `STANDARD`-only `+ Nouvel espace` & hidden `CONFIDENTIAL_RESTRICTED` invariants, and `Studio/VSM/Run` deep-link `workspace_id` resolution.
  3. Locked `/admin` per-tab RBAC (`PLATFORM_ADMIN`: `["iam","authentication","models","connectors","packs"]`; `SECOPS`: `["iam","connectors"]`; explicit `403` guard) and split `RemoteServiceTestBenchAndMcpExposureView` (Space MCP Exposure stays in Space `Agents`).
  4. Locked targeted `D4` `POST /{slug}/activate` (`allow_unbound=True`, `MissingDatasourceSlotItem`, plain Assistant `workflow_pack_id=None` unblocked, unbound packs excluded from `run_lock_manifests`, Story 31.4 activation test alignment).
  5. Split Story `33.2` into `33.2a` + `33.2b`, accounted for `/inbox`, `/catalog`, `/activity`, `/bootstrap`, `/wizards`, unified shim retirement in `33.5`, and corrected `bootstrap_accostage.py`/`workflows.py` & frontend file paths.
- **Architect Round 1 Triage (`11b9fac2`, `CHANGES_REQUESTED`)**: `BLOCKER-1..2`, `MAJOR-1..4`, `MINOR-1..5` all resolved.
- **Architect Round 2 Verdict (`11b9fac2`, `pro`)**: **`APPROVED`** — all 5 criteria `PASS` (`0` blockers, `0` majors, `1` non-blocking note on frozen §1/§2 retaining initial 5-story summary while §3.5 records the `33.2a`/`33.2b` split).

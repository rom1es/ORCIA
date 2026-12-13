---
date: 2026-12-10
story: "2"
domain: "Architecture & Governance (chore)"
summary: "Relocate living architecture spine, architecture doc, FAQ, and ADRs into docs/architecture/, archive the 2026-10-27 validation report, and rewrite every active consumer reference."
status: built
route: dispatch
baseline_commit: "de8f2eed762ab8d1df82e9cdcf396930c5e4598c" # pragma: allowlist secret
review_loop_iteration: 0
---

# 2 — Architecture Relocation to docs/architecture and Active Path Rewrite

- **Date**: 2026-12-10
- **Story / Sprint Key**: `2`
- **Capability(ies)**: `REQ-04`, `REQ-05`, `REQ-06`
- **Author / Context**: Relocate living architecture spine, architecture doc, FAQ, and ADRs into docs/architecture/, archive the 2026-10-27 validation report, and rewrite every active consumer reference. | Risk: Standard (`medium`)
- **Associated Commits**: `d5d19539`

---

<!-- frozen-after-approval:start -->
## 1. Needs Analysis & Tech Lead Impact Study (Pre-Implementation)

### 1.1 Context & Problem Statement
- **Risk Tier**: Standard (`medium`)
**Traces:** REQ-04, REQ-05, REQ-06, OKR-2, OKR-3, INV-1, INV-2, INV-3, INV-4

**Problem:** Living architecture SSOT files still reside under `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/`, forcing CI, pre-commit, guardrails, site-catalog sync, `orcia-core` Process 6 FAQ lookup, BMAD rules, and active backlog tickets to hardcode a dated planning path.

**Approach:** Split execution into two bounded lots (`<= 12` edited files/lot): Lot 1 moves living architecture assets via `git mv` to `docs/architecture/` and `validation-report-2026-10-27.md` to `archive-v6/reviews/`, re-levels internal links, and updates active backlog spine refs; Lot 2 rewrites active CI/pre-commit/BMAD/code/test references, adds Process 6 FAQ resolution tests, and syncs `/showcase`.

### 1.2 Exploration, GitNexus Impact Analysis, Test Reuse Inventory & Technical Debt
#### Deterministic Scout Pack (Phase 0 — 0 Token Pre-Pass)

- **Generated At (UTC)**: `2026-12-10T19:31:42Z`
- **Story Source**: `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-architecture-relocation-to-docs-architecture-and-active-path.md`
- **Story ID**: `story-architecture-relocation-to-docs-architecture-and-active-path`
- **Targets**: `8` | **Query tokens**: `active, and, architecture, docs, path, relocation, req, rewrite`
- **Scope Ceiling**: `8/15` files
- **Risk Tier Hint**: `Standard (diff-cover>=80%)`

#### 1. Target Symbols & Line Ranges
- `.github/workflows/ci.yml` (`240` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `.pre-commit-config.yaml` (`65` L, compact): *(no top-level exported symbols)*
- `AGENTS.md` (`29` L, compact): *(no top-level exported symbols)*
- `docs/planning-artifacts/architecture/architecture-ORCIA-2026-10-24/ARCHITECTURE-SPINE.md` (`393` L, bounded-read required (>200 L)): *(no top-level exported symbols)*
- `infra/scripts/sync_site_catalog.py` (`248` L, bounded-read required (>200 L)): def `build_manifest_data` (L95-L137), def `render_typescript_manifest` (L140-L150), def `_run_check` (L153-L196), def `main` (L199-L244)
- `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` (`226` L, bounded-read required (>200 L)): async def `execute_orcia_documentation_workflow` (L48-L226)
- `scripts/agent_check_lib/gate_contracts.py` (`50` L, compact): def `_norm_rel` (L14-L15), def `should_trigger_site_check` (L18-L27), def `validate_gate_result` (L30-L50)
- `tests/unit/tooling/test_deterministic_gate_runner.py` (`394` L, bounded-read required (>200 L)): def `_ok_gate_result` (L27-L31), def `_make_gate_repo` (L34-L63), def `test_english_dev_audit_excluded_from_impact_but_enforced_in_gate_runner` (L66-L77), def `test_should_trigger_site_check_paths` (L97-L98), def `test_extract_worker_claim_passed` (L112-L115), def `test_zero_trust_rejects_worker_passed_claim_on_gate_failure_or_timeout` (L130-L178), def `test_fails_closed_when_required_binary_or_script_is_missing` (L181-L196), def `test_pre_merge_fails_closed_when_coverage_xml_absent_and_py_changed` (L199-L227), def `test_passing_run_and_cli_gate_entrypoint` (L230-L288), def `test_pre_merge_closure_gates_and_lint_spine_fail_closed` (L291-L344), def `test_pre_merge_git_branch_diff_file_and_coverage_xml_resolution` (L347-L394)

#### 2. Existing Test Estate & Reuse Inventory (for TLR §1.2 / §2.5)
- **Overlap Watch**: Both `tests/unit/` and `tests/security/` matched — enforce Single Canonical Layer (no mirror duplication).
##### Security (`tests/security/`)
- `tests/security/test_epic_18_sources_and_codegraph_security.py` [canonical; parametrize: `test_webhook_hmac_constant_time_verification`:L87, `test_can_manage_workspace_codegraph_matrix`:L204, `test_codegraph_read_span_anti_path_traversal`:L237, `test_codegraph_read_span_bounds_validation`:L254 (+1)] *(via reverse_import:orcia_api.routers.datasource_webhooks, reverse_import:orcia_worker)*
- `tests/security/test_orchestration_and_gates_security_guards.py` [canonical] *(via reverse_import:orcia_api.routers.autonomous_supervision, reverse_import:orcia_api.routers.blackboard_and_engine)*
- `tests/security/test_routes_scope_and_observer_hardening.py` [canonical] *(via reverse_import:tests.security._routes_hardening_cases, reverse_import:tests.security._routes_hardening_fixtures)*
- `tests/security/test_story_31_7_packs_isolation_and_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.dependencies.pack_import_deps, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/security/test_story_7_1_contract_confinement_and_secrets.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.autonomy_contracts, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_story_7_2_webhook_hmac_and_self_trigger.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.autonomy_contracts, reverse_import:orcia_api.routers.workflow_triggers)*
- `tests/security/test_story_7_4_observer_and_rbac_guards.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.autonomous_supervision, router_prefix:apps/api/src/orcia_api/routers/assistant_workspace_folders.py)*
- `tests/security/test_packs_and_wizards_observer_guard.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_auth_session_routes.py, router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- *(+19 more)*
##### Unit (`tests/unit/`)
- `tests/unit/test_assistant_and_rag_routes_require_rag_guard_audit.py` [canonical] *(via always_run_audit, router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py)*
- `tests/unit/packs/test_soft_pack_activation_and_preflight.py` [canonical] *(via reverse_import:orcia_api.routers._workspace_packs_guards, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/packs/test_story_31_3_ontology_and_autocomplete.py` [legacy-story-file] *(via reverse_import:orcia_api.routers.agents_and_skills, router_prefix:apps/api/src/orcia_api/routers/_agents_and_skills_skills_routes.py)*
- `tests/unit/packs/test_story_31_5_delete_rbac_and_legacy_export.py` [legacy-story-file] *(via reverse_import:orcia_api.routers._entity_delete_rbac, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/unit/test_accostage_and_backfill_optimizations.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/unit/test_assistant_llm_resolver_and_rag_guards.py` [canonical] *(via reverse_import:orcia_api.dependencies._rag_availability_guards, reverse_import:orcia_api.dependencies.orchestration_and_settings)*
- `tests/unit/test_assistant_locale_and_tool_loop_i18n.py` [canonical; parametrize: `test_outbox_locale_messages_all_events_fr_and_en`:L232] *(via reverse_import:orcia_api.routers._assistant_turn_producer, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/unit/test_assistant_workspace_guards_and_sanitization.py` [canonical] *(via reverse_import:orcia_api.dependencies._assistant_guards, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- *(+167 more)*
##### Contract & Evals
- `tests/evals/test_story_30_6_assistant_clean_prompt_golden.py` [legacy-story-file; parametrize: `test_golden_empty_evidence_prompt_and_post_stream_scrub_zero_cost`:L79] *(via reverse_import:orcia_api.routers.assistant_llm_prompts)*
- `tests/contract/test_openapi_contract.py` [canonical] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py)*
- `tests/evals/test_story_26_10_assistant_golden_evals.py` [legacy-story-file; parametrize: `test_golden_assistant_tool_loop_and_citations_zero_cost`:L50, `test_golden_assistant_anchor_and_v5_halts`:L153] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
##### PG18 Integration (`tests/integration/`)
- `tests/integration/api/test_platform_auth_modes_2fa_and_local_isolation_postgres18.py` [canonical; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/auth.py)*
- `tests/integration/api/test_story_19_7_reindexing_and_blocking_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_worker, router_prefix:apps/api/src/orcia_api/routers/catalog.py)*
- `tests/integration/api/test_story_20_1_org_delegation_and_audit_postgres18.py` [legacy-story-file; shared-topology] *(via reverse_import:orcia_api.routers._auth_pg_helpers, router_prefix:apps/api/src/orcia_api/routers/audit_ledger.py)*
- `tests/integration/api/test_assistant_hot_path_sql_invariants_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_ai_models_test_and_reindex_routes.py, router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py)*
- `tests/integration/api/test_assistant_unified_turn_engine_and_mcp_postgres18.py` [canonical; standalone-container] *(via router_prefix:apps/api/src/orcia_api/routers/_assistant_turn_controls_routes.py, router_prefix:apps/api/src/orcia_api/routers/assistant_turns.py)*
- `tests/integration/api/test_dbos_return_loops_and_claim_check.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/_packs_export_legacy_route.py, router_prefix:apps/api/src/orcia_api/routers/_workflows_delete_routes.py)*
- `tests/integration/api/test_multi_lead_and_bu_no_members_postgres18.py` [canonical; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- `tests/integration/api/test_story_16_2_reflexive_runtime_and_sse_postgres18.py` [legacy-story-file; shared-topology] *(via router_prefix:apps/api/src/orcia_api/routers/catalog.py, router_prefix:apps/api/src/orcia_api/routers/enterprise_connectors.py)*
- *(+81 more)*
##### Frontend (`Vitest` / `Playwright`)
- `apps/web/e2e/01-day0-boot-and-f5-persistence.spec.ts` *(query-match)*
- `apps/web/e2e/02-assistant-streaming-and-folders.spec.ts` *(query-match)*
- `apps/web/e2e/03-human-led-anchor-and-arbitration.spec.ts` *(query-match)*
- `apps/web/e2e/05-mobile-companion-and-rgaa.spec.ts` *(query-match)*
- `apps/web/e2e/06-gates-review-and-anti-rubber-stamping.spec.ts` *(query-match)*
- `apps/web/e2e/07-spaces-org-and-workspace-persistence.spec.ts` *(query-match)*
- `apps/web/src/__tests__/story-19-5-ai-models-usage-and-active-embedding.test.tsx` *(query-match)*

#### 3. Candidate Capabilities (`docs/product/capabilities-index.md`)
| `CAP-030` | Bimodal out-of-process sandbox (wasmtime T1 / container T2) and deter… | feature | live | runtime | UJ-6 | 1 |
| `CAP-083` | orcia-pack-builder workshop (processes 1-5, generate-and-attach, vali… | feature | live | runtime | UJ-10, UJ-19 | 1 |
| `CAP-140` | ORCIA Process Studio v2 — Interactive Value Stream Map (11-step Macro… | feature | live | runtime | UJ-10, UJ-19 | 4 |

#### 4. Reusable Fixtures & Fakes (`tests/README.md`)
| `apps/web/src/__tests__/setup/installedPacksMockHandler.ts` | Vitest setup/mock helper module. | `handleInstalledPacksRoute`, `seedVitestActivePacks` |
| `tests/integration/_shared_topology_fixture.py` | Session-scoped PG18/Redis/SeaweedFS topology and `flock` template cloning helpers. | `SharedIntegrationTopology`, `clone_worker_database_from_template()`, `open_shared_integration_topology()`, `prepare_dbos_template_database()`, `prepare_pg18_template_database()`, `resolve_template_clone_lock_path()`, `resolve_worker_identity()`, `run_alembic_upgrade_head()`, `run_dbos_schema_migrations()` |
| `apps/web/src/__tests__/setup/agentsAndSkillsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAgentsAndSkillsMockRoute` |
| `apps/web/src/__tests__/setup/aiModelsAndToolsMockHandlers.ts` | Vitest setup/mock helper module. | `handleAiModelsAndToolsRoute` |
| `apps/web/src/__tests__/setup/assistantAndInboxMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantAndInboxRoute` |
| `apps/web/src/__tests__/setup/assistantGovernanceMockHandlers.ts` | Vitest setup/mock helper module. | `handleAssistantGovernanceAndThreadsRoute` |
| `apps/web/src/__tests__/setup/astSilentCatchAndPhantomAudit.ts` | Vitest setup/mock helper module. | `collectAuditTsFiles`, `scanMisplacedStorageErrorHelper`, `scanMisplacedStorageErrorHelperInSource`, `scanPhantomConstantsAndLabels`, `scanPhantomConstantsInSource`, `scanSilentCatchesAst`, `scanSilentCatchesInSource` |
| `apps/web/src/__tests__/setup/authAndBootstrapMockHandlers.ts` | Vitest setup/mock helper module. | `handleAuthAndBootstrapRoute` |

**Always:** `INV-1` (Zero CI and Governance Regression), `INV-2` (Zero Loss of History via `git mv`), `INV-3` (Single Source of Truth Preserved), `INV-4` (Bounded Story Sizing and Staged Hygiene); preserve `scripts/lint_spine.py` untouched (dynamic `--workspace`); keep `architecture.md` reads bounded (`R-READ-02`); keep all edited Python files `<= 400` L and `diff-cover >= 80%`.

**Never:** Touch immutable `tech-lead-reports/`, v6 artifacts (`epics.md`, `epics/`, `sprint-change-proposal-*`, `research/`, Story 3–4 scope), `prd-ORCIA-2026-10-24/`, `ux-ORCIA-2026-10-24/`, or `validation-report-2026-10-27.md` content; push to remote.

### 1.3 Acceptance Criteria
- REQ-04: WHEN relocation completes, `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md,adr/}` and `archive-v6/reviews/validation-report-2026-10-27.md` shall exist and `docs/planning-artifacts/architecture/` shall be removed.
- REQ-05: WHEN `agent_search.py` scans active code, CI, configs, BMAD custom rules, tests, and backlog, `architecture-ORCIA-2026-10-24` shall yield `0` hits and Process 6 FAQ lookup shall load `docs/architecture/faq-architecture-modele-metier.md`.
- REQ-06: WHEN `lint_spine.py --workspace docs/architecture`, `pnpm site:check`, and `agent_check.py static` run, each shall exit `0` with zero findings.

- **Ticket `verify`**: lint_spine.py --workspace docs/architecture exits 0 with 0 findings, agent_search.py returns 0 active architecture-ORCIA-2026-10-24 hits, and Process 6 FAQ resolution plus site:check pass.

### 1.4 I/O, Edge Cases & Design Notes
| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| REQ-04 | Living architecture & review relocation | `git mv` from `architecture-ORCIA-2026-10-24/` | `docs/architecture/{ARCHITECTURE-SPINE.md,architecture.md,faq-architecture-modele-metier.md,adr/}` & `archive-v6/reviews/validation-report-2026-10-27.md` exist; `docs/planning-artifacts/architecture/` removed | Non-empty legacy dir fails cleanup |
| REQ-05 | Active path rewrite & zero residual refs | `agent_search.py` on active code, CI, configs, BMAD, backlog, tests | Zero `architecture-ORCIA-2026-10-24` hits in active paths; `SPINE_WORKSPACE_REL == "docs/architecture"` | Residual active hit fails verification |
| REQ-05 (`orcia-core`) | Process 6 FAQ lookup | `repo_root` with `docs/architecture/faq-architecture-modele-metier.md` vs legacy-only path | Resolves `docs/architecture/faq-architecture-modele-metier.md` (`present`); legacy-only path reports `missing` without fallback file | Falls back to `spaces-sources.md` only when FAQ absent |
| REQ-06 | Re-leveled links & spine/site parity | `lint_spine.py --workspace docs/architecture` & `pnpm site:check` | `ok: true`, `total_findings: 0`; `pnpm site:sync && pnpm site:check` exits `0`; relative links `../testing-strategy.md` & `../../infra/...` resolve | Non-zero finding or catalog drift fails gate |

- Keep `ARCHITECTURE-SPINE.md` `sources:` (`product-brief.md`) untouched until Story 3 (`REQ-11`), keeping Story 2 strictly scoped to `REQ-04..06`.
- `scripts/lint_spine.py` accepts `--workspace` dynamically and needs zero edits.
<!-- frozen-after-approval:end -->

---

## 2. Implementation Plan

### 2.1 Data Schema & Alembic Migrations
- _None._

### 2.2 Hexagonal Core, Orchestration, Workers & Tooling
- _None._

### 2.3 Backend API, Security & Contracts
- _None._

### 2.4 User Interface & Experience
- _None._

### 2.5 Test Delta & Reuse Plan (`AD-17` Scoped)
| Layer | Status | Target | Rationale |
|---|---|---|---|
| **L1a — Python Unit** | Extend | `tests/unit/test_help_orcia_docs_workflow_count.py`, `tests/unit/tooling/test_deterministic_gate_runner.py` | Proves Process 6 FAQ resolution under `docs/architecture/` and `should_trigger_site_check` spine path; `diff-cover >= 80%`. |
| **L1b — TS/Vitest** | N/A | — | N/A: no TypeScript runtime or UI logic changed (`orciaSiteManifest.ts` regenerated via `pnpm site:sync`). |
| **L2 — PG18/Redis/S3** | N/A | — | N/A: no DB, Redis, or SeaweedFS changes. |
| **L3 — Contract** | N/A | — | N/A: no OpenAPI or connector contract changes. |
| **L4 — Evals ($0)** | N/A | — | N/A: deterministic path resolution verified in L1a unit suite. |
| **Security/Red-Team** | N/A | — | N/A: no auth, RBAC, or SSRF surface changes. |
| **L5 — Playwright E2E** | N/A | — | N/A: no UI routes or component behavior changed. |

---

## 3. Summary of Changes & Results (Post-Implementation)

### 3.1 Created & Modified Files
| File | Action | Diff (`+/-`) |
| :--- | :--- | :--- |
| `.github/workflows/ci.yml` | Modified | `+1 / -1` |
| `.pre-commit-config.yaml` | Modified | `+1 / -1` |
| `AGENTS.md` | Modified | `+1 / -1` |
| `_bmad/custom/bmad-code-review.toml` | Modified | `+1 / -1` |
| `_bmad/custom/rules.toml` | Modified | `+1 / -1` |
| `docs/architecture/ARCHITECTURE-SPINE.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/00-spine-context.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-01-monorepo-hybride-typescript-python-spa-pure.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-02-orchestration-durable-transactionnelle-checkpoints-immuables-du.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-03-garantie-d-ancrage-humain-contrat-d.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-04-verrou-de-presence-atomique-unifie-par.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-05-federation-pure-d-uri-multi-sources.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-06-authentification-primaire-bi-mode-identite-deleguee.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-07-modelisation-relationnelle-graphe-de-l-ontologie.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-08-indexation-differenciee-incrementale-multi-sources-vecteurs.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-09-sandbox-d-execution-sans-reseau-a.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-10-orthogonalite-stricte-des-modeles-confinee-par.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-11-politique-des-gates-humaines-adaptatives-registre.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-12-journal-d-audit-immuable-telemetrie-finops.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-13-hydratation-just-in-time-par-etape.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-14-decouplage-arbre-d-equipes-espace-solution.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-15-architecture-en-workflow-de-nuds-harness.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-16-amorcage-gouverne-par-workflows-systeme-onboarding.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-17-strategie-de-tests-a-5-couches.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-18-gouvernance-de-l-autonomie-sous-contrat.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-19-architecture-en-monolithe-modulaire-graphe-acyclique.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-20-core-agnostique-et-packs-metier-registres.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-21-gouvernance-post-jour-0-modele-d.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-22-socle-design-system-open-source-separation.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-23-journalisation-12-factor-unifiee-puits-de.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-24-hub-des-modeles-ia-fiable-decouverte.md` | Refactored | `+0 / -0` |
| `docs/architecture/adr/AD-25-unified-assistant-turn-engine-single-process.md` | Refactored | `+0 / -0` |
| `docs/architecture/architecture.md` | Refactored | `+0 / -0` |
| `docs/architecture/faq-architecture-modele-metier.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/archive-v6/reviews/validation-report-2026-10-27.md` | Refactored | `+0 / -0` |
| `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur-plan.md` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/backlog/story-purge-demo-reviews-scaffolding-paybuild-101-step-architectur.md` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/backlog/tickets.toml` | Modified | `+1 / -1` |
| `docs/implementation-artifacts/bmad/epic-bmad-v6-to-v7-artifacts-cleanup/tickets/story-architecture-relocation-to-docs-architecture-and-active-path-plan.md` | Created | `+124 / -0` |
| `infra/scripts/sync_site_catalog.py` | Modified | `+1 / -8` |
| `packages/orcia-core/src/orcia_core/orchestration/_help_orcia_docs_workflow.py` | Modified | `+1 / -5` |
| `scripts/agent_check_lib/gate_contracts.py` | Modified | `+1 / -1` |
| `tests/unit/test_help_orcia_docs_workflow_count.py` | Modified | `+66 / -0` |
| `tests/unit/tooling/test_deterministic_gate_runner.py` | Modified | `+5 / -6` |

### 3.2 Quantitative Metrics, Honest Coverage & Static Quality
- **Gate Profile & Status**: `profile=pre-merge`, `passed=true`, `worker_claim_contradicted=false`
- **Executable Diff Coverage (`diff-cover`)**: `PASS` (exit `0`)
- **Tier-1 Branch Coverage (`coverage-gate`)**: `PASS` (exit `0`)
- **Test Hygiene (`lint-tests`)**: `PASS` (exit `0`)
- **Static Quality & Contracts**:
  - `ruff-check`: `PASS` (exit `0`) | `ruff-format`: `PASS` (exit `0`)
  - `mypy`: `PASS` (exit `0`) | `lint-imports`: `PASS` (exit `0`)
  - `lint-spine`: `PASS` (exit `0`) | `openapi-check`: `PASS` (exit `0`) | `vitest-openapi-mocks`: `PASS` (exit `0`)
  - `rules-lint`: `PASS` (exit `0`) | `governance-lint`: `PASS` (exit `0`) | `fixture-index`: `PASS` (exit `0`) | `site-check`: `N/A (not run)`

### 3.3 Scoped AD-17 Verification & Test Delta
- **Test File Delta**: `+0` added test files | `-0` removed test files
- **Test Diff Stat (`tests/`, `apps/web/e2e/`)**:
```text
tests/unit/test_help_orcia_docs_workflow_count.py  | 66 ++++++++++++++++++++++
 .../unit/tooling/test_deterministic_gate_runner.py | 11 ++--
 2 files changed, 71 insertions(+), 6 deletions(-)
```

| Gate Check | Outcome | Exit | Duration (s) | Command |
| :--- | :--- | ---: | ---: | :--- |
| `ruff-check` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff check .` |
| `ruff-format` | `PASS` | 0 | 0.04 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/ruff format --check .` |
| `mypy` | `PASS` | 0 | 0.81 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/mypy --strict apps/api apps/worker packages/orci…` |
| `lint-tests` | `PASS` | 0 | 9.56 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_tests.py` |
| `english-dev-audit` | `PASS` | 0 | 14.16 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_i18n_backend_ca…` |
| `no-manual-app-state-audit` | `PASS` | 0 | 3.97 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m pytest tests/unit/test_integration_no_…` |
| `lint-imports` | `PASS` | 0 | 0.59 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/lint-imports` |
| `lint-spine` | `PASS` | 0 | 0.10 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_spine.py --workspace docs/ar…` |
| `rules-lint` | `PASS` | 0 | 0.16 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/check_agent_rules.py` |
| `governance-lint` | `PASS` | 0 | 2.70 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/lint_agent_governance.py` |
| `fixture-index` | `PASS` | 0 | 0.21 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_test_fixture_index.py --…` |
| `openapi-check` | `PASS` | 0 | 14.35 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/export_openapi.py --check` |
| `vitest-openapi-mocks` | `PASS` | 0 | 0.17 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/generate_vitest_openapi_mocks.py…` |
| `coverage-gate` | `PASS` | 0 | 0.40 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python scripts/agent_check_lib/coverage_gate.py…` |
| `diff-cover` | `PASS` | 0 | 0.51 | `/home/romain/Documents/Projects/ORCIA-bmad-cleanup/.venv/bin/python -m diff_cover.diff_cover_tool /home/romai…` |

### 3.4 Token, Test-Efficiency KPIs & Flake Log
| Metric | Value |
| :--- | :--- |
| Billed Input / Test-Related Tokens | `13,852,438` / `4,317,334` |
| Weighted Cost / Pro Share | `3,863,107.80` units / `0.0%` |
| Cache Hit / Duplicate `read_file` Rate | `86.6%` / `6.5%` |
| `R-READ-02` Full Reads | `0` |
| Matched Conversations | `372d8ba9-3034-433a-aa3e-b62b2a123072, 5b59eb44-ba22-4ca3-b7b9-ce7d531085b7, 6ecda35f-5095-4f41-a23d-26712be2d807, 7c0838bf-bc88-4c8b-bd2d-0…` |
| Always-On Rule Bytes | `AGENTS.md=3794 B`, `always-on=3805 B` |

| Model | Turns | Billed Input | Cache Hit | Output | Weighted Units | Cost Share |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `gemini-4-hydrogen-high` | 43 | 7,999,149 | 87.7% | 25,370 | 1,784,197.70 | 46.2% |
| `gemini-4-hydrogen-tiered-high` | 62 | 3,440,162 | 86.1% | 58,560 | 1,008,521.90 | 26.1% |
| `gemini-4-hydrogen-tiered-xhigh` | 11 | 669,247 | 87.1% | 14,200 | 201,610.70 | 5.2% |
| `gemini-4-neon-high` | 18 | 1,743,880 | 81.8% | 29,800 | 868,777.50 | 22.5% |

| Activity | Turns | Input Tokens |
| :--- | ---: | ---: |
| `no_tool_turn` | 24 | 3,548,151 |
| `other_tool` | 12 | 1,470,104 |
| `poll_task` | 1 | 222,168 |
| `read_docs` | 5 | 173,962 |
| `read_src` | 23 | 1,543,250 |
| `read_test` | 15 | 899,230 |
| `run_test_or_check` | 23 | 3,190,096 |
| `shell_explore` | 23 | 2,066,565 |
| `write_docs` | 3 | 378,139 |
| `write_src` | 1 | 132,765 |
| `write_test` | 4 | 228,008 |

### 3.5 Spec Change Log & Review Triage
- **Lenses Ran**: `arch-orcia`, `edge-case-hunter`, `verification-gap`
- **Plan Change Log**:
_None._
- **Review Triage Log**:
- **Pass 1 (`thorough`: `arch-orcia` [pro], `edge-case-hunter` [flash], `verification-gap` [flash])**: `0` high / `2` medium / `0` low / `0` false / `0` maybe-false:
  - `arch-orcia` (`pro`): `0` defects (`PASS` across hexagonal DAG, tenant/RBAC, SSRF/LLM, SQL, and Consolidate/Delete safety).
  - `edge-case-hunter` (`flash`): `0` defects (`[]`).
  - `medium` (`patch`, `verification-gap`): `scripts/agent_check_lib/gate_contracts.py:11` — `SPINE_WORKSPACE_REL` is only imported dynamically by `tests/unit/tooling/test_deterministic_gate_runner.py` and `test_agent_check_runner_exec_and_gates.py`, so a wrong value would silently skip `lint-spine` in `static_gates.py`/`gate_runner.py`. Fix: assert `SPINE_WORKSPACE_REL == "docs/architecture"` and `(Path(__file__).resolve().parents[3] / SPINE_WORKSPACE_REL / "ARCHITECTURE-SPINE.md").is_file()` in `tests/unit/tooling/test_deterministic_gate_runner.py`.
  - `medium` (`patch`, `verification-gap`): `tests/unit/test_help_orcia_docs_workflow_count.py:44-95` — `real_repo` case could pass via the `docs/help/fr/spaces-sources.md` fallback even if `docs/architecture/faq-architecture-modele-metier.md` were missing. Fix: in `mode == "real_repo"` assert `(Path(__file__).resolve().parents[2] / "docs" / "architecture" / "faq-architecture-modele-metier.md").is_file()` and add `"fallback_only"` case covering `docs/help/fr/spaces-sources.md` fallback explicitly.

# Sprint Change Proposal — Global Remediation Master Plan Epic 24 (Case B post-Story 23.7)

**Date:** 2026-11-20
**Author:** Winston (`bmad-architect-worker`, Tech Lead / Principal Architect — `23.8-impl`)
**Triggering Verdict:** **`Case B`** confirmed by `Story 23.7` on commit `dd2d382`
**Evidence Sources:**
- [`bilan-execution-tests-e2e-epic-23.md`](../implementation-artifacts/e2e-campaign-epic-23/bilan-execution-tests-e2e-epic-23.md) (`55` scenarios / `24` specs: **`44 passed / 7 failed / 1 timedOut / 3 skipped / 0 flaky`**, `84.6 %` Desktop, `58` PNGs `< 450 KB`, max `276 950` B)
- [`notes-audit-sally-ux.md`](../implementation-artifacts/e2e-campaign-epic-23/notes-audit-sally-ux.md) (`58/58` PNGs inspected: **`17` findings `UX23-01..UX23-17`** = `1 P0`, `9 P1`, `5 P2`, `2 P3`)
- [`notes-audit-winston-architecture.md`](../implementation-artifacts/e2e-campaign-epic-23/notes-audit-winston-architecture.md) (`8` RCA sheets + **`12` diagnostics `ARCH24-01..ARCH24-12`**)
- [`synthese-remediation-sally-winston-epic-23.md`](../implementation-artifacts/e2e-campaign-epic-23/synthese-remediation-sally-winston-epic-23.md) (`12` remediations **`REM24-01..REM24-12`**, `3`-wave DAG)
- [`capabilities.yaml`](../product/capabilities.yaml) (`65` capabilities: `39 runtime` [`36 feature` + `3 foundation`] and `26 failed_e2e` [`25` Desktop $\rightarrow$ Epic 24 + `CAP-042` $\rightarrow$ `ACTION_ITEM-23.6`])

---

## 1. Decision Summary & `Case B` Trigger

Epic 23 resolved `82` of the `90` historical failures (reaching **`84.6 %`** Desktop pass rate, `0` PG18 schema errors, `0` authenticated `00-smoke` SSE blocks). However, the frozen `Story 23.7` campaign highlights **`8` Desktop failures/timeouts** and **`10` blocking UX gaps (`1 P0` + `9 P1`)** that prevent direct closure without targeted remediation:

1. **RAM Persistence Pockets & Broken Contracts (`Wave 0` — `Stories 24.1..24.3`)**:
   - Staged Jira actions (`REM24-01` / `06 #15`) and MCP proposals/exposures (`REM24-01` / `19#2 #47`) stored in in-memory Python dictionaries (`MultiProjectJiraStagedActionService`, `GovernedMcpServerService`) or instantiated via lazy router helpers (`jira_and_mcp.py`), causing HTTP `404`/`500` state loss across workers and fake persistence on `F5` reload.
   - `SqlWorkflowDefinitionsV2Store` store not wired at runtime (`strict_sql=False`, `get_vsm_store()`/`get_runs_store()` in `_workflows_helpers.py`) $\rightarrow$ `20#1 #48` (`vsm_definitions_v2` missing for the canonical 11-step workflow / packs).
   - UUIDv7 collision on `trigger_key = f"trg-{tid[:8]}"` (`_triggers_lifecycle_ops.py:46-47`: the `32` MSBs encode a shared timestamp over `65.5 s`) $\rightarrow$ `20#2 #49` (`409` / SQL uniqueness error).
   - Non-`await`ed calls in `WorkspaceDnaAndWaiversSection.tsx`, Starlark DNA not persisted in PG18, and `"default-ws"` / `"ws-claims-alpha"` / `"ws-[m]on-compte"` remnants on Day 0 $\rightarrow$ `17#3 #40`.
   - Remote test bench (`useCatalogRemoteTestBench.ts`) displaying a synchronous optimistic `PASS` before the HTTP `200` response, `audit_ledger` contract out of sync with E2E test `18#5 #45`, MCP/Remote activations (`handleToggleMcp`) not persisted in PG18 (`RemoteServiceTestBenchAndGovernedMcpService`), and `_speed2_cache` in RAM inside `TwoSpeedFederatedSearchService`.
2. **Tailwind v4 CSS Debt, RGAA Contrast, Zone 4 Navigation & Jargon (`Wave 1` — `Stories 24.4..24.6`)**:
   - Inverted CSS import order in `main.tsx` + utility classes not wrapped in `@layer utilities` (`tokens.css` `1 266` L) overriding `md:flex-row` / `sm:grid-cols-2 xl:grid-cols-4` (`UX23-02`, `UX23-04`, `UX23-13`, `UX23-14`, `ARCH24-08`).
   - `AgentDetailAndSandboxModal` outside `OrciaDialog` with no scroll or sticky footer (`UX23-03`), dark contrast defect `--color-sidebar-active-fg`, and `#EAF2FB` band in `FourZoneDirectionCShell` (`ARCH24-11`, `UX23-16`).
   - Day 0 Onboarding (`Accostage`) identity confusion (`authDisplayName` displayed as `platformAdmin`), `/inbox` lacking a dedicated Zone 4 entry (`_contextualHelpSections.ts`), Sidebar on `/showcase`, `/organization` and `/spaces` breadcrumbs, pre-admin `Mes Espaces` lock (`UX23-07`, `UX23-09`, `UX23-15`, `ARCH24-09`).
   - `Cmd+K` search polluted by multilingual `HELP_ARTICLE` entries (`sql_federated_search.py`), red emoji `❓`, raw enum leaks (`PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`), inconsistent `/settings/packs` counters, and `1440×900` truncations (`UX23-05`, `UX23-08`, `UX23-10`, `UX23-11`, `UX23-12`, `UX23-16`, `ARCH24-10`).
3. **E2E Selector Reconciliation & Final `52/52` Proof (`Wave 2` — `Story 24.7`)**:
   - Ambiguous selector in `openCatalogOrAgentsPage` (`workspaceAndCatalogHelpers.ts:126-130` $\rightarrow$ `18#1 #41` timeout) and `07-spaces` (`L42` not scoped to `main` $\rightarrow$ `07 #16`).
   - Missing screenshots of rich business states (`11-step VSM`, `HITL drawer`, `tripartite/waivers` $\rightarrow$ `UX23-17`) and final `52/52` Desktop campaign + Sally counter-audit `0 P0 / 0 P1` closing without an infinite loop.

---

## 2. Execution Architecture — `3`-Wave DAG (`Stories 24.1..24.7`)

```mermaid
flowchart LR
    subgraph W0["Wave 0 — PG18 Persistence & Blocking Contracts (P0/P1)"]
        S241["Story 24.1<br/>Jira Staged + MCP + VSM v2<br/>(REM24-01, REM24-02)"]
        S242["Story 24.2<br/>UUIDv7 Triggers + Waivers/DNA + Purge default-ws<br/>(REM24-03, REM24-04)"]
        S243["Story 24.3<br/>MCP Bench + Audit Ledger + End Optimistic Pass + Redis<br/>(REM24-05, REM24-06)"]
    end
    subgraph W1["Wave 1 — Direction C, WCAG, Zone 4 Navigation & Zero Jargon"]
        S244["Story 24.4<br/>CSS Tailwind Layering + Modals + Contrast + Shell<br/>(REM24-07)"]
        S245["Story 24.5<br/>Onboarding Identity + Navigation + Zone 4 + Day 0<br/>(REM24-08)"]
        S246["Story 24.6<br/>Cmd+K Language + Jargon Purge + Packs + Microcopy<br/>(REM24-09, REM24-10)"]
    end
    subgraph W2["Wave 2 — E2E Reconciliation, 52/52 Campaign & Closure"]
        S247["Story 24.7<br/>E2E Reconciliation + Milestone Captures + 52/52 Campaign & Counter-Audit<br/>(REM24-11, REM24-12)"]
    end

    S241 --> S244
    S241 --> S246
    S242 --> S245
    S242 --> S247
    S243 --> S246
    S243 --> S247
    S244 --> S247
    S245 --> S247
    S246 --> S247
```

---

## 3. Matrix 1 — Desktop E2E Failures (`8/8`) & Mobile Skips (`3`)

| # | E2E Spec | Scenario (`manifest.jsonl`) | `23.7` Status | Confirmed Root Cause | Target Story | Target Status |
|---|---|---|---|---|---|---|
| 1 | `06-gates-and-human-review.spec.ts` | `#15` Staged Jira + HITL + Outbox | `failed` | `MultiProjectJiraStagedActionService` in RAM + lazy router helper (`ARCH24-01`) | `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `PASS` |
| 2 | `07-spaces-org-and-workspace-persistence.spec.ts` | `#16` Spaces / Org / Persistence | `failed` | Selector L42 not scoped to `page.getByRole("main")` + breadcrumb/navigation leak (`ARCH24-09`) | `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` (backed by `24-5`) | `PASS` |
| 3 | `17-workspace-waivers-and-dna-starlark.spec.ts` | `#40` `17#3` Waivers & Starlark DNA | `failed` | Non-`await`ed calls, DNA in RAM, `"default-ws"` / `"ws-claims-alpha"` fallback (`ARCH24-04`) | `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` | `PASS` |
| 4 | `18-catalog-packs-wizards-and-mcp-bench.spec.ts` | `#41` `18#1` Catalog / Packs / Wizards | `timedOut` | `openCatalogOrAgentsPage` waits for `agents-and-skills-manager-view` even on `/catalog` (`ARCH24-06`) | `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` | `PASS` |
| 5 | `18-catalog-packs-wizards-and-mcp-bench.spec.ts` | `#45` `18#5` MCP Bench & Audit Ledger | `failed` | Synchronous optimistic `PASS` + `audit_ledger` contract + RAM `_exposed_agents` (`ARCH24-05`, `ARCH24-07`) | `24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root` | `PASS` |
| 6 | `19-orchestration-blackboard-and-mcp.spec.ts` | `#47` `19#2` MCP Governance & Blackboard | `failed` | `GovernedMcpServerService._draft_proposals` in RAM + lazy `_get_mcp_service` (`ARCH24-01`) | `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `PASS` |
| 7 | `20-process-studio-and-triggers.spec.ts` | `#48` `20#1` 11-step VSM v2 | `failed` | `SqlWorkflowDefinitionsV2Store` not wired (`strict_sql=False`, RAM) (`ARCH24-02`) | `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `PASS` |
| 8 | `20-process-studio-and-triggers.spec.ts` | `#49` `20#2` Sequential Triggers | `failed` | Collision `f"trg-{tid[:8]}"` in `_triggers_lifecycle_ops.py:46-47` (`ARCH24-03`) | `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` | `PASS` |
| 9–11 | `05`, `10`, `11` (`mobile-only`) | `#14`, `#25`, `#27` Mobile Companion | `skipped` | Outside `--project=desktop-cockpit` — kept under `ACTION_ITEM-23.6` (`P2`) | `ACTION_ITEM-23.6` | `skipped` (`mobile-only`) |

---

## 4. Matrix 2 — Remediations `REM24-01..REM24-12`, Findings `UX23-01..UX23-17` & Diagnostics `ARCH24-01..ARCH24-12`

| `REM24` | Target Story (`slug`) | `UX23-*` Resolved | `ARCH24-*` Resolved | Technical Constraints & `< 350` L Split |
|---|---|---|---|---|
| `REM24-01` | `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `UX23-01` (`P0`, zero phantom state) | `ARCH24-01`, `ARCH24-12` | Alembic migration `jira_staged_actions` (`UUIDv7` + outbox) + PG18 persistence for `GovernedMcpServerService` + removal of `_get_jira_service`/`_get_mcp_service` (`jira_and_mcp.py` 7 routes) + split `jira_actions.py` (`459` L $\rightarrow$ `< 300` L) and `GatesAdaptiveHumanReviewSection.tsx` (`378` L $\rightarrow$ `< 300` L). |
| `REM24-02` | `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `UX23-01` (`P0`) | `ARCH24-02`, `ARCH24-12` | Wire `SqlWorkflowDefinitionsV2Store` (`vsm_definitions_v2`), idempotent 11-step VSM / packs seed, move `get_vsm_store`/`get_runs_store` from `_workflows_helpers.py` to `dependencies/`, `strict_sql=True` outside DB-less unit tests. |
| `REM24-03` | `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` | `UX23-06` (triggers & errors) | `ARCH24-03` | Fix `_triggers_lifecycle_ops.py:46-47` (full `tid` or entropic suffix `[-12:]`) + optional `trigger_key` in `WorkflowTriggersModal` (`workflow_triggers.py` 8 routes). |
| `REM24-04` | `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` | `UX23-06` (`P1` waivers & DNA without `"default-ws"`), **`USER24-BUG-6`** | `ARCH24-04` | Effective `await` + `submitting` state in `WorkspaceDnaAndWaiversSection.tsx`, PG18 persistence of Starlark mechanisms (`dependencies/workspace_and_packs.py`), full purge of `"default-ws"`/`"ws-claims-alpha"`/`"ws-[m]on-compte"`, do not mount when `0` spaces, working 5-tab switching in `WorkspaceFiveTabsAndExternalRebaseView.tsx` (`USER24-BUG-6`), split `dna_starlark_and_glossary_lifecycle.py` (`447` L $\rightarrow$ `< 350` L). |
| `REM24-05` | `24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root` | `UX23-08` (MCP bench statuses/steps) | `ARCH24-05`, `ARCH24-07` | Remove synchronous optimistic `PASS` in `useCatalogRemoteTestBench.ts` (`await` HTTP 200), align `audit_ledger` contract (`event_type`/`actor_type`), PG18 persistence for `RemoteServiceTestBenchAndGovernedMcpService` (`handleToggleMcp`, `_exposed_agents`, `_pat_tokens`), split `remote_test_bench_and_mcp_exposure.py` (`440` L $\rightarrow$ `< 350` L). |
| `REM24-06` | `24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root` | — | `ARCH24-12` | Migrate `TwoSpeedFederatedSearchService._speed2_cache` to Redis (TTL `300s` partitioned by user/role/workspace/scope/route), real health on `PacksRegistryPage`, real `wfKey` in `cockpit/index.tsx:113`, `dependencies/` audit. |
| `REM24-07` | `24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell` | `UX23-02` (`P1`), `UX23-03` (`P1`), `UX23-04` (`P1`), `UX23-13` (`P2`), `UX23-14` (`P2`), `UX23-16` (double scroll), **`USER24-BUG-1`**, **`USER24-BUG-4A`**, **`USER24-BUG-4B`**, **`USER24-BUG-5`** | `ARCH24-08`, `ARCH24-11` | `tokens.css` $\rightarrow$ `virtual:orcia-tailwind.css` order in `main.tsx:1-2` + `@layer` split/encapsulation in `tokens.css` (`1 266` L); Desktop vertical scroll lock (`100dvh`/`overflow: hidden`) + systematic Vitest & E2E test (`USER24-BUG-1`); convert `UserSettingsModalDialog` to horizontal `.orcia-ds-tabs` (`Mes Espaces` style, resolving `UX23-02` & `USER24-BUG-4A`); remove duplicate `Paramètres` entry in `SidebarAccountPopover` (`USER24-BUG-4B`); reset `lastIssuedPlaintext` on modal close + readable FR labels without `IDE MCP (SPACE · default)` / `60 RPM` (`USER24-BUG-5`); migrate `AgentDetailAndSandboxModal` (`318` L) to `OrciaDialog` (`max-h-[82vh]`, sticky footer, full slug); remove `150ms` tab transition + unify `[aria-selected="true"]` `FinopsScopePills` + dark contrast `--color-sidebar-active-fg >= 4.5:1`; fix `FourZoneDirectionCShell` (`348` L) height against `#EAF2FB` band, `Accostage` auto-compaction, align `Journal d'Activité →` `/finops`. |
| `REM24-08` | `24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0` | `UX23-07` (`P1`), `UX23-09` (`P1`), `UX23-15` (`P2`), **`USER24-BUG-2`** | `ARCH24-09` | Pass real `platformAdmin` in `cockpit/index.tsx:207-209` + permission-filtered Onboarding (`Accostage`) milestones (`ProgressiveDay0AccostageService`); fix milestone route `"1. Compte Admin"` (`/welcome-setup` $\rightarrow$ `/profile` post-admin / `/cockpit` Day 0) and audit all 6 milestones against `router.tsx` (`USER24-BUG-2`); dedicated Zone 4 `/inbox` route + `docs/help/{fr,en}/inbox.md`; `help` highlight on `/showcase` (`shellPresets.ts`); detach `/organization` from hidden parent + `[Espace]` in `buildShellBreadcrumbItems`; uniform Day 0 pre-admin `Mes Espaces` lock + `FirstBootAdminSetupModal` clarity; `6` `/settings` tabs on `1` row; remove duplicate pack footer & duplicate `/spaces` breadcrumb; split `ShellContainer.tsx` (`378` L $\rightarrow$ `< 300` L). |
| `REM24-09` | `24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy` | `UX23-05` (`P1`), `UX23-08` (`P1`), `UX23-10` (`P1`), `UX23-11` (`P2`), **`USER24-BUG-3`** | `ARCH24-10`, `ARCH24-11` | Markdown rendering (`renderInlineMarkdownNodes` / `FormattedMarkdownContent`) in `ContextualHelpSharedBlocks.tsx` and `ContextualHelpSectionsAndFooter.tsx` (`"Ce qui coince souvent"`, `"Questions fréquentes"`, `"Un exemple réel"`, `"Comment procéder pas à pas"`, `"Repères utiles"`) on `/help` and Zone 4 (`USER24-BUG-3`); SQL filter `ci.lang = locale` on `HELP_ARTICLE` (`sql_federated_search.py:51-329`, `portal_and_help.py:106`); white `OrciaIcon` in `TopHeaderSearchCommand` (`338` L); `100 %` translation of enums/statuses/steps (`PENDING`, `RUNNING`, `PAUSE_AND_ESCALATE`, `OPT_A_*`, `1_NETWORK_TLS_ANTI_SSRF..4_HOT_DRY_RUN`, `COMPLETED`, `PASS`, `HTTP 403`, `(AD-24.7)`, `PostgreSQL 18`, `< 15 s`, `0.5 ms`, `depth=0/1`); rendered Markdown in `PermissionBrokerCard` + URI decoding; replace bare `0` in `CatalogExplorerPanel.tsx:149` (`impactedCount: 261`, `CRITICAL`). |
| `REM24-10` | `24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy` | `UX23-12` (`P2`), `UX23-16` (`P3`) | `ARCH24-11` | Fix `5`-counter grid on `/settings/packs` (`4 Compétences`, split `PacksRegistryPage.tsx` `381` L $\rightarrow$ `< 300` L); `n <= 1` plural rule; readable connector/agent labels; fix `docs/help/fr/` (`` `@` ``, `L4 → L1`); `1440×900` truncations (`StudioCopilotSidebar`, `/spaces`, split `IamSecopsExceptionForm.tsx` `403` L $\rightarrow$ `< 350` L); deduplicate `/ontology`, `/showcase` `4` tabs without internal path, `/wizards`, double space `Mes  Espaces`, `paliers`, `Cassette` casing, FinOps precision `0.002 €`. |
| `REM24-11` | `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` | `UX23-17` (`P3` milestone captures) | `ARCH24-06` | Fix `openCatalogOrAgentsPage` (`workspaceAndCatalogHelpers.ts:126-130`) for `catalog-explorer-panel` (`/catalog`) vs `agents-and-skills-manager-view` (`/agents`); scope `07-spaces` L42 to `page.getByRole("main")`; await established business surface `00 #3/#4` & `04 #12` + add `< 450 KB` milestone captures (`milestone-*.png`) for 11-step VSM, HITL drawer, and tripartite/waivers. |
| `REM24-12` | `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` | Sally counter-audit (`0 P0`, `0 P1`) | `ARCH24-12` + Closure | Frozen run `--project=desktop-cockpit --retries=0 --max-failures=0` in `e2e-campaign-epic-24/`, promote `capabilities.yaml` to `runtime` (`64/65` with `CAP-042` unchanged on `ACTION_ITEM-23.6`), conditional exit closing Epic 24 without an infinite loop. |

> **Full coverage verified:** `12/12` `REM24-*`, `17/17` `UX23-*`, `12/12` `ARCH24-*`, `8/8` Desktop failures/timeouts (`#15`, `#16`, `#40`, `#41`, `#45`, `#47`, `#48`, `#49`).

---

## 5. Matrix 3 — Reassignment of the `26` `failed_e2e` Capabilities (`capabilities.yaml`)

All **`25` Desktop `failed_e2e` capabilities** move from `"23-8-rapports-tech-lead-plan-correction-global-et-initialisation-epic-24"` to their dedicated Epic 24 Story; **`CAP-042`** remains strictly on **`ACTION_ITEM-23.6`** (`P2` Mobile Companion `390×844`).

| Epic 24 Story (`e2e_remediation_ref`) | Count | Assigned `CAP-*` Capabilities | Scope & `runtime` Promotion Criterion |
|---|---:|---|---|
| `24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2` | `8` | `CAP-020`, `CAP-021`, `CAP-024`, `CAP-030`, `CAP-031`, `CAP-032`, `CAP-033`, `CAP-140` | Staged Jira actions, MCP Blackboard governance, gates/HITL (`06 #15`, `19#2 #47`), and `11`-step VSM v2 (`20#1 #48`). |
| `24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws` | `6` | `CAP-010`, `CAP-011`, `CAP-081`, `CAP-084`, `CAP-180`, `CAP-201` | Tripartite waivers, Starlark DNA, spaces without `"default-ws"` (`17#3 #40`), and sequential triggers + glossary (`20#2 #49`). |
| `24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root` | `5` | `CAP-055`, `CAP-082`, `CAP-092`, `CAP-150`, `CAP-200` | MCP exposure, real HTTP remote test bench, `audit_ledger` (`18#5 #45`), FinOps Outbox, and Redis cache. |
| `24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell` | `0`* | *Cross-cutting UX/CSS (`UX23-02..04`, `UX23-13..14`, `UX23-16` across `CAP-060`, `CAP-063`, `CAP-090`, `CAP-200`, etc.)* | Protects already-`runtime` surfaces and fixes Direction C visual regressions prior to final campaign `24-7`. |
| `24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0` | `2` | `CAP-050`, `CAP-067` | Day 0 `Mes Espaces` lock, organization/breadcrumb/Zone 4 navigation consistency (`07`, Onboarding, `/inbox`, `/showcase`). |
| `24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy` | `2` | `CAP-056`, `CAP-057` | Catalog/Packs/Wizards without jargon or wrong counters, `Cmd+K` language filter, and Markdown permissions (`18`). |
| `24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24` | `2` | `CAP-002`, `CAP-080` | `/catalog` & `07-spaces` E2E selectors, `< 450 KB` milestone captures, and frozen Desktop `52/52` campaign (`0` failures). |
| `ACTION_ITEM-23.6` (outside Epic 24) | `1` | `CAP-042` | Mobile Companion `390×844` (`#14`, `#25`, `#27` `mobile-only`, priority `P2`). |
| **Total `failed_e2e`** | **`26`** | **`25` Epic 24 + `1` `ACTION_ITEM-23.6`** | Registry total unchanged: `39 runtime + 26 failed_e2e = 65` capabilities. |

---

## 6. Stories & Tech Lead Reports Summary (`24-1..24-7`)

| Story | `sprint-status.yaml` Key & Tech Lead Report | Wave | Main Objective & Split Large Files (`< 350` L) |
|---|---|---|---|
| `24.1` | [`24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2`](../implementation-artifacts/tech-lead-reports/24-1-persistance-pg18-actions-jira-staged-mcp-et-vsm-v2-tech-lead-report.md) | `0` | Alembic migration `jira_staged_actions` + PG18 persistence `GovernedMcpServerService` + wire `SqlWorkflowDefinitionsV2Store` + split `jira_actions.py` (`459` L) & `GatesAdaptiveHumanReviewSection.tsx` (`378` L). |
| `24.2` | [`24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws`](../implementation-artifacts/tech-lead-reports/24-2-triggers-uuidv7-sans-collision-waivers-await-adn-pg18-et-fin-default-ws-tech-lead-report.md) | `0` | Fix `tid[:8]` collision (`_triggers_lifecycle_ops.py:46-47`), `await` + PG18 waivers & Starlark DNA, purge `"default-ws"`, skip mounting `/spaces` detail at `0` spaces + 5-tab switching (`USER24-BUG-6`), split `dna_starlark_and_glossary_lifecycle.py` (`447` L). |
| `24.3` | [`24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root`](../implementation-artifacts/tech-lead-reports/24-3-banc-mcp-audit-ledger-fin-pass-optimiste-et-assainissement-composition-root-tech-lead-report.md) | `0` | End optimistic `PASS` (`useCatalogRemoteTestBench.ts`), `audit_ledger` contract & PG18 MCP exposure, Redis cache `TwoSpeedFederatedSearchService`, split `remote_test_bench_and_mcp_exposure.py` (`440` L). |
| `24.4` | [`24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell`](../implementation-artifacts/tech-lead-reports/24-4-refonte-css-tailwind-tokens-modales-rgaa-contraste-onglets-et-shell-tech-lead-report.md) | `1` | `tokens.css` $\rightarrow$ Tailwind import (`main.tsx:1-2`), split/layering `tokens.css` (`1 266` L), Desktop `100dvh` scroll lock + systematic test (`USER24-BUG-1`), `UserSettingsModalDialog` horizontal `.orcia-ds-tabs` (`USER24-BUG-4A`), remove duplicate `Paramètres` (`USER24-BUG-4B`), secret reset + MCP labels (`USER24-BUG-5`), `AgentDetailAndSandboxModal` (`318` L) on `OrciaDialog`, tabs & dark RGAA contrast. |
| `24.5` | [`24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0`](../implementation-artifacts/tech-lead-reports/24-5-identite-accostage-cockpit-sync-navigation-zone4-et-coherence-jour0-tech-lead-report.md) | `1` | Milestone route `1. Compte Admin` `/welcome-setup` $\rightarrow$ `/profile` / `/cockpit` and audit 6 milestones vs `router.tsx` (`USER24-BUG-2`), Onboarding `platformAdmin` identity, Zone 4 `/inbox` route, `/showcase` Sidebar, `/organization` & `/spaces` breadcrumb, Day 0 `Mes Espaces` lock & admin modal, split `ShellContainer.tsx` (`378` L). |
| `24.6` | [`24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy`](../implementation-artifacts/tech-lead-reports/24-6-recherche-cmdk-filtre-langue-purge-jargon-packs-et-microcopy-tech-lead-report.md) | `1` | HTML Markdown rendering in `/help` & Zone 4 (`USER24-BUG-3`), `ci.lang = locale` filter (`sql_federated_search.py`), purge enums & `❓` emoji (`TopHeaderSearchCommand`), `/settings/packs` counters, `1440×900` truncations, split `PacksRegistryPage.tsx` (`381` L) & `IamSecopsExceptionForm.tsx` (`403` L). |
| `24.7` | [`24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24`](../implementation-artifacts/tech-lead-reports/24-7-reconciliation-e2e-captures-jalons-campagne-52-sur-52-et-cloture-epic-24-tech-lead-report.md) | `2` | `/catalog` & `07-spaces` E2E helpers, `< 450 KB` milestone captures, frozen Desktop `52/52` campaign (`e2e-campaign-epic-24/`), Sally counter-audit `0 P0 / 0 P1` including `USER24-BUG-1..6`, `capabilities.yaml` promotion & final closure without Epic 25. |

---

## 7. PG18 Invariants, No-Regression Policy & Conditional Exit Without Infinite Loop

1. **PostgreSQL 18 Persistence Guarantee (real `testcontainers`, zero mock)**: every user write (`jira_staged_actions`, MCP proposals/exposures, `vsm_definitions_v2`, sequential triggers, waivers, Starlark DNA, `audit_ledger`, preferences/packs) must survive a backend restart / `F5` reload (`reloadColdFromPg`) with zero in-memory business storage or synthetic `default-ws`.
2. **Zero Regression on Epic 23 Gains (`44 passed` Desktop) & Day 0 (`pnpm db:reset`)**:
   - `_first_boot_reset_guards.py` and `09_reset_db_first_boot.py` must include every new mutable table (`jira_staged_actions`, etc.) in `ORDERED_MUTABLE_TABLES_TO_CLEAR`.
   - No return of `ORCIA_E2E_SEED_FIXTURES`, bypass routes, or Playwright retries (`--retries=0`).
   - `ACTION_ITEM-23.6` remains explicitly open (`P2`) for Mobile Companion `390×844` compatibility (`#14`, `#25`, `#27`, `CAP-042`).
3. **Conditional Closure in `Story 24.7` (without Epic 25 infinite loop)**:
   - **If** the frozen `e2e-campaign-epic-24/` run achieves **`52/52` PASS Desktop (`0 failed`, `0 timedOut`, `3 skipped` `mobile-only`, `0 flaky`)** and the Sally × Winston counter-audit confirms **`0 P0`, `0 P1`**: promote the `25` capabilities to `runtime` (`64/65` with `CAP-042` on `ACTION_ITEM-23.6`) and move `epic-24: done` directly.
   - **If** a marginal residual remains after `24.7`, only a bounded `action_items:` ticket or targeted fix under explicit user decision is opened — never automatic generation of an un-arbitrated Epic 25.

---

## 8. User Feedback Integrated into Epic 24 (`USER24-BUG-1` .. `USER24-BUG-6`)

In addition to the `UX23-*` and `ARCH24-*` findings, six defects observed in live sessions on the Cockpit, Help, Account menu, and My Spaces are integrated directly into Epic 24's execution path:

| Feedback ID | Target Story | Exact Description & Root Cause | Fix & Systematic Test Guardrail |
|---|---|---|---|
| `USER24-BUG-1` | `24-4` (+ `24-7`) | Vertical window scroll allowing scrolling below the workspace shell (empty `#EAF2FB` area below the sidebar and main content). | Lock the Desktop viewport (`100dvh`, `overflow: hidden` on `html, body, #root` and `FourZoneDirectionCShell`, internal columns `h-full min-h-0 overflow-y-auto`) + add `shell-desktop-viewport-scroll-lock-audit.test.tsx` and `assertNoDesktopVerticalPageOverflow` in `layoutGeometryAssertions.ts` / `shell.spec.ts`. |
| `USER24-BUG-2` | `24-5` (+ `24-7`) | In the Cockpit (`"Étape 3 : Parcours en 6 jalons"`), clicking `"1. Compte Admin"` navigates to `/welcome-setup` and shows `Not Found`. | Replace `/welcome-setup` with `/profile` post-admin (`/cockpit` Day 0 pre-admin) in `progressive_accostage.py` and `platformSetupAccostage.ts`, and verify all 6 milestones point to existing routes in `router.tsx` (Vitest test + E2E click). |
| `USER24-BUG-3` | `24-6` (+ `24-7`) | In `/help` and the Zone 4 column (`"Ce qui coince souvent"`, `"Questions fréquentes"`, `"Un exemple réel"`), raw Markdown (`**...**`, `` `ⓘ` ``) renders without HTML formatting. | Use `renderInlineMarkdownNodes` / `FormattedMarkdownContent` in `ContextualHelpSharedBlocks.tsx` and `ContextualHelpSectionsAndFooter.tsx` + test asserting `0` raw `**` / backticks in the rendered DOM. |
| `USER24-BUG-4A` | `24-4` (+ `24-7`) | The `"Paramètres du compte"` modal shows a vertical list at the top-left with empty space and the panel underneath *(the 2-column `REM24-07` arbitration is replaced by the horizontal tab bar)*. | Switch `UserSettingsModalDialog.tsx` to horizontal `.orcia-ds-tabs` / `.orcia-ds-tab` tabs (`aria-orientation="horizontal"`) identical to `"Mes Espaces"`, with the panel below the tabs. |
| `USER24-BUG-4B` | `24-4` (+ `24-7`) | In the bottom-left Account menu (`SidebarAccountPopover`), `"Paramètres"` and `"Personnalisation"` open the same modal. | Remove the `"Paramètres"` entry (`account-popover-settings-btn`) to keep only `"Personnalisation"` (`account-popover-personalization-btn`), `"Profil"`, `"Aide"`, and `"Se déconnecter"`, and synchronize E2E/Vitest helpers/tests. |
| `USER24-BUG-5` | `24-4` (+ `24-7`) | In the `"Clés IDE & MCP"` tab, the display `"IDE MCP (SPACE · default) · pat_mcp_... /api/v1/mcp/spaces/default · 60 RPM"` is confusing and the `"ne sera plus jamais affichée"` banner reappears after closing/reopening the modal. | Reset `lastIssuedPlaintext` to `null` as soon as the modal closes (and on tab change) in `useSidebarAccountSettings.ts`, redesign the cards in clear French without `IDE MCP (SPACE · default)` or `60 RPM`, and verify in E2E that the banner is absent on reopen. |
| `USER24-BUG-6` | `24-2` (+ `24-7`) | In `"Mes Espaces"` (`/spaces`), the `"default-ws"` detail block renders even when no space exists (and the `"5. Membres & Équipe"` tab renders `"2. DOCUMENTS & SOURCES"`). | Never mount `WorkspaceDnaAndWaiversSection` when `0` spaces exist (`targetWorkspace === null`), purge `"default-ws"` everywhere, and wire panel rendering in `WorkspaceFiveTabsAndExternalRebaseView.tsx` to `activeTab`. |
